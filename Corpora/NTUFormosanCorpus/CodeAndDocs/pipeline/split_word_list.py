#!/usr/bin/env python3
"""Move each grammar's appendix-2 vocabulary list into a word-list file of its own.

Each NTU grammar JSON includes appendix 2, a list of words with their translations
(S ids "A2_..."). A word list is a file whose TEXT carries dictionary="yes", and a
word list and the example sentences it came with go in separate files, so this step
moves those records from <Lang>/<Lang>.xml into <Lang>/<Lang>_wordlist.xml. The new
file copies the grammar file's TEXT attributes, with "_wordlist" added to its id.

../generate_xml.sh runs this last, on XML/Grammar, after the standard gloss tier: the
gloss steps rewrite every file they change, and these records have no glosses, so
cutting from the published files keeps the word-list files in the same style as the rest.
The records are cut out as text, so every byte of the records, moved or not, is kept
as it was. A headword that is an affix (its original FORM begins or ends with a
hyphen, or is wholly in angle brackets) would get bound="yes"; appendix 2 has none.

Idempotent: a grammar file with no A2 records left is skipped; if A2 records remain
while the word-list file already exists, the step stops.

    python split_word_list.py --xml_dir ../../XML/Grammar
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from lxml import etree

SUFFIX = "_wordlist"
PREFIX = "A2_"
S_BLOCK = re.compile(r"(?m)^(?P<indent>[ \t]*)<S id=\"(?P<id>[^\"]*)\"[^>]*?(?:/>|>.*?^(?P=indent)</S>)\n", re.S)
TEXT_OPEN = re.compile(r"<TEXT\b[^>]*>")


def bound(sentence) -> bool:
    for form in sentence.findall("FORM"):
        if form.get("kindOf") == "original" and form.get("ver") is None:
            text = "".join(form.itertext()).strip()
            return text.startswith("-") or text.endswith("-") or (text.startswith("<") and text.endswith(">"))
    return False


def split(path: Path) -> int:
    text = path.read_text(encoding="utf-8")
    ids = [s.get("id") for s in etree.fromstring(text.encode("utf-8")).findall("S")]
    blocks = list(S_BLOCK.finditer(text))
    if [m.group("id") for m in blocks] != ids:
        raise SystemExit(f"{path}: the S records could not be cut out as text one-to-one")
    moving = [m for m in blocks if m.group("id").startswith(PREFIX)]
    target = path.with_name(path.stem + SUFFIX + ".xml")
    if not moving:
        return 0
    if target.exists():
        raise SystemExit(f"{path}: {len(moving)} {PREFIX} records remain but {target.name} already exists")
    if len(moving) == len(blocks):
        raise SystemExit(f"{path}: every record is {PREFIX}; nothing would be left of the grammar file")

    kept, cursor = [], 0
    for m in moving:
        kept.append(text[cursor:m.start()])
        cursor = m.end()
    kept.append(text[cursor:])
    path.write_text("".join(kept), encoding="utf-8")

    opening = TEXT_OPEN.search(text)
    root = etree.fromstring(text.encode("utf-8"))
    new_open = etree.Element("TEXT", attrib=dict(root.attrib), nsmap=root.nsmap)
    new_open.set("id", root.get("id") + SUFFIX)
    new_open.set("dictionary", "yes")
    open_tag = etree.tostring(new_open, encoding="unicode").replace("/>", ">")
    head = text[:opening.start()] + open_tag + "\n"
    records = []
    by_id = {s.get("id"): s for s in root.findall("S")}
    for m in moving:
        block = m.group(0)
        if bound(by_id[m.group("id")]):
            block = block.replace(f'<S id="{m.group("id")}"', f'<S id="{m.group("id")}" bound="yes"', 1)
        records.append(block)
    tail = text[text.rindex("</TEXT>"):]
    target.write_text(head + "".join(records) + tail, encoding="utf-8")
    return len(moving)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--xml_dir", type=Path, required=True)
    args = parser.parse_args()
    total = 0
    for path in sorted(args.xml_dir.glob("*/*.xml")):
        if path.stem.endswith(SUFFIX):
            continue
        moved = split(path)
        if moved:
            print(f"{path.parent.name}: {moved} appendix-2 records -> {path.stem}{SUFFIX}.xml")
        total += moved
    print(f"appendix-2 records moved: {total}")


if __name__ == "__main__":
    main()
