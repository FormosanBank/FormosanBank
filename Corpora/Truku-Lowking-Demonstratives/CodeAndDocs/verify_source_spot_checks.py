#!/usr/bin/env python3
"""Verify distributed manual source checks against reports and generated XML."""

from __future__ import annotations

import csv
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import build_xml


ROOT = Path(__file__).resolve().parents[1]
CHECKS_PATH = ROOT / "CodeAndDocs/source_spot_checks.csv"
REPORT_PATH = ROOT / "CodeAndDocs/linguistic_records.csv"
MARKDOWN_PATH = ROOT / "CodeAndDocs/source_spot_checks.md"
XML_PATH = ROOT / "XML/Truku/lowking_2019_truku_demonstratives.xml"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def normalize_space(text: str) -> str:
    return " ".join(text.split())


def normalize_source(text: str) -> str:
    return normalize_space(
        text.replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
    )


def xml_display(element: ET.Element) -> str:
    parts = [element.text or ""]
    for child in element:
        if child.tag != "UNCLEAR":
            raise ValueError(f"Unexpected child in {element.tag}: {child.tag}")
        parts.extend([build_xml.UNCLEAR_REPORT_TEXT, child.tail or ""])
    text = normalize_space("".join(parts))
    return text.replace(
        f" {build_xml.UNCLEAR_REPORT_TEXT}",
        build_xml.UNCLEAR_REPORT_TEXT,
    )


