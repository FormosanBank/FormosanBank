"""Remove the standard tier from the sentences listed in a table.

Runs after standardize.py and add_phonology.py. For each row of
Metadata/unstandardized_units.csv it finds the sentence by id, checks that its
original FORM still reads as recorded (the build stops otherwise, so a renumbered
or changed sentence is never silently skipped), and removes every
FORM kindOf="standard" and PHON kindOf="standard" in it, words included. Where
the row's original_phon_maintainer_words is filled, it also removes every
PHON kindOf="original" in it, words included.

Maintainer, 2026-12-15: "for those songs with unknown orthography: you can just
not standardize those lines. Easiest would be to run the standardizer than blank
out the standard tier for those songs."
Maintainer, 2026-12-15 (card acc-wanshan-ipa): "Drop the original-tier IPA of
these 7 lines too" (the original-tier IPA read the 1999 letters with today's
Rukai alphabet).
"""
import argparse
import csv
from pathlib import Path

from lxml import etree as ET


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xml-dir", required=True, type=Path)
    parser.add_argument("--table", required=True, type=Path)
    args = parser.parse_args()
    by_file: dict[str, list[dict]] = {}
    for row in csv.DictReader(open(args.table, encoding="utf-8", newline="")):
        if not row["maintainer_words"]:
            raise SystemExit(f"row without maintainer_words: {row}")
        by_file.setdefault(row["file"], []).append(row)
    for name, rows in by_file.items():
        path = args.xml_dir / f"{name}.xml"
        tree = ET.parse(str(path))
        sentences = {s.get("id"): s for s in tree.getroot().iter("S")}
        removed = 0
        for row in rows:
            s = sentences.get(row["sentence_id"])
            if s is None:
                raise SystemExit(f"{name}: no sentence {row['sentence_id']}")
            original = s.find("FORM[@kindOf='original']")
            if original is None or original.text != row["original_form"]:
                raise SystemExit(f"{name} {row['sentence_id']}: original FORM no longer reads {row['original_form']!r}")
            query = ".//FORM[@kindOf='standard'] | .//PHON[@kindOf='standard']"
            if row.get("original_phon_maintainer_words"):
                query += " | .//PHON[@kindOf='original']"
            for el in s.xpath(query):
                # Keep the layout: the whitespace after the removed element now
                # follows the element before it.
                previous = el.getprevious()
                if previous is not None:
                    previous.tail = el.tail
                el.getparent().remove(el)
                removed += 1
        # Same declaration as the other tools write, so only the removed lines change.
        path.write_bytes(b'<?xml version="1.0" ?>\n' + ET.tostring(tree.getroot(), encoding="UTF-8"))
        print(f"blank_standard_units: {name}: {len(rows)} sentences, {removed} elements removed (standard tier; original PHON where the table says so)")


if __name__ == "__main__":
    main()
