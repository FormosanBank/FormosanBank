#!/usr/bin/env python3
"""Write the source's single quotation marks as double ones.

In this book the apostrophe is never the glottal letter: the glottal letter is
``?``, and the introduction (section 1.5) keeps the apostrophe only in two
loanwords, ``tau'iyu`` and ``kisia'an``. The source sets a quotation inside a
quotation in single curly quotes (``‘idu,’``). The shared cleaner folds those
to ``'``, which the standard orthography reads as the glottal letter. So this
step runs before the cleaner, on every original FORM (sentence, word and
morpheme): ``‘`` becomes ``“`` and ``’`` becomes ``”``, except a mark written
between two letters, which is the loanword apostrophe and is kept. The cleaner
then folds the curly double quotes to ``"`` with all the others.
"""

from __future__ import annotations

import argparse
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

SINGLE_TO_DOUBLE = {"‘": "“", "’": "”", "'": '"'}


def convert_text(text: str) -> tuple[str, Counter]:
    counts: Counter = Counter()
    chars = list(text)
    for index, char in enumerate(text):
        if char not in SINGLE_TO_DOUBLE:
            continue
        between_letters = (
            0 < index < len(text) - 1 and text[index - 1].isalpha() and text[index + 1].isalpha()
        )
        if between_letters:
            counts["kept_between_letters"] += 1
            continue
        chars[index] = SINGLE_TO_DOUBLE[char]
        counts["converted"] += 1
    return "".join(chars), counts


def convert(corpora_path: Path) -> Counter:
    totals: Counter = Counter()
    for path in sorted(corpora_path.rglob("*.xml")):
        tree = ET.parse(path)
        root = tree.getroot()
        parents = {child: parent for parent in root.iter() for child in parent}
        changed = False
        for form in root.iter("FORM"):
            if form.get("kindOf") != "original" or not form.text:
                continue
            text, counts = convert_text(form.text)
            tier = parents[form].tag
            for key, value in counts.items():
                totals[f"{key}_{tier}"] += value
            if text != form.text:
                form.text = text
                changed = True
        if changed:
            tree.write(path, encoding="utf-8", xml_declaration=True)
            totals["files_changed"] += 1
    return totals


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpora-path", type=Path, default=Path("XML"))
    args = parser.parse_args()
    totals = convert(args.corpora_path.resolve())
    for key in (
        "files_changed",
        "converted_S",
        "converted_W",
        "converted_M",
        "kept_between_letters_S",
        "kept_between_letters_W",
        "kept_between_letters_M",
    ):
        print(f"{key}={totals.get(key, 0)}")


if __name__ == "__main__":
    main()
