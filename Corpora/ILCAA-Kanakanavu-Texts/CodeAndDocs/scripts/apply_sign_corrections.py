#!/usr/bin/env python3
"""Correct a - or = the source prints in a word against the sign its own gloss has.

    apply_sign_corrections.py --xml_dir <build XML dir> [--table gloss_sign_corrections.tsv]

Each row of the table (tier "word") names a W by id, the word as printed and the word as published; the two
differ only in - / =. The step runs on the built XML before cleaning: it rewrites the W's FORM, the same
token in the sentence's FORM (which must occur there exactly once), and the FORM of the morpheme after the
corrected sign, which takes a leading = when the sign becomes =. It stops if anything is not as the row says.
"""
import argparse
import csv
import re
from pathlib import Path

from lxml import etree

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--xml_dir", type=Path, required=True)
ap.add_argument("--table", type=Path, default=Path(__file__).resolve().parents[1] / "gloss_sign_corrections.tsv")
a = ap.parse_args()

with a.table.open(encoding="utf-8", newline="") as h:
    rows = list(csv.DictReader(h, delimiter="\t"))
todo = {r["element_id"]: r for r in rows}
done = set()
for path in sorted(a.xml_dir.rglob("*.xml")):
    tree = etree.parse(str(path))
    changed = False
    for w in tree.iter("W"):
        r = todo.get(w.get("id"))
        if r is None:
            continue
        if r["tier"] != "word":
            raise SystemExit(f"{r['element_id']}: only tier 'word' is handled")
        printed, published = r["printed"], r["published"]
        if re.sub("[-=]", "", printed) != re.sub("[-=]", "", published) or len(printed) != len(published):
            raise SystemExit(f"{r['element_id']}: the correction changes more than a sign")
        forms = w.findall("FORM")
        s_forms = w.getparent().findall("FORM")
        if [f.text for f in forms] != [printed] or len(s_forms) != 1 or s_forms[0].text.split().count(printed) != 1:
            raise SystemExit(f"{r['element_id']}: word or sentence FORM is not as the table says")
        forms[0].text = published
        s_forms[0].text = " ".join(published if t == printed else t for t in s_forms[0].text.split())
        pieces_before = re.split("[-=]", printed)
        signs = [published[i] for i, ch in enumerate(printed) if ch in "-="]
        ms = w.findall("M")
        if [m.findtext("FORM") for m in ms] != pieces_before:
            raise SystemExit(f"{r['element_id']}: morphemes are not {pieces_before}")
        for m, sign, old in zip(ms[1:], signs, [ch for ch in printed if ch in "-="]):
            if sign != old:
                if not (old == "-" and sign == "="):
                    raise SystemExit(f"{r['element_id']}: only - to = is handled")
                m.find("FORM").text = "=" + m.findtext("FORM")
        done.add(r["element_id"])
        changed = True
    if changed:
        tree.write(str(path), encoding="UTF-8", xml_declaration=True)
missing = set(todo) - done
if missing:
    raise SystemExit(f"sign corrections not applied: {sorted(missing)}")
print(f"apply_sign_corrections: {len(done)} word(s) corrected")
