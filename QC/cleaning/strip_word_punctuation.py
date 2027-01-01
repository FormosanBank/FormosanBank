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

Two further options, each named by the corpus that wants it (maintainer, 2027-01-01, parse register page, on stray
periods: "Remove the ellipses from W- and M-level FORM and TRANSLs everywhere. Delete periods in W- and M-level FORM
and TRANSLs everywhere where the period comes at the end of the gloss and is consistent with sentence-ending
punctuation (as illustrated in the S FORM)."):

``--ellipses``
    removes every ellipsis (``…`` or two or more periods in a row) from the FORMs and the glosses (TRANSL) of every W
    and M. Text that would be left empty is reported and kept.

``--sentence-final "."``
    where the sentence's own FORM ends with one of the named characters (closing quotation marks after it allowed),
    removes that character from the end of the FORMs and glosses of the sentence's last word and of that word's last
    morpheme. A period on any other word, or on the last word of a sentence that does not end with one, stays.

    python QC/cleaning/strip_word_punctuation.py --corpora_path <XML folder> --ellipses --sentence-final "."
"""
from __future__ import annotations

import argparse
import re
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


ELLIPSIS = re.compile(r"…+|\.{2,}")
CLOSERS = "\"”’'»)]"


def _plain_texts(element, tags=("FORM", "TRANSL")):
    """The FORM and TRANSL children that hold text only (one with a child element, such as <UNCLEAR/>, is skipped)."""
    return [c for c in element if c.tag in tags and not len(c) and c.text]


def strip_ellipses(root: ET.Element):
    """Returns (texts changed, texts left alone because nothing else would remain)."""
    changed, kept = 0, []
    for element in root.iter():
        if element.tag not in ("W", "M"):
            continue
        for node in _plain_texts(element):
            new = ELLIPSIS.sub("", node.text)
            if new == node.text:
                continue
            if not new.strip():
                kept.append((element.get("id"), node.text))
                continue
            node.text = new
            changed += 1
    return changed, kept


def strip_sentence_final(root: ET.Element, chars: str) -> int:
    """Returns the number of FORMs and glosses changed."""
    changed = 0
    for s in root.iter("S"):
        words = s.findall("W")
        if not words:
            continue
        s_form = next((f for f in s.findall("FORM") if f.get("kindOf") == "original" and f.get("ver") is None),
                      s.find("FORM"))
        if s_form is None:
            continue
        ending = "".join(s_form.itertext()).strip().rstrip(CLOSERS)
        if not ending or ending[-1] not in chars:
            continue
        final = ending[-1]
        last = words[-1]
        morphemes = last.findall("M")
        for element in [last] + morphemes[-1:]:
            for node in _plain_texts(element):
                text = node.text.rstrip()
                if text.endswith(final) and len(text) > 1 and text[-2] != final:
                    node.text = text[:-1]
                    changed += 1
    return changed


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpora_path", required=True, help="folder of XML files (searched recursively)")
    ap.add_argument("--chars", default="", help='the characters to remove from the end of a FORM, e.g. ","')
    ap.add_argument("--ellipses", action="store_true",
                    help="remove every ellipsis from the FORMs and glosses of words and morphemes")
    ap.add_argument("--sentence-final", dest="sentence_final", default="",
                    help='characters to remove from the end of the last word\'s FORMs and glosses when the sentence '
                         'FORM ends with them, e.g. "."')
    args = ap.parse_args(argv)
    for value in (args.chars, args.sentence_final):
        if any(c.isalnum() or c.isspace() for c in value):
            print("strip_word_punctuation: --chars and --sentence-final must be punctuation characters only",
                  file=sys.stderr)
            return 2
    if not (args.chars or args.ellipses or args.sentence_final):
        print("strip_word_punctuation: name --chars, --ellipses or --sentence-final", file=sys.stderr)
        return 2
    total, ellipses, finals, files = 0, 0, 0, 0
    for path in sorted(Path(args.corpora_path).rglob("*.xml")):
        tree = ET.parse(path)
        root = tree.getroot()
        changed = n_ell = n_fin = 0
        kept = []
        if args.ellipses:
            n_ell, kept_ell = strip_ellipses(root)
            kept += kept_ell
        if args.sentence_final:
            n_fin = strip_sentence_final(root, args.sentence_final)
        if args.chars:
            changed, kept_chars = strip_tree(root, args.chars)
            kept += kept_chars
        for wid, text in kept:
            print(f"  kept {text!r} on {wid} in {path.name}: nothing else in the text")
        if changed or n_ell or n_fin:
            tree.write(path, encoding="UTF-8", xml_declaration=True)
            total, ellipses, finals, files = total + changed, ellipses + n_ell, finals + n_fin, files + 1
    if args.chars:
        print(f"strip_word_punctuation: removed {args.chars!r} from the end of {total} word and morpheme FORMs")
    if args.ellipses:
        print(f"strip_word_punctuation: removed the ellipses from {ellipses} word and morpheme FORMs and glosses")
    if args.sentence_final:
        print(f"strip_word_punctuation: removed sentence-final {args.sentence_final!r} from {finals} FORMs and glosses "
              f"of last words")
    print(f"strip_word_punctuation: {files} files changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
