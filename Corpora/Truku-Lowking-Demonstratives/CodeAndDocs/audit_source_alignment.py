#!/usr/bin/env python3
"""Audit Lowking appendix extraction rows against generated FormosanBank XML.

The original FORM, source string and alternates of each row are compared with
the reviewed build (the ledgers plus the student's review and the maintainer's
adjudication, CodeAndDocs/apply_review.py), not with the ledger text alone; a
row the review changed is listed with `reviewed_change` in its notes.
"""

from __future__ import annotations

import csv
import re
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import build_xml
import verify_reviewed_delivery


ROOT = Path(__file__).resolve().parents[1]
REPORT_CSV = ROOT / "CodeAndDocs/extraction_report.csv"
REJECTED_CSV = ROOT / "CodeAndDocs/rejected_lines.csv"
XML_PATH = ROOT / "XML/Truku/lowking_2019_truku_demonstratives.xml"
AUDIT_CSV = ROOT / "CodeAndDocs/source_alignment_audit.csv"
AUDIT_MD = ROOT / "CodeAndDocs/source_alignment_audit.md"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def normalized(text: str) -> str:
    text = (text or "").replace(build_xml.UNCERTAIN_READING_REPORT_TEXT, "")
    text = " ".join(text.split())
    return text.replace(f" {build_xml.UNCLEAR_REPORT_TEXT}", build_xml.UNCLEAR_REPORT_TEXT)


def mixed_content_text(element: ET.Element) -> str:
    parts = [element.text or ""]
    for child in element:
        if child.tag != "UNCLEAR":
            raise ValueError(f"Unexpected mixed-content child in {element.tag}: {child.tag}")
        parts.append(build_xml.UNCLEAR_REPORT_TEXT)
        parts.append(child.tail or "")
    return "".join(parts)


def xml_rows(path: Path = XML_PATH) -> dict[str, dict[str, object]]:
    root = ET.parse(path).getroot()
    rows: dict[str, dict[str, object]] = {}
    for sentence in root.findall("S"):
        forms_by_kind: dict[str, list[str]] = {}
        notes_by_kind: dict[str, list[str]] = {}
        for form in sentence.findall("FORM"):
            kind = form.attrib.get("kindOf", "")
            # POL-028: an alternate reading is kindOf="original" ver="alt"
            # (its standard counterpart, ver="alt", is not counted)
            if form.attrib.get("ver") == "alt":
                kind = "alternate" if kind == "original" else kind + "_alt"
            forms_by_kind.setdefault(kind, []).append(mixed_content_text(form))
            notes_by_kind.setdefault(kind, []).append(form.attrib.get("notes", ""))
        rows[sentence.attrib["id"]] = {
            "source": sentence.attrib.get("source", ""),
            "original": forms_by_kind.get("original", [""])[0],
            "original_notes": notes_by_kind.get("original", [""])[0],
            "standard_count": len(forms_by_kind.get("standard", [])),
            "alternate": forms_by_kind.get("alternate", []),
            "alternate_notes": notes_by_kind.get("alternate", []),
            "phon_count": len(sentence.findall("PHON")),
        }
    return rows


def expected_source(row: dict[str, str]) -> str:
    parts = [
        row["source_id"],
        f"pdf_page_{row['pdf_page']}",
        f"pdf_lines_{row['pdf_lines']}",
        f"dissertation_page_{row['dissertation_page']}",
    ]
    if row.get("speaker"):
        parts.append(f"speaker_{row['speaker']}")
    return ":".join(parts)


def split_alternates(row: dict[str, str]) -> list[str]:
    value = row.get("alternate_forms", "")
    return [] if not value else value.split("|")


def merge_split_rows(rows: dict[str, dict[str, object]]) -> dict[str, dict[str, object]]:
    """A line the review split into one S per sentence (<id>_s1, <id>_s2, ...) is
    checked as the line it came from: the parts' FORMs joined by a space."""
    merged = dict(rows)
    groups: dict[str, list[str]] = {}
    for row_id in rows:
        match = re.fullmatch(r"(appendix_s\d{4}[a-z]?)_s(\d+)", row_id)
        if match:
            groups.setdefault(match.group(1), []).append(row_id)
    for base_id, ids in groups.items():
        ids.sort(key=lambda value: int(value.rpartition("_s")[2]))
        parts = [rows[i] for i in ids]
        merged[base_id] = {
            "source": parts[0]["source"],
            "original": " ".join(str(p["original"]) for p in parts),
            "original_notes": "; ".join(str(p["original_notes"]) for p in parts),
            "standard_count": min(int(p["standard_count"]) for p in parts),
            "alternate": parts[0]["alternate"],
            "alternate_notes": parts[0]["alternate_notes"],
            "phon_count": min(int(p["phon_count"]) for p in parts),
        }
        for i in ids:
            del merged[i]
    return merged


