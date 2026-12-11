#!/usr/bin/env python3
"""Give every dictionary entry the id of its root's own record (S/@root_id).

POL-065 (maintainer, 2026-12-01): "root_id: the S id for the root entry
itself. If the root is a headword already, then it is straightforward to enter
the root_id. ... if that headword was not given a root in the source, its root
should be set to itself (it's own original and standard FORM text, and its own
id). If there is no headword, there should still be an S, it just won't have a
TRANSL. Its root should be set to itself."

build_entry_xml.py already knows, for every entry it emits, which entry of the
book is its root (ROOT_ENTRY), which emitted S are that root's own line
(OWN_LINES), and which roots needed a record made for them (MADE_RECORDS). What
it cannot know is which S survive the duplicate removal and the same-form
verdicts. So this runs after those, when the ids are final:

1. the made records (roots with no entry of their own; held aside in
   blust_2003_thao_root_records.xml so the duplicate removal could not merge two
   numbered homograph roots) go into the entries file, ahead of their page's
   other entries;
2. every S in the entries file gets root_id: the first surviving own line of
   its root, or the record made for that root.

3. an entry the book files under no root, and which no other entry names as
   its root, loses original_root, standard_root and root_id (maintainer,
   2026-12-11: "An entry the source gives no root to but which is the root of
   other entires is its own root.").

A root's own record points at itself: Blust never files a root under another
root. Where a root entry has a second sense spelt like the root itself, that
sense is not filed under the first (V171), and the entry's other forms point at
the first; being the root of nothing, the second sense carries no root.
"""
from __future__ import annotations

import argparse
import collections
import re
import sys
from pathlib import Path

from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_entry_xml as builder  # noqa: E402

ROOT_ATTRIBUTES = ("original_root", "standard_root", "root_id")
ENTRY_ID = re.compile(r"^blust-entry-p(\d{4})-([rs])(\d{3})$")


def _order(sentence_id: str) -> tuple:
    """Page order; on a page the made root records come before the entries."""
    page, kind, number = ENTRY_ID.match(sentence_id).groups()
    return (int(page), kind, int(number))


def assign(directory: Path, root_records: Path) -> collections.Counter:
    builder.build_all()          # fills ROOT_ENTRY, OWN_LINES, MADE_RECORDS; ids are deterministic
    stats: collections.Counter = collections.Counter()
    paths = sorted(directory.glob("blust_2003_thao_entries_*.xml"))
    trees = {path: etree.parse(str(path)) for path in paths}
    ranges = {}
    for path in paths:
        start, end = map(int, re.search(r"_(\d{4})_(\d{4})\.xml$", path.name).groups())
        ranges[path] = (start, end)

    # 1. the made records, each into the file for its page
    made = etree.parse(str(root_records)).getroot()
    for record in made.findall("S"):
        page = _order(record.get("id"))[0]
        path = next(p for p, (start, end) in ranges.items() if start <= page <= end)
        root = trees[path].getroot()
        later = next(
            (s for s in root.findall("S") if _order(s.get("id")) > _order(record.get("id"))),
            None,
        )
        record.tail = "\n    "
        if later is not None:
            later.addprevious(record)
        else:
            last = root.findall("S")[-1]
            record.tail, last.tail = last.tail, "\n    "
            root.append(record)
        stats["records made for roots with no entry of their own"] += 1

    # 2. root_id
    alive = {
        s.get("id"): s for tree in trees.values() for s in tree.getroot().findall("S")
    }
    made_for = {v: k for k, v in builder.MADE_RECORDS.items()}
    unresolved = []
    for sentence_id, sentence in alive.items():
        positions = builder.ROOT_ENTRY.get(sentence_id) or [made_for.get(sentence_id)]
        targets = []
        for position in positions:
            own = [i for i in builder.OWN_LINES.get(position, []) if i in alive]
            if sentence_id in own and len(positions) == 1:
                # A second sense with the root's own spelling ('ina' mother; 'ina' + name, aunt) is a
                # homograph of the root's record, and homographs are not each other's root
                # (maintainer, 2026-12-01: "should either have something else as their root or
                # themselves as the root"; V171). It points at itself here, and step 3
                # takes its root away again unless another entry names it.
                targets.append(sentence_id)
            else:
                targets.append(own[0] if own else builder.MADE_RECORDS.get(position))
        if any(target is None or target not in alive for target in targets):
            unresolved.append(sentence_id)
            continue
        # Several roots (the book files the form under each): a comma list, in
        # the order of original_root.
        sentence.set("root_id", ",".join(targets))
        stats["its own root" if targets == [sentence_id]
              else "filed under several records" if len(targets) > 1
              else "filed under another record"] += 1
        named = ",".join(alive[target].get("original_root") for target in targets)
        if named != sentence.get("original_root"):
            raise SystemExit(
                f"{sentence_id}: original_root {sentence.get('original_root')!r} is not "
                f"the FORM of its root record(s) {targets}: {named!r}")
    if unresolved:
        raise SystemExit(
            f"{len(unresolved)} entries have no surviving root record, e.g. "
            + ", ".join(unresolved[:10]))
    # 3. its own root only when it is the root of other entries
    named_by_another = {
        target
        for sentence_id, sentence in alive.items()
        for target in sentence.get("root_id").split(",")
        if target != sentence_id
    }
    for sentence_id, sentence in alive.items():
        if sentence.get("root_id") == sentence_id and sentence_id not in named_by_another:
            for attribute in ROOT_ATTRIBUTES:
                del sentence.attrib[attribute]
            stats["its own root"] -= 1
            stats["no root (filed under none, the root of none)"] += 1
    for path, tree in trees.items():
        tree.write(str(path), pretty_print=False, encoding="utf-8", xml_declaration=True)
    return stats


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", type=Path, required=True)
    parser.add_argument("--root-records", type=Path, required=True,
                        help="blust_2003_thao_root_records.xml, after cleaning, "
                             "standardization and phonology")
    args = parser.parse_args()
    stats = assign(args.path, args.root_records)
    print("assign_root_ids: " + "; ".join(f"{v} {k}" for k, v in sorted(stats.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
