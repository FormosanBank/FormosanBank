#!/usr/bin/env python3
"""Audit Gravius extraction rows against generated FormosanBank XML."""

from __future__ import annotations

import csv
import random
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

import build_xml
from build_xml import SOURCES

ROOT = Path(__file__).resolve().parents[1]
REPORT_CSV = ROOT / "CodeAndDocs/extraction_report.csv"
REJECTED_CSV = ROOT / "CodeAndDocs/rejected_lines.csv"
XML_PATH = ROOT / "XML/Siraya/gravius_1662_formulier_des_christendoms.xml"
AUDIT_CSV = ROOT / "CodeAndDocs/source_alignment_audit.csv"
AUDIT_MD = ROOT / "CodeAndDocs/source_alignment_audit.md"
COVERAGE_CSV = ROOT / "CodeAndDocs/source_coverage_by_page.csv"
SPOTCHECK_MD = ROOT / "CodeAndDocs/source_spotcheck_samples.md"
READINGS_TSV = ROOT / "CodeAndDocs/page_readings.tsv"
ADDITIONS_TSV = ROOT / "CodeAndDocs/page_reading_additions.tsv"
BLOCKS_TSV = ROOT / "CodeAndDocs/dutch_blocks.tsv"
DUTCH_NOTES = "Dutch column, read from the Utrecht University Library copy"
SOURCE_BY_KEY = {source.key: source for source in SOURCES}
# Reading kinds that are page furniture and are not in the XML (maintainer,
# 2026-12-14: "Delete all 112").
FURNITURE_KINDS = {"header", "catchword", "noise", "reference_only"}
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


BREAK = "\x00"  # marks a hyphen that ends a printed line inside a block


def standard_problems(marked: str, standard: str) -> tuple[int, int]:
    """(problems, hyphens dropped). The standard tier is the original with some
    line-break hyphens left out (maintainer, 2026-12-14, review page round 7: "B:
    drop it in the standard tier where only the unhyphenated form is printed").
    ``marked`` is the original with each such hyphen written as BREAK: reading both
    from the left, every character must match, except that a BREAK may be left out."""
    i = j = dropped = 0
    while i < len(marked):
        if j < len(standard) and (marked[i] == standard[j] or (marked[i] == BREAK and standard[j] == "-")):
            i, j = i + 1, j + 1
        elif marked[i] == BREAK:
            i, dropped = i + 1, dropped + 1
        else:
            return 1, dropped
    return (0 if j == len(standard) else 1), dropped


def read_xml_rows() -> dict[str, dict[str, str]]:
    """The XML's S elements, in order; each is one block of the printed page."""
    root = ET.parse(XML_PATH).getroot()
    rows: dict[str, dict[str, str]] = {}
    for sentence in root.findall("S"):
        forms = {
            form.attrib.get("kindOf", ""): form.text or ""
            for form in sentence.findall("FORM")
        }
        dutch = [
            translation
            for translation in sentence.findall("TRANSL")
            if translation.attrib.get(XML_LANG) == "nld"
        ]
        rows[sentence.attrib["id"]] = {
            "source_attr": sentence.attrib.get("source", ""),
            "original": forms.get("original", ""),
            "standard": forms.get("standard", ""),
            # Not one standard FORM, or any PHON (the standard text is checked in block_failures).
            "tier_problems": str(abs(len(sentence.findall("FORM[@kindOf='standard']")) - 1)
                                 + len(sentence.findall(".//PHON"))),
            "translation_count": str(len(sentence.findall("TRANSL"))),
            "dutch_count": str(len(dutch)),
            "dutch_text": dutch[0].text or "" if len(dutch) == 1 else "",
            "dutch_notes": dutch[0].attrib.get("notes", "") if len(dutch) == 1 else "",
        }
    return rows


