#!/usr/bin/env python3
"""Standard glosses for the possessive words of Blust's five texts, from text_possessive_glosses.tsv.

The texts keep the glosses Blust printed, word by word in English, and have no standard gloss tier. The exceptions
are the three corrections of correct_text_glosses.py and the possessive words listed in the table (maintainer,
2026-12-21, possessive-vs-genitive page, card blust-r8: "Give Blust's texts a table for these possessive words, as
for Yedda"). It does not use the shared gloss standardization tool.

Each table row names a word form (lower case, punctuation at its edges removed), the gloss Blust printed for it,
the standard gloss, and how many such words the five texts hold. A matching word keeps the printed gloss as
TRANSL kindOf="original" and gains a TRANSL kindOf="standard". Nothing else is touched: the same form with another
gloss (cicu "he") is left as printed.

REFUSED (exit 1, nothing written) when a row matches a different number of words than its count, or a matching word
already has a standard gloss.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

from lxml import etree

XL = "{http://www.w3.org/XML/1998/namespace}lang"
TABLE = Path(__file__).with_name("text_possessive_glosses.tsv")
EDGE = re.compile(r"^[^\w']+|[^\w']+$")


def key_form(form: str) -> str:
    return EDGE.sub("", form or "").lower()


def load(table: Path) -> dict[tuple[str, str], tuple[str, int]]:
    with open(table, encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    out = {}
    for row in rows:
        key = (row["form"], row["gloss"])
        if key in out:
            raise SystemExit(f"{table.name}: two rows for {key}")
        out[key] = (row["standard"], int(row["count"]))
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--path", required=True, type=Path, help="the XML/Thao folder")
    parser.add_argument("--table", type=Path, default=TABLE)
    args = parser.parse_args()
    table = load(args.table)
    trees, matched, problems = {}, {key: [] for key in table}, []
    for path in sorted(args.path.glob("blust_2003_thao_text_*.xml")):
        trees[path] = etree.parse(str(path))
        for word in trees[path].iter("W"):
            form = word.find('FORM[@kindOf="original"]')
            printed = [t for t in word.findall("TRANSL") if t.get(XL) == "eng" and t.get("kindOf") in (None, "original")]
            if form is None or len(printed) != 1:
                continue
            key = (key_form(form.text), printed[0].text or "")
            if key not in table:
                continue
            if any(t.get("kindOf") == "standard" for t in word.findall("TRANSL")):
                problems.append(f"{word.get('id')}: already has a standard gloss")
                continue
            matched[key].append((word, printed[0]))
    for key, (standard, count) in table.items():
        if len(matched[key]) != count:
            problems.append(f"{key[0]} {key[1]!r}: {len(matched[key])} words in the texts, the table says {count}")
    if problems:
        for p in problems:
            print(f"add_text_possessive_glosses: REFUSED {p}", file=sys.stderr)
        return 1
    done = 0
    for key, hits in matched.items():
        for word, printed in hits:
            printed.set("kindOf", "original")
            new = etree.Element("TRANSL")
            new.set(XL, "eng")
            new.set("kindOf", "standard")
            new.text = table[key][0]
            new.tail = printed.tail
            printed.addnext(new)
            done += 1
    for path, tree in trees.items():
        # keep each file's own first line (the XML declaration as the earlier build steps wrote it)
        declaration = path.read_bytes().split(b"\n", 1)[0]
        body = etree.tostring(tree, encoding="UTF-8", xml_declaration=True).split(b"\n", 1)[1]
        path.write_bytes(declaration + b"\n" + body)
    print(f"add_text_possessive_glosses: {done} standard glosses on possessive words in {len(trees)} text files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
