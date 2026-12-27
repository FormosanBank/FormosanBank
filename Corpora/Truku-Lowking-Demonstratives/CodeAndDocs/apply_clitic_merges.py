#!/usr/bin/env python3
"""Write a host word and the clitic after it as one W, kept as two written words.

    python CodeAndDocs/apply_clitic_merges.py      # right after apply_sign_corrections.py

Input (committed): CodeAndDocs/clitic_merges.tsv, one row per host + clitic pair:
host_w_id, clitic_w_id, language (of the glosses), host_form, clitic_form,
host_gloss, clitic_gloss (the texts the two W hold when this step starts),
merged_form, merged_gloss (the texts the host W gets), basis (the maintainer's
ruling, quoted).

The host W keeps its id. Its original FORM becomes the host, a space, and the
clitic written with `=` (`hici-un =ta`), so the source's spelling as two words
is kept; its gloss becomes the host's gloss followed by the clitic's
(未來-受事焦點=咱們.屬格). The clitic's M moves to the end of the host's M with
its id and its gloss, its FORM written with `=` (`=ta`). The clitic's W is
removed and its id is retired. The S FORM is not touched. This is the way
Corpora/Nowbucyang-Truku-Thesis writes host + clitic (its apply_gloss_rulings.py).

The step runs on the original tiers, before the shared tools. It stops, writing
nothing, when a row's two W are not adjacent in that order, when either does not
hold exactly the listed texts, when the clitic W has anything but one FORM, one
gloss and one M holding the same form and gloss, or when merged_form /
merged_gloss are not built from the listed texts as described above.
"""
from __future__ import annotations

import argparse
import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import apply_review  # noqa: E402  (inner: text with <UNCLEAR/> written out; serialize: the build's writer)

TABLE = HERE / "clitic_merges.tsv"
COLUMNS = [
    "host_w_id", "clitic_w_id", "language", "host_form", "clitic_form",
    "host_gloss", "clitic_gloss", "merged_form", "merged_gloss", "basis",
]


class CliticMergeError(Exception):
    pass


def read_rows(table: Path) -> list[dict[str, str]]:
    with table.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if reader.fieldnames != COLUMNS:
            raise CliticMergeError(f"{table.name}: columns are {reader.fieldnames}, expected {COLUMNS}")
        return list(reader)


def only(node: ET.Element, tag: str, where: str) -> ET.Element:
    """The node's one original FORM or one non-standard gloss, a plain text leaf."""
    found = [
        item for item in node.findall(tag)
        if (item.get("kindOf") == "original" if tag == "FORM" else item.get("kindOf") != "standard")
    ]
    if len(found) != 1 or len(found[0]) != 0:
        raise CliticMergeError(f"{where}: expected one plain {tag}, found {[apply_review.inner(item) for item in found]}")
    return found[0]


def apply_rows(root: ET.Element, rows: list[dict[str, str]]) -> int:
    for row in rows:
        where = f"{row['host_w_id']} + {row['clitic_w_id']}"
        if not row["basis"].strip():
            raise CliticMergeError(f"{where}: no basis")
        bare = row["clitic_form"].lstrip("=")
        if not row["clitic_gloss"].startswith("="):
            raise CliticMergeError(f"{where}: the clitic's gloss does not begin with =")
        if row["merged_form"] != f"{row['host_form']} ={bare}" or row["merged_gloss"] != row["host_gloss"] + row["clitic_gloss"]:
            raise CliticMergeError(f"{where}: merged_form / merged_gloss are not host + clitic")
        sentence = next(
            (s for s in root.iter("S") if any(w.get("id") == row["host_w_id"] for w in s.findall("W"))), None
        )
        if sentence is None:
            raise CliticMergeError(f"{where}: no W with the host id")
        words = sentence.findall("W")
        index = next(i for i, w in enumerate(words) if w.get("id") == row["host_w_id"])
        if index + 1 >= len(words) or words[index + 1].get("id") != row["clitic_w_id"]:
            raise CliticMergeError(f"{where}: the clitic W does not follow the host W")
        host, clitic = words[index], words[index + 1]
        host_form, host_gloss = only(host, "FORM", where), only(host, "TRANSL", where)
        clitic_form, clitic_gloss = only(clitic, "FORM", where), only(clitic, "TRANSL", where)
        held = (host_form.text, clitic_form.text, host_gloss.text, clitic_gloss.text)
        listed = (row["host_form"], row["clitic_form"], row["host_gloss"], row["clitic_gloss"])
        if held != listed or host_gloss.get(apply_review.XML_LANG) != row["language"] or clitic_gloss.get(apply_review.XML_LANG) != row["language"]:
            raise CliticMergeError(f"{where}: the W hold {held}, the row lists {listed}")
        morphemes = clitic.findall("M")
        if set(clitic.attrib) != {"id"} or [child.tag for child in clitic] != ["FORM", "TRANSL", "M"] or not host.findall("M"):
            raise CliticMergeError(f"{where}: the clitic W is not one FORM, one gloss and one M, or the host has no M")
        m_form, m_gloss = only(morphemes[0], "FORM", where), only(morphemes[0], "TRANSL", where)
        if (m_form.text, m_gloss.text) != (row["clitic_form"], row["clitic_gloss"]):
            raise CliticMergeError(f"{where}: the clitic's M holds {(m_form.text, m_gloss.text)}")
        host_form.text = row["merged_form"]
        host_gloss.text = row["merged_gloss"]
        m_form.text = f"={bare}"
        host.insert(list(host).index(host.findall("M")[-1]) + 1, morphemes[0])
        sentence.remove(clitic)
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--xml", type=Path, default=apply_review.XML_PATH)
    parser.add_argument("--table", type=Path, default=TABLE)
    args = parser.parse_args()
    root = ET.parse(args.xml).getroot()
    try:
        rows = read_rows(args.table)
        count = apply_rows(root, rows)
    except CliticMergeError as error:
        raise SystemExit(f"apply_clitic_merges: {error}")
    apply_review.serialize(root, args.xml)
    print(f"apply_clitic_merges: {count} host + clitic pair(s) written as one W; retired W ids: "
          + ", ".join(row["clitic_w_id"] for row in rows))


if __name__ == "__main__":
    main()
