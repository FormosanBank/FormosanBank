#!/usr/bin/env python3
"""Audit every appendix source page line against extraction dispositions."""

from __future__ import annotations

import csv
import re
from collections import Counter, deque
from pathlib import Path

import build_xml


ROOT = Path(__file__).resolve().parents[1]
REPORT_CSV = ROOT / "CodeAndDocs/extraction_report.csv"
REJECTED_CSV = ROOT / "CodeAndDocs/rejected_lines.csv"
AUDIT_CSV = ROOT / "CodeAndDocs/source_page_line_audit.csv"
AUDIT_MD = ROOT / "CodeAndDocs/source_page_line_audit.md"

NARRATIVE_SOURCES = {"pear_story_001", "frog_story_004"}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def page_in_span(value: str, page: int) -> bool:
    for part in re.split(r"[|,]", value or ""):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start, end = part.split("-", 1)
            if start.isdigit() and end.isdigit() and int(start) <= page <= int(end):
                return True
        elif part == str(page):
            return True
    return False


def latin_signature(text: str) -> str:
    text = text.replace(build_xml.UNCLEAR_MARKER, "UNCLEAR")
    text = text.replace(build_xml.UNCLEAR_REPORT_TEXT, "UNCLEAR")
    text = text.replace(build_xml.UNCERTAIN_READING_MARKER, "")
    text = text.replace(build_xml.UNCERTAIN_READING_REPORT_TEXT, "")
    return "".join(build_xml.LATIN_RE.findall(text)).lower()


def narrative_signature(raw_line: str) -> str:
    prepared = build_xml.prepare_narrative_text(raw_line)
    return latin_signature(build_xml.clean_line(prepared))


def build_indexes(
    retained_rows: list[dict[str, str]],
    consolidated_rows: list[dict[str, str]],
    rejected_rows: list[dict[str, str]],
) -> tuple[
    dict[tuple[str, str, str, str, str], deque[str]],
    dict[tuple[str, str, str, str, str], deque[str]],
    dict[tuple[str, str, str, str, str], deque[str]],
    dict[tuple[str, int], str],
]:
    retained_exact: dict[tuple[str, str, str, str, str], deque[str]] = {}
    consolidated_exact: dict[tuple[str, str, str, str, str], deque[str]] = {}
    rejected_exact: dict[tuple[str, str, str, str, str], deque[str]] = {}
    narrative_pages: dict[tuple[str, int], list[str]] = {}

    for row in retained_rows:
        row_id = row["id"]
        key = (
            row["source_id"],
            row["pdf_page"],
            row["pdf_lines"],
            row.get("speaker", ""),
            row["raw_line"],
        )
        retained_exact.setdefault(key, deque()).append(row_id)
        if row["source_id"] in NARRATIVE_SOURCES:
            for page in range(290, 299):
                if page_in_span(row["pdf_page"], page):
                    narrative_pages.setdefault((row["source_id"], page), []).append(row["form"])
                    for alternate in filter(None, row.get("alternate_forms", "").split("|")):
                        narrative_pages.setdefault((row["source_id"], page), []).append(alternate)

    for row in rejected_rows:
        row_id = f"rejected_{int(row['seq']):04d}"
        key = (
            row["source_id"],
            row["pdf_page"],
            row["pdf_lines"],
            row.get("speaker", ""),
            row["raw_line"],
        )
        rejected_exact.setdefault(key, deque()).append(row_id)

    for row in consolidated_rows:
        key = (
            row["source_id"],
            row["pdf_page"],
            row["pdf_lines"],
            row.get("speaker", ""),
            row["raw_line"],
        )
        consolidated_exact.setdefault(key, deque()).append(row["canonical_id"])

    narrative_signatures = {
        key: latin_signature(" ".join(parts)) for key, parts in narrative_pages.items()
    }
    return retained_exact, consolidated_exact, rejected_exact, narrative_signatures


def row(
    pdf_page: int,
    dissertation_page: str,
    line_no: int,
    source_id: str,
    classification: str,
    disposition: str,
    audit_status: str,
    raw_line: str,
    cleaned_line: str = "",
    row_ids: list[str] | None = None,
    notes: str = "",
) -> dict[str, str]:
    return {
        "pdf_page": str(pdf_page),
        "dissertation_page": dissertation_page,
        "line_no": str(line_no),
        "source_id": source_id,
        "classification": classification,
        "disposition": disposition,
        "audit_status": audit_status,
        "row_ids": "|".join(row_ids or []),
        "raw_line": raw_line,
        "cleaned_line": cleaned_line,
        "notes": notes,
    }


