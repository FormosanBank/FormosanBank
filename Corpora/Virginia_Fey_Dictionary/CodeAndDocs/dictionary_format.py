#!/usr/bin/env python3
"""Put the headword file into the dictionary format and apply the record decisions.

Runs on the original tier, after `generate_headwords.py` and before `clean_xml.py`.
It marks `Amis_headwords.xml` as a dictionary (`dictionary="yes"` on `TEXT`) and applies
the rows of `dictionary_format.tsv`. The source names no roots, so no entry gets root
attributes. Every row names an S id and the text it expects to find; a row that does
not match stops the build.

Columns of the table: id, action, lang, expects, new_text, note.

  move_to_sentences   the entry (expects = its FORM) moves to the sentence file, same id
  remove_sentence     the sentence record (expects = its FORM) is removed
  sentence_to_entry   the sentence record (expects = its FORM) becomes an entry, same id
  remove_affix        the entry (expects = its FORM) is removed: affixes get no entry
  remove_entry        the entry (expects = its FORM) is removed: it has no translation
  remove_translation  the TRANSL of that language whose text is `expects` is removed
  move_to_note        that TRANSL becomes `new_text` (removed if empty); `note` is added
                      to the FORM's notes
  reword_translation  that TRANSL becomes `new_text`; nothing goes to the notes
  retag_translation   that TRANSL (lang = the language it is tagged now) is tagged `new_text`
  add_translation     a TRANSL of that language with the text `new_text` is added
                      (expects = the entry's FORM)
  example_to_sentence the two TRANSLs `expects` (Amis sentence ‖ its translation) leave the
                      entry and become the sentence record with id `new_text`
  repair_see_also     the FORM's notes (expects = the whole notes text) become `new_text`
"""
from __future__ import annotations

import argparse
import collections
import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

XML_NS = "http://www.w3.org/XML/1998/namespace"
LANG = f"{{{XML_NS}}}lang"
ET.register_namespace("xml", XML_NS)
ACTIONS = {"move_to_sentences", "remove_sentence", "sentence_to_entry", "remove_affix", "remove_translation",
           "move_to_note", "retag_translation", "remove_entry", "reword_translation", "add_translation", "example_to_sentence", "repair_see_also"}


def original_form(s: ET.Element) -> ET.Element:
    return next(f for f in s.findall("FORM") if f.get("kindOf") == "original")


def fail(row: dict, why: str) -> None:
    raise SystemExit(f"dictionary_format.tsv: {row['id']} {row['action']}: {why}")


def find_transl(s: ET.Element, row: dict) -> ET.Element:
    hits = [t for t in s.findall("TRANSL") if t.get(LANG) == row["lang"] and (t.text or "") == row["expects"]]
    if len(hits) != 1:
        fail(row, f"expected exactly one {row['lang']} TRANSL {row['expects']!r}, found {len(hits)}")
    return hits[0]


def add_note(s: ET.Element, note: str) -> None:
    form = original_form(s)
    notes = [n for n in (form.get("notes") or "").split(" | ") if n]
    if note not in notes:
        notes.append(note)
    form.set("notes", " | ".join(notes))


