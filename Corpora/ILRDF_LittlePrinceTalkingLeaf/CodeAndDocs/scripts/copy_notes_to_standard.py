#!/usr/bin/env python3
"""Copy FORM/@notes from each S's original FORM to its standard FORM.

standardize.py --copy writes the standard FORM's text only. The maintainer
ruled (2026-12-12, round-1 card 4) that the Tsou translator's note goes "in a
note, in both tiers", so after standardizing, every S whose original FORM
carries notes gets the same notes on its standard FORM. Prints what it copied.
"""
import argparse
from pathlib import Path

from lxml import etree

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--xml-dir", type=Path, required=True)
a = ap.parse_args()
n = 0
for path in sorted(a.xml_dir.rglob("*.xml")):
    tree = etree.parse(str(path))
    changed = False
    for s in tree.getroot().iter("S"):
        orig = s.find("FORM[@kindOf='original']")
        std = s.find("FORM[@kindOf='standard']")
        if orig is None or std is None or orig.get("notes") is None:
            continue
        if std.get("notes") != orig.get("notes"):
            std.set("notes", orig.get("notes"))
            changed = True
            n += 1
            print(f"{path.name} S{s.get('id')}: notes copied to standard FORM")
    if changed:
        tree.write(str(path), encoding="utf-8", xml_declaration=True, pretty_print=True)
print(f"copy_notes_to_standard.py: {n} standard FORM(s) given notes")
