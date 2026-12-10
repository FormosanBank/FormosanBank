#!/usr/bin/env python3
"""Compare the question marks of each sentence with those of its translation.

A sentence and its English translation are expected to carry the same number
of question marks. Where they do not, the sentence is listed in
``question_mark_counts.tsv`` for a reader to look at; nothing is changed and
the build does not stop. The list is how a ``?`` that is really the glottal
letter (see fix_ferrell.py) would show up: the text would have a question mark
its translation lacks.

The translator also writes ``(?)`` and ``(word?)`` for a rendering he is unsure
of. The ``outside_parentheses`` column counts the translation's question marks
with those bracketed queries set aside, and ``kind`` says which way the
difference then runs:

``text_has_more``            the Paiwan line has a question mark the translation lacks;
``bracketed_query_only``     the counts agree once the bracketed queries are set aside;
``translation_has_more``     the translation asks a question the Paiwan line does not mark.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fix_ferrell import QUESTION, classify_marks, load_glottal_overrides  # noqa: E402

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
BRACKETED_QUERY = re.compile(r"\([^()]*\?[^()]*\)")
COLUMNS = (
    "sentence",
    "text_question_marks",
    "translation_question_marks",
    "outside_parentheses",
    "kind",
    "original",
    "translation",
)


def compare(corpora_path: Path) -> tuple[int, list[dict[str, str]]]:
    overrides = load_glottal_overrides()
    rows = []
    compared = 0
    for path in sorted(corpora_path.rglob("*.xml")):
        for sentence in ET.parse(path).getroot().findall("S"):
            original = sentence.find("FORM[@kindOf='original']")
            translations = [
                "".join(element.itertext())
                for element in sentence.findall("TRANSL")
                if element.get(XML_LANG) == "eng"
            ]
            if original is None or not original.text or not translations:
                continue
            compared += 1
            translation = " ".join(translations)
            in_text = classify_marks(
                original.text, overrides.get(sentence.get("id", ""), set())
            ).count(QUESTION)
            in_translation = translation.count("?")
            if in_text == in_translation:
                continue
            outside = BRACKETED_QUERY.sub("", translation).count("?")
            if in_text > outside:
                kind = "text_has_more"
            elif in_text == outside:
                kind = "bracketed_query_only"
            else:
                kind = "translation_has_more"
            rows.append(
                {
                    "sentence": sentence.get("id", ""),
                    "text_question_marks": str(in_text),
                    "translation_question_marks": str(in_translation),
                    "outside_parentheses": str(outside),
                    "kind": kind,
                    "original": original.text,
                    "translation": translation,
                }
            )
    return compared, rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpora-path", type=Path, default=Path("XML"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    compared, rows = compare(args.corpora_path.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"sentences_compared={compared}")
    print(f"counts_differ={len(rows)}")
    for kind in ("text_has_more", "bracketed_query_only", "translation_has_more"):
        print(f"{kind}={sum(row['kind'] == kind for row in rows)}")


if __name__ == "__main__":
    main()