def renumber(s: ET.Element) -> None:
    """Within each language the first TRANSL is the main one, the others ver="alt"; languages stay grouped."""
    transl = s.findall("TRANSL")
    order = list(dict.fromkeys(t.get(LANG) for t in transl))
    for t in transl:
        s.remove(t)
    for lang in order:
        for i, t in enumerate(x for x in transl if x.get(LANG) == lang):
            if i:
                t.set("ver", "alt")
            else:
                t.attrib.pop("ver", None)
            s.append(t)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--headwords", type=Path, required=True)
    ap.add_argument("--sentences", type=Path, required=True)
    ap.add_argument("--table", type=Path, default=Path(__file__).with_name("dictionary_format.tsv"))
    a = ap.parse_args()

    head_tree, sent_tree = ET.parse(a.headwords), ET.parse(a.sentences)
    head, sent = head_tree.getroot(), sent_tree.getroot()
    where = {s.get("id"): (root, s) for root in (head, sent) for s in root.findall("S")}
    with a.table.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    done: collections.Counter = collections.Counter()
    touched: dict[str, ET.Element] = {}

    for row in rows:
        action = row["action"]
        if action not in ACTIONS:
            fail(row, "unknown action")
        if row["id"] not in where:
            fail(row, "no such S")
        root, s = where[row["id"]]
        if action in ("move_to_sentences", "remove_affix", "remove_entry", "add_translation") and root is not head:
            fail(row, "is not in the headword file")
        if action in ("remove_sentence", "sentence_to_entry") and root is not sent:
            fail(row, "is not in the sentence file")
        if action in ("move_to_sentences", "remove_sentence", "sentence_to_entry", "remove_affix", "remove_entry", "add_translation"):
            if (original_form(s).text or "") != row["expects"]:
                fail(row, f"FORM is {original_form(s).text!r}, expected {row['expects']!r}")
        if action in ("move_to_sentences", "sentence_to_entry"):
            target = sent if action == "move_to_sentences" else head
            root.remove(s)
            target.append(s)
            where[row["id"]] = (target, s)
        elif action in ("remove_sentence", "remove_affix", "remove_entry"):
            if action == "remove_entry" and s.findall("TRANSL"):
                fail(row, "still has a translation")
            root.remove(s)
            del where[row["id"]]
            touched.pop(row["id"], None)
        elif action == "reword_translation":
            if not row["new_text"]:
                fail(row, "needs the new text")
            find_transl(s, row).text = row["new_text"]
        elif action == "remove_translation":
            s.remove(find_transl(s, row))
            touched[row["id"]] = s
        elif action == "move_to_note":
            t = find_transl(s, row)
            if row["new_text"]:
                t.text = row["new_text"]
            else:
                s.remove(t)
            if not row["note"]:
                fail(row, "needs a note")
            add_note(s, row["note"])
            touched[row["id"]] = s
        elif action == "retag_translation":
            find_transl(s, row).set(LANG, row["new_text"])
            touched[row["id"]] = s
        elif action == "add_translation":
            ET.SubElement(s, "TRANSL", {LANG: row["lang"]}).text = row["new_text"]
            touched[row["id"]] = s
        elif action == "example_to_sentence":
            amis, _, meaning = row["expects"].partition(" ‖ ")
            pieces = [t for t in s.findall("TRANSL") if (t.text or "") in (amis, meaning)]
            if sorted(t.text for t in pieces) != sorted([amis, meaning]) or row["new_text"] in where:
                fail(row, "the two translations were not found, or the new id is taken")
            for t in pieces:
                s.remove(t)
            new = ET.SubElement(sent, "S", {"id": row["new_text"]})
            ET.SubElement(new, "FORM", {"kindOf": "original"}).text = amis
            ET.SubElement(new, "TRANSL", {LANG: row["lang"]}).text = meaning
            where[row["new_text"]] = (sent, new)
            touched[row["id"]] = s
        elif action == "repair_see_also":
            form = original_form(s)
            if (form.get("notes") or "") != row["expects"]:
                fail(row, f"FORM notes are {form.get('notes')!r}, expected {row['expects']!r}")
            form.set("notes", row["new_text"])
        done[action] += 1

    for s in touched.values():
        renumber(s)
    head.set("dictionary", "yes")
    for s in head.findall("S"):
        form = original_form(s).text or ""
        if form.startswith("-") or form.endswith("-") or (form.startswith("<") and form.endswith(">")):
            raise SystemExit(f"{s.get('id')} {form!r}: an entry written as an affix needs a row in the table")
    for tree, path in ((head_tree, a.headwords), (sent_tree, a.sentences)):
        ET.indent(tree.getroot(), space="    ")
        tree.write(path, encoding="UTF-8", xml_declaration=True)
    empty = sum(1 for s in head.findall("S") if not s.findall("TRANSL"))
    print("Dictionary format: " + ", ".join(f"{k} {v}" for k, v in sorted(done.items()))
          + f"; entries {len(head.findall('S'))} ({empty} with no translation), sentences {len(sent.findall('S'))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
