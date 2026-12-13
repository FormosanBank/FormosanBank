#!/usr/bin/env python3
"""Put the headword files into the dictionary format (POL-065, POL-066).

Runs on the original tier, after the source-side splits and before clean_xml:
the standard FORM, PHON and S/@standard_root are written afterwards by the
shared tools. For each `XML/<Language>/<Language>_dictionary.xml` it

  1. undoes the Yami entries made from a bracketed companion word
     (`nginom (ji)`): the companion's record goes, and the word's record is
     folded into the plain entry of the same spelling, where there is one, as
     one more translation noted "with ji";
  2. removes the entries listed in `dictionary_format/affix_removals.tsv`;
  3. merges the entries listed in `dictionary_format/glottal_merges.tsv`
     (spellings that differ only by a glottal stop, meanings very close) and
     `dictionary_format/same_spelled_merges.tsv`;
  4. writes the source's focus label of a definition as `voice` on the
     original FORM, splitting an entry whose definitions carry different
     labels into one record per label;
  5. writes each entry's root from the source's `derivativeRoot`
     (`original_root`, `root_id`), adding a record with no translation for a
     root that has no entry; an entry the source gives no root to is its own
     root when other entries name it as theirs, and has no root otherwise;
  6. applies the record decisions in `dictionary_format/record_edits.tsv`
     (translations removed, corrected or moved to the FORM's note, headwords
     freed of an editor's comment, records that leave the sentence file);
  7. tags an entry written with a hyphen at an edge, or wholly in angle
     brackets, `bound="yes"`, and marks the file `dictionary="yes"`.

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
import re
import sys
from pathlib import Path
import xml.etree.ElementTree as ET

from ilrdf_source import LANGUAGES, normalize_source_form, normalize_source_text, verify_and_load_snapshot

BASE = Path(__file__).resolve().parent
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
TABLES = BASE / "dictionary_format"
SOURCE_DATA = BASE / "source_data"

#: Orthographies in which a capital letter is a different letter: these are
#: never folded when a root is matched to an entry.
PHONEMIC_CAPITALS = {"Kavalan": "R", "Saisiyat": "S"}
YAMI_BRACKET = re.compile(r"^source: (\S+) \(([^()]+)\)$")
SPLIT_SUFFIX = re.compile(r"-opt\d*$")
FOCUS_SUFFIX = re.compile(r"-f\d+$")


def fold_quote(text: str) -> str:
    return (text or "").replace("ʼ", "'").replace("’", "'").replace("‘", "'")


def table(name: str) -> list[dict[str, str]]:
    with (TABLES / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def base_form(s: ET.Element) -> ET.Element:
    return next(f for f in s.findall("FORM") if f.get("kindOf") == "original" and f.get("ver") is None)


def forms_of(s: ET.Element) -> list[str]:
    return [fold_quote(f.text or "") for f in s.findall("FORM") if f.get("kindOf") == "original"]


def strip_markup(text: str) -> str:
    text = text.strip()
    if text.startswith("<") and text.endswith(">"):
        text = text[1:-1]
    return text.strip("-")


def fold_case(text: str, language: str) -> str:
    keep = PHONEMIC_CAPITALS.get(language, "")
    return "".join(c if c in keep else c.lower() for c in text)


def match_key(text: str, language: str) -> str:
    return fold_case(strip_markup(fold_quote(text)), language)


def is_phrase(text: str) -> bool:
    """A root of several words (a set phrase): never a root."""
    return " " in (text or "").strip()


def source_roots(raw: str) -> list[str]:
    """The roots a derivativeRoot value names: comma list, `X(Y)` is two roots, a final number is dropped."""
    roots: list[str] = []
    for piece in fold_quote(raw or "").split(","):
        piece = re.sub(r"\s+", " ", piece).strip()
        if not piece:
            continue
        bracket = re.fullmatch(r"([^()（）]+)[(（]([^()（）]+)[)）]", piece)
        for one in ([bracket.group(1), bracket.group(2)] if bracket else [piece]):
            one = re.sub(r"\d+$", "", one.strip()).strip()
            # As on a FORM: no space between the word and a hyphen at its edge.
            one = re.sub(r"^-\s+", "-", re.sub(r"\s+-$", "-", one))
            if one and one not in roots:
                roots.append(one)
    return roots


def focus_label(item: dict) -> str:
    names = []
    for value in item.get("focus") or []:
        name = (value.get("name") if isinstance(value, dict) else str(value) or "").strip()
        if name and name not in names:
            names.append(name)
    return ".".join(names)


class Language:
    def __init__(self, language: str, xml_dir: Path, manifest: dict, report: list[dict]):
        self.language = language
        self.path = xml_dir / language / f"{language}_dictionary.xml"
        self.tree = ET.parse(self.path)
        self.root = self.tree.getroot()
        self.report = report
        self.counts: collections.Counter[str] = collections.Counter()
        snapshot = verify_and_load_snapshot(language, SOURCE_DATA / "snapshots", manifest)
        self.words = {}
        by_name = collections.defaultdict(list)
        for response in snapshot.get("responses", []):
            for word in (response.get("words") or []) if isinstance(response, dict) else []:
                if isinstance(word, dict) and word.get("id") and word["id"] not in self.words:
                    self.words[word["id"]] = word
                    by_name[normalize_source_form(word.get("name"))].append(word)
        self.by_name = by_name
        self.removed_affixes: set[str] = set()
        self.removed_sentence_audio: dict[str, list[dict]] = {}
        self.sentences_changed = False
        self.annotate()

    # -- helpers -----------------------------------------------------------
    def note(self, action: str, s: ET.Element | None, detail: str = "", identifier: str = "") -> None:
        self.counts[action] += 1
        self.report.append({"language": self.language, "action": action,
                            "id": identifier or (s.get("id") if s is not None else ""),
                            "form": fold_quote(base_form(s).text or "") if s is not None else "", "detail": detail})

    def by_id(self) -> dict[str, ET.Element]:
        return {s.get("id"): s for s in self.root.findall("S")}

    def source_words(self, s: ET.Element) -> list[dict]:
        guid = SPLIT_SUFFIX.sub("", s.get("id").split("_d", 1)[1])
        word = self.words.get(guid)
        if word is None:
            return []
        same = self.by_name.get(normalize_source_form(word.get("name")), [])
        return [word] + [w for w in same if w is not word]

    def annotate(self) -> None:
        """Carry the source's roots, usage count and focus labels on each record while it is reshaped."""
        for s in self.root.findall("S"):
            words = self.source_words(s)
            roots: list[str] = []
            labels: dict[str, str] = {}
            if not SPLIT_SUFFIX.search(s.get("id")) and any(
                    re.search(r"\d\s*(?:,|$)", fold_quote(w.get("derivativeRoot") or "")) for w in words):
                self.counts["root: a final number removed from the source's root"] += 1
            for word in words:
                for root in source_roots(word.get("derivativeRoot") or ""):
                    if root not in roots:
                        roots.append(root)
                for item in word.get("explanationItems") or []:
                    if isinstance(item, dict):
                        labels.setdefault(normalize_source_text(item.get("chineseExplanation")), focus_label(item))
            if SPLIT_SUFFIX.search(s.get("id")):
                # One word split off a headword that held two: the source's root belongs to the
                # whole headword, so it is this word's root only when it is part of the word.
                own = fold_quote(base_form(s).text or "")
                roots = [r for r in roots if strip_markup(r) and strip_markup(r) in own]
                s.set("_split", "yes")
            s.set("_roots", json.dumps(roots, ensure_ascii=False))
            frequency = words[0].get("frequency") if words else 0
            s.set("_freq", str(frequency if isinstance(frequency, (int, float)) else 0))
            for transl in s.findall("TRANSL"):
                transl.set("_focus", labels.get(normalize_source_text(transl.text), ""))

    def add_translations(self, target: ET.Element, source: ET.Element, extra_note: str = "") -> None:
        """Append `source`'s translations to `target`; a translation `target` already has is not repeated."""
        for transl in source.findall("TRANSL"):
            new = copy.deepcopy(transl)
            if extra_note:
                new.set("notes", "; ".join(x for x in (new.get("notes"), extra_note) if x))
            same = [t for t in target.findall("TRANSL") if t.text == new.text
                    and (not extra_note or t.get("notes") == new.get("notes"))]
            if same:
                if new.get("notes") and not same[0].get("notes"):
                    same[0].set("notes", new.get("notes"))
                continue
            if target.findall("TRANSL"):
                new.set("ver", "alt")
            else:
                new.attrib.pop("ver", None)
            target.append(new)

    # -- 1. Yami -----------------------------------------------------------
    def yami(self) -> None:
        if self.language != "Yami":
            return
        plain: dict[str, ET.Element] = {}
        bracketed: list[tuple[ET.Element, str]] = []
        for s in list(self.root.findall("S")):
            form = base_form(s)
            m = YAMI_BRACKET.match(fold_quote(form.get("notes") or ""))
            if not m:
                plain.setdefault(fold_quote(form.text or ""), s)
                continue
            word, companion = m.group(1), m.group(2)
            text = fold_quote(form.text or "")
            if SPLIT_SUFFIX.search(s.get("id")) and text == companion:
                self.note("yami: companion-word record removed", s, form.get("notes"))
                self.root.remove(s)
            elif text == word:
                form.set("notes", f"with {companion}")
                bracketed.append((s, companion))
            else:
                raise SystemExit(f"Yami: {s.get('id')} does not fit its note {form.get('notes')!r}")
        for s, companion in bracketed:
            target = plain.get(fold_quote(base_form(s).text or ""))
            if target is None:
                self.note("yami: bracketed word kept as its own entry (no plain entry)", s, f"with {companion}")
                continue
            self.add_translations(target, s, f"with {companion}")
            roots = json.loads(target.get("_roots"))
            roots += [r for r in json.loads(s.get("_roots")) if r not in roots]
            target.set("_roots", json.dumps(roots, ensure_ascii=False))
            self.note("yami: folded into the plain entry", s, f"into {target.get('id')}; with {companion}")
            self.root.remove(s)

    # -- 2. affixes --------------------------------------------------------
    def affixes(self) -> None:
        index = self.by_id()
        for row in table("affix_removals.tsv"):
            if row["language"] != self.language:
                continue
            s = index.get(row["id"])
            if s is None or fold_quote(base_form(s).text or "") != fold_quote(row["form"]):
                raise SystemExit(f"affix_removals.tsv: {row['id']} is not {row['form']!r} in the build")
            self.removed_affixes.add(match_key(row["form"], self.language))
            self.note("affix removed", s, row["basis"])
            self.root.remove(s)
        # An affix that other entries name as their root keeps its entry, as a bound form.
        for row in table("affixes_kept_as_roots.tsv"):
            if row["language"] != self.language:
                continue
            s = index.get(row["id"])
            if s is None or fold_quote(base_form(s).text or "") != fold_quote(row["form"]):
                raise SystemExit(f"affixes_kept_as_roots.tsv: {row['id']} is not {row['form']!r} in the build")
            s.set("bound", "yes")
            s.set("_own_root", "yes")
            self.note("affix kept as a bound form (entries name it as their root)", s, row["named_as_root"])

    # -- 3. merges ---------------------------------------------------------
    def merges(self) -> None:
        index = self.by_id()
        parent: dict[str, str] = {}

        def find(x: str) -> str:
            parent.setdefault(x, x)
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        why: dict[str, str] = {}
        for name, column, label in (("glottal_merges.tsv", "forms", "glottal-stop spellings"),
                                    ("same_spelled_merges.tsv", "form", "same spelling")):
            for row in table(name):
                if row["language"] != self.language:
                    continue
                ids = row["ids"].split()
                expected = [fold_quote(x) for x in row[column].split(" / ")] if column == "forms" else [fold_quote(row[column])] * len(ids)
                present = []
                for identifier, form in zip(ids, expected):
                    s = index.get(identifier)
                    if s is None:
                        self.note("merge: listed record is not in the build (already removed or folded)", None, f"{name}: {form}", identifier)
                        continue
                    if fold_quote(base_form(s).text or "") != form:
                        raise SystemExit(f"{name}: {identifier} is not {form!r} in the build")
                    present.append(identifier)
                for identifier in present[1:]:
                    parent[find(identifier)] = find(present[0])
                    why[identifier] = why[present[0]] = label
        groups = collections.defaultdict(list)
        order = {s.get("id"): n for n, s in enumerate(self.root.findall("S"))}
        for identifier in parent:
            groups[find(identifier)].append(identifier)
        for members in groups.values():
            if len(members) < 2:
                continue
            members.sort(key=lambda i: (-float(index[i].get("_freq")), order[i]))
            main = index[members[0]]
            for identifier in members[1:]:
                other = index[identifier]
                have = forms_of(main)
                position = list(main).index([f for f in main.findall("FORM")][-1]) + 1
                for text in forms_of(other):
                    if text not in have:
                        alt = ET.Element("FORM", {"kindOf": "original", "ver": "alt"})
                        alt.text = text
                        main.insert(position, alt)
                        position += 1
                        have.append(text)
                if base_form(other).get("notes") and not base_form(main).get("notes"):
                    base_form(main).set("notes", base_form(other).get("notes"))
                self.add_translations(main, other)
                roots = json.loads(main.get("_roots"))
                roots += [r for r in json.loads(other.get("_roots")) if r not in roots]
                main.set("_roots", json.dumps(roots, ensure_ascii=False))
                self.note(f"merged ({why.get(identifier, '')})", other, f"into {main.get('id')} {fold_quote(base_form(main).text or '')}")
                self.root.remove(other)

    # -- 4. voice ----------------------------------------------------------
    def voice(self) -> None:
        for s in list(self.root.findall("S")):
            labels = []
            for transl in s.findall("TRANSL"):
                if transl.get("_focus") not in labels:
                    labels.append(transl.get("_focus"))
            named = [x for x in labels if x]
            if not named:
                continue
            form = base_form(s)
            if len((form.text or "").split()) != 1:
                self.note("voice: multi-word entry, focus label not written", s, " | ".join(named))
                continue
            if len(named) == 1:
                form.set("voice", named[0])
                self.counts["voice: written on the entry"] += 1
                if "." in named[0]:
                    self.counts["voice: two labels on one definition"] += 1
                continue
            position = list(self.root).index(s)
            whole = copy.deepcopy(s)
            for number, label in enumerate(labels, 1):
                if number == 1:
                    record = s
                else:
                    record = copy.deepcopy(whole)
                    record.set("id", f"{s.get('id')}-f{number}")
                    position += 1
                    self.root.insert(position, record)
                wanted = label
                for transl in list(record.findall("TRANSL")):
                    if transl.get("_focus") != wanted:
                        record.remove(transl)
                first = record.find("TRANSL")
                if first is not None:
                    first.attrib.pop("ver", None)
                if label:
                    base_form(record).set("voice", label)
                else:
                    base_form(record).attrib.pop("voice", None)
                if number > 1:
                    self.note("voice: record split off for a different focus label", record, label or "(no label)")
            self.counts["voice: entries split by focus label"] += 1

    # -- 5. roots ----------------------------------------------------------
    def roots(self) -> None:
        overrides = {fold_quote(r["form"]): [fold_quote(r["root"])] for r in table("root_overrides.tsv")
                     if r["language"] == self.language}
        # A root the source names that is another word for the same thing, not the word's root (root_removals.tsv).
        not_roots = collections.defaultdict(set)
        for r in table("root_removals.tsv"):
            if r["language"] == self.language:
                not_roots[fold_quote(r["form"])].add(fold_quote(r["root"]))
        self.unused_removals = {(f, r) for f, rs in not_roots.items() for r in rs}
        # Two roots with no entry of their own that differ only by a glottal-stop letter and were read as one root
        # (glottal_root_only_links.tsv): entries naming `root` point at the record of `kept_root`.
        same_root = {fold_quote(r["root"]): fold_quote(r["kept_root"]) for r in table("glottal_root_only_links.tsv")
                     if r["language"] == self.language}
        self.unused_same_root = set(same_root)
        exact = collections.defaultdict(list)
        folded = collections.defaultdict(list)
        # A root that differs from an entry by a glottal-stop letter (' or ^) is that entry's
        # only where the pair is listed in glottal_root_links.tsv; nothing is matched by shape.
        index = self.by_id()
        linked: dict[str, ET.Element] = {}
        for row in table("glottal_root_links.tsv"):
            if row["language"] != self.language:
                continue
            target = index.get(row["entry_id"])
            if target is None or fold_quote(base_form(target).text or "") != fold_quote(row["entry_form"]):
                raise SystemExit(f"glottal_root_links.tsv: {row['entry_id']} is not {row['entry_form']!r} in the build")
            meaning = " ¦ ".join(t.text or "" for t in target.findall("TRANSL"))
            if meaning != row["entry_translation"]:
                raise SystemExit(f"glottal_root_links.tsv: {row['entry_form']!r} no longer means {row['entry_translation']!r} "
                                 f"(now {meaning!r})")
            linked[fold_quote(row["root"])] = target
        self.unused_links = set(linked)

        def register(s: ET.Element) -> None:
            # The entry's own spelling comes first; an alternate spelling answers only when no entry is spelled so.
            for rank, text in enumerate(forms_of(s)):
                for table_, key in ((exact, text), (folded, match_key(text, self.language))):
                    if all(e is not s for _, e in table_[key]):
                        table_[key].append((min(rank, 1), s))

        def lookup(index, key) -> list[ET.Element]:
            found = index.get(key, [])
            best = min((rank for rank, _ in found), default=0)
            return [e for rank, e in found if rank == best]

        entries = list(self.root.findall("S"))
        for s in entries:
            register(s)
        created: dict[str, ET.Element] = {}
        for s in entries:
            own = forms_of(s)
            roots = overrides.get(own[0]) or json.loads(s.get("_roots"))
            if s.get("_own_root"):
                roots = []
            if own[0] in overrides:
                self.counts["root: taken from root_overrides.tsv"] += 1
            targets: list[tuple[str, ET.Element]] = []
            unresolved = ""
            # A multi-word phrase is never a root: such a root is not written.
            phrases = [r for r in roots if is_phrase(r)]
            for root in phrases:
                self.note("root: a multi-word phrase, never a root; not written", s, root)
            roots = [r for r in roots if not is_phrase(r)]
            for root in [r for r in roots if r in not_roots.get(own[0], ())]:
                self.note("root: another word for the same thing, not a root; not written (root_removals.tsv)", s, root)
                self.unused_removals.discard((own[0], root))
            roots = [r for r in roots if r not in not_roots.get(own[0], ())]
            for root in roots:
                if match_key(root, self.language) in self.removed_affixes and not lookup(exact, root):
                    self.note("root: names a removed affix, not written", s, root)
                    continue
                if root in own:
                    targets.append((root, s))
                    continue
                for kind, candidates in (("exact", lookup(exact, root)),
                                         ("ignoring capitals and segmentation marks", lookup(folded, match_key(root, self.language))),
                                         ("differing by ' or ^, listed in glottal_root_links.tsv",
                                          [linked[root]] if root in linked else [])):
                    if not candidates:
                        continue
                    if kind.startswith("differing"):
                        self.unused_links.discard(root)
                        if s in candidates:
                            self.note(f"root matched {kind}", s, f"{root} -> {own[0]}")
                    if s in candidates:
                        targets.append((root, s))
                    elif len(candidates) == 1:
                        targets.append((root, candidates[0]))
                        self.counts[f"root: matched an entry ({kind})"] += 1
                        if kind != "exact":
                            self.note(f"root matched {kind}", s, f"{root} -> {forms_of(candidates[0])[0]}")
                    elif len({FOCUS_SUFFIX.sub("", e.get("id")) for e in candidates}) == 1:
                        # One source entry, split into a record per focus label: the root is all of them.
                        targets.extend((forms_of(e)[0] if kind != "exact" else root, e) for e in candidates)
                        self.note("root: an entry split by focus label; all its records named", s,
                                  f"{root}: {len(candidates)} records")
                    else:
                        unresolved = f"{root}: {len(candidates)} entries ({kind})"
                    break
                else:
                    kept = same_root.get(root, root)
                    if kept != root:
                        self.unused_same_root.discard(root)
                        if lookup(exact, kept) and kept not in created:
                            raise SystemExit(f"glottal_root_only_links.tsv: {kept!r} is an entry, not a root-only record")
                        self.note("root matched differing by ' or ^, listed in glottal_root_only_links.tsv", s, f"{root} -> {kept}")
                    record = created.get(kept)
                    if record is None:
                        digest = hashlib.sha1(f"{self.language}\t{kept}".encode("utf-8")).hexdigest()[:16]
                        record = ET.Element("S", {"id": f"{self.language}_droot-{digest}", "_roots": "[]"})
                        ET.SubElement(record, "FORM", {"kindOf": "original"}).text = kept
                        self.root.append(record)
                        created[kept] = record
                        register(record)
                        kind = "written with a hyphen" if kept != strip_markup(kept) else "ordinary spelling"
                        self.note(f"root-only record added ({kind})", record, f"first named by {own[0]}")
                    if any(t is record for _, t in targets):
                        continue            # the entry names both spellings of the one root
                    targets.append((root, record))
                    self.counts["root: points to a root-only record"] += 1
                if unresolved:
                    break
            if unresolved:
                self.note("root: spelled like several entries, no root written", s, unresolved)
                continue
            if not targets and s.get("_split"):
                self.note("root: split-off word, the headword's root is not part of it; no root written", s, " ".join(roots))
                continue
            if not targets and phrases:
                continue
            if not targets:
                if is_phrase(own[0]):
                    continue
                targets = [(own[0], s)]
                self.counts["root: none in the source (own root)"] += 1
            elif len(targets) > 1:
                self.counts["root: several roots"] += 1
            s.set("original_root", ",".join(r for r, _ in targets))
            s.set("root_id", ",".join(t.get("id") for _, t in targets))
        for record in created.values():
            text = forms_of(record)[0]
            record.set("original_root", text)
            record.set("root_id", record.get("id"))
        if self.unused_same_root:
            raise SystemExit(f"glottal_root_only_links.tsv: no {self.language} entry names {sorted(self.unused_same_root)}")
        if self.unused_removals:
            raise SystemExit(f"root_removals.tsv: no {self.language} entry names {sorted(self.unused_removals)}")
        if self.unused_links:
            raise SystemExit(f"glottal_root_links.tsv: no {self.language} entry names the root(s) {sorted(self.unused_links)}")

    # -- 6. record decisions ------------------------------------------------
    @staticmethod
    def first_is_main(s: ET.Element) -> None:
        seen = set()
        for transl in s.findall("TRANSL"):
            lang = transl.get(XML_LANG)
            if lang not in seen:
                transl.attrib.pop("ver", None)
                seen.add(lang)

    @staticmethod
    def add_note(form: ET.Element, text: str) -> None:
        if text and text not in (form.get("notes") or "").split(" | "):
            form.set("notes", " | ".join(x for x in (form.get("notes"), text) if x))

    def record_edits(self) -> None:
        rows = [r for r in table("record_edits.tsv") if r["language"] == self.language]
        self.sentence_path = self.path.with_name(f"{self.language}.xml")
        self.sentences_changed = False
        if not rows:
            return
        index = self.by_id()
        self.sentences = ET.parse(self.sentence_path)
        sentence_root = self.sentences.getroot()
        sentence_index = {s.get("id"): s for s in sentence_root.findall("S")}
        for row in rows:
            pool, parent = (index, self.root) if row["file"] == "dictionary" else (sentence_index, sentence_root)
            s = pool.get(row["id"])
            if s is None or fold_quote(base_form(s).text or "") != fold_quote(row["form"]):
                raise SystemExit(f"record_edits.tsv: {row['id']} is not {row['form']!r} in the build")
            form, action, expect, value = base_form(s), row["action"], row["expect"], row["value"]
            texts = [t.text or "" for t in s.findall("TRANSL")]
            if expect and action != "remove_alternate" and expect not in texts:
                raise SystemExit(f"record_edits.tsv: {row['id']} ({row['form']}) has no translation {expect!r}")
            transl = next((t for t in s.findall("TRANSL") if (t.text or "") == expect), None)
            if action == "remove_record":
                if row["file"] == "sentences":
                    self.removed_sentence_audio[row["id"]] = [dict(a.attrib) for a in s.findall("AUDIO")]
                parent.remove(s)
                del pool[row["id"]]
                self.sentences_changed |= row["file"] == "sentences"
            elif action == "sentence_to_entry":
                sentence_root.remove(s)
                del sentence_index[row["id"]]
                self.sentences_changed = True
                s.set("original_root", fold_quote(form.text or ""))
                s.set("root_id", s.get("id"))
                self.root.append(s)
                index[s.get("id")] = s
            elif action == "remove_translation":
                s.remove(transl)
                self.first_is_main(s)
            elif action == "replace_translation":
                lang, text = value.split("|", 1)
                transl.set(XML_LANG, lang)
                transl.text = text
            elif action == "strip_from_translation":
                new = (transl.text or "").replace(value, "").strip()
                if not new:
                    raise SystemExit(f"record_edits.tsv: {row['id']}: nothing left of {expect!r}")
                if new in texts:
                    s.remove(transl)
                    self.first_is_main(s)
                else:
                    transl.text = new
            elif action == "reference_to_note":
                new = re.sub(r"\s+", " ", (transl.text or "").replace(value, "")).strip(" ；;，,")
                self.add_note(form, value.strip("（）()"))
                if new and new not in [x for x in texts if x != expect]:
                    transl.text = new
                else:
                    s.remove(transl)
                    self.first_is_main(s)
            elif action == "translation_to_note":
                self.add_note(form, expect)
                s.remove(transl)
                self.first_is_main(s)
            elif action == "remove_alternate":
                gone = [f for f in s.findall("FORM") if f.get("ver") == "alt" and fold_quote(f.text or "") == fold_quote(expect)]
                if not gone:
                    raise SystemExit(f"record_edits.tsv: {row['id']} has no alternate {expect!r}")
                for f in gone:
                    s.remove(f)
            elif action == "add_form_note":
                self.add_note(form, value)
            elif action == "set_form":
                new, note = value.split("|", 1)
                twin = next((e for e in self.root.findall("S") if e is not s and fold_quote(base_form(e).text or "") == new
                             and expect in [t.text or "" for t in e.findall("TRANSL")]), None)
                if twin is not None:
                    # The headword without its comment is an entry already, with this translation: one record.
                    self.add_note(base_form(twin), note)
                    self.root.remove(s)
                    del index[row["id"]]
                    self.note("record decision: set_form (the entry already exists; this repeat removed)", twin, row["form"])
                    continue
                old = fold_quote(form.text or "")
                form.text = new
                self.add_note(form, note)
                if s.get("original_root") == old and s.get("root_id") == s.get("id"):
                    s.set("original_root", new)
            else:
                raise SystemExit(f"record_edits.tsv: unknown action {action!r}")
            self.note(f"record decision: {action}", None, f"{row['form']} | {expect} | {value}", row["id"])
        for s in self.root.findall("S"):
            ids = (s.get("root_id") or "").split(",")
            if s.get("root_id") and any(i not in index for i in ids):
                raise SystemExit(f"record_edits.tsv removed a record that {s.get('id')} names as its root: {s.get('root_id')}")

    def recordings_to_entries(self) -> None:
        """A sentence record removed because its word is already an entry gives
        its recording to that entry (recordings_moved_to_entries.tsv). Each row
        names the entry and the text it expects, and the recording exactly as
        the removed record carried it."""
        rows = [r for r in table("recordings_moved_to_entries.tsv") if r["language"] == self.language]
        index = self.by_id()
        for row in rows:
            s = index.get(row["entry_id"])
            if s is None or fold_quote(base_form(s).text or "") != fold_quote(row["entry_form"]):
                raise SystemExit(f"recordings_moved_to_entries.tsv: {row['entry_id']} is not {row['entry_form']!r} in the build")
            if row["entry_translation"] not in [t.text or "" for t in s.findall("TRANSL")]:
                raise SystemExit(f"recordings_moved_to_entries.tsv: {row['entry_id']} has no translation {row['entry_translation']!r}")
            if s.find("AUDIO") is not None:
                raise SystemExit(f"recordings_moved_to_entries.tsv: {row['entry_id']} already has a recording")
            wanted = {k: row[k] for k in ("url", "file", "start", "end") if row[k]}
            if self.removed_sentence_audio.get(row["from_sentence_id"]) != [wanted]:
                raise SystemExit(f"recordings_moved_to_entries.tsv: {row['from_sentence_id']} was not removed with the recording {wanted}")
            audio = ET.SubElement(s, "AUDIO")
            for key in ("url", "file", "start", "end"):
                if row[key]:
                    audio.set(key, row[key])
            self.note("recording: moved from a removed sentence record to the entry", s, row["file"])

    # -- 7. own roots ------------------------------------------------------
    def own_roots(self) -> None:
        """An entry the source gives no root to is its own root only when another
        entry names it as its root; otherwise it has no root attributes. A
        record with no translation exists because entries name it, and keeps
        its own root."""
        named: set[str] = set()
        for s in self.root.findall("S"):
            for target in (s.get("root_id") or "").split(","):
                if target and target != s.get("id"):
                    named.add(target)
        for s in self.root.findall("S"):
            if s.get("root_id") != s.get("id"):
                continue
            if is_phrase(s.get("original_root") or ""):
                # A multi-word phrase is never a root, not even its own.
                del s.attrib["original_root"]
                del s.attrib["root_id"]
                self.counts["root: a multi-word entry, never its own root (no root attributes)"] += 1
            elif s.get("id") in named:
                self.counts["root: its own root (the root of other entries)"] += 1
            elif s.find("TRANSL") is None:
                self.counts["root: root-only record (its own root)"] += 1
            else:
                del s.attrib["original_root"]
                del s.attrib["root_id"]
                self.counts["root: none in the source and the root of no entry (no root attributes)"] += 1

    # -- run ---------------------------------------------------------------
    def run(self) -> None:
        self.yami()
        self.affixes()
        self.merges()
        self.voice()
        self.roots()
        self.record_edits()
        self.recordings_to_entries()
        self.own_roots()
        # A form the source writes with a hyphen at an edge, or wholly in angle
        # brackets, is a bound form that kept its entry (the affixes are gone).
        for s in self.root.findall("S"):
            text = (base_form(s).text or "").strip()
            if text.startswith("-") or text.endswith("-") or (text.startswith("<") and text.endswith(">")):
                s.set("bound", "yes")
            if s.get("bound") == "yes":
                self.counts["bound form: tagged bound=\"yes\""] += 1
        self.root.set("dictionary", "yes")
        for element in self.root.iter():
            for key in [k for k in element.attrib if k.startswith("_")]:
                del element.attrib[key]
        ET.indent(self.root, space="    ")
        self.tree.write(str(self.path), encoding="UTF-8", xml_declaration=True)
        if self.sentences_changed:
            ET.indent(self.sentences.getroot(), space="    ")
            self.sentences.write(str(self.sentence_path), encoding="UTF-8", xml_declaration=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xml-dir", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads((SOURCE_DATA / "source_manifest.json").read_text(encoding="utf-8"))
    report: list[dict] = []
    total: collections.Counter[str] = collections.Counter()
    dictionary_ids: set[str] = set()
    jobs = []
    for language in LANGUAGES:
        job = Language(language, args.xml_dir, manifest, report)
        job.run()
        jobs.append(job)
        dictionary_ids.update(s.get("id") for s in job.root.findall("S"))
        total.update(job.counts)
        print(f"{language}: {len(job.root.findall('S'))} records")
    # Every root is a record of a dictionary file of this corpus, never of a sentence file,
    # and never a multi-word phrase.
    for job in jobs:
        for s in job.root.findall("S"):
            for target in filter(None, (s.get("root_id") or "").split(",")):
                if target not in dictionary_ids:
                    raise SystemExit(f"{s.get('id')}: root_id {target!r} is not a record of a dictionary file")
            if any(is_phrase(r) for r in (s.get("original_root") or "").split(",")):
                raise SystemExit(f"{s.get('id')}: original_root {s.get('original_root')!r} is a multi-word phrase")
    for action, count in sorted(total.items()):
        print(f"  {count:7d}  {action}")
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, ["language", "action", "id", "form", "detail"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
