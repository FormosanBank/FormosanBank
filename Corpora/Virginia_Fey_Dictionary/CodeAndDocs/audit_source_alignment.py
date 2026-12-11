#!/usr/bin/env python3
"""Fail-closed source coverage audit for the Virginia Fey corpus."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

from lxml import etree

from reconcile_source import XML_LANG, load_decisions, normalize, validate_inputs


def english_tokens(text: str | None) -> set[str]:
    return set(
        re.findall(
            r"[A-Za-z]+(?:['’-][A-Za-z]+)*",
            unicodedata.normalize("NFC", text or "").lower(),
        )
    )


def han_characters(text: str | None) -> set[str]:
    return {
        character
        for character in unicodedata.normalize("NFC", text or "")
        if "\u3400" <= character <= "\u9fff"
    }


def tier_text(node: etree._Element) -> str:
    return "".join(node.itertext())


def original_form(sentence: etree._Element) -> etree._Element:
    forms = sentence.xpath('./FORM[@kindOf="original"]')
    if len(forms) != 1:
        raise ValueError(
            f"{sentence.get('id')}: expected one original FORM, found {len(forms)}"
        )
    return forms[0]


def build_expected(
    decisions: dict, rows: dict[int, list[str]]
) -> tuple[dict[str, int], dict[str, str], dict[str, str | None]]:
    row_by_id = {f"S{row}": row for row in rows}
    form_by_id = {f"S{row}": rows[row][3].strip() for row in rows}
    form_note_by_id: dict[str, str | None] = {}

    for decision in decisions["form_variants"]:
        row = decision["source_row"]
        for variant in decision["variants"]:
            sentence_id = variant["id"]
            if sentence_id in row_by_id and sentence_id != f"S{row}":
                raise ValueError(
                    f"variant id collides with a source row: {sentence_id}"
                )
            row_by_id[sentence_id] = row
            form_by_id[sentence_id] = variant["form"]
            form_note_by_id[sentence_id] = decision["source_form"]

    for decision in decisions["single_form_decisions"]:
        sentence_id = f"S{decision['source_row']}"
        form_by_id[sentence_id] = decision["form"]
        # The sheet's text of a repaired row is the converter's damage. It is a
        # FORM note only where the decision keeps it; otherwise no note at all.
        form_note_by_id[sentence_id] = (
            decision["source_form"] if decision.get("keep_source_form_note") else None
        )
    return row_by_id, form_by_id, form_note_by_id


def apply_same_form_merges(
    decisions: dict, row_by_id: dict[str, int]
) -> dict[str, list[int]]:
    """Source rows behind each S: a merged pair is one S carrying both rows."""
    rows_by_id = {sentence_id: [row] for sentence_id, row in row_by_id.items()}
    for survivor, merged in decisions["same_form_merges"]["expected"]:
        if survivor not in rows_by_id or merged not in rows_by_id:
            raise ValueError(f"same-form merge names an unknown id: {survivor}, {merged}")
        rows_by_id[survivor].extend(rows_by_id.pop(merged))
    return rows_by_id


def dictionary_format_moves(path: Path) -> tuple[set[str], set[str]]:
    """Ids that leave, and ids that enter, the sentence file in the dictionary-format step."""
    leaves: set[str] = set()
    enters: set[str] = set()
    with path.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source, delimiter="\t"):
            if row["action"] in {"remove_sentence", "sentence_to_entry"}:
                leaves.add(row["id"])
            elif row["action"] == "move_to_sentences":
                enters.add(row["id"])
            elif row["action"] == "example_to_sentence":
                enters.add(row["new_text"])
    return leaves, enters


def translation_exceptions(decisions: dict) -> dict[tuple[int, str], set[str]]:
    result: dict[tuple[int, str], set[str]] = defaultdict(set)
    for item in decisions["translation_token_exceptions"]:
        result[(item["source_row"], item["lang"])].update(item["tokens"])
    return result


def validate_translation_shape(
    sentence: etree._Element,
    source_rows: list[int],
    rows: dict[int, list[str]],
    exceptions: dict[tuple[int, str], set[str]],
    findings: list[str],
) -> None:
    sentence_id = sentence.get("id")
    by_language: dict[str, list[etree._Element]] = defaultdict(list)
    for translation in sentence.findall("TRANSL"):
        language = translation.get(XML_LANG, "")
        by_language[language].append(translation)
        text = tier_text(translation)
        if text.count("(") != text.count(")") or text.count("（") != text.count("）"):
            findings.append(
                f"{sentence_id}: unbalanced translation parentheses: {text!r}"
            )

    if set(by_language) != {"eng", "zho"}:
        findings.append(
            f"{sentence_id}: expected eng and zho translations, found {sorted(by_language)}"
        )
        return

    for language, nodes in by_language.items():
        keys = [normalize(tier_text(node)) for node in nodes]
        if len(keys) != len(set(keys)):
            findings.append(f"{sentence_id}: duplicate {language} translation text")
        if len(nodes) > 1:
            if nodes[0].get("ver") is not None:
                findings.append(f"{sentence_id}: first {language} translation has ver")
            for node in nodes[1:]:
                if node.get("ver") != "alt":
                    findings.append(
                        f"{sentence_id}: later {language} translation lacks ver=alt"
                    )

        column = 4 if language == "eng" else 5
        source_texts = [rows[row][column].strip() for row in source_rows]
        output_norms = {normalize(tier_text(node)) for node in nodes}
        note_norms = {
            normalize(node.get("notes")) for node in nodes if node.get("notes")
        }
        for source_text in source_texts:
            source_norm = normalize(source_text)
            if source_norm not in output_norms and source_norm not in note_norms:
                findings.append(
                    f"{sentence_id}: {language} source row text is neither an output nor a note: "
                    f"{source_text!r}"
                )

        output_text = " ".join(tier_text(node) for node in nodes)
        source_text = " ".join(source_texts)
        allowed = set().union(
            *(exceptions.get((row, language), set()) for row in source_rows)
        )
        if language == "eng":
            unexpected = (
                english_tokens(output_text)
                - english_tokens(source_text)
                - {token.lower() for token in allowed}
            )
        else:
            unexpected = (
                han_characters(output_text) - han_characters(source_text) - allowed
            )
        if unexpected:
            findings.append(
                f"{sentence_id}: unreviewed {language} output additions: {sorted(unexpected)}"
            )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", required=True, help="XML file to audit")
    parser.add_argument(
        "--decisions",
        default=str(Path(__file__).with_name("source_decisions.json")),
    )
    parser.add_argument(
        "--dictionary-format",
        default=str(Path(__file__).with_name("dictionary_format.tsv")),
        help="table of the dictionary-format step (records that leave or enter the sentence file)",
    )
    parser.add_argument(
        "--stage",
        choices=("published", "reconciled"),
        default="published",
        help="published: the built sentence file; reconciled: the output of "
        "reconcile_source.py, before the dictionary-format step",
    )
    parser.add_argument("--json", help="optional JSON summary output")
    args = parser.parse_args()

    decisions_path = Path(args.decisions).resolve()
    decisions = load_decisions(decisions_path)
    rows = validate_inputs(decisions_path.parent, decisions)
    row_by_id, form_by_id, form_note_by_id = build_expected(decisions, rows)
    exceptions = translation_exceptions(decisions)

    tree = etree.parse(str(Path(args.path).resolve()))
    root = tree.getroot()
    findings: list[str] = []
    if root.get("{http://www.w3.org/XML/1998/namespace}lang") != "ami":
        findings.append("TEXT xml:lang is not ami")
    if root.get("dialect") != decisions["dialect"]["xml_value"]:
        findings.append("TEXT dialect does not match the confirmed decision")
    for attribute, expected in decisions["header_updates"].items():
        if root.get(attribute) != expected:
            findings.append(f"TEXT {attribute} does not match source_decisions.json")

    sentences = list(root.iter("S"))
    by_id = {sentence.get("id"): sentence for sentence in sentences}
    if len(by_id) != len(sentences):
        findings.append("duplicate S ids remain")

    rows_by_id = apply_same_form_merges(decisions, row_by_id)
    expected_ids = set(rows_by_id)
    entered: set[str] = set()
    if args.stage == "published":
        left, entered = dictionary_format_moves(Path(args.dictionary_format).resolve())
        unknown = left - expected_ids
        if unknown:
            findings.append(
                f"dictionary_format.tsv removes sentence ids the source does not have: {sorted(unknown)}"
            )
        expected_ids = (expected_ids - left) | entered
    if set(by_id) != expected_ids:
        findings.append(
            "S inventory mismatch: "
            f"missing={sorted(expected_ids - set(by_id))}, "
            f"extra={sorted(set(by_id) - expected_ids)}"
        )

    for sentence_id, sentence in by_id.items():
        if sentence_id not in rows_by_id:
            continue
        source_rows = rows_by_id[sentence_id]
        if sentence.text and sentence.text.strip():
            findings.append(
                f"{sentence_id}: stray S character content {sentence.text!r}"
            )
        for child in sentence:
            if child.tail and child.tail.strip():
                findings.append(
                    f"{sentence_id}: stray character content after {child.tag}: "
                    f"{child.tail.strip()!r}"
                )
        try:
            form = original_form(sentence)
        except ValueError as error:
            findings.append(str(error))
            continue
        expected_form = form_by_id[sentence_id]
        if normalize(tier_text(form)) != normalize(expected_form):
            findings.append(
                f"{sentence_id}: original FORM differs: "
                f"{tier_text(form)!r} != {expected_form!r}"
            )
        if sentence_id in form_note_by_id:
            expected_note = form_note_by_id[sentence_id]
            if expected_note is None and form.get("notes") is not None:
                findings.append(
                    f"{sentence_id}: FORM carries a note, but the repaired row's "
                    f"damaged sheet text is not kept as a note: {form.get('notes')!r}"
                )
            elif expected_note is not None and form.get("notes") != expected_note:
                findings.append(f"{sentence_id}: source FORM note is missing or changed")
        if "/" in tier_text(form):
            findings.append(f"{sentence_id}: unresolved slash remains in original FORM")
        validate_translation_shape(sentence, source_rows, rows, exceptions, findings)

    summary = {
        "source_rows": len(rows),
        "expected_source_units": len(expected_ids),
        "sentences": len(sentences),
        "findings": findings,
    }
    if args.json:
        Path(args.json).write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    if findings:
        for finding in findings:
            print(f"FAIL: {finding}")
        print(f"Source alignment failed with {len(findings)} finding(s).")
        return 1
    print(
        f"Source alignment passed: {len(rows)} source rows, "
        f"{len(expected_ids)} source units, {len(sentences)} S records."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