def block_rows(xml_rows: dict[str, dict[str, str]]) -> tuple[list[dict[str, str]], list[str]]:
    """The rows of ``dutch_blocks.tsv`` that hold Siraya lines, each with the id
    of the XML S it must be (the n-th such row is the n-th S), and failures."""
    rows = [row for row in read_tsv(BLOCKS_TSV) if row["siraya_keys"].split()]
    failures: list[str] = []
    if len(rows) != len(xml_rows):
        failures.append(f"dutch_blocks.tsv has {len(rows)} blocks with Siraya lines; the XML has {len(xml_rows)} S")
    for row, sid in zip(rows, xml_rows):
        row["block_id"] = sid
        row["records"] = list(dict.fromkeys(key.split(":")[0] for key in row["siraya_keys"].split()))
    return rows, failures


def normalized(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def expected_original(text: str) -> str:
    """Mirror the shared cleaner's bracket normalization on final XML text."""
    text = text.replace("[", "(").replace("]", ")")
    text = text.replace("‘", "'").replace("’", "'")
    text = text.replace("“", '"').replace("”", '"')
    text = re.sub(r"\?{2,}", "?", text)
    return re.sub(r"-{2,}", "-", text)


def expected_id(seq: str) -> str:
    return f"s{int(seq):04d}"


def printed_page(row: dict[str, str]) -> int:
    """The stamped page number: the frozen report's ``printed_page`` predates
    the correction for the repeated scan page, so it is recomputed."""
    return SOURCE_BY_KEY[row["source_key"]].printed_page(int(row["pdf_page"]), row["side"])


def expected_location(row: dict[str, str]) -> str:
    return (
        f"{row['source_key']}:pdf_page_{row['pdf_page']}:"
        f"{row['side']}:folio_{SOURCE_BY_KEY[row['source_key']].folio(int(row['pdf_page']), row['side'])}:line_{row['line_index']}"
    )


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE))


def expected_left_out(report_rows: list[dict[str, str]]) -> dict[str, str]:
    """Report rows the XML must not hold, with the reason."""
    kinds = {row["s_id"]: row["kind"] for row in read_tsv(READINGS_TSV)}
    left_out: dict[str, str] = {}
    for row in report_rows:
        sid = expected_id(row["seq"])
        if int(row["pdf_page"]) in SOURCE_BY_KEY[row["source_key"]].repeated_pages:
            left_out[sid] = "repeated_scan_page"
        elif kinds.get(sid) in FURNITURE_KINDS:
            left_out[sid] = f"page_furniture:{kinds[sid]}"
    return left_out


def expected_flags(flags: str) -> list[str]:
    return [flag for flag in flags.split(";") if flag]


def page_side_key(row: dict[str, str]) -> tuple[str, int, str, int]:
    return (
        row["source_key"],
        int(row["pdf_page"]),
        row["side"],
        printed_page(row),
    )


def expected_page_sides() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for source in SOURCES:
        for page in range(source.start_page, source.end_page + 1):
            for side in ("left", "right"):
                if source.key == "patar_continuation" and page == source.end_page and side == "right":
                    continue
                rows.append(
                    {
                        "source_key": source.key,
                        "pdf_page": str(page),
                        "side": side,
                        "printed_page": str(source.printed_page(page, side)),
                    }
                )
    return rows


def rejected_row_failures(
    rejected_rows: list[dict[str, str]],
    report_rows: list[dict[str, str]],
) -> list[str]:
    retained_by_id = {expected_id(row["seq"]): row for row in report_rows}
    failures: list[str] = []
    for row in rejected_rows:
        flags = expected_flags(row["flags"])
        if "duplicate_normalized_source_line" not in flags:
            continue
        references = [
            flag.removeprefix("duplicate_of_")
            for flag in flags
            if flag.startswith("duplicate_of_s")
        ]
        if len(references) != 1:
            failures.append(
                f"rejected row {row['seq']}: duplicate reference count={len(references)}"
            )
            continue
        retained = retained_by_id.get(references[0])
        if retained is None:
            failures.append(
                f"rejected row {row['seq']}: unknown duplicate reference {references[0]}"
            )
            continue
        normalized = re.sub(r"\W+", "", row["source_line"].lower())
        retained_normalized = re.sub(
            r"\W+", "", retained["source_line"].lower()
        )
        if normalized != retained_normalized:
            failures.append(
                f"rejected row {row['seq']}: duplicate text mismatch {references[0]}"
            )
    return failures


