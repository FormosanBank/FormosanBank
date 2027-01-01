#!/usr/bin/env python3
"""Take punctuation off the end of word and morpheme FORMs.

Maintainer, 2026-12-30, on the 390 word FORMs that end in a comma (Truku-Lowking-Demonstratives,
Seediq-Chang-Reference-Grammar, Kavalan-Chang-Reference-Grammar, ePark): "Definitely get rid of the commas."; asked
where the code should live: "One new shared tool".

A source's word line often carries the sentence's punctuation on the word it follows (``m-eepah,``). The sentence FORM
is where punctuation belongs; on a word it makes ``m-eepah,`` a different word from ``m-eepah`` for every count and
comparison. This step removes the characters named by ``--chars`` from the END of every FORM of every W and M element
(all tiers and alternates). It never touches a sentence FORM, a character inside a word, or a FORM that would be left
empty (that one is reported and kept).

Run it in the corpus's generate_xml.sh after the XML is built and before the cleaner and standardization:

    python QC/cleaning/strip_word_punctuation.py --corpora_path <XML folder> --chars ","

Which characters are punctuation at the end of a word differs by language and source (``?`` is a letter in some
orthographies, a trailing ``.`` can be an abbreviation), so there is no default: the corpus names them.
"""
from __future__ import annotations

import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ET.register_namespace("xml", "http://www.w3.org/XML/1998/namespace")


def strip_tree(root: ET.Element, chars: str):
    """Returns (FORMs changed, FORMs left alone because nothing else would remain)."""
    changed, kept = 0, []
    for element in root.iter():
        if element.tag not in ("W", "M"):
            continue
        for form in element.findall("FORM"):
            if len(form) or not form.text:
                continue
            new = form.text.rstrip(chars)
            if new == form.text:
                continue
            if not new.strip():
                kept.append((element.get("id"), form.text))
                continue
            form.text = new
            changed += 1
    return changed, kept


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpora_path", required=True, help="folder of XML files (searched recursively)")
    ap.add_argument("--chars", required=True, help='the characters to remove from the end of a FORM, e.g. ","')
    args = ap.parse_args(argv)
    if not args.chars or any(c.isalnum() or c.isspace() for c in args.chars):
        print("strip_word_punctuation: --chars must be punctuation characters only", file=sys.stderr)
        return 2
    total, files = 0, 0
    for path in sorted(Path(args.corpora_path).rglob("*.xml")):
        tree = ET.parse(path)
        changed, kept = strip_tree(tree.getroot(), args.chars)
        for wid, text in kept:
            print(f"  kept {text!r} on {wid} in {path.name}: nothing else in the FORM")
        if changed:
            tree.write(path, encoding="UTF-8", xml_declaration=True)
            total, files = total + changed, files + 1
    print(f"strip_word_punctuation: removed {args.chars!r} from the end of {total} word and morpheme FORMs in {files} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
