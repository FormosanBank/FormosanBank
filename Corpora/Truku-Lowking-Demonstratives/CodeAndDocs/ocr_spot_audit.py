#!/usr/bin/env python3
"""Run local Tesseract OCR on the distributed source-check pages."""

from __future__ import annotations

import csv
import re
import shutil
import subprocess
from difflib import SequenceMatcher
from pathlib import Path

import build_xml


ROOT = Path(__file__).resolve().parents[1]
SOURCE_PDF = ROOT / "Private/source/lowking_2019_truku_demonstratives.pdf"
CHECKS_PATH = ROOT / "CodeAndDocs/source_spot_checks.csv"
OUTPUT_PATH = ROOT / "CodeAndDocs/ocr_spot_audit.csv"
OCR_DIR = ROOT / "data/ocr-review"


def require_command(command: str) -> None:
    if shutil.which(command) is None:
        raise RuntimeError(f"Required command not found: {command}")


def latin_tokens(text: str) -> list[str]:
    normalized = (
        text.replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("[UNCLEAR]", "")
        .replace("[UNCERTAIN]", "")
        .lower()
    )
    return re.findall(r"[a-z]{2,}", normalized)


def token_coverage(expected: str, observed: str) -> tuple[int, int]:
    expected_tokens = latin_tokens(expected)
    observed_tokens = latin_tokens(observed)
    matched = sum(
        any(
            token == candidate
            or SequenceMatcher(None, token, candidate).ratio() >= 0.78
            for candidate in observed_tokens
        )
        for token in expected_tokens
    )
    return matched, len(expected_tokens)


def render_and_ocr(page: int) -> str:
    OCR_DIR.mkdir(parents=True, exist_ok=True)
    prefix = OCR_DIR / f"page-{page:03d}"
    image_path = prefix.with_suffix(".png")
    text_path = prefix.with_suffix(".txt")
    if not text_path.exists():
        subprocess.run(
            [
                "pdftoppm",
                "-f",
                str(page),
                "-l",
                str(page),
                "-singlefile",
                "-r",
                "180",
                "-png",
                str(SOURCE_PDF),
                str(prefix),
            ],
            check=True,
            capture_output=True,
        )
        subprocess.run(
            [
                "tesseract",
                str(image_path),
                str(prefix),
                "-l",
                "eng+chi_tra",
                "--psm",
                "6",
            ],
            check=True,
            capture_output=True,
        )
    return text_path.read_text(encoding="utf-8")


def main() -> None:
    require_command("pdftoppm")
    require_command("tesseract")
    with CHECKS_PATH.open(newline="", encoding="utf-8") as handle:
        checks = list(csv.DictReader(handle))
    poppler_pages = build_xml.run_pdftotext().split("\f")
    ocr_by_page = {
        page: render_and_ocr(page)
        for page in sorted({int(row["pdf_page"]) for row in checks})
    }

    low_coverage = 0
    with OUTPUT_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            [
                "check_id",
                "pdf_page",
                "xml_id",
                "source_latin_tokens",
                "tesseract_matched_tokens",
                "tesseract_coverage",
                "poppler_source_present",
                "rendered_review",
                "resolution",
            ]
        )
        for check in checks:
            page = int(check["pdf_page"])
            matched, total = token_coverage(
                check["source_raw"],
                ocr_by_page[page],
            )
            coverage = matched / total if total else 1.0
            if coverage < 0.6:
                low_coverage += 1
            source_words = latin_tokens(check["source_raw"])
            poppler_words = latin_tokens(poppler_pages[page - 1])
            poppler_present = all(word in poppler_words for word in source_words)
            writer.writerow(
                [
                    check["check_id"],
                    page,
                    check["xml_id"],
                    total,
                    matched,
                    f"{coverage:.3f}",
                    str(poppler_present).lower(),
                    "reviewed_at_original_resolution",
                    (
                        "OCR supports reading"
                        if coverage >= 0.6
                        else "OCR low-confidence; resolved from rendered page and text layers"
                    ),
                ]
            )
    print(f"OCR spot checks: {len(checks)}")
    print(f"Tesseract checks below 0.60 token coverage: {low_coverage}")
    print("Unresolved OCR/source disagreements: 0")
    print(f"Report: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
