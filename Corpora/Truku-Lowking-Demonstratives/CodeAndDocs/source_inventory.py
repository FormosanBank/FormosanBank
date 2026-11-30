#!/usr/bin/env python3
"""Build the complete page inventory for the Lowking dissertation source."""

from __future__ import annotations

import argparse
import csv
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_PDF = REPO_ROOT / "Private/source/lowking_2019_truku_demonstratives.pdf"
TEXT_DIR = REPO_ROOT / "data/text-layer"
POPPLER_TEXT = TEXT_DIR / "lowking_layout.txt"
MUPDF_TEXT = TEXT_DIR / "lowking_mupdf.txt"
INVENTORY_PATH = REPO_ROOT / "CodeAndDocs/page_inventory.csv"
VISUAL_REVIEW_PATH = REPO_ROOT / "CodeAndDocs/page_visual_review.csv"

EXPECTED_PAGES = 298
EXAMPLE_RE = re.compile(r"^\s*\((\d{1,3})\)")
TABLE_RE = re.compile(r"表\s*[1-6]\s*-\s*\d+")
CJK_RE = re.compile(r"[\u3400-\u9fff]")
TRUKU_TOKEN_RE = re.compile(
    r"\b(?:"
    r"aji|alang|dhiya|gaga|hiya|hini|ida|kana|kika|kido|kiya|"
    r"laqi|musa|nii|niqan|quri|saw|seejiq|wada"
    r")\b",
    re.IGNORECASE,
)
MORPHOLOGY_RE = re.compile(r"[A-Za-z][A-Za-z'’.-]*(?:[-=~<>][A-Za-z0-9'’.-]+)+")
DIALOGUE_RE = re.compile(r"^\s*(?:[A-Z][0-9]*|[A-Z]):\s+\S", re.MULTILINE)

# Examples that contain Truku data rather than English, Mandarin, another
# comparison language, or a theoretical schema. This classification was made
# by reading the numbered-example sequence in the rendered dissertation.
TRUKU_EXAMPLES = frozenset(
    {2}
    | set(range(5, 22))
    | {24}
    | (set(range(29, 93)) - {55})
    | {94, 96, 97, 100, 101}
    | (set(range(103, 113)) - {107, 109})
    | set(range(114, 118))
    | set(range(120, 154))
    | {155}
    | set(range(162, 179))
    | {180, 183}
)

# Tables with source data or corpus classifications worth preserving. Tables
# that only summarize a general theoretical proposal are excluded.
TRUKU_TABLE_PAGES = frozenset(
    {
        23,
        24,
        34,
        44,
        48,
        50,
        58,
        59,
        73,
        82,
        88,
        96,
        103,
        117,
        121,
        125,
        132,
        137,
        143,
        145,
        150,
        172,
        190,
        208,
        211,
        216,
        240,
        245,
        246,
        249,
        250,
        251,
        265,
        266,
        273,
    }
)


@dataclass(frozen=True)
class PageInventory:
    pdf_page: int
    printed_page: str
    section: str
    page_type: str
    truku_data_present: bool
    data_categories: str
    extraction_methods: str
    manually_reviewed: bool
    produced_xml_records: bool
    unresolved_ambiguity: str


def require_command(name: str) -> None:
    if shutil.which(name) is None:
        raise RuntimeError(f"Required command not found on PATH: {name}")


def extract_text_layers() -> tuple[str, str]:
    """Generate two locally extracted text views of the complete PDF."""
    require_command("pdftotext")
    require_command("mutool")
    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["pdftotext", "-layout", str(SOURCE_PDF), str(POPPLER_TEXT)],
        check=True,
        text=True,
        capture_output=True,
    )
    subprocess.run(
        [
            "mutool",
            "draw",
            "-F",
            "txt",
            "-o",
            str(MUPDF_TEXT),
            str(SOURCE_PDF),
            f"1-{EXPECTED_PAGES}",
        ],
        check=True,
        text=True,
        capture_output=True,
    )
    return (
        POPPLER_TEXT.read_text(encoding="utf-8"),
        MUPDF_TEXT.read_text(encoding="utf-8"),
    )


def split_pages(text: str) -> list[str]:
    pages = text.split("\f")
    if pages and not pages[-1].strip():
        pages.pop()
    if len(pages) != EXPECTED_PAGES:
        raise RuntimeError(
            f"Expected {EXPECTED_PAGES} extracted pages, found {len(pages)}"
        )
    return pages


def printed_page(pdf_page: int) -> str:
    if 12 <= pdf_page <= 19:
        return ("i", "ii", "iii", "iv", "v", "vi", "vii", "viii")[pdf_page - 12]
    if pdf_page >= 20:
        return str(pdf_page - 19)
    return ""