def reviewed_rows() -> dict[str, dict[str, object]]:
    with tempfile.TemporaryDirectory(prefix="truku-source-alignment-") as temp_dir:
        path = Path(temp_dir) / "reviewed.xml"
        verify_reviewed_delivery.build_expected_xml(path)
        return merge_split_rows(xml_rows(path))


RULED_OUT: set[str] = set()


def ruled_out() -> set[str]:
    """Appendix lines the maintainer ruled out (drop_record rows in
    CodeAndDocs/review/review_adjudication.tsv), e.g. appendix_s0154 (port audit card D5)."""
    path = Path(__file__).resolve().parents[1] / "CodeAndDocs/review/review_adjudication.tsv"
    with path.open(encoding="utf-8", newline="") as handle:
        return {row["record"] for row in csv.DictReader(handle, delimiter="\t") if row["action"] == "drop_record"}


def audit_retained(
    report_rows: list[dict[str, str]],
    rows_by_id: dict[str, dict[str, object]],
    reviewed: dict[str, dict[str, object]],
) -> list[dict[str, str]]:
    audit: list[dict[str, str]] = []
    global RULED_OUT
    RULED_OUT = ruled_out()
    for row in report_rows:
        sid = row["id"]
        xml = rows_by_id.get(sid)
        expected = reviewed.get(sid)
        checks: list[str] = []
        dropped = xml is None and expected is None and sid in RULED_OUT
        if dropped:
            pass
        elif xml is None:
            checks.append("missing_xml_row")
        elif expected is None:
            checks.append("missing_reviewed_row")
        else:
            if xml["source"] != expected_source(row):
                checks.append("source_mismatch")
            if normalized(str(xml["original"])) != normalized(str(expected["original"])):
                checks.append("original_mismatch")
            expected_alternates = [normalized(str(value)) for value in expected["alternate"]]
            actual_alternates = [normalized(str(value)) for value in xml["alternate"]]
            if actual_alternates != expected_alternates:
                checks.append("alternate_mismatch")
            original_is_uncertain = (
                build_xml.UNCERTAIN_READING_REPORT_TEXT in row["form"]
            )
            if original_is_uncertain != ("uncertain" in str(xml["original_notes"]).lower()):
                checks.append("original_uncertainty_note_mismatch")
            expected_alt_uncertainty = [
                build_xml.UNCERTAIN_READING_REPORT_TEXT in value
                for value in split_alternates(row)
            ]
            actual_alt_uncertainty = [
                "uncertain" in str(value).lower() for value in xml["alternate_notes"]
            ]
            if actual_alt_uncertainty != expected_alt_uncertainty:
                checks.append("alternate_uncertainty_note_mismatch")
            if xml["standard_count"] != 1:
                checks.append("standard_count_mismatch")
            if xml["phon_count"] != 2:
                checks.append("phon_count_mismatch")
        reviewed_change = bool(
            expected and normalized(str(expected["original"])) != normalized(row["form"])
        )
        audit.append(
            {
                "row_id": sid,
                "source_status": "retained",
                "source_id": row["source_id"],
                "pdf_page": row["pdf_page"],
                "pdf_lines": row["pdf_lines"],
                "dissertation_page": row["dissertation_page"],
                "speaker": row.get("speaker", ""),
                "xml_present": "true" if xml else "false",
                "original_matches_report": (
                    "true"
                    if xml and expected
                    and normalized(str(xml["original"])) == normalized(str(expected["original"]))
                    else ""
                ),
                "source_matches_report": "true" if xml and xml["source"] == expected_source(row) else "",
                "standard_count": str(xml["standard_count"]) if xml else "0",
                "phon_count": str(xml["phon_count"]) if xml else "0",
                "audit_status": "pass" if not checks else "fail",
                "notes": "; ".join(checks) if checks else "left out by the maintainer's ruling (drop_record)" if dropped else "; ".join(
                    filter(None, [row.get("flags", ""), "reviewed_change" if reviewed_change else ""])
                ),
            }
        )
    return audit


