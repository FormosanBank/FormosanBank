#!/usr/bin/env python3
"""Among identical entries, keep the one that carries the etymology.

Blust lists every derived form twice: once as a numbered sub-entry under its
root, once as an alphabetical index entry in its own place. The two are
identical in FORM and gloss, so QC/cleaning/remove_duplicate_sentences.py will
remove one - but it keeps the first by (file, S id), and because the dictionary
is alphabetical an index entry may be printed before or after its root.

That choice is free except in one respect: the root's entry carries the
etymology (`Etymology: (PAN *aCay 'die; death')`) and the index entry does not.
38 pairs in the book differ that way. This runs before the remover and deletes,
within each group of identical FORM+gloss, any S whose FORM/@notes lacks an
etymology that a sibling has - leaving the remover a set of interchangeable
copies, so its own keep-rule cannot lose anything (maintainer, 2026-09-11).

The same holds for Blust's printed NOTE (a borrowing source, an alternative
recording): where one listing carries it and its twin does not, the twin goes.

Corpus-local on purpose: "prefer the one with an etymology" is a fact about this
book's layout, not a general rule about duplicates.
"""
from __future__ import annotations

import argparse
import collections
from pathlib import Path
from xml.etree import ElementTree as ET

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def _key(sentence: ET.Element) -> tuple:
    form = sentence.find('FORM[@kindOf="standard"]')
    if form is None or not (form.text or "").strip():
        form = sentence.find('FORM[@kindOf="original"]')
    text = " ".join((form.text or "").split()) if form is not None else ""
    glosses = tuple(sorted(
        ((t.get(XML_LANG) or "").strip().lower(), " ".join((t.text or "").split()))
        for t in sentence.findall("TRANSL")
    ))
    return (text, glosses)


def _has_etymology(sentence: ET.Element) -> bool:
    return any(
        "Etymology:" in (f.get("notes") or "")
        for f in sentence.findall("FORM")
    )


def _source_notes(sentence: ET.Element) -> list[str]:
    return [
        e.get("notes") for e in list(sentence.findall("TRANSL")) + list(sentence.findall("FORM"))
        if "Source note:" in (e.get("notes") or "")
    ]


def _has_source_note(sentence: ET.Element) -> bool:
    return bool(_source_notes(sentence))


def prune(directory: Path) -> int:
    trees = {path: ET.parse(path) for path in sorted(directory.glob("*.xml"))}
    groups: dict[tuple, list] = collections.defaultdict(list)
    for path, tree in trees.items():
        root = tree.getroot()
        for sentence in root.findall("S"):
            groups[_key(sentence)].append((path, root, sentence))

    doomed: dict[Path, list] = collections.defaultdict(list)
    still_lost = 0
    for members in groups.values():
        if len(members) < 2:
            continue
        # First the etymology, then Blust's own NOTE (maintainer, 2026-12-10:
        # "Fix now: prefer the copy with the note"): at each step the copies
        # that lack what a sibling has are removed.
        if any(_has_etymology(s) for _p, _r, s in members):
            for path, root, sentence in members:
                if not _has_etymology(sentence):
                    doomed[path].append((root, sentence))
            members = [m for m in members if _has_etymology(m[2])]
        # The note: among the dictionary's entries only. An example sentence
        # is not a listing of the entry, and the parenthesis lifted out of its
        # translation carries the same "Source note" label.
        entries = [m for m in members if (m[2].get("id") or "").startswith("blust-entry-")]
        if any(_has_source_note(s) for _p, _r, s in entries):
            for path, root, sentence in entries:
                if not _has_source_note(sentence):
                    doomed[path].append((root, sentence))
    gone = {id(v) for victims in doomed.values() for _r, v in victims}
    for members in groups.values():
        entries = [m[2] for m in members if (m[2].get("id") or "").startswith("blust-entry-")]
        have = {n for s in entries if id(s) not in gone for n in _source_notes(s)}
        still_lost += sum(1 for s in entries if id(s) in gone and set(_source_notes(s)) - have)
    if still_lost:
        raise SystemExit(f"prefer_the_etymology: {still_lost} removed entries carry a "
                         "note that no kept entry has")

    removed = 0
    for path, victims in doomed.items():
        for root, sentence in victims:
            root.remove(sentence)
            removed += 1
        trees[path].write(path, encoding="utf-8", xml_declaration=True)
    return removed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", type=Path, required=True)
    args = parser.parse_args()
    removed = prune(args.path)
    print(f"prefer_the_etymology: removed {removed} duplicate entries that lacked an etymology or a note a sibling has")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
