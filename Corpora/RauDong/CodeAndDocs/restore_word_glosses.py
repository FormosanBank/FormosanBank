#!/usr/bin/env python3
"""Put back the commas and parentheses RauDong's word glosses lost.

In the delivered data (already in the July 2025 delivery, 0d0df4710) 33 word
glosses run their morpheme glosses together: word ``ai`` is glossed
``pillarfoot`` while its morpheme says ``pillar,foot``; ``om-zaong`` is
``<AF>look_downPLN`` while its morpheme says ``look_down(PLN)``. Each such
word gloss is rebuilt from the word's own morpheme glosses, keeping their
commas and parentheses exactly as delivered. Maintainer, 2026-12-16, on the
infix-gloss page: "Restore all 33 as they are".

The same table also takes the brackets off six word glosses whose word is
written with the piece between hyphens (``om-avang`` glossed ``<主焦>-載``
becomes ``主焦-載``). Maintainer, 2026-12-25, on the "Case or Voice Label:
Decisions" page: "For a true infix, the gloss shoudl have 1 fewer segments
than the word. [...] Here, though, the gloss has the same number of segments
as the example word, so neither should have infix notation."; card "Pattern
3", 2026-12-26, answered "Do as suggested".

Every change is a row of ``restored_word_glosses.tsv`` next to this script
(POL-038: the table is the record, nothing is hand-edited): TEXT/@id, the W
id, the TRANSL's xml:lang, the text the snapshot gives that TRANSL, and the
gloss it becomes. The script fails, writing nothing, when a row's W or
TRANSL is missing or its text is not ``snapshot_text`` (the snapshot changed
under the table), or when a row's TEXT id is in no file.

Runs in generate_xml.sh after apply_unclear_glosses.py and before the standard
gloss tier, so the standard tier is made from the restored gloss.

Usage:
    python restore_word_glosses.py --corpora_path <XML dir> [--table <tsv>]
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

from lxml import etree

HERE = Path(__file__).resolve().parent
DEFAULT_TABLE = HERE / "restored_word_glosses.tsv"
COLUMNS = ["text", "id", "lang", "snapshot_text", "gloss"]
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def load_table(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE)
        if reader.fieldnames != COLUMNS:
            raise ValueError(f"{path.name}: header must be {COLUMNS}, got {reader.fieldnames}")
        rows = list(reader)
    keys = [(r["text"], r["id"], r["lang"]) for r in rows]
    if len(set(keys)) != len(keys):
        raise ValueError(f"{path.name}: duplicate rows")
    for row in rows:
        if not row["gloss"] or row["gloss"] == row["snapshot_text"]:
            raise ValueError(f"{path.name}: a row needs a gloss that differs from the snapshot: {row}")
    return rows


def write_preserving_declaration(path: Path, tree: etree._ElementTree) -> None:
    raw = path.read_bytes()
    declaration = raw.split(b"\n", 1)[0] if raw.startswith(b"<?xml") else None
    body = etree.tostring(tree.getroot(), encoding="unicode").encode("utf-8")
    trailing = raw[len(raw.rstrip()):]
    path.write_bytes((declaration + b"\n" if declaration is not None else b"") + body + trailing)


def apply(corpora_path: Path, table_path: Path) -> Counter:
    by_text: dict[str, list[dict[str, str]]] = {}
    for row in load_table(table_path):
        by_text.setdefault(row["text"], []).append(row)
    stats: Counter = Counter()
    trees = {}
    for path in sorted(corpora_path.rglob("*.xml")):
        tree = etree.parse(str(path))
        text_id = tree.getroot().get("id")
        if text_id in trees:
            raise ValueError(f"two files carry TEXT id {text_id!r}")
        trees[text_id] = (path, tree)
        for row in by_text.get(text_id, []):
            where = f"{row['text']} W {row['id']} {row['lang']}"
            matches = [e for e in tree.getroot().iter("W") if e.get("id") == row["id"]]
            if len(matches) != 1:
                raise ValueError(f"{where}: {len(matches)} words with that id")
            transls = [t for t in matches[0].findall("TRANSL")
                       if t.get(XML_LANG) == row["lang"] and t.get("kindOf") in (None, "original")]
            if len(transls) != 1:
                raise ValueError(f"{where}: {len(transls)} original TRANSL with that xml:lang")
            transl = transls[0]
            if len(transl) or (transl.text or "") != row["snapshot_text"]:
                raise ValueError(
                    f"{where}: TRANSL is {etree.tostring(transl, encoding='unicode').strip()!r}, "
                    f"table expects text {row['snapshot_text']!r}")
            transl.text = row["gloss"]
            stats["restored_word_glosses"] += 1
    unknown = sorted(set(by_text) - set(trees))
    if unknown:
        raise ValueError(f"{table_path.name}: no file has TEXT id {unknown}")
    # Nothing is written until every row has been checked.
    for text_id in sorted(by_text):
        path, tree = trees[text_id]
        write_preserving_declaration(path, tree)
        stats["files_changed"] += 1
    return stats


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--corpora_path", type=Path, required=True)
    parser.add_argument("--table", type=Path, default=DEFAULT_TABLE)
    args = parser.parse_args()
    try:
        stats = apply(args.corpora_path.resolve(), args.table)
    except ValueError as error:
        print(f"restore_word_glosses: {error}", file=sys.stderr)
        return 1
    for key in ("restored_word_glosses", "files_changed"):
        print(f"{key}={stats[key]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