def expected_xml_display(text: str) -> str:
    text = text.replace(build_xml.UNCERTAIN_READING_REPORT_TEXT, "")
    text, _ = build_xml.canonical_sentence_form(text)
    # clean_xml.py straightens typographic quotes in the published XML (POL-010).
    text = text.translate(str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'}))
    text = normalize_space(text)
    return text.replace(
        f" {build_xml.UNCLEAR_REPORT_TEXT}",
        build_xml.UNCLEAR_REPORT_TEXT,
    )


def add_failure(
    failures: list[str],
    check_failures: list[str],
    check_id: str,
    message: str,
) -> None:
    failure = f"{check_id}: {message}"
    failures.append(failure)
    check_failures.append(message)


def verify_translation(
    sentence: ET.Element,
    language: str,
    expected: str,
    failures: list[str],
    check_failures: list[str],
    check_id: str,
) -> None:
    actual = [
        normalize_source(element.text or "")
        for element in sentence.findall("TRANSL")
        if element.attrib.get(XML_LANG) == language
    ]
    expected_values = [
        normalize_source(value)
        for value in expected.split("|")
        if normalize_source(value)
    ]
    if any(value not in actual for value in expected_values):
        add_failure(
            failures,
            check_failures,
            check_id,
            f"{language} translation mismatch",
        )


def write_markdown(
    checks: list[dict[str, str]],
    results: list[tuple[str, str]],
    failures: list[str],
) -> None:
    main_count = sum(not row["xml_id"].startswith("appendix_") for row in checks)
    appendix_count = len(checks) - main_count
    lines = [
        "# Source Spot Checks",
        "",
        (
            f"Result: **{len(checks) - len({value.split(':', 1)[0] for value in failures})}"
            f"/{len(checks)} checks passed**; {len(failures)} individual failures."
        ),
        "",
        (
            f"The sample contains {main_count} main-text records and "
            f"{appendix_count} appendix records distributed from PDF page "
            f"{min(int(row['pdf_page']) for row in checks)} through "
            f"{max(int(row['pdf_page']) for row in checks)}."
        ),
        "",
        "Each check compares the manually transcribed source text and exact PDF "
        "locator with the extraction report and generated XML. Main-text checks "
        "also verify source segmentation, gloss, translation, and W/M tier "
        "presence; appendix checks include uncertainty and alternate readings.",
        "",
        "| Check | PDF / printed page | Source item | XML ID | Category | Result |",
        "|---:|---|---|---|---|---|",
    ]
    for check, (_, result) in zip(checks, results, strict=True):
        item = check["example_number"].replace("|", "\\|")
        lines.append(
            f"| {check['check_id']} | {check['pdf_page']} / "
            f"{check['printed_page']} | {item} | `{check['xml_id']}` | "
            f"{check['check_category']} | {result} |"
        )
    if failures:
        lines.extend(["", "## Failures", ""])
        lines.extend(f"- {failure}" for failure in failures)
    lines.extend(
        [
            "",
            "The `ocr_comparison` column in "
            "`CodeAndDocs/source_spot_checks.csv` records the independent text/"
            "image comparison used for each item.",
            "",
        ]
    )
    MARKDOWN_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    with CHECKS_PATH.open(newline="", encoding="utf-8") as handle:
        checks = list(csv.DictReader(handle))
    if len(checks) < 30:
        raise RuntimeError("At least 30 distributed source checks are required.")
    if any(None in row for row in checks):
        raise RuntimeError("Malformed source check row with extra CSV fields.")
    check_ids = [row["check_id"] for row in checks]
    if len(check_ids) != len(set(check_ids)):
        raise RuntimeError("Duplicate source check IDs.")

    with REPORT_PATH.open(newline="", encoding="utf-8") as handle:
        reports = {
            row["stable_id"]: row
            for row in csv.DictReader(handle)
        }
    root = ET.parse(XML_PATH).getroot()
    sentences = {sentence.attrib["id"]: sentence for sentence in root.findall("S")}
    pages = (
        build_xml.run_pdftotext().split("\f")
        if build_xml.SOURCE_PDF.exists()
        else None
    )

    failures: list[str] = []
    results: list[tuple[str, str]] = []
    for check in checks:
        check_id = check["check_id"]
        check_failures: list[str] = []
        page = int(check["pdf_page"])
        source_page = normalize_source(pages[page - 1]) if pages else ""
        source_raw = normalize_source(check["source_raw"])
        if pages and source_raw not in source_page:
            # Layout extraction can insert whitespace around punctuation.
            relaxed_page = re.sub(r"\s+([,.;:?])", r"\1", source_page)
            relaxed_raw = re.sub(r"\s+([,.;:?])", r"\1", source_raw)
            source_terms = re.findall(
                r"[A-Za-z]+(?:['=-][A-Za-z]+)*",
                relaxed_raw,
            )
            terms_in_order = bool(source_terms) and re.search(
                ".*?".join(re.escape(term) for term in source_terms),
                relaxed_page,
                flags=re.IGNORECASE,
            )
            if relaxed_raw not in relaxed_page and not terms_in_order:
                add_failure(
                    failures,
                    check_failures,
                    check_id,
                    "source transcription not found on PDF page",
                )

        # The xml_* columns hold what the final XML has where the maintainer's
        # rulings or the review changed it (xml_reason names the ruling); the
        # source columns stay what the PDF and the extraction ledger hold.
        # "-" in an xml_* column: the final XML has none (e.g. the alternate became its own S).
        final = lambda field: ("" if check.get(f"xml_{field}") == "-" else check.get(f"xml_{field}")) or (
            "" if check.get(f"xml_{field}") == "-" else check[f"expected_{field}"])
        sentence = sentences.get(check.get("xml_sentence_id") or check["xml_id"])
        if sentence is None:
            add_failure(
                failures,
                check_failures,
                check_id,
                "XML sentence missing",
            )
            results.append((check_id, "; ".join(check_failures)))
            continue
        source = sentence.attrib.get("source", "")
        required_locators = [
            f"pdf_page_{page}",
            f"pdf_lines_{check['pdf_lines']}",
        ]
        if not check["xml_id"].startswith("appendix_"):
            required_locators.append(f"printed_page_{check['printed_page']}")
        if any(locator not in source for locator in required_locators):
            add_failure(
                failures,
                check_failures,
                check_id,
                "XML source locator mismatch",
            )

        original = sentence.find("FORM[@kindOf='original']")
        if original is None:
            add_failure(
                failures,
                check_failures,
                check_id,
                "original FORM missing",
            )
            results.append((check_id, "; ".join(check_failures)))
            continue
        if xml_display(original) != expected_xml_display(final("original")):
            add_failure(
                failures,
                check_failures,
                check_id,
                "original FORM mismatch",
            )

        expected_note = check["expected_note_contains"]
        if expected_note and expected_note.lower() not in original.attrib.get(
            "notes", ""
        ).lower():
            add_failure(
                failures,
                check_failures,
                check_id,
                "FORM note mismatch",
            )

        if build_xml.UNCERTAIN_READING_REPORT_TEXT in check["expected_original"]:
            if "uncertain" not in original.attrib.get("notes", "").lower():
                add_failure(
                    failures,
                    check_failures,
                    check_id,
                    "uncertainty note missing",
                )

        # POL-028: alternates are FORM kindOf="original" ver="alt"
        alternates = [f for f in sentence.findall("FORM")
                      if f.get("kindOf") == "alternate"
                      or (f.get("kindOf") == "original" and f.get("ver") == "alt")]
        expected_alternate = final("alternate")
        if expected_alternate:
            if len(alternates) != 1:
                add_failure(
                    failures,
                    check_failures,
                    check_id,
                    "expected exactly one alternate FORM",
                )
            elif xml_display(alternates[0]) != expected_xml_display(
                expected_alternate
            ):
                add_failure(
                    failures,
                    check_failures,
                    check_id,
                    "alternate FORM mismatch",
                )
            elif (
                build_xml.UNCERTAIN_READING_REPORT_TEXT in expected_alternate
                and "uncertain"
                not in alternates[0].attrib.get("notes", "").lower()
            ):
                add_failure(
                    failures,
                    check_failures,
                    check_id,
                    "alternate uncertainty note missing",
                )
        elif alternates:
            add_failure(
                failures,
                check_failures,
                check_id,
                "unexpected alternate FORM",
            )

        if not check["xml_id"].startswith("appendix_"):
            report = reports.get(check["xml_id"])
            if report is None:
                add_failure(
                    failures,
                    check_failures,
                    check_id,
                    "linguistic extraction report row missing",
                )
            else:
                for check_field, report_field, label in [
                    ("expected_original", "form", "report FORM"),
                    ("expected_segmented", "segmented", "segmentation"),
                    ("expected_gloss", "gloss", "gloss"),
                    ("expected_zho", "chinese_translations", "Chinese translation"),
                    ("expected_eng", "english_translations", "English translation"),
                ]:
                    if normalize_space(check[check_field]) != normalize_space(
                        report[report_field]
                    ):
                        add_failure(
                            failures,
                            check_failures,
                            check_id,
                            f"{label} mismatch in extraction report",
                        )
                # a record split into one S per sentence (_s1, _s2, ...) is counted whole
                parts = [sentences[k] for k in sentences
                         if k == check["xml_id"] or re.fullmatch(re.escape(check["xml_id"]) + r"_s\d+", k)]
                words = [w for part in parts for w in part.findall("W")]
                morphemes = [m for part in parts for m in part.findall(".//M")]
                if len(words) != int(report["word_count"]):
                    add_failure(
                        failures,
                        check_failures,
                        check_id,
                        "XML W count differs from extraction report",
                    )
                if len(morphemes) < int(report["morpheme_count"]):
                    add_failure(
                        failures,
                        check_failures,
                        check_id,
                        "XML omits source morphemes",
                    )
                if any(
                    word.find("TRANSL") is None
                    for word in words
                ):
                    add_failure(
                        failures,
                        check_failures,
                        check_id,
                        "XML word gloss missing",
                    )
                if any(morpheme.find("TRANSL") is None for morpheme in morphemes):
                    add_failure(
                        failures,
                        check_failures,
                        check_id,
                        "XML morpheme gloss missing",
                    )
            verify_translation(
                sentence,
                "zho",
                final("zho"),
                failures,
                check_failures,
                check_id,
            )
            verify_translation(
                sentence,
                "eng",
                final("eng"),
                failures,
                check_failures,
                check_id,
            )

        results.append(
            (check_id, "pass" if not check_failures else "; ".join(check_failures))
        )

    write_markdown(checks, results, failures)
    print(f"source spot checks: {len(checks)}")
    print(f"source spot check failures: {len(failures)}")
    print(
        "private PDF comparison: "
        + ("performed" if pages else "not available; reviewed ledgers checked")
    )
    print(f"report: {MARKDOWN_PATH}")
    for failure in failures:
        print(f"- {failure}")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