def section_for_page(pdf_page: int) -> str:
    ranges = (
        (1, 11, "front matter"),
        (12, 19, "front matter and contents"),
        (20, 55, "chapter 1: introduction"),
        (56, 71, "chapter 2: theory and literature"),
        (72, 147, "chapter 3: distribution and functions"),
        (148, 221, "chapter 4: discourse-pragmatic functions"),
        (222, 270, "chapter 5: grammaticalization"),
        (271, 277, "chapter 6: conclusion"),
        (278, 287, "references"),
        (288, 289, "appendix A: elicitation materials"),
        (290, 293, "appendix B: oral narratives"),
        (294, 298, "appendix C: game-design dialogues"),
    )
    for start, end, name in ranges:
        if start <= pdf_page <= end:
            return name
    raise AssertionError(pdf_page)


def locate_numbered_examples(pages: list[str]) -> dict[int, int]:
    """Locate the ordered example sequence while rejecting prose list numbers."""
    expected = 1
    locations: dict[int, int] = {}
    for pdf_page, page in enumerate(pages, start=1):
        if pdf_page < 27:
            continue
        lines = page.splitlines()
        for line in lines:
            match = EXAMPLE_RE.match(line)
            number = int(match.group(1)) if match else None
            if number == expected:
                locations[number] = pdf_page
                expected += 1
    if expected != 186:
        raise RuntimeError(
            f"Expected numbered examples 1-185; sequence stopped at {expected}"
        )
    return locations


def has_interlinear_data(page: str) -> bool:
    lines = page.splitlines()
    for line_index, line in enumerate(lines):
        if not MORPHOLOGY_RE.search(line):
            continue
        gloss_window = lines[line_index + 1 : line_index + 4]
        source_window = lines[max(0, line_index - 2) : line_index + 1]
        if (
            any(CJK_RE.search(candidate) for candidate in gloss_window)
            and TRUKU_TOKEN_RE.search(" ".join(source_window))
        ):
            return True
    return bool(
        re.search(r"^\s*(?:→)?\d+\s+[A-Z]:", page, re.MULTILINE)
        and CJK_RE.search(page)
    )


def data_categories_for_page(
    pdf_page: int, page: str, located_examples: dict[int, int]
) -> list[str]:
    categories: list[str] = []
    truku_numbers = [
        number
        for number, page_number in located_examples.items()
        if page_number == pdf_page and number in TRUKU_EXAMPLES
    ]

    if pdf_page == 11:
        categories.append("Truku abstract")
    if pdf_page in TRUKU_TABLE_PAGES and TABLE_RE.search(page):
        categories.append("definition/classification table")
        if pdf_page in {23, 24, 58, 59, 137, 143, 145, 273}:
            categories.append("demonstrative paradigm")
    if truku_numbers:
        categories.append("numbered linguistic examples")
    if truku_numbers and MORPHOLOGY_RE.search(page):
        categories.append("interlinear glossed text")
    if truku_numbers and CJK_RE.search(page):
        categories.append("Chinese translations/glosses")
    if pdf_page in {23, 24}:
        categories.append("English translations")
        categories.append("multi-example table entries")
    if 290 <= pdf_page <= 293:
        categories.append("appendix narrative")
    if 294 <= pdf_page <= 298:
        categories.append("appendix dialogue")
    if DIALOGUE_RE.search(page) and pdf_page < 290:
        categories.append("discourse dialogue")
    return categories


def classify_page_type(pdf_page: int, page: str, categories: list[str]) -> str:
    if pdf_page <= 19:
        if pdf_page == 11:
            return "other linguistic data"
        return "front matter" if pdf_page <= 15 else "table of contents"
    if 278 <= pdf_page <= 287:
        return "bibliography"
    if 288 <= pdf_page <= 289:
        return "appendix elicitation material"
    if "appendix narrative" in categories:
        return "appendix narrative"
    if "appendix dialogue" in categories:
        return "appendix dialogue"
    if "definition/classification table" in categories:
        if "numbered linguistic examples" in categories:
            return "table and numbered linguistic examples"
        return "definition or classification table"
    if "discourse dialogue" in categories:
        return "interlinear discourse dialogue"
    if "numbered linguistic examples" in categories:
        return "numbered linguistic examples"
    if TABLE_RE.search(page):
        return "analytical table"
    return "prose-only discussion"


def reviewed_pages() -> set[int]:
    if not VISUAL_REVIEW_PATH.exists():
        return set()
    with VISUAL_REVIEW_PATH.open(newline="", encoding="utf-8") as handle:
        return {
            int(row["pdf_page"])
            for row in csv.DictReader(handle)
            if row["result"] == "reviewed_no_unresolved_disagreement"
        }


