#!/usr/bin/env python3
"""Write the standard gloss of Yedda's genitive and possessive words (standard_glosses.tsv).

Yedda glosses words in prose ("my, 1st person singular genitive (GEN)"), which the shared gloss standardizer
cannot convert, so this corpus has its own step (maintainer, 2026-12-21: "Yedda's blog is probably going to
require it's own standardization mechanism, not the shared one"; "Now it should have them so we can have gen &
poss! These will be W-level. M-level glosses only for the gen/poss").

CodeAndDocs/standard_glosses.tsv has one row per word form and gloss wording:

    form       the word's original FORM, lowercased
    gloss      Yedda's gloss of the word, exactly as in the original tier
    morpheme   the part of the word the standard gloss belongs to: the word itself (ku, ni-madju) or, where the
               genitive is a prefix on a longer word (tja-kai "our language"), that prefix (tja)
    standard   the standard gloss
    basis      the ruling

For every word whose form and gloss match a row:

* if the word is the morpheme (their letters are the same), the word gets
  <TRANSL xml:lang="eng" kindOf="standard">, placed after its original gloss;
* if exactly one of the word's M elements is the morpheme, that M gets the same standard gloss. A sentence the
  source does not parse has no M elements, and none is created.

A word with a gloss that has no row gets no standard gloss. The step stops, changing nothing, if a row matches
no word or would write nothing for a word it matches, or if a word it would write to has a standard gloss
already. Run after label_original_glosses.py. Running it on its own output therefore stops.
"""
from __future__ import annotations

import argparse
import csv
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

XMLLANG = "{http://www.w3.org/XML/1998/namespace}lang"
MAIN_FILE = "Paiwan_Yedda_Blog.xml"
COLUMNS = ["form", "gloss", "morpheme", "standard", "basis"]
NAMES_CASE = re.compile(r"possessiv|(?<![A-Za-z])GEN(?![A-Za-z])|genitiv", re.I)


def letters(form: str) -> str:
    """A form without segmentation marks, lowercased."""
    return re.sub(r"[-=<>]", "", form).lower()


def original_form(el: ET.Element) -> str:
    for form in el.findall("FORM"):
        if form.get("kindOf") == "original":
            return "".join(form.itertext())
    return ""


def original_gloss(el: ET.Element):
    for transl in el.findall("TRANSL"):
        if transl.get("kindOf") == "original" and transl.get(XMLLANG) == "eng" and not transl.get("ver"):
            return transl
    return None


def load_table(path: pathlib.Path) -> dict:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if reader.fieldnames != COLUMNS:
            sys.exit(f"{path.name}: columns must be {COLUMNS}, found {reader.fieldnames}")
        table = {}
        for n, row in enumerate(reader, start=2):
            key = (row["form"], row["gloss"])
            if key in table:
                sys.exit(f"{path.name} line {n}: second row for form {row['form']!r} and this gloss")
            if not (row["form"] and row["gloss"] and row["morpheme"] and row["standard"] and row["basis"]):
                sys.exit(f"{path.name} line {n}: empty cell")
            table[key] = row
    return table


def add_standard(parent: ET.Element, after: ET.Element | None, text: str) -> None:
    transl = ET.Element("TRANSL", {XMLLANG: "eng", "kindOf": "standard"})
    transl.text = text
    children = list(parent)
    if after is not None:
        index = children.index(after) + 1
        transl.tail = after.tail
    else:                                   # an M has no gloss of its own: after its last FORM / PHON
        index = len(children)
        transl.tail = children[-1].tail if children else parent.tail
    parent.insert(index, transl)


def apply(root: ET.Element, table: dict):
    """Returns (plan, unmatched rows, problems, words naming a case with no row). Writes nothing."""
    plan, problems, uncovered = [], [], []
    used = set()
    for word in root.iter("W"):
        gloss = original_gloss(word)
        if gloss is None:
            continue
        text = "".join(gloss.itertext())
        form = original_form(word).lower()
        row = table.get((form, text))
        if row is None:
            if NAMES_CASE.search(text):
                uncovered.append((word.get("id"), form, text))
            continue
        used.add((form, text))
        target = letters(row["morpheme"])
        on_word = letters(form) == target
        morphemes = [m for m in word.findall("M") if letters(original_form(m)) == target]
        if len(morphemes) > 1:
            problems.append(f"{word.get('id')} {form}: {len(morphemes)} M elements are {row['morpheme']!r}")
            continue
        if not on_word and not morphemes:
            problems.append(f"{word.get('id')} {form}: neither the word nor one of its M is {row['morpheme']!r}")
            continue
        for el in ([word] if on_word else []) + morphemes:
            if any(t.get("kindOf") == "standard" for t in el.findall("TRANSL")):
                problems.append(f"{el.get('id')}: already has a standard gloss")
        plan.append((word, gloss if on_word else None, morphemes, row["standard"]))
    unmatched = [key for key in table if key not in used]
    return plan, unmatched, problems, uncovered


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--corpora_path", required=True, help="the corpus's XML/ directory")
    ap.add_argument("--table", required=True, help="standard_glosses.tsv")
    a = ap.parse_args()
    table = load_table(pathlib.Path(a.table))
    paths = sorted(pathlib.Path(a.corpora_path).rglob(MAIN_FILE))
    if len(paths) != 1:
        sys.exit(f"add_standard_glosses: expected one {MAIN_FILE}, found {len(paths)}")
    tree = ET.parse(paths[0])
    plan, unmatched, problems, uncovered = apply(tree.getroot(), table)
    for form, text in unmatched:
        problems.append(f"row matches no word: {form!r} | {text!r}")
    if problems:
        sys.exit("add_standard_glosses: STOP, nothing written\n  " + "\n  ".join(problems))
    words = morphemes = 0
    for word, gloss, ms, standard in plan:
        if gloss is not None:
            add_standard(word, gloss, standard)
            words += 1
        for m in ms:
            add_standard(m, None, standard)
            morphemes += 1
    tree.write(paths[0], encoding="UTF-8", xml_declaration=True)
    print(f"add_standard_glosses: {len(table)} rows; {len(plan)} words matched; standard gloss written on "
          f"{words} W and {morphemes} M")
    print(f"add_standard_glosses: {len(uncovered)} word(s) whose gloss names possessive / GEN / genitive have no row:")
    for wid, form, text in uncovered:
        print(f"  {wid}\t{form}\t{text[:140]}")


if __name__ == "__main__":
    main()
