#!/usr/bin/env python3
"""Remove the glosses of the morphemes of listed words; the word keeps its gloss.

For a few segmented words the source's gloss is one meaning for the whole word, so
the glosses standing on the morphemes did not come from it. The maintainer decided
on the "Case or Voice Label: Decisions" page (2026-12-26) that these words lose
their morpheme glosses; each row of morpheme_glosses_removed.tsv is one word and
quotes his answer.

The M elements and their ids stay (POL-037); only their TRANSL children go. Runs
after the prune and before the standard tier, so no standard gloss is made for
them. Fails, writing nothing, when a listed word is found with another FORM than
the table expects. A word of a subcorpus that is not in the work dir is skipped.
Idempotent.

    python remove_morpheme_glosses.py --xml_dir <dir> [--table <tsv>]
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from lxml import etree

COLUMNS = ["w_id", "form", "reviewer", "rationale"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--xml_dir", required=True, type=Path)
    ap.add_argument("--table", type=Path, default=Path(__file__).with_name("morpheme_glosses_removed.tsv"))
    args = ap.parse_args(argv)
    with args.table.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        if reader.fieldnames != COLUMNS:
            raise SystemExit(f"{args.table.name}: header must be {COLUMNS}")
        rows = {r["w_id"]: r for r in reader}
    words = glosses = 0
    pending = []
    for path in sorted(args.xml_dir.rglob("*.xml")):
        raw = path.read_bytes()
        tree = etree.parse(str(path))
        changed = False
        for w in tree.getroot().iter("W"):
            row = rows.get(w.get("id"))
            if row is None:
                continue
            forms = {"".join(f.itertext()).strip().rstrip(".,?!;:") for f in w.findall("FORM")}   # sentence punctuation may still be on the word
            if forms != {row["form"]}:
                raise SystemExit(f"{row['w_id']}: expected the form {row['form']!r}, found {forms}")
            words += 1
            for m in w.findall("M"):
                for t in m.findall("TRANSL"):
                    prev = t.getprevious()
                    if prev is not None:
                        prev.tail = t.tail
                    else:
                        m.text = t.tail
                    m.remove(t)
                    glosses += 1
                    changed = True
        if changed:
            pending.append((path, raw, tree))
    for path, raw, tree in pending:
        decl = raw.split(b"?>", 1)[0] + b"?>\n" if raw.startswith(b"<?xml") else b""
        body = etree.tostring(tree.getroot(), encoding="unicode").encode("utf-8")
        path.write_bytes(decl + body + (b"\n" if raw.endswith(b"\n") else b""))
    print(f"  listed words found here: {words}; morpheme glosses removed: {glosses}")
    print(f"files rewritten: {len(pending)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
