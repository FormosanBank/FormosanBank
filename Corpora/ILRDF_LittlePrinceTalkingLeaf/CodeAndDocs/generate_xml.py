#!/usr/bin/env python3
"""Build the original tier for the ILRDF Little Prince / Talking Leaf corpus.

Source (committed under CodeAndDocs/source/): two JSON exports of the ILRDF
"reading" pages (https://ilrdc.tw/research/reading/announce.php?lid=N), one per
book. Each holds 15 languages; every language has the same sentences, in the
same order, paired with the same Mandarin. The CSV files beside them are
row-for-row flattenings of the JSON (test_source_accounting.py checks that);
the build reads only the JSON.

Output: XML/<Language>/<Book>_<Language>.xml, one TEXT per book and language.
  - TEXT/@xml:lang from the source's iso639_3; TEXT/@dialect comes from
    decisions/dialect_assignments.tsv (ILRDF named the dialects, 2026-12-14);
    otherwise it is the language name for single-dialect languages, Truku for
    Truku (language identity, xml:lang trv), and "unknown" for a multi-dialect
    language and book with no row there (Little Prince Paiwan: ILRDF did not
    name its dialect). The source itself does not record dialects.
  - S/@id is the source's sentence number within the language (1-based), so
    sentence N is the same sentence in every language. The Little Prince also
    gets S id="0": the book's title in that language (the source's title_ab),
    with the Mandarin title 小王子.
  - FORM kindOf="original" is the Formosan text as given, with runs of
    whitespace (including the source's line breaks) collapsed to one space
    and the ends trimmed. Nothing else is changed here; typography is the
    shared cleaner's job (clean_xml.py, POL-010/011/012).
  - TRANSL xml:lang="zho" is the Mandarin, whitespace-collapsed the same way.

Per-sentence decisions come from decisions/source_decisions.tsv (exclude,
delete a string, drop the translation, move a string into FORM/@notes, replace
a string, join a source line break, renumber a sentence, put another row's
Mandarin in front of a sentence's own), each gated on the text it expects.
join_line_break is applied to the raw source text, before whitespace is
collapsed: its `expected` writes the source's line break as "⏎", so it can only
remove a real line break. Every source row is emitted or written to
rejected.tsv with its reason.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

from lxml import etree

XML_NS = "http://www.w3.org/XML/1998/namespace"
COPYRIGHT = "CC BY-NC-SA 4.0"
PUBLISHER = "Indigenous Languages Research and Development Foundation (原住民族語言研究發展基金會)"

# Languages that FormosanBank's dialects.csv lists with no dialects: the
# dialect value is the language name itself (V036). Every other language here
# is multi-dialect, and the source does not record which dialect was used.
SINGLE_DIALECT = {"Kanakanavu", "Kavalan", "Saaroa", "Saisiyat", "Sakizaya",
                  "Truku", "Tsou", "Yami"}

BOOKS = {
    # book key: (source file, English title, year). Years as given by the
    # maintainer, 2026-12-12 (round-2 page, card 16): "2015 for Little Prince.
    # 2016 for Talking Leaf."
    "LittlePrince": ("little_prince_formosan_ILRDC2015.json",
                     "The Little Prince (children's edition)", "2015"),
    "TalkingLeaf": ("talking_leaves_formosan_ILRDC.json",
                    "The Talking Leaf", "2016"),
}

# Mandarin title paired with the Formosan title (the source's title_ab) in
# S id="0". Maintainer, 2026-12-12 (round-2 page, card 14), chose: "Add each
# title as S id "0" with Mandarin 小王子". The Talking Leaf export has no
# per-language title, so it gets no S 0.
TITLE_ZH = {"LittlePrince": "小王子"}

WS = re.compile(r"\s+")
LINE_BREAK = "⏎"   # stands for the source's line break in decisions' `expected`


def collapse(text: str) -> str:
    return WS.sub(" ", text).strip()


def rows_of(book: str, entry: dict) -> list[dict]:
    """Normalise the two exports' field names to one shape."""
    out = []
    for i, row in enumerate(entry["rows"], 1):
        if book == "LittlePrince":
            out.append({"n": i, "span": f"ab{row['id']}", "ab": row["ab"], "zh": row["zh"]})
        else:
            out.append({"n": row["sentence_no"], "span": row["source_span_id"],
                        "ab": row["formosan"], "zh": row["mandarin"]})
    return out


