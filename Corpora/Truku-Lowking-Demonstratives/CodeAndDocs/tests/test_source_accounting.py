"""Every source unit is accounted for: emitted, or rejected with a reason.

The test enumerates the SOURCE's own units, never the build's output:

- the appendix (the game dialogues and the two stories, PDF pages 290-298):
  every nonblank printed line, as pdftotext prints it, read by
  audit_source_page_lines.audit_pages();
- the numbered Truku examples in scope (source_inventory.TRUKU_EXAMPLES): each
  must be recovered from the text layer by the extractor
  (linguistic_extract.extract_main_records) and present in the XML, either as an
  S or as a later occurrence of an S (main_consolidated_occurrences.csv).

A unit is "rejected" when rejected_lines.csv lists it with a reason (its flags)
or a drop_record row of CodeAndDocs/review/review_adjudication.tsv removes it
with the maintainer's words in its reason.

It skips when the private PDF (or pdftotext) is not on this machine.
"""
from __future__ import annotations

import csv
import re
import shutil
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

HERE = Path(__file__).resolve().parent
CODE = HERE.parent                      # CodeAndDocs/
CORPUS = CODE.parent
sys.path.insert(0, str(CODE))

import audit_source_page_lines  # noqa: E402
import build_xml  # noqa: E402
import linguistic_extract  # noqa: E402
import source_inventory  # noqa: E402

XML_FILE = CORPUS / "XML/Truku/lowking_2019_truku_demonstratives.xml"
REJECTED = CODE / "rejected_lines.csv"
MAIN_CONSOLIDATED = CODE / "main_consolidated_occurrences.csv"
ADJUDICATION = CODE / "review/review_adjudication.tsv"
LEDGER = CODE / "linguistic_records.csv"

needs_source = pytest.mark.skipif(
    not build_xml.SOURCE_PDF.exists() or shutil.which("pdftotext") is None,
    reason="private source PDF or pdftotext not on this machine",
)

TRANSCRIPT = {"game_dialogue_line", "narrative_transcript_line"}
ACCOUNTED = {"retained_in_xml", "covered_by_extracted_sentences", "rejected_line_logged"}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def dropped_by_ruling() -> dict[str, str]:
    """Records a maintainer's ruling removes: record id -> reason."""
    with ADJUDICATION.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    return {row["record"]: row["reason"] for row in rows if row["action"] == "drop_record"}


def xml_sentences() -> list[ET.Element]:
    return ET.parse(XML_FILE).getroot().findall("S")


@needs_source
def test_every_printed_appendix_line_is_emitted_or_rejected():
    rows = audit_source_page_lines.audit_pages()
    transcript = [row for row in rows if row["classification"] in TRANSCRIPT]
    assert transcript, "the audit found no transcript lines on PDF pages 290-298"
    failed = [row for row in rows if row["audit_status"] != "pass"]
    assert not failed, f"{len(failed)} printed lines not accounted for: {failed[:5]}"
    unaccounted = [row for row in transcript if row["disposition"] not in ACCOUNTED]
    assert not unaccounted, f"{len(unaccounted)} transcript lines neither emitted nor rejected: {unaccounted[:5]}"
    emitted_ids = {s.get("id") for s in xml_sentences()}
    dropped = dropped_by_ruling()
    for row in transcript:
        if row["disposition"] != "retained_in_xml":
            continue
        ids = [value for value in row["row_ids"].split("|") if value]
        assert ids, f"PDF {row['pdf_page']}.{row['line_no']}: retained line names no S"
        # an S may have been split into one S per sentence (<id>_s1, <id>_s2, ...)
        for sid in ids:
            if sid in dropped:
                assert dropped[sid].strip(), f"{sid} dropped without a reason"
                continue
            assert sid in emitted_ids or any(e.startswith(sid + "_s") for e in emitted_ids), (
                f"PDF {row['pdf_page']}.{row['line_no']}: {sid} is not in the XML"
            )
    print(f"appendix: {len(transcript)} printed transcript lines, all emitted or rejected")


def test_every_rejection_has_a_reason():
    rows = read_csv(REJECTED)
    empty = [row["pdf_lines"] for row in rows if not row["flags"].strip()]
    assert not empty, f"rejected without a reason: {empty}"


@needs_source
def test_no_truku_example_is_missing():
    if not linguistic_extract.SOURCE_TEXT.exists():
        # the text layer is written by pdftotext; regenerate it from the PDF
        build_xml.run_pdftotext()
    _, missing = linguistic_extract.extract_main_records(linguistic_extract.load_source_text())
    assert not missing, f"in-scope examples the extractor recovers no record for: {missing}"
    in_xml: set[int] = set()
    for sentence in xml_sentences():
        match = re.search(r":example_(\d+)", sentence.get("source", ""))
        if match:
            in_xml.add(int(match.group(1)))
    for row in read_csv(MAIN_CONSOLIDATED):
        if row["example_number"].isdigit():
            in_xml.add(int(row["example_number"]))
    # an example whose every record a ruling removes is rejected with a reason
    dropped = dropped_by_ruling()
    records_by_example: dict[int, list[str]] = {}
    for row in read_csv(LEDGER):
        if row["example_number"].isdigit():
            records_by_example.setdefault(int(row["example_number"]), []).append(row["stable_id"])
    absent = sorted(
        number for number in set(source_inventory.TRUKU_EXAMPLES) - in_xml
        if not records_by_example.get(number)
        or not all(dropped.get(record, "").strip() for record in records_by_example[number])
    )
    assert not absent, f"Truku examples neither in the XML nor removed by a ruling: {absent}"
    print(f"examples: all {len(source_inventory.TRUKU_EXAMPLES)} in-scope Truku examples are in the XML")