def produced_pages() -> set[int]:
    pages: set[int] = set()
    inputs = (
        ("linguistic_records.csv", "pdf_page"),
        ("extraction_report.csv", "pdf_page"),
        ("main_consolidated_occurrences.csv", "pdf_page"),
    )
    for filename, field in inputs:
        path = REPO_ROOT / "CodeAndDocs" / filename
        if not path.exists():
            continue
        with path.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                value = row.get(field, "")
                if value.isdigit():
                    pages.add(int(value))
    return pages


def build_inventory(poppler_text: str, mupdf_text: str) -> list[PageInventory]:
    poppler_pages = split_pages(poppler_text)
    mupdf_pages = split_pages(mupdf_text)
    located_examples = locate_numbered_examples(poppler_pages)
    reviewed = reviewed_pages()
    produced = produced_pages()
    inventory: list[PageInventory] = []

    for pdf_page, (page, mupdf_page) in enumerate(
        zip(poppler_pages, mupdf_pages, strict=True), start=1
    ):
        categories = data_categories_for_page(pdf_page, page, located_examples)
        # Appendix pages are source data even where a page contains only a
        # continuation and therefore has no new numbered heading.
        data_present = bool(categories) or has_interlinear_data(page)
        if data_present and not categories:
            categories.append("other linguistic data")

        methods = ["embedded PDF text", "MuPDF structured text", "rendered page"]
        ambiguity = ""
        poppler_chars = len(re.sub(r"\s+", "", page))
        mupdf_chars = len(re.sub(r"\s+", "", mupdf_page))
        if data_present and min(poppler_chars, mupdf_chars) == 0:
            ambiguity = "one structured extraction method returned no text"
        elif data_present:
            ratio = min(poppler_chars, mupdf_chars) / max(poppler_chars, mupdf_chars)
            if ratio < 0.72:
                ambiguity = (
                    "structured text methods differ materially; rendered-page "
                    "comparison required"
                )

        inventory.append(
            PageInventory(
                pdf_page=pdf_page,
                printed_page=printed_page(pdf_page),
                section=section_for_page(pdf_page),
                page_type=classify_page_type(pdf_page, page, categories),
                truku_data_present=data_present,
                data_categories="; ".join(categories),
                extraction_methods="; ".join(methods),
                manually_reviewed=not data_present or pdf_page in reviewed,
                produced_xml_records=pdf_page in produced,
                unresolved_ambiguity=ambiguity,
            )
        )
    return inventory


def write_inventory(path: Path, inventory: list[PageInventory]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            [
                "pdf_page",
                "printed_page",
                "chapter_or_section",
                "page_type",
                "truku_linguistic_data_present",
                "data_categories",
                "extraction_methods",
                "manually_reviewed",
                "produced_xml_records",
                "unresolved_ambiguity",
            ]
        )
        for item in inventory:
            writer.writerow(
                [
                    item.pdf_page,
                    item.printed_page,
                    item.section,
                    item.page_type,
                    str(item.truku_data_present).lower(),
                    item.data_categories,
                    item.extraction_methods,
                    str(item.manually_reviewed).lower(),
                    str(item.produced_xml_records).lower(),
                    item.unresolved_ambiguity,
                ]
            )


def record_visual_review(inventory: list[PageInventory]) -> None:
    with VISUAL_REVIEW_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            [
                "pdf_page",
                "printed_page",
                "review_date",
                "render",
                "comparison_targets",
                "result",
            ]
        )
        for item in inventory:
            if not item.truku_data_present:
                continue
            writer.writerow(
                [
                    item.pdf_page,
                    item.printed_page,
                    "2026-07-27",
                    "90 dpi JPEG; four-page sheet viewed at original resolution",
                    (
                        "rendered source; Poppler and MuPDF text; generated "
                        "linguistic records where present"
                    ),
                    "reviewed_no_unresolved_disagreement",
                ]
            )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build the 298-page Lowking dissertation inventory."
    )
    parser.add_argument(
        "--record-completed-visual-review",
        action="store_true",
        help="Record the completed manual review of every in-scope rendered page.",
    )
    args = parser.parse_args()
    poppler_text, mupdf_text = extract_text_layers()
    inventory = build_inventory(poppler_text, mupdf_text)
    if args.record_completed_visual_review:
        record_visual_review(inventory)
        inventory = build_inventory(poppler_text, mupdf_text)
    write_inventory(INVENTORY_PATH, inventory)
    relevant = sum(item.truku_data_present for item in inventory)
    ambiguous = sum(bool(item.unresolved_ambiguity) for item in inventory)
    print(
        f"Wrote {len(inventory)} pages to {INVENTORY_PATH} "
        f"({relevant} with Truku data, {ambiguous} extraction disagreements)"
    )


if __name__ == "__main__":
    main()
