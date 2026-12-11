#!/usr/bin/env python3
"""Put the Glosbe entry files into the FormosanBank dictionary format.

Marks the four entry files as dictionaries (TEXT/@dictionary="yes") and applies
the record decisions in dictionary_format.csv. Every row names the S id, the
original FORM and the translation it expects; a row whose record no longer
matches stops the build. An entry whose form begins or ends with a hyphen must
have a row (removed as an affix, or tagged bound="yes"). Glosbe names no roots, so no root attributes are
written. Runs before standardization, so moved records get their standard and
PHON tiers from the shared tools like every other record.
"""

import csv
import sys
from pathlib import Path

from lxml import etree

HERE = Path(__file__).resolve().parent
XML = HERE.parent / "XML"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
ENTRY_FILES = ["Amis/Glosbe_ami_eng_lexical.xml", "Atayal/Glosbe_tay_eng_lexical.xml",
               "Saisiyat/Glosbe_xsy_eng_lexical.xml", "Truku/Glosbe_trv_eng_lexical.xml"]
ACTIONS = {"withdraw", "remove_affix", "drop_translation", "move_to_sentences", "fold_into_entry", "bound"}


def rows():
    with (HERE / "dictionary_format.csv").open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _text(element):
    return " ".join("".join(element.itertext()).split())


def _matching(sentence, row):
    """The TRANSL the row names, after checking the record is the one it expects."""
    form = sentence.find("FORM[@kindOf='original']")
    if _text(form) != row["form"]:
        raise ValueError(f"{row['id']}: FORM is {_text(form)!r}, the table expects {row['form']!r}")
    found = [t for t in sentence.findall("TRANSL") if _text(t) == row["translation"]]
    if len(found) != 1:
        raise ValueError(f"{row['id']}: expected one translation {row['translation']!r}, found {len(found)}")
    return found[0]


def main():
    trees = {path: etree.parse(str(path), etree.XMLParser(remove_blank_text=True))
             for path in sorted(XML.rglob("*.xml"))}
    where = {s.get("id"): (path, s) for path, tree in trees.items() for s in tree.getroot().findall("S")}
    counts = dict.fromkeys(sorted(ACTIONS), 0)
    for row in rows():
        if row["action"] not in ACTIONS:
            raise ValueError(f"{row['id']}: unknown action {row['action']!r}")
        if row["id"] not in where:
            raise ValueError(f"{row['id']}: not in the build")
        path, sentence = where[row["id"]]
        transl = _matching(sentence, row)
        in_entry_file = str(path.relative_to(XML)) in ENTRY_FILES
        if row["action"] in ("withdraw", "remove_affix"):
            if not in_entry_file:
                raise ValueError(f"{row['id']}: not in an entry file")
            sentence.getparent().remove(sentence)
        elif row["action"] == "bound":
            if not in_entry_file:
                raise ValueError(f"{row['id']}: not in an entry file")
            sentence.set("bound", "yes")
        elif row["action"] == "drop_translation":
            if len(sentence.findall("TRANSL")) < 2:
                raise ValueError(f"{row['id']}: no translation would be left")
            sentence.remove(transl)
            sentence.find("TRANSL").attrib.pop("ver", None)  # the next translation becomes the main one
        elif row["action"] == "move_to_sentences":
            if not in_entry_file:
                raise ValueError(f"{row['id']}: not in an entry file")
            target = trees[XML / row["detail"]].getroot()
            sentence.getparent().remove(sentence)
            target.append(sentence)
        elif row["action"] == "fold_into_entry":
            entry_id, entry_form, added = row["detail"].split("|")
            entry_path, entry = where[entry_id]
            if str(entry_path.relative_to(XML)) not in ENTRY_FILES or in_entry_file:
                raise ValueError(f"{row['id']}: expected a sentence record folded into an entry")
            if _text(entry.find("FORM[@kindOf='original']")) != entry_form:
                raise ValueError(f"{entry_id}: FORM is not {entry_form!r}")
            if added.casefold() != _text(transl).casefold():
                raise ValueError(f"{row['id']}: {added!r} is not the record's translation")
            if all(_text(t) != added for t in entry.findall("TRANSL")):
                new = etree.Element("TRANSL", attrib={XML_LANG: transl.get(XML_LANG), "ver": "alt"})
                new.text = added
                entry.findall("TRANSL")[-1].addnext(new)
            sentence.getparent().remove(sentence)
        counts[row["action"]] += 1
    for relative in ENTRY_FILES:
        root = trees[XML / relative].getroot()
        root.set("dictionary", "yes")
        for sentence in root.findall("S"):
            for name in ("original_root", "standard_root", "root_id"):
                if name in sentence.attrib:
                    raise ValueError(f"{sentence.get('id')}: Glosbe names no roots, but {name} is set")
            form = _text(sentence.find("FORM[@kindOf='original']"))
            marked = form.startswith("-") or form.endswith("-") or (form.startswith("<") and form.endswith(">"))
            if marked and sentence.get("bound") != "yes":
                raise ValueError(f"{sentence.get('id')}: {form!r} has affix markup and no row in dictionary_format.csv")
    for path, tree in trees.items():
        tree.write(str(path), encoding="utf-8", xml_declaration=True, pretty_print=True)
    print("Dictionary format: " + ", ".join(f"{k} {v}" for k, v in counts.items())
          + f"; dictionary=\"yes\" on {len(ENTRY_FILES)} entry files")


if __name__ == "__main__":
    sys.exit(main())