def audit_rejected(rejected_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    allowed_reasons = {"empty_after_cleanup", "no_latin_tokens", "too_short"}
    audit: list[dict[str, str]] = []
    for row in rejected_rows:
        flags = set(filter(None, row.get("flags", "").split(";")))
        checks: list[str] = []
        if not flags.intersection(allowed_reasons):
            checks.append("missing_supported_rejection_reason")
        if build_xml.UNCLEAR_REPORT_TEXT in row.get("form", ""):
            checks.append("unclear_source_content_must_be_retained")
        audit.append(
            {
                "row_id": f"rejected_{int(row['seq']):04d}",
                "source_status": "rejected",
                "source_id": row["source_id"],
                "pdf_page": row["pdf_page"],
                "pdf_lines": row["pdf_lines"],
                "dissertation_page": row["dissertation_page"],
                "speaker": row.get("speaker", ""),
                "xml_present": "false",
                "original_matches_report": "",
                "source_matches_report": "",
                "standard_count": "",
                "phon_count": "",
                "audit_status": "pass" if not checks else "fail",
                "notes": "; ".join(checks) if checks else row.get("flags", ""),
            }
        )
    return audit


def audit_extra_xml(
    report_rows: list[dict[str, str]],
    rows_by_id: dict[str, dict[str, object]],
    reviewed: dict[str, dict[str, object]],
) -> list[dict[str, str]]:
    # Rows the review added (a line the build had folded into a repeat) are
    # expected; anything else is extra.
    expected_ids = {
        row["id"] for row in report_rows
    } | {row_id for row_id in reviewed if row_id.startswith("appendix_s")}
    appendix_ids = {
        row_id for row_id in rows_by_id if row_id.startswith("appendix_s")
    }
    extra = sorted(appendix_ids - expected_ids)
    return [
        {
            "row_id": sid,
            "source_status": "extra_xml",
            "source_id": "",
            "pdf_page": "",
            "pdf_lines": "",
            "dissertation_page": "",
            "speaker": "",
            "xml_present": "true",
            "original_matches_report": "",
            "source_matches_report": "",
            "standard_count": str(rows_by_id[sid]["standard_count"]),
            "phon_count": str(rows_by_id[sid]["phon_count"]),
            "audit_status": "fail",
            "notes": "xml_row_not_in_extraction_report",
        }
        for sid in extra
    ]


def write_csv(rows: list[dict[str, str]]) -> None:
    fieldnames = [
        "row_id",
        "source_status",
        "source_id",
        "pdf_page",
        "pdf_lines",
        "dissertation_page",
        "speaker",
        "xml_present",
        "original_matches_report",
        "source_matches_report",
        "standard_count",
        "phon_count",
        "audit_status",
        "notes",
    ]
    with AUDIT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_summary(rows: list[dict[str, str]]) -> None:
    retained = [row for row in rows if row["source_status"] == "retained"]
    rejected = [row for row in rows if row["source_status"] == "rejected"]
    failures = [row for row in rows if row["audit_status"] != "pass"]
    AUDIT_MD.write_text(
        "\n".join(
            [
                "# Source Alignment Audit",
                "",
                "This audit checks `CodeAndDocs/extraction_report.csv` and",
                "`CodeAndDocs/rejected_lines.csv` against the generated XML, with the",
                "student's review and the maintainer's adjudication applied",
                "(`CodeAndDocs/apply_review.py`; rows it changed carry `reviewed_change`).",
                "It verifies retained-row presence, source provenance strings, original FORM text,",
                "alternate FORM preservation, standard tier count, PHON count, and rejected-row accounting.",
                "Mixed-content `[UNCLEAR]` report markers are compared to inline XML `<UNCLEAR/>`.",
                "",
                "## Results",
                "",
                f"- Retained extraction rows checked: {len(retained)}",
                f"- Rejected rows checked: {len(rejected)}",
                f"- Audit failures: {len(failures)}",
                "",
                "## Manual Source Spot Checks",
                "",
                "- PDF page 290 / dissertation page 271 confirms the Pear Story opening and preserves source `???` as inline `<UNCLEAR/>` without creating false sentence boundaries.",
                "- PDF pages 291-292 / dissertation pages 272-273 confirm Frog Story continuity across the physical page break.",
                "- PDF pages 293-295 / dissertation pages 274-276 confirm game 1 speaker labels, source repetitions, and uncertain readings.",
                "- PDF pages 296-298 / dissertation pages 277-279 confirm game 13 speaker labels, repeated turns, and fully unclear utterances.",
                "- The source `ga/hega(??)` reading is primary `ga` plus alternate `hega`; FORM notes retain the source uncertainty on `hega` and the earlier `ay(??)` reading.",
                "",
                "## Output",
                "",
                "- `CodeAndDocs/source_alignment_audit.csv`",
                "",
            ]
        ),
        encoding="utf-8",
    )


def main() -> None:
    report_rows = read_csv(REPORT_CSV)
    rejected_rows = read_csv(REJECTED_CSV)
    rows_by_id = merge_split_rows(xml_rows())
    reviewed = reviewed_rows()
    audit = (
        audit_retained(report_rows, rows_by_id, reviewed)
        + audit_rejected(rejected_rows)
        + audit_extra_xml(report_rows, rows_by_id, reviewed)
    )
    write_csv(audit)
    write_summary(audit)
    failures = sum(1 for row in audit if row["audit_status"] != "pass")
    print(f"source alignment retained rows: {len(report_rows)}")
    print(f"source alignment rejected rows: {len(rejected_rows)}")
    print(f"source alignment audit failures: {failures}")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