def url_of(book: str, entry: dict) -> str:
    return entry["url"] if book == "LittlePrince" else entry["source_url"]


def citation(book: str, entry: dict) -> tuple[str, str]:
    _, title_en, year = BOOKS[book]
    lang = entry["language"]
    url = url_of(book, entry)
    year_txt = year or "n.d."
    parts = [f"{lang} translation"]
    if book == "LittlePrince":
        parts.insert(0, f"{lang} title: {entry['title_ab']}")
        parts.append(f"translated by {entry['translator'].strip()}")
    note = "; ".join(parts)
    human = f"{PUBLISHER}. ({year_txt}). {title_en} [{note}]. {url}"
    key = f"ILRDF_{book}_{lang}"
    bib = (f"@misc{{{key}, author = {{{{Indigenous Languages Research and Development Foundation}}}}, "
           f"title = {{{title_en}}}, "
           + (f"year = {{{year}}}, " if year else "")
           + f"note = {{{note}}}, url = {{{url}}} }}")
    return human, bib


def load_decisions(decisions: Path) -> tuple[dict, dict]:
    """Read the maintainer's per-sentence decisions and per-file dialects.

    source_decisions.tsv: one row per decision, keyed by (book, language, S id)
    and gated on the text it expects to find: the build stops if the source no
    longer contains `expected` exactly `count` times (stale decision).
    dialect_assignments.tsv: TEXT/@dialect for a (book, language) pair, where
    the maintainer approved one; otherwise the default rule applies.
    """
    with (decisions / "source_decisions.tsv").open(encoding="utf-8", newline="") as h:
        per_s = {}
        for row in csv.DictReader(h, delimiter="\t"):
            per_s.setdefault((row["book"], row["language"], int(row["s"])), []).append(row)
    with (decisions / "dialect_assignments.tsv").open(encoding="utf-8", newline="") as h:
        dialects = {(r["book"], r["language"]): r["dialect"] for r in csv.DictReader(h, delimiter="\t")}
    return per_s, dialects


def join_line_breaks(key, raw, rows, used):
    """Apply join_line_break decisions to the raw source text (before collapse)."""
    for d in rows:
        if d["action"] != "join_line_break":
            continue
        left, sep, right = d["expected"].partition(LINE_BREAK)
        if not sep or not left or not right:
            raise SystemExit(f"join_line_break for {key} needs 'left{LINE_BREAK}right': {d['expected']!r}")
        pat = re.compile(re.escape(left) + r"\r?\n" + re.escape(right))
        found = len(pat.findall(raw))
        if found != int(d["count"]):
            raise SystemExit(f"stale decision for {key}: expected {d['expected']!r} "
                             f"{d['count']}x, found {found}x")
        raw = pat.sub(lambda m: left + right, raw)
        used.add((key, d["action"], d["expected"]))
    return raw


def apply_decisions(key, ab, zh, rows, used, zh_of):
    """Return (ab, zh, notes, new_id, reject_reason) after this sentence's decisions.

    zh_of maps a source row number of the same book and language to its
    (whitespace-collapsed) Mandarin, for prepend_translation_from.
    """
    notes = None
    new_id = None
    for d in rows:
        if d["action"] == "join_line_break":
            continue    # applied to the raw text by join_line_breaks()
        if d["action"] == "prepend_translation_from":
            other = zh_of[int(d["value"])]
            if other != d["expected"] or int(d["count"]) != 1:
                raise SystemExit(f"stale decision for {key}: row {d['value']}'s Mandarin is "
                                 f"{other!r}, not {d['expected']!r}")
            used.add((key, d["action"], d["expected"]))
            zh = other + zh
            continue
        field = zh if d["action"] == "drop_translation" else ab
        found = field.count(d["expected"])
        if found != int(d["count"]):
            raise SystemExit(f"stale decision for {key}: expected {d['expected']!r} "
                             f"{d['count']}x, found {found}x")
        used.add((key, d["action"], d["expected"]))
        if d["action"] == "exclude":
            return ab, zh, None, None, f"{d['reason']} ({d['ruling']})"
        if d["action"] == "drop_translation":
            zh = ""
        elif d["action"] == "delete":
            ab = collapse(ab.replace(d["expected"], ""))
        elif d["action"] == "replace":
            ab = ab.replace(d["expected"], d["value"])
        elif d["action"] == "renumber":
            new_id = d["value"]
        elif d["action"] == "move_to_notes":
            ab = collapse(ab.replace(d["expected"], ""))
            notes = d["value"] + d["expected"]
        else:
            raise SystemExit(f"unknown action {d['action']!r} for {key}")
    return ab, zh, notes, new_id, None


