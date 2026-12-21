#!/usr/bin/env python3
"""Apply a corpus's per-item gloss registry to the standard gloss tier, after every other gloss step.

Maintainer, 2026-12-21: "This will require additional functionality for gloss standardization, since it is per-item
but not a typo fix. It should be done with a tsv registry and apply after all other gloss standardizations."

The conversion table and its rules file decide a standard gloss from the source gloss and the word's forms. A few
decisions are about one gloss in one place and cannot be written that way: a possessor the free translation shows
to be a possessor though the source glosses it genitive, or a slip in a single gloss of a corpus that has no fix
table of its own. Those are rows of ``Glossing/ItemRegistry/<Corpus>.tsv``:

    file      the XML file, relative to the corpus's XML/ folder
    element   the id of the W or M element
    language  the gloss language (eng, zho)
    find      text that occurs exactly once in that element's standard gloss in that language
    replace   what it becomes
    kind      why the row exists, one word or phrase per family of decisions (e.g. free-translation, typo)
    basis     the ruling, in the maintainer's words

A word and its morpheme each need a row, since each carries its own gloss. Only ``TRANSL kindOf="standard"`` is
changed; the original tier is never touched (POL-036).

If any row does not match (no such file or element, no standard gloss in that language, or ``find`` not occurring
exactly once) nothing is written and the exit status is 1, with the rows named: a row is never applied to text it
was not written for. Run it last among the gloss steps of a corpus's generate_xml.sh:

    python QC/glossing/apply_gloss_items.py --path Corpora/<Corpus>/XML \\
        --registry Glossing/ItemRegistry/<Corpus>.tsv --write

Without ``--write`` it checks every row and reports, changing nothing.
"""
from __future__ import annotations

import argparse
import collections
import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

XMLLANG = "{http://www.w3.org/XML/1998/namespace}lang"
COLUMNS = ["file", "element", "language", "find", "replace", "kind", "basis"]
ET.register_namespace("xml", "http://www.w3.org/XML/1998/namespace")


def load_registry(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if reader.fieldnames != COLUMNS:
            raise SystemExit(f"{path}: columns must be {COLUMNS}, found {reader.fieldnames}")
        rows = list(reader)
    seen = set()
    for n, row in enumerate(rows, start=2):
        if not all(row[c] for c in ("file", "element", "language", "find", "kind", "basis")):
            raise SystemExit(f"{path} line {n}: file, element, language, find, kind and basis must not be empty")
        key = (row["file"], row["element"], row["language"], row["find"])
        if key in seen:
            raise SystemExit(f"{path} line {n}: a second row for {row['element']} ({row['language']}) and {row['find']!r}")
        seen.add(key)
    return rows


def apply_rows(xml_root: Path, rows: list[dict]):
    """Apply every row to parsed trees held in memory. Returns (trees by path, errors, count by kind)."""
    trees: dict[Path, ET.ElementTree] = {}
    index: dict[Path, dict[str, list[ET.Element]]] = {}
    errors: list[str] = []
    done: collections.Counter = collections.Counter()
    for n, row in enumerate(rows, start=2):
        where = f"line {n} ({row['element']}, {row['language']})"
        path = xml_root / row["file"]
        if path not in trees:
            if not path.is_file():
                errors.append(f"{where}: no file {row['file']}")
                continue
            trees[path] = ET.parse(path)
            by_id: dict[str, list[ET.Element]] = collections.defaultdict(list)
            for el in trees[path].iter():
                if el.tag in ("W", "M") and el.get("id"):
                    by_id[el.get("id")].append(el)
            index[path] = by_id
        hits = index[path].get(row["element"], [])
        if len(hits) != 1:
            errors.append(f"{where}: {len(hits)} W / M elements with this id")
            continue
        standard = [t for t in hits[0].findall("TRANSL")
                    if t.get(XMLLANG) == row["language"] and t.get("kindOf") == "standard"]
        if len(standard) != 1:
            errors.append(f"{where}: {len(standard)} standard glosses in {row['language']}")
            continue
        if len(standard[0]):
            errors.append(f"{where}: the standard gloss holds an element (such as UNCLEAR), not plain text")
            continue
        text = standard[0].text or ""
        if text.count(row["find"]) != 1:
            errors.append(f"{where}: {row['find']!r} occurs {text.count(row['find'])} times in {text!r}")
            continue
        standard[0].text = text.replace(row["find"], row["replace"])
        done[row["kind"]] += 1
    return trees, errors, done


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--path", required=True, help="the corpus's XML/ folder")
    ap.add_argument("--registry", required=True, help="Glossing/ItemRegistry/<Corpus>.tsv")
    ap.add_argument("--write", action="store_true", help="write the changes (default: check and report only)")
    args = ap.parse_args(argv)

    rows = load_registry(Path(args.registry))
    trees, errors, done = apply_rows(Path(args.path), rows)
    if errors:
        print("apply_gloss_items: STOP, these rows do not match the data; nothing written:", file=sys.stderr)
        for e in errors:
            print("  " + e, file=sys.stderr)
        return 1
    if args.write:
        for path, tree in trees.items():
            tree.write(path, encoding="UTF-8", xml_declaration=True)
    kinds = ", ".join(f"{k} {v}" for k, v in sorted(done.items())) or "none"
    print(f"apply_gloss_items: {'WROTE' if args.write else 'checked (not written)'} {sum(done.values())} "
          f"glosses in {len(trees)} files ({kinds})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