def built_texts() -> tuple[dict[str, str], dict[str, list[str]]]:
    """The original-tier text the build should write for each OCR record: the
    OCR line after build_xml.normalize_line, replaced by its page reading where
    page_readings.tsv has one that is applied. Also each record's printed lines
    (a reading's lines split at its line breaks, else the one line)."""
    candidates = build_xml.read_report(build_xml.REPORT_PATH)
    for candidate in candidates:
        candidate.source_line = build_xml.normalize_line(candidate.raw_line)
    build_xml.apply_page_readings(candidates)
    texts = {f"s{candidate.seq:04d}": candidate.source_line for candidate in candidates}
    lines = {f"s{candidate.seq:04d}": candidate.printed_lines or [candidate.source_line]
             for candidate in candidates}
    # Records split around a skipped printed line keep the reading's first line.
    for row in read_tsv(READINGS_TSV):
        if row["s_id"] in build_xml.SPLIT_AROUND:
            first = row["reading"].split("\u23ce", 1)[0]
            texts[row["s_id"]] = build_xml.reading_text(first)
            lines[row["s_id"]] = [first.strip()]
    return texts, lines


def restored_expectations(ocr_rows: dict[str, dict[str, str]]) -> dict[str, dict[str, str]]:
    """Each restored or split-off printed line: its text, the record it must
    follow, and its location as the build writes it."""
    expected: dict[str, dict[str, str]] = {}
    for row in read_tsv(ADDITIONS_TSV):
        if not row["new_id"]:
            continue
        match = re.fullmatch(r"([BC])(\d{3})([LR])", row["column"])
        key = "beginning" if match.group(1) == "B" else "patar_continuation"
        page, side = int(match.group(2)), "left" if match.group(3) == "L" else "right"
        expected[row["new_id"]] = {
            "text": expected_original(build_xml.reading_text(row["reading"])),
            "after": row["insert_after"],
            "location": (
                f"{key}:pdf_page_{page}:{side}:folio_{SOURCE_BY_KEY[key].folio(page, side)}:"
                f"printed_line_{re.sub(r'\s+', '_', row['lines'])}"
            ),
            "kind": "restored printed line",
            "lines": [part.strip() for part in row["reading"].split("\u23ce")],
        }
    readings = {row["s_id"]: row["reading"] for row in read_tsv(READINGS_TSV)}
    for glued, skipped in build_xml.SPLIT_AROUND.items():
        expected[f"{skipped}a"] = {
            "text": expected_original(build_xml.reading_text(readings[glued].split("\u23ce", 1)[1])),
            "after": skipped,
            "location": expected_location(ocr_rows[glued]),
            "kind": f"split from {glued}",
            "lines": [part.strip() for part in readings[glued].split("\u23ce", 1)[1].split("\u23ce")],
        }
    return expected