def build(source: Path, out: Path, rejected: Path, decisions: Path) -> None:
    per_s, dialects = load_decisions(decisions)
    used: set = set()
    rejected_rows: list[tuple[str, str]] = []
    n_files = n_s = n_ws = 0
    for book, (fname, title_en, _) in BOOKS.items():
        data = json.loads((source / fname).read_text(encoding="utf-8"))
        for entry in data:
            lang = entry["language"]
            dialect = dialects.get((book, lang), lang if lang in SINGLE_DIALECT else "unknown")
            human, bib = citation(book, entry)
            text = etree.Element("TEXT", nsmap=None)
            text.set("id", f"ILRDF_{book}_{lang}")
            text.set(f"{{{XML_NS}}}lang", entry["iso639_3"])
            text.set("dialect", dialect)
            text.set("source", f"{title_en}, {lang} translation, ILRDF reading page {url_of(book, entry)}")
            text.set("copyright", COPYRIGHT)
            text.set("citation", human)
            text.set("BibTeX_citation", bib)
            if book in TITLE_ZH:
                s = etree.SubElement(text, "S", id="0")
                etree.SubElement(s, "FORM", kindOf="original").text = collapse(entry["title_ab"])
                etree.SubElement(s, "TRANSL", {f"{{{XML_NS}}}lang": "zho"}).text = TITLE_ZH[book]
                n_s += 1
            zh_of = {r["n"]: collapse(r["zh"]) for r in rows_of(book, entry)}
            for row in rows_of(book, entry):
                key = (book, lang, row["n"])
                raw = join_line_breaks(key, row["ab"], per_s.get(key, []), used)
                ab, zh = collapse(raw), collapse(row["zh"])
                if ab != row["ab"] or zh != row["zh"]:
                    n_ws += 1
                ab, zh, notes, new_id, reason = apply_decisions(key, ab, zh, per_s.get(key, []), used, zh_of)
                if reason is None and not ab:
                    reason = "empty Formosan text in source"
                if reason:
                    rejected_rows.append((f"{book}/{lang}/{row['n']}", reason))
                    continue
                s = etree.SubElement(text, "S", id=new_id or str(row["n"]))
                form = etree.SubElement(s, "FORM", kindOf="original")
                form.text = ab
                if notes:
                    form.set("notes", notes)
                if zh:
                    etree.SubElement(s, "TRANSL", {f"{{{XML_NS}}}lang": "zho"}).text = zh
                n_s += 1
            path = out / lang / f"{book}_{lang}.xml"
            path.parent.mkdir(parents=True, exist_ok=True)
            etree.ElementTree(text).write(str(path), encoding="utf-8",
                                          xml_declaration=True, pretty_print=True)
            n_files += 1
    unused = [(k, d["action"], d["expected"]) for k, rows in per_s.items() for d in rows
              if (k, d["action"], d["expected"]) not in used]
    if unused:
        raise SystemExit(f"decisions that matched no source sentence: {unused}")
    with rejected.open("w", encoding="utf-8", newline="") as handle:
        w = csv.writer(handle, delimiter="\t", lineterminator="\n")
        w.writerow(["unit", "reason"])
        w.writerows(rejected_rows)
    print(f"generate_xml.py: {n_files} files, {n_s} S, {len(rejected_rows)} rejected, "
          f"{n_ws} rows had whitespace collapsed, {len(used)} decisions applied")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--source", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rejected", type=Path, required=True)
    ap.add_argument("--decisions", type=Path, required=True,
                    help="folder holding source_decisions.tsv and dialect_assignments.tsv")
    a = ap.parse_args()
    build(a.source, a.out, a.rejected, a.decisions)


if __name__ == "__main__":
    main()
