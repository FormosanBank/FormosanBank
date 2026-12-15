#!/usr/bin/env python3
"""Standard tier: drop the hyphen of a word broken across printed lines where the
corpus prints that word, unbroken, only without the hyphen.

The standard FORM of each block is rebuilt from its printed lines, so only the hyphen
at the line break is dropped, never one the word carries elsewhere.

Runs after QC/utilities/standardize.py --copy. Maintainer, 2026-12-14 (review page
round 7): "B: drop it in the standard tier where only the unhyphenated form is
printed" ("I do not need to approve the list; this is done automatically anyway").
The original tier keeps every printed hyphen. The words changed are written to
CodeAndDocs/standard_hyphens.tsv.
"""
from __future__ import annotations

import argparse
import csv
import unicodedata
from pathlib import Path
from xml.etree import ElementTree as ET

import build_xml

TABLE_PATH = Path(__file__).resolve().parent / "standard_hyphens.tsv"


def cleaned(word: str) -> str:
    """The spelling the shared cleaner writes (Unicode NFC, [ ] as ( ))."""
    return unicodedata.normalize("NFC", word).replace("[", "(").replace("]", ")")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--xml", type=Path, required=True)
    args = parser.parse_args()
    records, _ = build_xml.frozen_records()
    lines = [line for _, _, line in build_xml.printed_line_keys(records)]
    pairs, counts = build_xml.hyphen_joins([lines])
    blocks, _ = build_xml.build_blocks(records)
    by_id = {block.s_id: block for block in blocks}
    tree = ET.parse(args.xml)
    changed_forms = dropped = 0
    for sentence in tree.getroot().iter("S"):
        block = by_id[sentence.get("id")]
        forms = {form.get("kindOf"): form for form in sentence.findall("FORM")}
        # The standard tier is the cleaned copy of the original; recompute it from the
        # printed lines only where the cleaned original is what those lines give.
        if forms["original"].text != cleaned(block.text) or forms["standard"].text != forms["original"].text:
            raise SystemExit(f"{block.s_id}: the FORMs are not the cleaned text of the printed lines")
        dropped += sum(1 for _, h, p, _ in build_xml.broken_words(block.lines) if h is not None and (h, p) in pairs)
        text = cleaned(build_xml.punctuation_spacing(build_xml.standard_text(block.lines, pairs)))
        if text != forms["standard"].text:
            forms["standard"].text = text
            changed_forms += 1
    if dropped != counts["dropped"]:
        raise SystemExit(f"expected {counts['dropped']} hyphens to drop, found {dropped} in the blocks")
    ET.indent(tree, space="    ")
    tree.write(args.xml, encoding="utf-8", xml_declaration=True)
    with TABLE_PATH.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(["printed_broken", "standard"])
        writer.writerows(sorted((cleaned(h), cleaned(p)) for h, p in pairs))
    print(f"Line-end hyphens: {counts['joins']} words broken across lines; dropped the break hyphen in "
          f"{dropped} ({len(pairs)} distinct words) in {changed_forms} standard FORMs")


if __name__ == "__main__":
    main()
