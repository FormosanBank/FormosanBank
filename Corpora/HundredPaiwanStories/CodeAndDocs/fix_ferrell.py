#!/usr/bin/env python3
"""Tell the source's question marks from its glottal letter.

In Ferrell's orthography ``?`` is two things. Written directly before a letter
it is the glottal letter (``sa?a``, ``?aming``); anywhere else it is a question
mark (``"aku matsay? su kinuda?" aya``). In this book the letter occurs only in
texts 095-098, always before a letter.

standardize.py and add_phonology.py know ``?`` only as the letter: the standard
FORM gets ``'`` and both PHON tiers get ``ʔ`` for every one. This step runs after
them and undoes that for the question marks, using the original FORM as the
witness: the nth ``?`` or ``'`` of the original is the nth ``'`` of the standard
FORM, and the nth ``ʔ`` of each PHON. A question mark is written back as ``?``
in the standard FORM and removed from both PHON tiers. Glottal letters and
apostrophes are left as the shared tools wrote them.

The build stops if the marks of a tier cannot be matched to the original.
"""

from __future__ import annotations

import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

GLOTTAL = "glottal"
QUESTION = "question"
APOSTROPHE = "apostrophe"


def classify_marks(original: str) -> list[str]:
    """One label per ``?`` or ``'`` in the original FORM, in order."""
    marks = []
    for index, char in enumerate(original):
        if char == "'":
            marks.append(APOSTROPHE)
        elif char == "?":
            following = original[index + 1 : index + 2]
            marks.append(GLOTTAL if following.isalpha() else QUESTION)
    return marks


def _child(element: ET.Element, tag: str, kind: str) -> ET.Element | None:
    found = element.findall(f"{tag}[@kindOf='{kind}']")
    return found[0] if len(found) == 1 else None


def _rewrite(text: str, targets: str, labels: list[str], where: str) -> str:
    """Apply ``labels`` to the characters of ``text`` that are in ``targets``."""
    positions = [index for index, char in enumerate(text) if char in targets]
    if len(positions) != len(labels):
        raise SystemExit(
            f"fix_ferrell: {where}: {len(positions)} mark(s) in {text!r} "
            f"but the original FORM has {len(labels)}"
        )
    chars = list(text)
    for position, label in zip(positions, labels):
        if label != QUESTION:
            continue
        chars[position] = "?" if targets == "'?" else ""
    return "".join(chars)


def fix_element(element: ET.Element) -> dict[str, int]:
    counts = {"standard_forms": 0, "original_phon": 0, "standard_phon": 0}
    original = _child(element, "FORM", "original")
    if original is None or not original.text:
        return counts
    marks = classify_marks(original.text)
    questions = marks.count(QUESTION)
    if not questions:
        return counts
    label = element.get("id", "?")
    letters = [mark for mark in marks if mark != APOSTROPHE]

    standard = _child(element, "FORM", "standard")
    if standard is not None and standard.text:
        standard.text = _rewrite(standard.text, "'?", marks, f"{label} standard FORM")
        counts["standard_forms"] = questions
    phon = _child(element, "PHON", "original")
    if phon is not None and phon.text:
        phon.text = _rewrite(phon.text, "ʔ", letters, f"{label} original PHON")
        counts["original_phon"] = questions
    phon = _child(element, "PHON", "standard")
    if phon is not None and phon.text:
        phon.text = _rewrite(phon.text, "ʔ", marks, f"{label} standard PHON")
        counts["standard_phon"] = questions
    return counts


def fix(corpora_path: Path) -> dict[str, int]:
    totals = {"files_changed": 0, "standard_forms": 0, "original_phon": 0, "standard_phon": 0}
    for path in sorted(corpora_path.rglob("*.xml")):
        tree = ET.parse(path)
        root = tree.getroot()
        changed = False
        for element in root.iter():
            if element.tag not in {"S", "W", "M"}:
                continue
            counts = fix_element(element)
            for key, value in counts.items():
                totals[key] += value
                changed = changed or bool(value)
        if changed:
            ET.indent(root, space="    ")
            tree.write(path, encoding="utf-8", xml_declaration=True)
            totals["files_changed"] += 1
    return totals


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpora-path", type=Path, default=Path("XML"))
    args = parser.parse_args()
    totals = fix(args.corpora_path.resolve())
    print(f"files_changed={totals['files_changed']}")
    print(f"question_marks_restored_in_standard_form={totals['standard_forms']}")
    print(f"question_marks_silenced_in_original_phon={totals['original_phon']}")
    print(f"question_marks_silenced_in_standard_phon={totals['standard_phon']}")


if __name__ == "__main__":
    main()
