#!/usr/bin/env python3
"""Standard-tier corrections to three of Blust's interlinear glosses in text 2.

Runs after standardization (regenerate.py, last step). The texts otherwise keep
exactly the glosses Blust printed, with no standard gloss tier; this is the one
exception (maintainer, 2026-11-29: "I am going to ask you to add something to
the pipeline for Blust that affects text *after* standardization. We don't do
this often, but it's a special case."):

  - izaháy is printed with the gloss "was-seen" twice (text 2, sentences 25 and
    26), which is very unlikely for this word: elsewhere it is glossed "that",
    "those", "there". In context it is almost certainly "those".
  - In sentence 26 that "was-seen" belongs to riqazan, printed with "(when)";
    riqazan is glossed see/seen elsewhere.

Each word keeps Blust's gloss as TRANSL kindOf="original" and gains a
TRANSL kindOf="standard" with the correction. It does not use the shared gloss
standardization tool. A word whose form or printed gloss is not what is listed
here is REFUSED (exit 1), not corrected.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from lxml import etree

XL = "{http://www.w3.org/XML/1998/namespace}lang"
FILE = "blust_2003_thao_text_02.xml"
# (W id, printed form, printed gloss, standard gloss)
CORRECTIONS = [
    ("blust-text-t02-s025-w032", "izaháy", "was-seen", "those"),
    ("blust-text-t02-s026-w002", "riqazan", "(when)", "was-seen"),
    ("blust-text-t02-s026-w003", "izaháy", "was-seen", "those"),
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--path", required=True, type=Path, help="the XML/Thao folder")
    args = parser.parse_args()
    path = args.path / FILE
    tree = etree.parse(str(path))
    words = {w.get("id"): w for w in tree.iter("W")}
    problems = []
    for wid, form, printed, standard in CORRECTIONS:
        w = words.get(wid)
        if w is None:
            problems.append(f"{wid}: not found")
            continue
        original_form = w.find('FORM[@kindOf="original"]')
        glosses = [t for t in w.findall("TRANSL") if t.get(XL) == "eng"]
        if original_form is None or original_form.text != form:
            problems.append(f"{wid}: form {getattr(original_form, 'text', None)!r}, expected {form!r}")
            continue
        printed_tr = [t for t in glosses if t.get("kindOf") in (None, "original")]
        if len(printed_tr) != 1 or printed_tr[0].text != printed:
            problems.append(f"{wid}: printed gloss {[t.text for t in printed_tr]!r}, expected {printed!r}")
            continue
        if any(t.get("kindOf") == "standard" for t in glosses):
            problems.append(f"{wid}: already has a standard gloss")
            continue
        printed_tr[0].set("kindOf", "original")
        new = etree.Element("TRANSL")
        new.set(XL, "eng")
        new.set("kindOf", "standard")
        new.text = standard
        new.tail = printed_tr[0].tail
        printed_tr[0].addnext(new)
    if problems:
        for p in problems:
            print(f"correct_text_glosses: REFUSED {p}", file=sys.stderr)
        return 1
    tree.write(str(path), encoding="UTF-8", xml_declaration=True)
    print(f"correct_text_glosses: {len(CORRECTIONS)} standard-tier glosses in {FILE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