def audit_pages() -> list[dict[str, str]]:
    retained_rows = read_csv(REPORT_CSV)
    # texts and dialogues are not folded: every printed line is a retained row
    consolidated_rows: list[dict[str, str]] = []
    rejected_rows = read_csv(REJECTED_CSV)
    (
        retained_exact,
        consolidated_exact,
        rejected_exact,
        narrative_signatures,
    ) = build_indexes(retained_rows, consolidated_rows, rejected_rows)

    text = build_xml.run_pdftotext()
    pages = text.split("\f")
    audit: list[dict[str, str]] = []
    current_source = ""

    for pdf_page in range(290, 299):
        lines = pages[pdf_page - 1].splitlines()
        dissertation_page = build_xml.dissertation_page(lines)
        for line_no, raw_line in enumerate(lines, start=1):
            stripped = raw_line.strip()
            if not stripped:
                continue
            if build_xml.PAGE_NUMBER_RE.match(stripped):
                audit.append(
                    row(
                        pdf_page,
                        dissertation_page,
                        line_no,
                        current_source,
                        "page_number",
                        "non_transcript",
                        "pass",
                        stripped,
                    )
                )
                continue
            if stripped.startswith("2. Pear Story 001"):
                current_source = "pear_story_001"
                audit.append(
                    row(
                        pdf_page,
                        dissertation_page,
                        line_no,
                        current_source,
                        "section_header",
                        "non_transcript",
                        "pass",
                        stripped,
                    )
                )
                continue
            if stripped.startswith("3. Frog Story 004"):
                current_source = "frog_story_004"
                audit.append(
                    row(
                        pdf_page,
                        dissertation_page,
                        line_no,
                        current_source,
                        "section_header",
                        "non_transcript",
                        "pass",
                        stripped,
                    )
                )
                continue
            if "編號：13" in stripped:
                current_source = "game_design_013"
                audit.append(
                    row(
                        pdf_page,
                        dissertation_page,
                        line_no,
                        current_source,
                        "section_header",
                        "non_transcript",
                        "pass",
                        stripped,
                    )
                )
                continue
            if "編號：1" in stripped:
                current_source = "game_design_001"
                audit.append(
                    row(
                        pdf_page,
                        dissertation_page,
                        line_no,
                        current_source,
                        "section_header",
                        "non_transcript",
                        "pass",
                        stripped,
                    )
                )
                continue
            if build_xml.APPENDIX_HEADER_RE.match(stripped) or stripped.startswith("1. "):
                audit.append(
                    row(
                        pdf_page,
                        dissertation_page,
                        line_no,
                        current_source,
                        "appendix_or_table_header",
                        "non_transcript",
                        "pass",
                        stripped,
                    )
                )
                continue

            if current_source in NARRATIVE_SOURCES:
                signature = narrative_signature(stripped)
                page_signature = narrative_signatures.get((current_source, pdf_page), "")
                ok = bool(signature) and signature in page_signature
                audit.append(
                    row(
                        pdf_page,
                        dissertation_page,
                        line_no,
                        current_source,
                        "narrative_transcript_line",
                        "covered_by_extracted_sentences" if ok else "unmatched",
                        "pass" if ok else "fail",
                        stripped,
                        build_xml.display_form(
                            build_xml.clean_line(build_xml.prepare_narrative_text(stripped))
                        ),
                        notes="" if ok else "cleaned line signature not found in retained narrative rows for this page",
                    )
                )
                continue

            if current_source.startswith("game_design"):
                match = build_xml.SPEAKER_RE.match(stripped)
                if not match:
                    audit.append(
                        row(
                            pdf_page,
                            dissertation_page,
                            line_no,
                            current_source,
                            "game_context_line",
                            "unmatched",
                            "fail",
                            stripped,
                            notes="nonblank line inside game section lacks a speaker label",
                        )
                    )
                    continue
                speaker, utterance = match.groups()
                source_line = f"{pdf_page}.{line_no}"
                retained_key = (
                    current_source,
                    str(pdf_page),
                    source_line,
                    speaker,
                    utterance,
                )
                rejected_key = (
                    current_source,
                    str(pdf_page),
                    source_line,
                    speaker,
                    utterance,
                )
                retained_ids = retained_exact.get(retained_key, deque())
                consolidated_ids = consolidated_exact.get(retained_key, deque())
                rejected_ids = rejected_exact.get(rejected_key, deque())
                if retained_ids:
                    row_id = retained_ids.popleft()
                    audit.append(
                        row(
                            pdf_page,
                            dissertation_page,
                            line_no,
                            current_source,
                            "game_dialogue_line",
                            "retained_in_xml",
                            "pass",
                            stripped,
                            build_xml.display_form(build_xml.clean_line(utterance)),
                            [row_id],
                        )
                    )
                elif consolidated_ids:
                    row_id = consolidated_ids.popleft()
                    audit.append(
                        row(
                            pdf_page,
                            dissertation_page,
                            line_no,
                            current_source,
                            "game_dialogue_line",
                            "consolidated_source_repetition",
                            "pass",
                            stripped,
                            build_xml.display_form(build_xml.clean_line(utterance)),
                            [row_id],
                        )
                    )
                elif rejected_ids:
                    row_id = rejected_ids.popleft()
                    audit.append(
                        row(
                            pdf_page,
                            dissertation_page,
                            line_no,
                            current_source,
                            "game_dialogue_line",
                            "rejected_line_logged",
                            "pass",
                            stripped,
                            build_xml.display_form(build_xml.clean_line(utterance)),
                            [row_id],
                        )
                    )
                else:
                    audit.append(
                        row(
                            pdf_page,
                            dissertation_page,
                            line_no,
                            current_source,
                            "game_dialogue_line",
                            "unmatched",
                            "fail",
                            stripped,
                            build_xml.display_form(build_xml.clean_line(utterance)),
                            notes="speaker line not found in retained or rejected extraction reports",
                        )
                    )
                continue

            audit.append(
                row(
                    pdf_page,
                    dissertation_page,
                    line_no,
                    current_source,
                    "source_context",
                    "non_transcript",
                    "pass",
                    stripped,
                )
            )

    return audit


