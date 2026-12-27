#!/usr/bin/env python3
"""Verify every immutable reviewed tier against the canonical XML.

The expected XML is the reviewed ledgers built by build_xml.py with the
student's review and the maintainer's adjudication applied (apply_review.py,
stage "review"), then the sign corrections of gloss_sign_corrections.tsv
(apply_sign_corrections.py) and the host + clitic pairs of clitic_merges.tsv
(apply_clitic_merges.py). Only the original tiers are compared: FORM original/alternate
and the TRANSL elements that are not the standard gloss tier.
"""

from __future__ import annotations

import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import apply_review
import apply_clitic_merges
import apply_sign_corrections
import build_xml


ROOT = Path(__file__).resolve().parents[1]
XML_PATH = ROOT / "XML/Truku/lowking_2019_truku_demonstratives.xml"


def normalized_text(element: ET.Element, text: str) -> str:
    if element.tag == "TRANSL":
        text = text.translate(
            str.maketrans(
                {
                    "「": '"',
                    "」": '"',
                    "“": '"',
                    "”": '"',
                    "＂": '"',
                    "‘": "'",
                    "’": "'",
                }
            )
        )
    if element.tag == "FORM":
        # clean_xml.py writes the full-width ， and 。 the student typed in a few
        # Latin-script word boxes as , and ., and straightens typographic quotes,
        # which the parser keeps as printed (POL-010; audit card F9).
        text = text.translate(str.maketrans({"，": ",", "。": ".", "‘": "'", "’": "'", "“": '"', "”": '"'}))
    if element.find("UNCLEAR") is not None:
        text = text.rstrip()
    return " ".join(text.split())


def compared_attributes(element: ET.Element) -> tuple[tuple[str, str], ...]:
    # apply_gloss_standard.py stamps kindOf="original" on W/M glosses (g5).
    return tuple(
        sorted(
            (key, value)
            for key, value in element.attrib.items()
            if not (element.tag == "TRANSL" and key == "kindOf")
        )
    )


def compared_child(child: ET.Element) -> bool:
    if child.tag == "FORM":
        return child.attrib.get("kindOf") in {"original", "alternate"}
    return child.tag == "TRANSL" and child.attrib.get("kindOf") != "standard"


def freeze_leaf(element: ET.Element) -> tuple[object, ...]:
    return (
        element.tag,
        compared_attributes(element),
        normalized_text(element, element.text or ""),
        tuple(
            (
                child.tag,
                tuple(sorted(child.attrib.items())),
                child.text or "",
                " ".join((child.tail or "").split()),  # pretty-print layout around <UNCLEAR/> is not content
            )
            for child in element
        ),
    )


def freeze_morpheme(element: ET.Element) -> tuple[object, ...]:
    return (
        tuple(sorted(element.attrib.items())),
        tuple(
            freeze_leaf(child)
            for child in element
            if compared_child(child)
        ),
    )


def freeze_word(element: ET.Element) -> tuple[object, ...]:
    return (
        tuple(sorted(element.attrib.items())),
        tuple(
            freeze_leaf(child)
            for child in element
            if compared_child(child)
        ),
        tuple(freeze_morpheme(child) for child in element.findall("M")),
    )


def freeze_sentence(element: ET.Element) -> tuple[object, ...]:
    return (
        tuple(sorted(element.attrib.items())),
        tuple(
            freeze_leaf(child)
            for child in element
            if compared_child(child)
        ),
        tuple(freeze_word(child) for child in element.findall("W")),
    )


def build_expected_xml(path: Path) -> None:
    appendix, main = build_xml.ledger_records()
    old_xml_path = build_xml.XML_PATH
    try:
        build_xml.XML_PATH = path
        build_xml.write_xml(appendix, main)
    finally:
        build_xml.XML_PATH = old_xml_path
    root = ET.parse(path).getroot()
    apply_review.apply_review_to_root(root)
    # ~ written - in the listed words and glosses (CodeAndDocs/gloss_sign_corrections.tsv)
    apply_sign_corrections.apply_rows(root, apply_sign_corrections.read_rows(apply_sign_corrections.TABLE))
    # host + clitic written as one W for the listed pairs (CodeAndDocs/clitic_merges.tsv)
    apply_clitic_merges.apply_rows(root, apply_clitic_merges.read_rows(apply_clitic_merges.TABLE))
    apply_review.serialize(root, path)


def verify() -> tuple[int, int, int, list[str]]:
    with tempfile.TemporaryDirectory(prefix="truku-reviewed-delivery-") as temp_dir:
        expected_path = Path(temp_dir) / "expected.xml"
        build_expected_xml(expected_path)
        expected_root = ET.parse(expected_path).getroot()
    actual_root = ET.parse(XML_PATH).getroot()

    failures: list[str] = []
    if actual_root.attrib != expected_root.attrib:
        failures.append("TEXT metadata differs from reviewed build")
    expected = {
        sentence.attrib["id"]: freeze_sentence(sentence)
        for sentence in expected_root.findall("S")
    }
    actual = {
        sentence.attrib["id"]: freeze_sentence(sentence)
        for sentence in actual_root.findall("S")
    }
    for sentence_id in sorted(set(expected) | set(actual)):
        if sentence_id not in actual:
            failures.append(f"{sentence_id}: missing from canonical XML")
        elif sentence_id not in expected:
            failures.append(f"{sentence_id}: not present in reviewed ledgers + review")
        elif actual[sentence_id] != expected[sentence_id]:
            failures.append(f"{sentence_id}: immutable reviewed tiers differ")

    sentence_count = len(actual_root.findall("S"))
    word_count = len(actual_root.findall(".//W"))
    morpheme_count = len(actual_root.findall(".//M"))
    expected_shape = (
        len(expected_root.findall("S")),
        len(expected_root.findall(".//W")),
        len(expected_root.findall(".//M")),
    )
    if (sentence_count, word_count, morpheme_count) != expected_shape:
        failures.append(
            "canonical shape differs: expected {} S/{} W/{} M, found ".format(*expected_shape)
            + f"{sentence_count} S/{word_count} W/{morpheme_count} M"
        )
    return sentence_count, word_count, morpheme_count, failures


def main() -> None:
    sentence_count, word_count, morpheme_count, failures = verify()
    print(
        f"reviewed delivery: {sentence_count} S, {word_count} W, "
        f"{morpheme_count} M"
    )
    print(f"immutable tier failures: {len(failures)}")
    for failure in failures[:20]:
        print(f"- {failure}")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