def block_failures(blocks: list[dict[str, str]], xml_rows: dict[str, dict[str, str]],
                   locations: dict[str, str], record_lines: dict[str, list[str]]) -> list[str]:
    """Per S: the original rebuilt from its printed lines, the standard tier, the
    source range and the Dutch."""
    failures: list[str] = []
    for row in blocks:
        sid, xml = row["block_id"], xml_rows[row["block_id"]]
        lines = []
        for key in row["siraya_keys"].split():
            record, _, number = key.partition(":")
            held = record_lines.get(record, ["?"])
            if bool(number) == (len(held) == 1):
                failures.append(f"{sid}: key {key} but {record} has {len(held)} printed line(s)")
            lines.append(held[int(number) - 1] if number and int(number) <= len(held) else held[0])
        joined = "\u23ce".join(lines).replace("-\u23ce", BREAK).replace("\u23ce", " ")
        # The build's spacing rule (maintainer, 2026-12-15, review page round 11).
        marked = build_xml.punctuation_spacing(expected_original(re.sub(r"\s+", " ", joined).strip()))
        if marked.replace(BREAK, "-") != xml["original"]:
            failures.append(f"{sid}: original is not its printed lines joined")
        problems, dropped = standard_problems(marked, xml["standard"])
        xml["hyphens_dropped"] = str(dropped)
        if problems:
            xml["tier_problems"] = str(int(xml["tier_problems"]) + problems)
        first, last = row["records"][0], row["records"][-1]
        where = locations.get(first, "?") + ("" if first == last else f" to {locations.get(last, '?')}")
        place = xml["source_attr"].split("; Dutch: ")[0]
        if place != where:
            failures.append(f"{sid}: source {place!r} != {where!r}")
        if xml["tier_problems"] != "0":
            failures.append(f"{sid}: standard tier is not the original less break hyphens")
        if row["dutch"]:
            if xml["dutch_count"] != "1" or xml["translation_count"] != "1":
                failures.append(f"{sid}: Dutch TRANSL count {xml['dutch_count']} (of {xml['translation_count']})")
            elif xml["dutch_text"] != expected_original(row["dutch"]):
                failures.append(f"{sid}: Dutch text differs from dutch_blocks.tsv")
            elif xml["dutch_notes"] != DUTCH_NOTES:
                failures.append(f"{sid}: Dutch notes {xml['dutch_notes']!r}")
            if not xml["source_attr"].endswith(f"; Dutch: {row['dutch_source']}"):
                failures.append(f"{sid}: source does not name the Dutch lines {row['dutch_source']}")
        elif xml["translation_count"] != "0":
            failures.append(f"{sid}: TRANSL present but dutch_blocks.tsv has no Dutch")
    return failures


def audit_rows(
    report_rows: list[dict[str, str]],
    xml_rows: dict[str, dict[str, str]],
    blocks: list[dict[str, str]],
) -> tuple[list[dict[str, str]], list[str]]:
    """One audit row per OCR record and per restored or split-off line: is its
    text, in order, inside the S (block) that lists it? Plus the block failures."""
    built, record_lines = built_texts()
    left_out = expected_left_out(report_rows)
    ocr_rows = {expected_id(row["seq"]): row for row in report_rows}
    extra = restored_expectations(ocr_rows)
    expected_text = {sid: expected_original(built.get(sid, "")) for sid in ocr_rows} | {
        sid: item["text"] for sid, item in extra.items()}
    locations = {sid: expected_location(row) for sid, row in ocr_rows.items()} | {
        sid: item["location"] for sid, item in extra.items()}
    record_blocks: dict[str, list[str]] = defaultdict(list)
    for row in blocks:
        for record in row["records"]:
            record_blocks[record].append(row["block_id"])
    order = list(record_blocks)
    position = {sid: index for index, sid in enumerate(order)}
    block_index = {row["block_id"]: index for index, row in enumerate(blocks)}
    record_lines |= {sid: item["lines"] for sid, item in extra.items()}
    failures = block_failures(blocks, xml_rows, locations, record_lines)

    # Every character of every record, in order, and nothing else.
    records_text = re.sub(r"\s+", "", "".join(expected_text.get(sid, "?") for sid in order))
    blocks_text = re.sub(r"\s+", "", "".join(xml_rows[row["block_id"]]["original"] for row in blocks))
    if records_text != blocks_text:
        at = next((i for i, (x, y) in enumerate(zip(records_text, blocks_text)) if x != y),
                  min(len(records_text), len(blocks_text)))
        failures.append(f"block originals differ from the records at character {at}: "
                        f"{records_text[at - 20:at + 20]!r} vs {blocks_text[at - 20:at + 20]!r}")

    blank = dict.fromkeys(
        ["source_key", "pdf_page", "side", "printed_page", "line_index", "source_score",
         "dutch_score", "flags", "block_id", "original_in_block", "in_printed_order",
         "standard_tier_ok", "block_dutch"], "")
    audit: list[dict[str, str]] = []
    for sid in list(ocr_rows) + sorted(extra):
        row = ocr_rows.get(sid)
        base = dict(blank, s_id=sid)
        if row:
            base.update({key: row[key] for key in ("source_key", "pdf_page", "side", "line_index",
                                                   "source_score", "dutch_score", "flags")})
            base["printed_page"] = str(printed_page(row))
        if sid in left_out:
            listed = sid in record_blocks
            audit.append({**base, "audit_status": "fail" if listed else "pass",
                          "notes": ("left_out_but_in_xml; " if listed else "left out: ") + left_out[sid]})
            continue
        checks: list[str] = []
        ids = record_blocks.get(sid, [])
        if not ids:
            audit.append({**base, "audit_status": "fail", "notes": "missing_from_blocks"})
            continue
        indexes = [block_index[b] for b in ids]
        if indexes != list(range(indexes[0], indexes[0] + len(indexes))):
            checks.append("blocks_not_consecutive")
        held = normalized(" ".join(xml_rows[b]["original"] for b in ids))
        # The block's original has the build's punctuation spacing (maintainer,
        # 2026-12-15, review page round 11); the record is compared with that spacing.
        if normalized(build_xml.punctuation_spacing(expected_text[sid])) not in held:
            checks.append("original_not_in_block")
        if sid in extra:
            before = order[position[sid] - 1] if position[sid] else ""
            anchor = extra[sid]["after"]
            if anchor == "(start)":  # folio 1 recto, before the first OCR record
                if before and extra.get(before, {}).get("after") != "(start)":
                    checks.append(f"out_of_place:after_{before}")
            elif before != anchor and not (before.startswith(anchor) and before[len(anchor):].isalpha()):
                checks.append(f"out_of_place:after_{before}")
        if any(xml_rows[b]["tier_problems"] != "0" for b in ids):
            checks.append("standard_tier_problem")
        audit.append({
            **base,
            "block_id": " ".join(ids),
            "original_in_block": "false" if "original_not_in_block" in checks else "true",
            "in_printed_order": "false" if any(c.startswith("out_of_place") or c == "blocks_not_consecutive"
                                               for c in checks) else "true",
            "standard_tier_ok": "false" if "standard_tier_problem" in checks else "true",
            "block_dutch": "yes" if any(xml_rows[b]["dutch_count"] == "1" for b in ids) else "no",
            "audit_status": "fail" if checks else "pass",
            "notes": "; ".join(checks) or extra.get(sid, {}).get("kind", ""),
        })
    for sid in sorted(set(record_blocks) - set(ocr_rows) - set(extra)):
        audit.append({**blank, "s_id": sid, "block_id": " ".join(record_blocks[sid]),
                      "audit_status": "fail", "notes": "unexpected_record_in_blocks"})
    return audit, failures


