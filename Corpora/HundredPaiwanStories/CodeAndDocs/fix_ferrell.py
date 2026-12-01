#!/usr/bin/env python3
"""Tell the source's question marks from its glottal letter.

In Ferrell's orthography ``?`` is two things. Written directly before a letter
it is the glottal letter (``sa?a``, ``?aming``); anywhere else it is a question
mark (``"aku matsay? su kinuda?" aya``). In this book the letter occurs only in
texts 095-098, always before a letter, with one reviewed exception listed in
``data/question_mark_glottals.tsv`` (a word-final glottal letter).

standardize.py and add_phonology.py know ``?`` only as the letter. So the build
hides the question marks from them:

``mask``    before standardize.py: every question mark in an original FORM
            becomes ``？`` (U+FF1F). standardize.py copies it unchanged into the
            standard FORM and add_phonology.py leaves it out of both PHON tiers,
            as it does any punctuation.
``unmask``  after the last add_phonology.py run: every ``？`` in a FORM is
            written back as ``?``. The build stops if a PHON still holds one.

Glottal letters are never touched, so they keep the ``'`` and ``ʔ`` the shared
tools give them.
"""

from __future__ import annotations

import argparse
import csv
import xml.etree.ElementTree as ET
from pathlib import Path

GLOTTAL = "glottal"
QUESTION = "question"
APOSTROPHE = "apostrophe"
MASK = "？"
DEFAULT_GLOTTALS = Path(__file__).resolve().parent / "data" / "question_mark_glottals.tsv"


def load_glottal_overrides(path: Path = DEFAULT_GLOTTALS) -> dict[str, set[int]]:
    """Sentence id -> 1-based positions (among its ``?``) that are glottal letters."""
    overrides: dict[str, set[int]] = {}
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            overrides.setdefault(row["sentence"], set()).add(int(row["occurrence"]))
    return overrides


def classify_marks(original: str, glottal_positions: set[int] | frozenset = frozenset()) -> list[str]:
    """One label per ``?``, ``？`` or ``'`` in the original FORM, in order.

    ``glottal_positions`` are 1-based positions among the text's ``?`` that a
    reviewed decision makes glottal letters although no letter follows them.
    """
    marks = []
    question_number = 0
    for index, char in enumerate(original):
        if char == "'":
            marks.append(APOSTROPHE)
        elif char in ("?", MASK):
            question_number += 1
            following = original[index + 1 : index + 2]
            if char == "?" and (following.isalpha() or question_number in glottal_positions):
                marks.append(GLOTTAL)
            else:
                marks.append(QUESTION)
    return marks


def _sentence_id(element: ET.Element, parents: dict[ET.Element, ET.Element]) -> str:
    while element is not None and element.tag != "S":
        element = parents.get(element)
    return element.get("id", "") if element is not None else ""


def mask_text(text: str, glottal_positions: set[int]) -> tuple[str, int]:
    marks = iter(classify_marks(text, glottal_positions))
    chars = []
    masked = 0
    for char in text:
        if char in ("?", "'"):
            label = next(marks)
            if char == "?" and label == QUESTION:
                chars.append(MASK)
                masked += 1
                continue
        chars.append(char)
    return "".join(chars), masked


def mask(corpora_path: Path, overrides: dict[str, set[int]]) -> dict[str, int]:
    totals = {"files_changed": 0, "question_marks_masked": 0, "glottal_overrides_used": 0}
    used: set[tuple[str, int]] = set()
    for path in sorted(corpora_path.rglob("*.xml")):
        tree = ET.parse(path)
        root = tree.getroot()
        parents = {child: parent for parent in root.iter() for child in parent}
        changed = False
        for form in root.iter("FORM"):
            if form.get("kindOf") != "original" or not form.text:
                continue
            parent = parents[form]
            # Overrides are given per sentence and apply to its sentence-level
            # FORM only; word and morpheme FORMs hold no question marks.
            positions = overrides.get(parent.get("id", ""), set()) if parent.tag == "S" else set()
            for position in positions:
                used.add((parent.get("id", ""), position))
            text, count = mask_text(form.text, positions)
            if count:
                form.text = text
                totals["question_marks_masked"] += count
                changed = True
        if changed:
            tree.write(path, encoding="utf-8", xml_declaration=True)
            totals["files_changed"] += 1
    wanted = {(sentence, position) for sentence, positions in overrides.items() for position in positions}
    missing = wanted - used
    if missing:
        raise SystemExit(f"fix_ferrell: glottal overrides match no sentence: {sorted(missing)}")
    totals["glottal_overrides_used"] = len(used)
    return totals


def unmask(corpora_path: Path) -> dict[str, int]:
    totals = {"files_changed": 0, "question_marks_restored": 0}
    for path in sorted(corpora_path.rglob("*.xml")):
        tree = ET.parse(path)
        root = tree.getroot()
        changed = False
        for element in root.iter():
            if not element.text or MASK not in element.text:
                continue
            if element.tag != "FORM":
                raise SystemExit(
                    f"fix_ferrell: {path.name}: a masked question mark reached a {element.tag}: "
                    f"{element.text!r}"
                )
            totals["question_marks_restored"] += element.text.count(MASK)
            element.text = element.text.replace(MASK, "?")
            changed = True
        if changed:
            ET.indent(root, space="    ")
            tree.write(path, encoding="utf-8", xml_declaration=True)
            totals["files_changed"] += 1
    return totals


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("mask", "unmask"))
    parser.add_argument("--corpora-path", type=Path, default=Path("XML"))
    parser.add_argument("--glottals", type=Path, default=DEFAULT_GLOTTALS)
    args = parser.parse_args()
    if args.action == "mask":
        totals = mask(args.corpora_path.resolve(), load_glottal_overrides(args.glottals))
    else:
        totals = unmask(args.corpora_path.resolve())
    for key, value in totals.items():
        print(f"{key}={value}")


if __name__ == "__main__":
    main()
