#!/usr/bin/env python3
"""Write RauDong's infixed words the way the rest of FormosanBank writes them.

Rau & Dong print an infixed word with hyphens (``k-om-an``) over a gloss with
angle brackets (``<主焦>吃`` / ``<AF>eat``), and use the same brackets in the
gloss of a word whose ``om`` is a prefix (``om-lavi`` ``<主焦>哭``). Under
POL-014 a word FORM marks an infix with angle brackets, and a gloss has
brackets only where the word has them. The maintainer decided, word group by
word group, on the decision page "Case or Voice Label: Decisions"
(2026-12-26), which words get the brackets in the FORM and which glosses lose
them; each row's ``basis`` column quotes the card and the answer.

Every change is a row of one of two tables next to this script (POL-038: the
table is the record, nothing is hand-edited).

``gloss_sign_corrections.tsv`` holds the word-level rows, in the layout the
other corpora use for sign corrections, so that the Glossing page's count of
typo corrections reads it (maintainer, decision page, 2026-12-26: "Both are
typo corrections"): ``element_id`` (the W id, `` | ``, the TEXT/@id; W ids
repeat from text to text), ``tier`` (``word`` = the original FORM, ``gloss``),
``language`` (the gloss language), the ``printed`` text the snapshot gives and
the ``published`` text.

``infix_notation.tsv`` holds the morpheme rows that follow from them: the
TEXT/@id, the level, the element id, the field (``FORM`` = the original FORM,
``zho`` / ``eng`` = the gloss of that language), the text the snapshot gives
that field, and the text to publish. The infix is written ``-om-`` and the
root it stands in ``k-an``, as in the other corpora (the snapshot has ``om``
and ``k:an``). An empty ``published`` on a gloss field removes that gloss. The script fails, writing nothing, when a row's element is missing or
its field does not hold ``snapshot_text`` (the snapshot changed under the
table), or when a row's TEXT id is in no file.

It runs first in generate_xml.sh, on the restored snapshot, so that the
shared steps build the standard tier, the phonology and the standard glosses
from the corrected original. The sentence line (S FORM) is not touched: it
keeps the book's ``k-om-an``.

Usage:
    python apply_infix_notation.py --corpora_path <XML dir> [--table <tsv>] [--sign_table <tsv>]
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path

from lxml import etree

HERE = Path(__file__).resolve().parent
DEFAULT_TABLE = HERE / "infix_notation.tsv"
DEFAULT_SIGN_TABLE = HERE / "gloss_sign_corrections.tsv"
SIGN_COLUMNS = ["element_id", "tier", "language", "printed", "published", "basis"]
COLUMNS = ["text", "level", "id", "field", "snapshot_text", "published", "basis"]
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def load_sign_table(path: Path) -> list[dict[str, str]]:
    """The word-level rows, turned into the layout of infix_notation.tsv."""
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE)
        if reader.fieldnames != SIGN_COLUMNS:
            raise ValueError(f"{path.name}: header must be {SIGN_COLUMNS}, got {reader.fieldnames}")
        rows = []
        for row in reader:
            element, sep, text = row["element_id"].partition(" | ")
            if not sep or row["tier"] not in ("word", "gloss"):
                raise ValueError(f"{path.name}: bad element_id or tier: {row}")
            rows.append({"text": text, "level": "W", "id": element,
                         "field": "FORM" if row["tier"] == "word" else row["language"],
                         "snapshot_text": row["printed"], "published": row["published"], "basis": row["basis"]})
    return rows


def load_table(path: Path, sign_path: Path | None = None) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE)
        if reader.fieldnames != COLUMNS:
            raise ValueError(f"{path.name}: header must be {COLUMNS}, got {reader.fieldnames}")
        rows = list(reader)
    if sign_path is not None:
        rows = load_sign_table(sign_path) + rows
    keys = [(r["text"], r["level"], r["id"], r["field"]) for r in rows]
    if len(set(keys)) != len(keys):
        raise ValueError(f"{path.name}: duplicate rows")
    for row in rows:
        if row["level"] not in ("W", "M") or row["field"] not in ("FORM", "zho", "eng") or not row["basis"]:
            raise ValueError(f"{path.name}: bad level, field or empty basis: {row}")
        if row["snapshot_text"] == row["published"] or (row["field"] == "FORM" and not row["published"]):
            raise ValueError(f"{path.name}: row changes nothing or empties a FORM: {row}")
    return rows


def apply_rows(root: etree._Element, rows: list[dict[str, str]], stats: Counter) -> None:
    for row in rows:
        where = f"{row['text']} {row['level']} {row['id']} {row['field']}"
        matches = [e for e in root.iter(row["level"]) if e.get("id") == row["id"]]
        if len(matches) != 1:
            raise ValueError(f"{where}: {len(matches)} elements with that id")
        element = matches[0]
        if row["field"] == "FORM":
            targets = element.findall("FORM[@kindOf='original']")
        else:
            targets = [t for t in element.findall("TRANSL") if t.get(XML_LANG) == row["field"]]
        if len(targets) != 1:
            raise ValueError(f"{where}: {len(targets)} such fields")
        target = targets[0]
        if len(target) or (target.text or "") != row["snapshot_text"]:
            raise ValueError(f"{where}: holds {target.text!r}, table expects {row['snapshot_text']!r}")
        if row["published"]:
            target.text = row["published"]
            stats[f"{row['level']} {row['field']} rewritten"] += 1
        else:
            element.remove(target)
            stats[f"{row['level']} {row['field']} gloss removed"] += 1


def write_preserving_declaration(path: Path, tree: etree._ElementTree) -> None:
    raw = path.read_bytes()
    declaration = re.match(rb"<\?xml[^>]*\?>", raw)
    body = etree.tostring(tree.getroot(), encoding="UTF-8")
    trailing = b"\n" if raw.endswith(b"\n") else b""
    path.write_bytes((declaration.group(0) + b"\n" if declaration is not None else b"") + body + trailing)


def apply(corpora_path: Path, table_path: Path, sign_path: Path | None = DEFAULT_SIGN_TABLE) -> Counter:
    rows = load_table(table_path, sign_path)
    by_text: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        by_text.setdefault(row["text"], []).append(row)
    stats: Counter = Counter()
    seen = set()
    pending = []
    for path in sorted(corpora_path.rglob("*.xml")):
        tree = etree.parse(str(path))
        text_id = tree.getroot().get("id")
        if text_id in seen:
            raise ValueError(f"two files carry TEXT id {text_id!r}")
        seen.add(text_id)
        if text_id in by_text:
            apply_rows(tree.getroot(), by_text[text_id], stats)
            pending.append((path, tree))
    unknown = sorted(set(by_text) - seen)
    if unknown:
        raise ValueError(f"{table_path.name}: no file has TEXT id {unknown}")
    for path, tree in pending:
        write_preserving_declaration(path, tree)
    stats["files rewritten"] = len(pending)
    return stats


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--corpora_path", type=Path, required=True)
    parser.add_argument("--table", type=Path, default=DEFAULT_TABLE)
    parser.add_argument("--sign_table", type=Path, default=DEFAULT_SIGN_TABLE)
    args = parser.parse_args()
    try:
        stats = apply(args.corpora_path, args.table, args.sign_table)
    except ValueError as error:
        print(f"apply_infix_notation: {error}", file=sys.stderr)
        return 1
    for key, value in sorted(stats.items()):
        print(f"apply_infix_notation: {value} {key}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
