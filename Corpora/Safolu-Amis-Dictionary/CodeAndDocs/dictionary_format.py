#!/usr/bin/env python3
"""Put the Safolu headword file into the dictionary format.

Runs after clean_xml and before standardize, on the original tier: the standard
FORM, PHON and S/@standard_root are written afterwards by the shared tools.

  1. applies the record fixes in dictionary_format/record_fixes.tsv;
  2. moves the one-word word-and-gloss records of the sentence file to the
     headword file (dictionary_format/one_word_records.tsv);
  3. merges headwords that differ only by ' or ^ and mean the same
     (dictionary_format/glottal_merges.tsv);
  4. writes each entry's root from the source's stem (original_root, root_id),
     adding a record with no translation for a stem that has no entry;
  5. marks the headword file dictionary="yes".

Every table row names the id and the text it expects; a row that no longer
matches stops the build. A report of what was done is written as CSV.
"""
from __future__ import annotations

import argparse
import collections
import copy
import csv
import hashlib
import json
import sys
from pathlib import Path
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parent
TABLES = BASE / "dictionary_format"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def table(name: str) -> list[dict[str, str]]:
    with (TABLES / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def original(s: ET.Element) -> ET.Element:
    return next(f for f in s.findall("FORM") if f.get("kindOf") == "original" and f.get("ver") != "alt")


def form(s: ET.Element) -> str:
    return original(s).text or ""


def notes_of(element: ET.Element) -> list[str]:
    return [piece.strip() for piece in (element.get("notes") or "").split("|") if piece.strip()]


def set_notes(element: ET.Element, pieces: list[str]) -> None:
    pieces = list(dict.fromkeys(piece for piece in pieces if piece))
    if pieces:
        element.set("notes", " | ".join(pieces))
    elif "notes" in element.attrib:
        del element.attrib["notes"]


def renumber_translations(s: ET.Element) -> None:
    """The first TRANSL of each language is the base; the others are ver="alt"."""
    seen: set[str] = set()
    for t in s.findall("TRANSL"):
        lang = t.get(XML_LANG) or ""
        if lang in seen:
            t.set("ver", "alt")
        else:
            seen.add(lang)
            t.attrib.pop("ver", None)


def add_translation(s: ET.Element, text: str, lang: str = "zho", notes: str | None = None) -> bool:
    """Append a translation unless the entry already has exactly that text."""
    if any((t.text or "") == text and (t.get(XML_LANG) or "") == lang for t in s.findall("TRANSL")):
        return False
    attrib = {XML_LANG: lang}
    if notes:
        attrib["notes"] = notes
    t = ET.Element("TRANSL", attrib)
    t.text = text
    position = max((i for i, child in enumerate(list(s)) if child.tag == "TRANSL"), default=len(list(s)) - 1)
    s.insert(position + 1, t)
    renumber_translations(s)
    return True


#: The shared cleaner turns curly single quotes in a FORM into the straight
#: glottal letter; a stem in the FORM's note is read the same way.
QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'"})


def stem_of(s: ET.Element) -> str | None:
    for piece in notes_of(original(s)):
        if piece.startswith("Stem:"):
            return piece[len("Stem:"):].strip().translate(QUOTES)
    return None


def drop_stem_note(s: ET.Element) -> None:
    f = original(s)
    set_notes(f, [piece for piece in notes_of(f) if not piece.startswith("Stem:")])


def root_record_id(spelling: str) -> str:
    return "HR" + hashlib.sha1(spelling.encode("utf-8")).hexdigest()[:8]


class Build:
    def __init__(self, headwords: Path, examples: Path):
        self.hpath, self.epath = headwords, examples
        self.htree, self.etree = ET.parse(headwords), ET.parse(examples)
        self.hroot, self.eroot = self.htree.getroot(), self.etree.getroot()
        self.h = {s.get("id"): s for s in self.hroot.findall("S")}
        self.e = {s.get("id"): s for s in self.eroot.findall("S")}
        self.report: list[dict[str, str]] = []
        self.counts: collections.Counter = collections.Counter()

    def log(self, action: str, sid: str, text: str = "", detail: str = "") -> None:
        self.counts[action] += 1
        self.report.append({"action": action, "id": sid, "form": text, "detail": detail})

    def fail(self, message: str) -> None:
        raise SystemExit(f"dictionary_format: {message}")

    # ------------------------------------------------------------------ 1
    def record_fixes(self) -> None:
        for row in table("record_fixes.tsv"):
            sid, action, expects, value, note = row["id"], row["action"], row["expects"], row["value"], row["note"]
            if action == "remove_sentence":
                s = self.e.get(sid)
                if s is None or form(s) != expects:
                    self.fail(f"{sid}: expected sentence record {expects!r}")
                self.eroot.remove(s); del self.e[sid]
                self.log("sentence record removed (not Amis text)", sid, expects)
            elif action == "split_sentence":
                s = self.e.get(sid)
                texts = [t.text or "" for t in s.findall("TRANSL")] if s is not None else []
                if texts != [expects]:
                    self.fail(f"{sid}: expected the translation {expects!r}, found {texts!r}")
                pieces = json.loads(value)
                position = list(self.eroot).index(s)
                self.eroot.remove(s); del self.e[sid]
                for k, (word, gloss) in enumerate(pieces, 1):
                    pid = sid if k == 1 else f"{sid}_{k}"
                    new = ET.Element("S", {"id": pid})
                    ET.SubElement(new, "FORM", {"kindOf": "original"}).text = word
                    ET.SubElement(new, "TRANSL", {XML_LANG: "zho"}).text = gloss
                    self.eroot.insert(position + k - 1, new); self.e[pid] = new
                self.log("sentence record split into word-and-gloss pairs", sid, expects, f"{len(pieces)} records")
            elif action == "translation_to_example":
                s, target = self.h.get(sid), self.e.get(value)
                ts = s.findall("TRANSL") if s is not None else []
                if not ts or (ts[-1].text or "") != expects or target is None or target.findall("TRANSL"):
                    self.fail(f"{sid}: expected its last translation to be {expects!r} and {value} to be untranslated")
                s.remove(ts[-1]); renumber_translations(s)
                ET.SubElement(target, "TRANSL", {XML_LANG: "zho"}).text = expects
                self.log("definition moved to its example sentence", sid, form(s), f"{value}: {expects}")
            elif action == "label_to_note":
                s = self.h.get(sid)
                t = next((t for t in s.findall("TRANSL") if (t.text or "") == expects), None) if s is not None else None
                if t is None:
                    self.fail(f"{sid}: expected the translation {expects!r}")
                t.text = value
                set_notes(t, notes_of(t) + [note])
                self.log("label moved from a translation to its note", sid, form(s), f"{expects} -> {value} [{note}]")
            elif action == "remove_label_translation":
                s = self.h.get(sid)
                t = next((t for t in s.findall("TRANSL") if (t.text or "") == expects), None) if s is not None else None
                if t is None:
                    self.fail(f"{sid}: expected the translation {expects!r}")
                s.remove(t); renumber_translations(s)
                for other in s.findall("TRANSL"):
                    set_notes(other, notes_of(other) + [note])
                self.log("translation that is only a label removed; label noted on the others", sid, form(s), expects)
            elif action == "join_form":
                s = self.h.get(sid)
                if s is None or form(s) != expects:
                    self.fail(f"{sid}: expected the form {expects!r}")
                original(s).text = value
                self.log("stray space inside a headword removed", sid, expects, value)
            elif action == "remove_affix":
                s = self.h.get(sid)
                if s is None or form(s) != expects:
                    self.fail(f"{sid}: expected the form {expects!r}")
                self.hroot.remove(s); del self.h[sid]
                self.log("affix entry removed", sid, expects)
            elif action == "reference_to_form_note":
                s = self.h.get(sid)
                t = next((t for t in s.findall("TRANSL") if (t.text or "") == expects), None) if s is not None else None
                if t is None:
                    self.fail(f"{sid}: expected the translation {expects!r}")
                if value:
                    t.text = value
                else:
                    s.remove(t); renumber_translations(s)
                f = original(s)
                set_notes(f, notes_of(f) + [note])
                self.log("reference moved from a translation to the FORM's note", sid, form(s), f"{expects} -> {value or '(removed)'}")
            else:
                self.fail(f"{sid}: unknown action {action!r}")

    # ------------------------------------------------------------------ 2
    def one_word_records(self) -> None:
        for row in table("one_word_records.tsv"):
            sid, action = row["id"], row["action"]
            s = self.e.get(sid)
            if s is None:
                self.fail(f"{sid}: one-word record not found in the sentence file")
            got = " ‖ ".join(t.text or "" for t in s.findall("TRANSL"))
            if form(s) != row["form"] or got != row["translation"]:
                self.fail(f"{sid}: expected {row['form']!r} / {row['translation']!r}, found {form(s)!r} / {got!r}")
            if action == "leave":
                self.log("one-word record left in the sentence file", sid, row["form"])
                continue
            self.eroot.remove(s); del self.e[sid]
            if action == "remove":
                if not all(hid in self.h for hid in row["headword_id"].split(";")):
                    self.fail(f"{sid}: headword {row['headword_id']} not found")
                self.log("one-word record removed (its headword has the meaning)", sid, row["form"], row["headword_id"])
            elif action == "add_translation":
                head = self.h.get(row["headword_id"])
                if head is None:
                    self.fail(f"{sid}: headword {row['headword_id']} not found")
                for t in s.findall("TRANSL"):
                    add_translation(head, t.text or "", t.get(XML_LANG) or "zho")
                self.log("one-word record's meaning added to its headword", sid, row["form"], row["headword_id"])
            elif action == "new_entry":
                entry = ET.Element("S", {"id": sid})
                word = row["form"][:-1] if row["form"].endswith(".") else row["form"]
                ET.SubElement(entry, "FORM", {"kindOf": "original"}).text = word
                for t in s.findall("TRANSL"):
                    entry.append(copy.deepcopy(t))
                renumber_translations(entry)
                entry.tail = "\n    "
                self.hroot.append(entry); self.h[sid] = entry
                self.log("one-word record made an entry", sid, word)
            else:
                self.fail(f"{sid}: unknown action {action!r}")

    # ------------------------------------------------------------------ 3
    def glottal_merges(self) -> None:
        self.merged_into: dict[str, str] = {}
        for row in table("glottal_merges.tsv"):
            keep, gone = self.h.get(row["keep_id"]), self.h.get(row["merged_id"])
            if keep is None or gone is None or form(keep) != row["keep_form"] or form(gone) != row["merged_form"]:
                self.fail(f"{row['keep_id']} / {row['merged_id']}: expected {row['keep_form']!r} / {row['merged_form']!r}")
            alt = ET.Element("FORM", {"kindOf": "original", "ver": "alt"})
            alt.text = form(gone)
            forms = keep.findall("FORM")
            keep.insert(list(keep).index(forms[-1]) + 1, alt)
            for t in gone.findall("TRANSL"):
                if add_translation(keep, t.text or "", t.get(XML_LANG) or "zho", t.get("notes")):
                    self.counts["translations carried over by a merge"] += 1
            f = original(keep)
            set_notes(f, notes_of(f) + [p for p in notes_of(original(gone)) if not p.startswith("Stem:")])
            self.hroot.remove(gone); del self.h[row["merged_id"]]
            self.merged_into[row["merged_id"]] = row["keep_id"]
            self.log("entries differing only by ' or ^ merged", row["merged_id"], row["merged_form"], f"into {row['keep_id']} {row['keep_form']}")

    # ------------------------------------------------------------------ 4
    def roots(self) -> None:
        links = {}
        for row in table("stem_links.tsv"):
            target = self.merged_into.get(row["headword_id"], row["headword_id"])
            head = self.h.get(target)
            spellings = {f.text for f in head.findall("FORM") if f.get("kindOf") == "original"} if head is not None else set()
            if row["headword_form"] not in spellings:
                self.fail(f"stem link {row['stem']!r}: expected {row['headword_id']} to be {row['headword_form']!r}")
            links[row["stem"]] = target
        # the source's own headword entries, by every original spelling (a merged entry answers to both)
        by_form: dict[str, list[str]] = collections.defaultdict(list)
        for sid, s in self.h.items():
            if not sid.startswith("H"):
                continue      # an entry made from a sentence record is never what a stem names
            for f in s.findall("FORM"):
                if f.get("kindOf") == "original" and sid not in by_form[f.text or ""]:
                    by_form[f.text or ""].append(sid)
        root_of: dict[str, tuple[str, str]] = {}
        wanted: dict[str, list[str]] = collections.defaultdict(list)
        for sid, s in list(self.h.items()):
            stem = stem_of(s)
            if stem is None:
                continue
            candidates = by_form.get(stem, [])
            if " " in stem and not candidates and stem not in links:
                self.log("root: stem has a space inside it and matches no headword, no root written", sid, form(s), stem)
                continue
            if len(candidates) == 1:
                root_of[sid] = (stem, candidates[0])
                self.log("root: its own stem" if candidates[0] == sid else "root: stem is a headword", sid, form(s), stem)
            elif len(candidates) > 1:
                if sid in candidates and form(s) == stem:
                    root_of[sid] = (stem, sid)
                    self.log("root: its own stem", sid, form(s), stem)
                else:
                    self.log("root: stem is spelled like several headwords, no root written", sid, form(s), f"{stem}: {', '.join(candidates)}")
            elif stem in links:
                root_of[sid] = (stem, links[stem])
                self.log("root: stem linked to a headword that differs only by ' or ^", sid, form(s), f"{stem} -> {links[stem]}")
            else:
                wanted[stem].append(sid)
        for stem in sorted(wanted):
            rid = root_record_id(stem)
            if rid in self.h:
                self.fail(f"root record id clash for {stem!r}")
            record = ET.Element("S", {"id": rid})
            ET.SubElement(record, "FORM", {"kindOf": "original"}).text = stem
            if stem.startswith("-") or stem.endswith("-"):
                record.set("bound", "yes")
            record.tail = "\n    "
            self.hroot.append(record); self.h[rid] = record
            root_of[rid] = (stem, rid)
            self.log("root-only record added", rid, stem, f"named by {len(wanted[stem])} entries, first {wanted[stem][0]}")
            for sid in wanted[stem]:
                root_of[sid] = (stem, rid)
                self.log("root: stem has no entry, points to a root-only record", sid, form(self.h[sid]), stem)
        named = {rid for sid, (_stem, rid) in root_of.items() if rid != sid}
        for sid, s in self.h.items():
            if sid in root_of:
                stem, rid = root_of[sid]
                s.set("original_root", stem); s.set("root_id", rid)
                drop_stem_note(s)
            elif sid in named:
                s.set("original_root", form(s)); s.set("root_id", sid)
                self.log("its own root (the root of other entries)", sid, form(s))
            else:
                self.counts["no root attributes (no stem, and the stem of no other entry)" if stem_of(s) is None
                            else "no root attributes (stem kept in the note)"] += 1

    # ------------------------------------------------------------------ 5
    def check_definition_less(self) -> None:
        """Two definition-less records spelled alike cannot be told apart, so none may exist."""
        seen: dict[str, str] = {}
        for sid, s in self.h.items():
            if s.find("TRANSL") is None:
                spelling = form(s)
                if spelling in seen:
                    self.fail(f"two definition-less records spelled {spelling!r}: {seen[spelling]} and {sid}")
                seen[spelling] = sid
        self.counts["definition-less records (all spelled differently)"] = len(seen)

    def finish(self, report: Path) -> None:
        self.check_definition_less()
        self.hroot.set("dictionary", "yes")
        ET.indent(self.hroot, space="    "); ET.indent(self.eroot, space="    ")
        self.htree.write(self.hpath, encoding="UTF-8", xml_declaration=True)
        self.etree.write(self.epath, encoding="UTF-8", xml_declaration=True)
        report.parent.mkdir(parents=True, exist_ok=True)
        with report.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, ["action", "id", "form", "detail"], lineterminator="\n")
            writer.writeheader(); writer.writerows(self.report)
        for action, n in sorted(self.counts.items()):
            print(f"{n:7d} {action}")
        print(f"{len(self.h):7d} entries in the headword file; {len(self.e)} records in the sentence file")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--headwords", type=Path, required=True)
    parser.add_argument("--examples", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    build = Build(args.headwords, args.examples)
    build.record_fixes()
    build.one_word_records()
    build.glottal_merges()
    build.roots()
    build.finish(args.report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