def write_csv(rows: list[dict[str, str]]) -> None:
    fieldnames = [
        "pdf_page",
        "dissertation_page",
        "line_no",
        "source_id",
        "classification",
        "disposition",
        "audit_status",
        "row_ids",
        "raw_line",
        "cleaned_line",
        "notes",
    ]
    with AUDIT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_summary(rows: list[dict[str, str]]) -> None:
    failures = [row for row in rows if row["audit_status"] != "pass"]
    by_page = Counter(row["pdf_page"] for row in rows)
    by_class = Counter(row["classification"] for row in rows)
    by_disposition = Counter(row["disposition"] for row in rows)
    AUDIT_MD.write_text(
        "\n".join(
            [
                "# Source Page-Line Audit",
                "",
                "This audit classifies every nonblank `pdftotext -layout` line on PDF pages 290-298,",
                "covering the Appendix B/C transcript scope. Transcript lines must either be represented",
                "by retained XML rows, mapped to a canonical repeated XML row, or logged with a supported rejection reason.",
                "",
                "## Results",
                "",
                f"- Nonblank source lines checked: {len(rows)}",
                f"- Audit failures: {len(failures)}",
                "",
                "## Lines By PDF Page",
                "",
                *(f"- {page}: {by_page[page]}" for page in sorted(by_page, key=int)),
                "",
                "## Lines By Classification",
                "",
                *(f"- `{key}`: {by_class[key]}" for key in sorted(by_class)),
                "",
                "## Lines By Disposition",
                "",
                *(f"- `{key}`: {by_disposition[key]}" for key in sorted(by_disposition)),
                "",
                "## Output",
                "",
                "- `CodeAndDocs/source_page_line_audit.csv`",
                "",
            ]
        ),
        encoding="utf-8",
    )


def main() -> None:
    rows = audit_pages()
    write_csv(rows)
    write_summary(rows)
    failures = sum(1 for row in rows if row["audit_status"] != "pass")
    print(f"source page-line rows checked: {len(rows)}")
    print(f"source page-line audit failures: {failures}")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
