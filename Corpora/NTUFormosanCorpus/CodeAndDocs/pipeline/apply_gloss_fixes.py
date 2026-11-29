#!/usr/bin/env python3
"""Apply the per-gloss fixes in ../gloss_fixes.tsv to the standard gloss tier.

Runs after QC/glossing/apply_gloss_standard.py (generate_xml.sh calls it).
These are single glosses that the conversion tables cannot produce: a typing
slip whose fix is a Chinese word, a gloss that differs between a word and its
morphemes, a morpheme NTU left without a Chinese gloss. Each one was ruled by
the maintainer; the basis column quotes the ruling.

Each row names one element (W or M id) in one file and one language:

* ``find`` not empty: the element's standard gloss in that language must
  contain ``find`` exactly once; it is replaced by ``replace``.
* ``find`` empty: the element must have no standard gloss in that language;
  one is added with the text ``replace``.

If any row's expectation does not hold (NTU's data or the tables changed),
nothing is written and the script exits 1, naming the rows, so a fix is never
applied to text it was not written for.

    python apply_gloss_fixes.py --xml ../../XML --table ../gloss_fixes.tsv
"""
import argparse
import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

XL = "{http://www.w3.org/XML/1998/namespace}lang"
ET.register_namespace("xml", "http://www.w3.org/XML/1998/namespace")


def load(table):
    with open(table, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    need = {"file", "element", "language", "find", "replace", "basis"}
    if rows and not need <= set(rows[0]):
        sys.exit(f"{table}: columns must include {sorted(need)}")
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--xml", required=True, help="the corpus XML/ folder")
    ap.add_argument("--table", required=True, help="gloss_fixes.tsv")
    args = ap.parse_args(argv)

    trees, errors, done = {}, [], 0
    for n, r in enumerate(load(args.table), start=2):
        where = f"row {n} ({r['element']}, {r['language']})"
        path = Path(args.xml) / r["file"]
        if path not in trees:
            if not path.is_file():
                errors.append(f"{where}: no file {r['file']}")
                continue
            trees[path] = ET.parse(path)
        hits = [e for e in trees[path].iter() if e.get("id") == r["element"]]
        if len(hits) != 1:
            errors.append(f"{where}: {len(hits)} elements with this id")
            continue
        el = hits[0]
        transls = el.findall("TRANSL")
        std = [t for t in transls
               if t.get(XL) == r["language"] and t.get("kindOf") == "standard"]
        if r["find"] == "":
            if std:
                errors.append(f"{where}: expected no standard gloss, found {std[0].text!r}")
                continue
            same = [t for t in transls if t.get(XL) == r["language"]]
            ref = same[-1] if same else transls[0]
            new = ET.Element("TRANSL", {XL: r["language"], "kindOf": "standard"})
            new.text = r["replace"]
            new.tail = ref.tail
            pos = list(el).index(ref) + (1 if same else 0)
            el.insert(pos, new)
            done += 1
            continue
        if len(std) != 1:
            errors.append(f"{where}: {len(std)} standard glosses")
            continue
        text = std[0].text or ""
        if text.count(r["find"]) != 1:
            errors.append(f"{where}: {r['find']!r} occurs {text.count(r['find'])} times in {text!r}")
            continue
        std[0].text = text.replace(r["find"], r["replace"])
        done += 1

    if errors:
        print("apply_gloss_fixes: STOP, these fixes no longer match the data; nothing written:", file=sys.stderr)
        for e in errors:
            print("  " + e, file=sys.stderr)
        return 1
    for path, tree in trees.items():
        tree.write(path, encoding="UTF-8", xml_declaration=True)
    print(f"apply_gloss_fixes: {done} fixes in {len(trees)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