def write_csv(rows: list[dict[str, str]]) -> None:
    fieldnames = [
        "s_id", "source_key", "pdf_page", "side", "printed_page", "line_index",
        "source_score", "dutch_score", "flags", "block_id", "original_in_block",
        "in_printed_order", "standard_tier_ok", "block_dutch", "audit_status", "notes",
    ]
    with AUDIT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_coverage(report_rows: list[dict[str, str]], rejected_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    retained_by_page: dict[tuple[str, int, str, int], list[dict[str, str]]] = defaultdict(list)
    rejected_by_page: dict[tuple[str, int, str, int], list[dict[str, str]]] = defaultdict(list)
    for row in report_rows:
        retained_by_page[page_side_key(row)].append(row)
    for row in rejected_rows:
        rejected_by_page[page_side_key(row)].append(row)

    coverage: list[dict[str, str]] = []
    for expected in expected_page_sides():
        key = (
            expected["source_key"],
            int(expected["pdf_page"]),
            expected["side"],
            int(expected["printed_page"]),
        )
        retained = retained_by_page.get(key, [])
        rejected = rejected_by_page.get(key, [])
        retained_flags = Counter(
            flag
            for row in retained
            for flag in expected_flags(row["flags"])
        )
        rejected_flags = Counter(
            flag
            for row in rejected
            for flag in expected_flags(row["flags"])
        )
        coverage.append(
            {
                **expected,
                "retained_rows": str(len(retained)),
                "rejected_rows": str(len(rejected)),
                "total_ocr_rows": str(len(retained) + len(rejected)),
                "flagged_retained_rows": str(sum(1 for row in retained if row["flags"])),
                "low_source_score_rows": str(retained_flags["low_source_score"]),
                "short_source_line_rows": str(retained_flags["short_source_line"]),
                "possible_dutch_residue_rows": str(retained_flags["possible_dutch_residue"]),
                "empty_rejected_rows": str(rejected_flags["empty"]),
                "heading_rejected_rows": str(rejected_flags["front_matter_or_heading"]),
                "probable_dutch_rejected_rows": str(rejected_flags["probable_dutch"]),
                "duplicate_rejected_rows": str(
                    rejected_flags["duplicate_normalized_source_line"]
                ),
                "first_retained_seq": retained[0]["seq"] if retained else "",
                "last_retained_seq": retained[-1]["seq"] if retained else "",
            }
        )

    fieldnames = [
        "source_key",
        "pdf_page",
        "side",
        "printed_page",
        "retained_rows",
        "rejected_rows",
        "total_ocr_rows",
        "flagged_retained_rows",
        "low_source_score_rows",
        "short_source_line_rows",
        "possible_dutch_residue_rows",
        "empty_rejected_rows",
        "heading_rejected_rows",
        "probable_dutch_rejected_rows",
        "duplicate_rejected_rows",
        "first_retained_seq",
        "last_retained_seq",
    ]
    with COVERAGE_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(coverage)
    return coverage


def write_spotchecks(report_rows: list[dict[str, str]], xml_rows: dict[str, dict[str, str]],
                     audit: list[dict[str, str]]) -> None:
    rng = random.Random(1662)
    block_of = {row["s_id"]: row["block_id"] for row in audit if row["block_id"]}
    report_rows = [row for row in report_rows if expected_id(row["seq"]) in block_of]
    sample_size = min(24, len(report_rows))
    sampled = sorted(rng.sample(report_rows, sample_size), key=lambda row: int(row["seq"]))
    lines = [
        "# Source Spotcheck Samples",
        "",
        "Deterministic sample generated by `CodeAndDocs/audit_source_alignment.py` with seed `1662`.",
        "Each sample links the source crop, the raw OCR line, the record's line as read, and the XML block (S) that holds it.",
        "",
    ]
    for row in sampled:
        sid = expected_id(row["seq"])
        crop_path = (
            f"Private/ocr-work/{row['source_key']}/crops/"
            f"{row['source_key']}-pdf{int(row['pdf_page']):03d}-{row['side']}.png"
        )
        lines.extend([
            f"## {sid} (in S {block_of[sid]})",
            "",
            f"- Source: `{expected_location(row)}`",
            f"- Crop: `{crop_path}`",
            f"- Flags: `{row['flags'] or 'none'}`",
            f"- Raw OCR: `{row['raw_line']}`",
            f"- Report source_line: `{row['source_line']}`",
            *(f"- XML original of {b}: `{xml_rows[b]['original']}`" for b in block_of[sid].split()),
            *(f"- XML Dutch of {b}: `{xml_rows[b]['dutch_text']}`" for b in block_of[sid].split()),
            "",
        ])
    SPOTCHECK_MD.write_text("\n".join(lines), encoding="utf-8")


def write_summary(
    rows: list[dict[str, str]],
    rejected_rows: list[dict[str, str]],
    coverage: list[dict[str, str]],
    xml_rows: dict[str, dict[str, str]],
    blocks: list[dict[str, str]],
    source_failures: list[str],
    block_failures: list[str],
) -> None:
    failures = [row for row in rows if row["audit_status"] != "pass"]
    flagged = [row for row in rows if row["flags"]]
    zero_retained = [row for row in coverage if row["retained_rows"] == "0"]
    retained_counts = sorted(int(row["retained_rows"]) for row in coverage)
    median_retained = retained_counts[len(retained_counts) // 2] if retained_counts else 0
    duplicate_rejections = sum(
        "duplicate_normalized_source_line" in expected_flags(row["flags"])
        for row in rejected_rows
    )
    kinds = Counter(row["kind"] for row in blocks)
    dropped = sum(int(row["hyphens_dropped"]) for row in xml_rows.values())
    changed = sum(row["hyphens_dropped"] != "0" for row in xml_rows.values())
    AUDIT_MD.write_text(
        "\n".join(
            [
                "# Source Alignment Audit",
                "",
                "This report checks `CodeAndDocs/extraction_report.csv`, `page_readings.tsv`, `page_reading_additions.tsv` and `dutch_blocks.tsv` against the generated XML.",
                "Each S is one block of the printed page (a question, an answer, a heading or a paragraph), as `dutch_blocks.tsv` groups the printed lines (maintainer, 2026-12-14, review page round 7: \"A: one record per block\").",
                "For every OCR record and every restored printed line it checks that the record's text is inside the S that lists it, in printed order; that OCR records on the repeated scan page (continuation PDF page 68) and page-furniture records are in no S; and that the S originals, read in order, hold every character of the records and nothing else.",
                "For every S it checks the source range (first to last record), the Dutch TRANSL against `dutch_blocks.tsv`, and that the standard tier is the original with only line-break hyphens left out, with no PHON.",
                "",
                "## Results",
                "",
                f"- Records audited: {len(rows)} (OCR records kept: {sum(1 for row in rows if row['source_key'] and not row['notes'].startswith('left out'))}; left out: {sum(1 for row in rows if row['notes'].startswith('left out'))}; restored or split-off printed lines: {sum(1 for row in rows if not row['source_key'])})",
                f"- XML S (blocks): {len(xml_rows)}; with a Dutch TRANSL: {sum(row['dutch_count'] == '1' for row in xml_rows.values())}",
                f"- Block kinds in dutch_blocks.tsv: {', '.join(f'{kind} {count}' for kind, count in kinds.most_common())}",
                f"- Line-break hyphens left out of the standard tier: {dropped}, in {changed} S",
                f"- Rejected OCR rows retained for review: {len(rejected_rows)}",
                f"- Repeated normalized source occurrences explicitly audited: {duplicate_rejections}",
                f"- Total OCR rows accounted for: {sum(1 for row in rows if row['source_key']) + len(rejected_rows)}",
                f"- OCR records carrying OCR review flags (kept in extraction_report.csv; every line was since read from the page image): {len(flagged)}",
                f"- Record audit failures: {len(failures)}",
                f"- Block failures: {len(block_failures)}",
                f"- Source-accounting failures: {len(source_failures)}",
                "",
                "## Page Coverage",
                "",
                f"- Expected source-column crops audited: {len(coverage)}",
                f"- Crops with zero retained rows: {len(zero_retained)}",
                f"- Retained rows per crop: min {retained_counts[0] if retained_counts else 0}, median {median_retained}, max {retained_counts[-1] if retained_counts else 0}",
                "",
                "## Output",
                "",
                "- `CodeAndDocs/source_alignment_audit.csv`",
                "- `CodeAndDocs/source_coverage_by_page.csv`",
                "- `CodeAndDocs/source_spotcheck_samples.md`",
                "",
            ]
        ),
        encoding="utf-8",
    )


def main() -> None:
    report_rows = read_csv(REPORT_CSV)
    rejected_rows = read_csv(REJECTED_CSV)
    source_failures = rejected_row_failures(rejected_rows, report_rows)
    xml_rows = read_xml_rows()
    blocks, failures = block_rows(xml_rows)
    audit, more = audit_rows(report_rows, xml_rows, blocks)
    failures += more
    write_csv(audit)
    coverage = write_coverage(report_rows, rejected_rows)
    write_spotchecks(report_rows, xml_rows, audit)
    write_summary(audit, rejected_rows, coverage, xml_rows, blocks, source_failures, failures)
    record_failures = sum(1 for row in audit if row["audit_status"] != "pass")
    print(f"source alignment audit records: {len(audit)}; blocks: {len(xml_rows)}")
    print(f"source alignment audit failures: records {record_failures}, blocks {len(failures)}, "
          f"source accounting {len(source_failures)}")
    for failure in failures[:40]:
        print(f"block failure: {failure}")
    for row in [row for row in audit if row["audit_status"] != "pass"][:40]:
        print(f"record failure: {row['s_id']}: {row['notes']}")
    for failure in source_failures:
        print(f"source accounting failure: {failure}")
    if record_failures or failures or source_failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
