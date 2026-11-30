#!/usr/bin/env python3
"""Say which homograph a root is by the id of that root's own record.

Blust prints 98 root spellings more than once, as numbered homographs: `ara 1`
"take", `ara 2` ... Every form filed under either has original_root="ara", so
the spelling alone cannot tell the two families apart. build_entry_xml.py
writes the book's number into FORM/@notes as `Homograph 1 of ara`, on the
root's own record and on every form filed under it.

This step runs after the duplicates are settled, when the surviving S ids are
final, and rewrites the note on each form that is not the root's own record:

    Under homograph 1 of ara: blust-entry-p0299-s002

so the family can be followed to a FormosanBank id (maintainer, 2026-11-30, on
the same question in Ferrell's Paiwan dictionary: "Use the FormosanBank id.
But only for homographs that have different meanings."). The root's own record
keeps `Homograph 1 of ara`.

Where the root has no record of its own the note is `Under homograph 1 of
ara` with no id. That happens when the numbered root is a bound root (a bound
root is not a word and has no entry of its own; maintainer, 2026-09-11), or
when its record was merged with an identical one.

No two of Blust's numbered homographs have the same first definition, so
none is "the same meaning" in the ruling's sense.
"""
from __future__ import annotations

import argparse
import collections
import re
import sys
from pathlib import Path

from lxml import etree

NOTE = re.compile(r"^Homograph (\d) of (.+)$")
SEPARATOR = " | "
FAMILIES = ("blust_2003_thao_entries_*.xml", "blust_2003_thao_entry_phrases.xml")


def _base_original(sentence):
    for form in sentence.findall("FORM"):
        if form.get("kindOf") == "original" and form.get("ver") is None:
            return form
    return None


def rewrite(directory: Path) -> collections.Counter:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_entry_xml import root_text  # the root as an original FORM spells it

    paths = sorted(p for pattern in FAMILIES for p in directory.glob(pattern))
    trees = {path: etree.parse(str(path)) for path in paths}
    marked = []                      # (sentence, form, index of the note, number, root)
    own_record: dict[tuple[str, str], list[str]] = collections.defaultdict(list)
    for tree in trees.values():
        for sentence in tree.getroot().findall("S"):
            form = _base_original(sentence)
            if form is None or not form.get("notes"):
                continue
            parts = form.get("notes").split(SEPARATOR)
            for index, part in enumerate(parts):
                match = NOTE.match(part)
                if not match:
                    continue
                number, root = match.group(1), match.group(2)
                marked.append((sentence, form, index, number, root))
                if " ".join((form.text or "").split()) == root_text(root):
                    own_record[(number, root)].append(sentence.get("id"))
    stats = collections.Counter()
    for sentence, form, index, number, root in marked:
        records = own_record.get((number, root), [])
        if sentence.get("id") in records:
            stats["the root's own record (note unchanged)"] += 1
            continue
        parts = form.get("notes").split(SEPARATOR)
        if records:
            parts[index] = f"Under homograph {number} of {root}: {records[0]}"
            stats["forms pointed to the root's record"] += 1
        else:
            parts[index] = f"Under homograph {number} of {root}"
            stats["forms whose homograph root has no record of its own"] += 1
        form.set("notes", SEPARATOR.join(parts))
    stats["numbered roots with a record"] = len(own_record)
    stats["numbered roots with more than one record (first one cited)"] = sum(
        len(ids) > 1 for ids in own_record.values())
    stats["numbered roots without a record"] = len(
        {(n, r) for _s, _f, _i, n, r in marked} - set(own_record))
    for path, tree in trees.items():
        tree.write(str(path), pretty_print=False, encoding="utf-8", xml_declaration=True)
    return stats


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", type=Path, required=True)
    args = parser.parse_args()
    stats = rewrite(args.path)
    print("root_reference_notes: " + "; ".join(f"{v} {k}" for k, v in sorted(stats.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
