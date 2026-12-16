#!/usr/bin/env python3
"""Build the Namoh Rata (吳明義) dictionary XML from CodeAndDocs/source/namoh_entries.jsonl.

What it writes (one pair of files per FormosanBank dialect, POL-067):
  <out>/Amis/namoh_<Dialect>_headwords.xml   TEXT dictionary="yes": one S per entry (POL-065)
  <out>/Amis/namoh_<Dialect>_examples.xml    the entries' example sentences (POL-065: separate files)
where <Dialect> comes from the "dialect" column of tables/labels.tsv for the entry's label(s).

Decisions it reads, never hard-codes:
  tables/labels.tsv            each label the pages show -> kind (variety / ritual / general / loan /
                               residue / drop), FormosanBank dialect(s), subdialect, note, status
  tables/zh_function_words.txt words dropped before comparing Chinese definitions
  tables/rejected_entries.tsv  entries that get no S (affixes, grammar formulas): by spelling, or one
                               source entry by number; their example sentences are kept
  tables/form_corrections.tsv  headword spellings corrected to the source
  tables/definition_notes.tsv  source entries (number + name) whose every （…） in a definition goes to the
                               TRANSL notes
  tables/misa_patterns.tsv     the book's description of the misa- prefix, cut into 18 entries by the
                               site: each becomes an entry, an example sentence, or nothing
  tables/fragment_drops.tsv    example "sentences" that are fragments of another line, dropped
  tables/definition_joins.tsv  a definition the site cut, put back together with the "example" after it
  tables/derived_name_corrections.tsv  derived headwords (from "=" lines) whose printed spelling is corrected
  tables/one_word_held.tsv     one-word "examples" that are halves of a line the site cut, kept as
                               examples: not sub-entry lines (round 11, one-word); empty since round 12,
                               whose rulings made its 32 lines rows of cut_lines.tsv
  tables/formula_drops.tsv     word-building formulas ("ci + | 人名 + | an = | 地名。如") the site cut in
                               the middle: the line and its pieces dropped (round 17, cut-formula)
  tables/definition_rewrites.tsv  definitions rewritten by a ruling: new text, notes, example lines,
                               equivalents (round 17: cut-wrong, neg-left, sero, nika, miwarih; round 18:
                               defs-eq-phrase, where an "=" side naming the headword gives it the meaning)
  tables/circled_splits.tsv    TRANSLs with numbered readings ㊀ ㊁: one TRANSL per reading (round 17)
  tables/quote_moves.tsv       quotation marks the site cut onto the text before, moved back (round 18)
  tables/definition_codes.tsv  dialect codes inside definitions: each meaning to its code's dialect
                               (round 18 chat rulings: Type 3 and the chain rule)
  tables/transl_fixes.tsv      translations repaired by FORM + TRANSL as built: set, remove, remove the S,
                               add (round 18, cut-bracket; round 19: demak-chain, kaeka, katama, kalolo, po,
                               affix-eq, defs-amisfirst, formula-left)
  tables/headword_fixes.tsv    headwords the site printed wrongly, by source entry: corrected spelling, one S
                               per name for two names ("hakiya, hokiya"; the second gets "<entry>-h1"), a
                               cut dialect code put back as a label, the definition it starts (round 19:
                               hw-odd, hw-letter); 同 links naming the old spelling follow it
  tables/eq_lines.tsv          every "=" line among an entry's examples, read one by one: each piece an
                               example S or a headword phrase with the line's Chinese, codes out of the
                               text (round 19, eq-lines); a headword phrase's first letter lower-cased
                               (round 20, caps)
  tables/equivalent_fixes.tsv  同 / = equivalents the build held as "not a word", written as ruled: the
                               forms listed, or dropped (round 20, held)
  tables/dup_joins.tsv         two S in one file with one spelling that named different roots: roots merged
                               into one headword with two spellings where ruled, then the two S joined
                               (round 20, dup-join); the S that leave are in rejected.tsv

At the end, swadesh_id (POL-069; round 20, swadesh B and its note, sw-copies A, sw-ties A; round 21,
sw-subdialect C; see swadesh_ids()): words the book lists as the same (同, =, 又稱) in two dialect files, or
in one file under subdialect lists that differ (a general word with none included), share an identifier, one per meaning; CodeAndDocs/swadesh_rows.tsv holds the
rows for QC/validation/swadesh_registry.tsv.

Per entry:
  - files: one S in each dialect its variety / ritual / general labels name (a general label names
    several). Labels for two varieties of one dialect give one S whose subdialect lists both,
    comma-separated (maintainer, 2026-12-15: "For same-dialect, they should just specify both
    subdialects in their subdialect attribute."). An entry with no variety label uses the
    "(no variety label)" row.
  - FORM kindOf="original": the headword as the page shows it. Its notes keep every label that is not
    a variety (loan, general, ritual, residue): the "note" column, else the key's full text.
  - TRANSL xml:lang="zho": the first sense's definition, then one ver="alt" TRANSL per further sense
    (the Safolu and Cuerq & Pourrias layout).
  - bound="yes" when the headword begins or ends with a hyphen or the book's en dash (POL-065, V170).
  - a headword's final "." is the site's typing, not the word's: it goes ("hina'orad." -> hina'orad); "..."
    stands for a word and stays (round 19, hw-dot). A translation's final "=" goes (round 19, eq-tail).
  - subdialect on every FORM and TRANSL of a file that holds several subdialects; a file whose S all
    carry one value carries none (POL-067: "A file whose dialect has a single source carries no
    subdialect").
  - joins: entries with the same spelling in the same file whose definitions share a Chinese word (or
    are identical) are one S: the first in source order keeps its id; all senses in source order
    (an exact repeat dropped), notes and subdialects pooled, all example sentences. Entries naming
    different roots join only when the shorter root is inside the longer and the meanings agree
    (1/3 of glosses identical, 33% of characters shared); the S then names the shorter root. No join,
    even through an entry with no root, brings two such entries together otherwise. An entry joined
    in every file it belongs to is listed in rejected.tsv as "joined into <id>".
  - the 一般用語 / 一般祭詞 entries carry no subdialect (d-gensub B); in a file with other varieties
    they count as one more source.
Headword lines the site split (2026-12-15 page round 7): an "=" word list among the examples that
contains the headword is a sense of the headword (its Chinese a definition, unless the entry already has
it; the other words kept as equivalents, not written); a definition "=" takes back the first example's
Chinese; an example opening with a variety code cut at "(" ("N)= kecec") is a sense of that variety. A
sense of a variety the entry does not have becomes its own S "<file>-<entry>-v<m>" (or the entry takes
the variety when nothing else is left); such an S joins like any entry and is listed in rejected.tsv as
"<entry>-v<m>" when joined.
haherher's first definition, cut at a quotation mark, is put back together (tables/definition_joins.tsv,
round 9 hw-quote); three derived headwords printed with a sentence-initial capital are lower-cased
(tables/derived_name_corrections.tsv, round 9 hw-caps).
Derived-word lines (2026-12-15 page round 8): an "=" word list among a root's examples whose first word
is derived from the headword (contains it, or its entry names the headword as root) is that word's
sub-entry, unbolded in the Word file: its Chinese becomes a sense of the derived word's entry (the one
sharing most definition words), with the sentences after it that contain one of its words; a word with
no entry gets an S "<file>-<root>-d<m>". Sentences after a cut-off code go with that coded sense; a
restored line that was the entry's first sense is its main translation; tables/fragment_drops.tsv drops
named fragments.
Definitions and example sentences (namoh_text.py): Amis phrases and Bible verses printed inside a
definition become example sentences (a verse's reference in the TRANSL notes; text after the last verse
dropped); grammar formulas among the "=" definitions are dropped; 參閱附錄 pointers are removed.
Examples with "=": "(= …)" groups dropped, then word lists and sentence pairs split into one S per
side (a side marked with a variety code goes to that variety's file with that subdialect, the code
taken out), sentences with "=" between some of their words dropped (rejected_examples.tsv). Each
examples file then holds each (sentence, translation) once; the first keeps its id.
Roots (POL-065):
  - original_root = the page's （詞幹: X）. An entry whose root is its own spelling is its own root.
  - root_id: chosen in each file the entry is in, always an S of that same file (2026-12-15 page round
    9, r-xfile2 B). The candidates are the entries spelled like the root (exact spelling; if none,
    ignoring letter case), those in the same file first. Among several, the closest meaning: most
    shared words between the two entries' definitions (jieba segmentation, Chinese words only, function
    words and punctuation dropped); on a tie, the same variety labels; still tied, the most shared
    pieces of text (strings of 1, 2, 3 … characters; r-ties3 F); still tied: the first in the source
    order, and the case is listed in the report.
  - a root with no entry in the file gets one root S there (id "<file>-R<n>", one per root spelling
    per file, however many entries name it), spelled as the root, or as the entry it stands for when
    that entry matched only ignoring capitals ("Pangi"). When the book has the root in another file,
    every gloss of that entry sharing at least COPY_MIN_WORDS Chinese words with the definitions of an
    entry naming the root is copied to the root S, with a note naming the S it came from (r-xfile2
    note); otherwise the root S has a FORM and no TRANSL.
  - an entry the page gives no root to that is chosen as the root of another entry is its own root.
Reports (written next to --report): one row per decision the build had to make, for review.
"""
import argparse
import collections
import copy
import csv
import difflib
import json
import logging
import os
import re
import sys
from pathlib import Path
from xml.dom import minidom
from xml.etree import ElementTree as ET

import jieba

import namoh_text as TX

jieba.setLogLevel(logging.ERROR)

HERE = Path(__file__).resolve().parent
CITATION = ("Namoh Rata (吳明義). 阿美族語辭典 (Amis dictionary), 2nd ed. Taipei: SMC Publishing (南天書局), 2019. "
            "Online edition: 吳明義阿美族語辭典 on new-amis.moedict.tw (g0v Amis Moedict), provided by the author's family.")
BIBTEX = ("@book{namoh_rata_2019, author={{Namoh Rata (吳明義)}}, title={阿美族語辭典}, edition={2}, "
          "publisher={南天書局}, address={Taipei}, year={2019}, note={Online edition on new-amis.moedict.tw, "
          "provided by the author's family}}")
LICENCE = "CC BY-NC-SA 4.0"
GLOTTO = {"Southern": "nata1254", "Xiuguluan": "cent2104", "Coastal": "cent2104", "Malan": "sout2929",
          "Hengchun": "sout2929", "unknown": "amis1246"}
DIALECT_ORDER = ["Southern", "Xiuguluan", "Coastal", "Malan", "Hengchun", "unknown"]


def read_tsv(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))




# a definition that starts with Amis words joined by "=" (codes allowed) and goes on in Chinese
EQ_DEF = re.compile(r"^((?:[A-Za-z'^:!]+(?:\s*\([A-Za-z .\-]+\))?\s*(?:=\s*(?:\([A-Za-z .\-]+\))?\s*)?)+)([\u3400-\u9fff（(。].*)$")
# an Amis word or phrase in parentheses inside an example sentence (one letter, e.g. "(s)", is a code)
ALT_EQ = re.compile(r"([A-Za-z'^:\-]+)(\s*\([A-Za-z .,]+\))?\s*\(\s*=\s*([^()]*(?:\([A-Za-z .,]+\)[^()]*)*)\)")
ALT_WORD = re.compile(r"[A-Za-z'^:\-]+(\s*\([A-Za-z .,]+\))?")
# "+" lines (2026-12-16 page round 13, plus-wm "A. As shown (207 lines)": "Hyphens in the W FORM; the 4
# doubtful ones and the 48 formulas left"; maintainer's note, round 12: "Write the word whole, with Ms")
PLUS_CHAIN = re.compile(r"[A-Za-z'^:\-]+(?:\s*\+\s*[A-Za-z'^:\-]+)+")
PLUS_DOUBT = {"no", "ko", "to", "a", "i", "ni", "ci"}


def plus_words(amis):
    """(sentence with each "X + Y" written "X-Y", [pieces of each word]) or None: no "+", a grammar formula
    (a "+" at an edge or next to a non-letter), a placeholder piece ("ci + N"), a piece that is a
    function word ("pala + no tireng", "ni + sanga' + an": the 4 doubtful ones), or a parenthesis."""
    if "+" not in (amis or "") or "(" in amis:
        return None
    if re.search(r"\+\s*$|^\s*\+|\+\s*[^A-Za-z'\s]|[^A-Za-z'\s]\s*\+", amis):
        return None
    chains = PLUS_CHAIN.findall(amis)
    if not chains:
        return None
    pieces = {}
    for c in chains:
        ps = [q.strip() for q in c.split("+")]
        if any(re.fullmatch(r"[A-Z]", q) or q.lower() in PLUS_DOUBT for q in ps):
            return None
        pieces["-".join(ps)] = ps
    # round 15, pol028-nonword note: "+s should be handled in the usual way (combine with -s in original,
    # remove the -s in the standard, and have Ms conveying the segmentation)": the S FORM keeps the hyphens
    whole = amis
    for c in chains:
        whole = whole.replace(c, "-".join(q.strip() for q in c.split("+")), 1)
    whole = re.sub(r"\s{2,}", " ", whole).strip()
    words = []
    for tok in whole.split():
        w_ = tok.strip(".,!?;:\"“”「」『』")
        if re.search(r"[A-Za-z]", w_):     # a quote mark standing alone is not a word
            words.append(pieces.get(w_, [w_]))
    return whole, words


ANY_CODE = re.compile(r"\s*\(\s*([A-Za-z][A-Za-z\-]*\.?(?:[\s,]+[A-Za-z][A-Za-z\-]*\.?)*)\s*\)")   # "(N)", "(T F)" anywhere
ALT_PAREN = re.compile(r"\s*[(（]([a-z'^:][A-Za-z'^: ]*)[)）]")
COPY_MIN_WORDS = 1     # r-xfile2 note "closely-matching gloss": shared Chinese words needed to copy a gloss


class Words:
    def __init__(self, stop_path):
        self.stop = {l.strip() for l in open(stop_path, encoding="utf-8") if l.strip() and not l.startswith("#")}
        self.cache = {}

    def of(self, text):
        if text not in self.cache:
            # Chinese words only: an Amis word inside a definition ("no", "ko") is not a shared meaning
            self.cache[text] = {w for w in jieba.cut(text or "")
                                if re.search(r"[㐀-鿿]", w) and w not in self.stop}
        return self.cache[text]

    def entry(self, e):
        out = set()
        for s in e["senses"]:
            out |= self.of(s["definition"] or "")
        return out

    def chars(self, e):
        return {c for s in e["senses"] for c in (s["definition"] or "")
                if "\u3400" <= c <= "\u9fff" and c not in self.stop}

    @staticmethod
    def runs(e):
        """The runs of Chinese characters in an entry's definitions (anything else splits a run)."""
        return [r for s in e["senses"] for r in re.split(r"[^\u3400-\u9fff]+", s["definition"] or "") if r]

    def grams(self, mine, theirs):
        """Shared pieces of text: the number of different character strings (1 character, 2, 3 …, never
        across punctuation) found in both. A shared run of length L counts L(L+1)/2, so ABCD scores 3
        against ABXX (A, B, AB) and 4 against AXBXCXD (A, B, C, D). Single function-word characters do
        not count."""
        def bag(runs):
            return {r[i:i + n] for r in runs for n in range(1, len(r) + 1) for i in range(len(r) - n + 1)
                    if not (n == 1 and r[i] in self.stop)}
        return len(bag(mine) & bag(theirs))

    def seq(self, mine, theirs):
        """Greedy tiling: take the longest stretch of characters both texts have in the same order, mark
        it used on both sides, repeat. The score is the tile lengths, longest first, compared in that
        order, so AB scores (2,) against ABC and (1, 1) against ACB. Single function-word characters
        do not count."""
        a = [list(r) for r in mine]
        b = [list(r) for r in theirs]
        tiles = []
        while True:
            best = (0, None)
            for ia, ra in enumerate(a):
                for ib, rb in enumerate(b):
                    for x in range(len(ra)):
                        for y in range(len(rb)):
                            n = 0
                            while x + n < len(ra) and y + n < len(rb) and ra[x + n] == rb[y + n] and ra[x + n]:
                                n += 1
                            if n > best[0] and not (n == 1 and ra[x] in self.stop):
                                best = (n, (ia, x, ib, y))
            if not best[0]:
                return tuple(tiles)
            n, (ia, x, ib, y) = best
            tiles.append(n)
            for k in range(n):
                a[ia][x + k] = None
                b[ib][y + k] = None


def _absorb(K, G, report, why, qnorm):
    """Move the content of S G into S K: G's original FORMs not on K become variant FORMs, its TRANSLs not on
    K become further TRANSLs (subdialects pooled where both have the same text). G is not removed here."""
    kf = {f.text: f for f in K.findall("FORM[@kindOf='original']")}
    kt = {qnorm(t.text): t for t in K.findall("TRANSL")}
    def pool(e1, e2):
        s1 = [v for v in (e1.get("subdialect") or "").split(",") if v]
        s2 = [v for v in (e2.get("subdialect") or "").split(",") if v]
        if s1 and s2 and s1 != s2:
            e1.set("subdialect", ",".join(dict.fromkeys(s1 + s2)))
        if e2.get("notes") and e2.get("notes") not in (e1.get("notes") or "").split("; "):
            e1.set("notes", "; ".join([q for q in [e1.get("notes"), e2.get("notes")] if q]))
    for f in G.findall("FORM[@kindOf='original']"):
        if f.text in kf:
            pool(kf[f.text], f)
            continue
        nf = ET.Element("FORM", {q: v for q, v in f.attrib.items()})
        nf.set("ver", "alt")
        nf.text = f.text
        K.insert(max(list(K).index(q) for q in K.findall("FORM")) + 1, nf)
        kf[f.text] = nf
    placeholder = "-R" in G.get("id")
    for t in G.findall("TRANSL"):
        if placeholder:          # a gloss copied from another file onto a root record stays behind
            report.append(("dup-join: copied gloss of a root record not carried over (round 20)", G.get("id"), t.text))
            continue
        if qnorm(t.text) in kt:
            pool(kt[qnorm(t.text)], t)
            continue
        nt = ET.Element("TRANSL", {q: v for q, v in t.attrib.items()})
        nt.text = t.text
        ts = K.findall("TRANSL")
        K.insert((max(list(K).index(q) for q in ts) if ts else max(list(K).index(q) for q in K.findall("FORM"))) + 1, nt)
        kt[qnorm(t.text)] = nt
    for n_, t in enumerate(K.findall("TRANSL")):
        if n_ == 0:
            t.attrib.pop("ver", None)
        else:
            t.set("ver", "alt")
    if G.findall("W"):
        report.append(("dup-join: W of the absorbed S not carried over (round 20)", G.get("id"), K.get("id")))
    report.append((f"dup-join: {why} (round 20)", G.get("id"), f"-> {K.get('id')}"))


def dup_joins(path, heads, exs, report, qnorm):
    """tables/dup_joins.tsv (2026-12-16 page round 20, dup-join note): two S in one file with the same FORM that
    stayed apart only because they named different roots. root_merge rows first: a root becomes a spelling of
    another root (its FORM a variant FORM, its meanings further TRANSLs) and every root_id naming it is repointed;
    then s_merge rows: the two S become one (the first keeps its id) naming result_root. Each S keeps the root
    spelling its source gives where it already had one; an example S named after a removed S is renamed."""
    rows = read_tsv(path)
    byid = {S.get("id"): (k, S) for k, lst in heads.items() for S in lst}
    gone = []          # (removed S id, its FORM, the S it went into, why) for rejected.tsv
    def main_form(S):
        return S.find("FORM[@kindOf='original']").text
    def first_tr(S):
        t = S.find("TRANSL")
        return t.text if t is not None and "-R" not in S.get("id") else ""
    def rename_examples(old, new):
        for k, lst in exs.items():
            used = [int(m.group(1)) for X in lst for m in [re.fullmatch(re.escape(new) + r"-x(\d+)", X.get("id"))] if m]
            nxt = max(used, default=0)
            for X in lst:
                m = re.fullmatch(re.escape(old) + r"-x(\d+)", X.get("id"))
                if m:
                    nxt += 1
                    was = X.get("id")
                    report.append(("dup-join: example renamed after its headword's merge (round 20)", was, f"{new}-x{nxt}"))
                    for el in X.iter():
                        if el.get("id", "").startswith(was):
                            el.set("id", f"{new}-x{nxt}" + el.get("id")[len(was):])
    def repoint(old, new):
        for k, lst in heads.items():
            for S in lst:
                ids = (S.get("root_id") or "").split(",")
                if old not in ids:
                    continue
                pairs, seen = [], set()
                for r, i in zip(S.get("original_root").split(","), ids):
                    i = new if i == old else i
                    if i not in seen:
                        seen.add(i)
                        pairs.append((r, i))
                S.set("original_root", ",".join(r for r, _ in pairs))
                S.set("root_id", ",".join(i for _, i in pairs))
    def remove(k, S, into, why):
        gone.append((S.get("id"), main_form(S), into.get("id"), why))
        heads[k].remove(S)
        del byid[S.get("id")]
        repoint(S.get("id"), into.get("id"))
        rename_examples(S.get("id"), into.get("id"))
    for r in (r for r in rows if r["kind"] == "root_merge"):
        k = r["file"]
        def find(form, tr):
            c = [S for S in heads[k] if main_form(S) == form and first_tr(S) == tr and S.get("root_id") == S.get("id")]
            if len(c) != 1:
                sys.exit(f"dup_joins.tsv: root {form!r} | {tr!r} in {k}: {len(c)} root S found")
            return c[0]
        G, K = find(r["form"], r["transl"]), find(r["keep_root"], r["keep_transl"])
        _absorb(K, G, report, f"root {r['form']} becomes a spelling of {r['keep_root']}", qnorm)
        remove(k, G, K, f"became a spelling of the root {r['keep_root']} (the two roots are one letter apart"
                        + (", the other only a record made to be pointed at)" if "-R" in G.get("id") else ", meanings similar)"))
    for r in (r for r in rows if r["kind"] == "s_merge"):
        k = r["file"]
        two = []
        for want in (r["root_a"], r["root_b"]):
            c = [S for S in heads[k] if main_form(S) == r["form"] and S.get("original_root") == want
                 and r["transl"] in [t.text for t in S.findall("TRANSL")]]
            if len(c) != 1:
                sys.exit(f"dup_joins.tsv: {r['form']!r} with root {want!r} in {k}: {len(c)} S found")
            two.append(c[0])
        A, B = sorted(two, key=heads[k].index)
        ids = {A.get("id"), B.get("id")}
        # the (spelling, id) pairs the two S name, then those their roots name (a root's own root, step 2)
        named = [p_ for S in two for p_ in zip((S.get("original_root") or "").split(","), (S.get("root_id") or "").split(","))
                 if p_[1] and p_[1] not in ids]
        named += [p_ for _, c_ in list(named) for p_ in zip((byid[c_][1].get("original_root") or "").split(","),
                                                            (byid[c_][1].get("root_id") or "").split(",")) if p_[1] not in ids]
        res = []
        for sp in r["result_root"].split(","):
            hit = list(dict.fromkeys(i for sp_, i in named if sp_ == sp))
            if len(hit) != 1:
                sys.exit(f"dup_joins.tsv: {r['form']!r}: result root {sp!r} matches {hit}")
            res.append((sp, hit[0]))
        before = f"{A.get('original_root')} / {B.get('original_root')}"
        _absorb(A, B, report, f"{r['form']}: the two S joined, {r['step']}", qnorm)
        remove(k, B, A, "the same word printed twice under different roots: one S")
        A.set("original_root", ",".join(sp for sp, _ in res))
        A.set("root_id", ",".join(i for _, i in res))
        report.append(("dup-join: root of the joined S (round 20)", A.get("id"), f"{r['form']}: {before} -> {A.get('original_root')} {A.get('root_id')} | {r['step']}"))
    return gone

SWADESH_SET = "namoh-rata"


def swadesh_ids(links, heads, report, rows_path, words_of):
    """swadesh_id (POL-069; 2026-12-16 page round 20, swadesh "B. Only links between two dialects", note: "This
    should also apply within file if it links different subdialects. The issue of word A being a swadesh twin to
    word B under sense 1 and to word C under sense 2 is straightforward: two swadesh_id's, one for each. That stops
    chains."; sw-copies "A. Yes: the copies of one entry share its id"; sw-ties "A. Link to every tied S").

    Each end of a 同 / = link is resolved to an S by the round-19 note: same spelling (then a variant FORM, then the
    spelling with "+"/"-" taken out, then case aside), in the file of the word's dialect, and among several the S
    whose best TRANSL shares the largest share of Chinese characters with the link's meaning (a tie: every tied S).
    The unit is the sense: an S's TRANSLs that share a Chinese word are one sense (the test of the round-3
    r-merge ruling, "B. Join when the definitions share a Chinese word"), and a link joins the sense of its best
    TRANSL. A link counts when it joins two dialect files, or two S of one
    file whose subdialect lists differ: also in part, or when one S is a general word with none (2026-12-16 page
    round 21, sw-subdialect "C. Also those, and links with a general word"). The copies of one entry in several files (same entry id) are linked through
    their identical TRANSLs. Each connected set of senses gets one id; an S carries the ids of all its senses,
    comma-separated. Key: the id of the group's first S and the place of its TRANSL ("Xiuguluan-08507.1")."""
    def nq(t):
        return (t or "").replace("’", "'").replace("‘", "'").strip().rstrip("!！").strip()
    def nh(t):
        return re.sub(r"\s*[+\-－]\s*", "", nq(t))
    HZ = re.compile(r"[一-鿿]")
    def chars(t):
        return set(HZ.findall(t or ""))
    order = {k: n for n, k in enumerate(DIALECT_ORDER)}
    S, by, byv, byh, byc = {}, collections.defaultdict(list), collections.defaultdict(list), \
        collections.defaultdict(list), collections.defaultdict(list)
    for k in DIALECT_ORDER:
        for el in heads.get(k, []):
            i = el.get("id")
            fo = nq(el.find("FORM[@kindOf='original']").text)
            subs = frozenset(v for f in el.findall("FORM[@kindOf='original']") for v in (f.get("subdialect") or "").split(",") if v)
            S[i] = dict(el=el, k=k, tr=[t.text or "" for t in el.findall("TRANSL")], subs=subs)
            ws = [words_of(t) for t in S[i]["tr"]]
            sense = list(range(len(ws)))
            for p_ in range(len(ws)):
                for q_ in range(p_):
                    if ws[p_] & ws[q_]:
                        a_, b_ = sense[p_], sense[q_]
                        sense = [min(a_, b_) if v in (a_, b_) else v for v in sense]
            S[i]["sense"] = sense            # TRANSL position -> the first TRANSL of its sense
            by[(k, fo)].append(i)
            byh[(k, nh(fo))].append(i)
            byc[(k, fo.lower())].append(i)
            for v in {nq(x.text) for x in el.findall("FORM[@kindOf='original']")} - {fo}:
                byv[(k, v)].append(i)
    stat = collections.Counter()
    def ends(form, files, meaning):
        out = []
        m = chars(meaning)
        for k in sorted(files):
            c, how = by.get((k, nq(form)), []), "exact"
            if not c:
                c, how = byv.get((k, nq(form)), []), "variant"
            if not c:
                c, how = byh.get((k, nh(form)), []), "hyphen"
            if not c:
                c, how = byc.get((k, nq(form).lower()), []), "case"
            if not c:
                stat["link end: no S with that spelling in that file"] += 1
                continue
            def score(t):
                return len(m & chars(t)) / len(m | chars(t)) if m | chars(t) else 0
            sc = {i: max([score(t) for t in S[i]["tr"]] or [0]) for i in c}
            best = max(sc.values())
            top = [i for i in c if sc[i] == best]
            stat[f"link end: {how}" + (", tie: every tied S" if len(top) > 1 else "") + (", no shared character" if best == 0 else "")] += 1
            for i in top:
                ts = S[i]["tr"]
                out.append((i, S[i]["sense"][max(range(len(ts)), key=lambda n: (score(ts[n]), -n))] if ts else 0))
        return out
    par = {}
    def find(x):
        par.setdefault(x, x)
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    def join(x, y, why):
        a_, b_ = S[x[0]], S[y[0]]
        # one file: counted unless both S name the same subdialects ("links different subdialects", round 20);
        # links whose subdialects overlap in part, or where one S is a general word with no subdialect, count too
        # (2026-12-16 page round 21, answer C: "Also those, and links with a general word")
        if x[0] == y[0] or (a_["k"] == b_["k"] and a_["subs"] == b_["subs"]):
            kind_ = "same S" if x[0] == y[0] else "same subdialects" if a_["subs"] == b_["subs"] else \
                "one S has no subdialect" if not (a_["subs"] and b_["subs"]) else "some subdialect shared"
            stat[f"{why}: one dialect file, not counted: {kind_}"] += 1
            return
        stat[f"{why}: counted" + ("" if a_["k"] != b_["k"] else " (one file, different subdialects)")] += 1
        if find(x) != find(y):
            par[find(y)] = find(x)
    pieces = {}
    for L_ in links:
        A = ends(L_["hw"], L_["hfiles"], L_["d"] or L_["mean"])
        B = ends(L_["w"], L_["files"], L_["mean"])
        if L_.get("eqline") and not L_.get("eqhw"):
            key = (L_["i"], L_["eqline"])
            A = pieces.get(key, [])
            pieces.setdefault(key, []).extend(B)
        for x in A:
            for y in B:
                join(x, y, "link")
    copies = collections.defaultdict(list)
    for i in S:
        copies[i.split("-", 1)[1]].append(i)
    for ids in copies.values():
        for n, x in enumerate(ids):
            for y in ids[n + 1:]:
                for p, t in enumerate(S[x]["tr"]):
                    for q, u in enumerate(S[y]["tr"]):
                        if t == u:
                            join((x, S[x]["sense"][p]), (y, S[y]["sense"][q]), "copy of one entry")
    comp = collections.defaultdict(list)
    for x in par:
        comp[find(x)].append(x)
    def skey(x):
        num = re.sub(r"^[A-Za-z]+-", "", x[0])
        return (num, order[S[x[0]]["k"]], x[1])
    have = collections.defaultdict(set)
    rows = []
    for g in comp.values():
        if len({n[0] for n in g}) < 2:
            continue
        first = min(g, key=skey)
        sid = f"{SWADESH_SET}:{first[0]}.{first[1] + 1}"
        label = collections.Counter(S[i]["tr"][n] for i, n in g if S[i]["tr"]).most_common(1)[0][0]
        rows.append((sid, label, len({n[0] for n in g})))
        for i, _ in g:
            have[i].add(sid)
    def nkey(v):
        a_, b_ = v.split(":", 1)[1].rsplit(".", 1)
        return (re.sub(r"^[A-Za-z]+-", "", a_), order[a_.split("-")[0]], int(b_))
    for i, ids in have.items():
        S[i]["el"].set("swadesh_id", ",".join(sorted(ids, key=nkey)))
    rows.sort(key=lambda r: nkey(r[0]))
    with rows_path.open("w", encoding="utf-8") as f:
        f.write("swadesh_id\tset\tlabel\n")
        for sid, label, _ in rows:
            f.write(f"{sid}\t{SWADESH_SET}\t{label}\n")
    for k_, v in sorted(stat.items()):
        report.append(("swadesh_id: " + k_, "", str(v)))
    many = sum(1 for v in have.values() if len(v) > 1)
    report.append(("swadesh_id: ids written", "", f"{len(rows)} ids on {len(have)} S ({many} S carry more than one)"))
    print(f"  swadesh_id: {len(rows):,} ids on {len(have):,} S ({many:,} carry more than one); largest group "
          f"{max((r[2] for r in rows), default=0)} S", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", type=Path, default=HERE / "source" / "namoh_entries.jsonl")
    ap.add_argument("--tables", type=Path, default=HERE / "tables")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rejected", type=Path, default=HERE / "rejected.tsv")
    ap.add_argument("--rejected-examples", type=Path, default=HERE / "rejected_examples.tsv")
    ap.add_argument("--report", type=Path, default=HERE / "build_report.tsv")
    ap.add_argument("--swadesh-rows", type=Path, default=HERE / "swadesh_rows.tsv",
                    help="the swadesh_id values this build writes, as rows for QC/validation/swadesh_registry.tsv")
    ap.add_argument("--root-steps", default="words,label,grams",
                    help="how to choose among several entries spelled like a root, in order: words (shared "
                         "words of the definitions), chars (shared characters), seq (shared character "
                         "stretches in order, longest first), grams (shared pieces of text of every length), label (same "
                         "variety label). "
                         "Default: words,label,grams (2026-12-15 page round 9, r-ties3 \"F. Shared pieces after label\").")
    a = ap.parse_args()

    L = [json.loads(l) for l in open(a.source, encoding="utf-8")]
    # one-word lines held back from the round-11 one-word A (they are halves of a line the site cut,
    # not sub-entry lines; a card in round 12). Checked against the source as loaded.
    held = {}
    for r in read_tsv(a.tables / "one_word_held.tsv"):
        n = int(r["entry"]) - 1
        if not (0 <= n < len(L)) or L[n]["name"] != r["headword"] or \
                (r["example"], r["zh"]) not in [(x["amis"], x["zh"]) for s in L[n]["senses"] for x in s["examples"]]:
            sys.exit(f"one_word_held.tsv: source entry {r['entry']} no longer prints {r['example']} {r['zh']}")
        held[(n, r["example"], r["zh"].strip()[:5])] = r
    held_used = set()
    qm_report = []
    # tables/quote_moves.tsv (2026-12-16 page round 18, q-marks "A"): the site cut a line so that its
    # opening quotation mark ended the text before (the definition or the previous line's Chinese) and
    # the Chinese's opening 「 ended the Amis. Each mark goes back to the start of its own text. Checked
    # against the source as loaded.
    for r in read_tsv(a.tables / "quote_moves.tsv"):
        n, si, j = int(r["entry"]) - 1, int(r["sense"]), int(r["example"])
        e = L[n] if 0 <= n < len(L) else None
        try:
            s = e["senses"][si]
            x = s["examples"][j]
            prev_ok = (s["definition"] if r["target"] == "def" else s["examples"][j - 1]["zh"]) == r["prev"]
        except (TypeError, IndexError, KeyError):
            prev_ok = False
        if not prev_ok or e["name"] != r["headword"] or (x["amis"] or "") != r["amis"] or (x["zh"] or "") != r["zh"]:
            sys.exit(f"quote_moves.tsv: source entry {r['entry']} {r['headword']} no longer prints {r['amis']!r}")
        if r["target"] == "def":
            s["definition"] = r["prev_new"]
        else:
            s["examples"][j - 1]["zh"] = r["prev_new"]
        x["amis"], x["zh"] = r["amis_new"], r["zh_new"]
        qm_report.append(("quotation marks moved back to their own text (round 18)", r["headword"],
                          f"{r['prev']} | {r['amis']} | {r['zh']} -> {r['prev_new']} | {r['amis_new']} | {r['zh_new']}"))
    labels = {r["label"]: r for r in read_tsv(a.tables / "labels.tsv")}
    none_row = labels["(no variety label)"]
    sub_order = []      # subdialect values in labels.tsv order, for a stable comma list
    for r in labels.values():
        if r["kind"] in ("variety", "ritual", "general"):
            for d in r["dialect"].split(","):
                if d not in DIALECT_ORDER:
                    sys.exit(f"labels.tsv: {r['label']}: unknown dialect {d}")
            if r["subdialect"] and r["subdialect"] not in sub_order:
                sub_order.append(r["subdialect"])
    W = Words(a.tables / "zh_function_words.txt")
    report = list(qm_report)   # (what, entry, detail)

    # 0. entries ruled out and headword corrections (tables, each row checked against the source so a
    #    changed source cannot silently miss a ruling)
    #    A rejected_entries.tsv row with an "entry" number drops that one entry only (a homograph with
    #    another meaning stays), and only while the source still has that headword with that first
    #    definition; its root links are left alone. A row without one drops every entry so spelled and
    #    removes the root links to it (round 1, e-affix).
    reject_rows = read_tsv(a.tables / "rejected_entries.tsv")
    corr_rows = read_tsv(a.tables / "form_corrections.tsv")
    by_entry = {}
    for r in reject_rows:
        if r.get("entry"):
            n = int(r["entry"]) - 1
            e = L[n] if 0 <= n < len(L) else None
            first = (e["senses"][0]["definition"] or "") if e and e["senses"] else ""
            if e is None or e["name"] != r["name"] or first != r["definition"]:
                sys.exit(f"rejected_entries.tsv: source entry {r['entry']} is no longer {r['name']} {r['definition']!r}")
            by_entry[n] = r
    by_name = [r for r in reject_rows if not r.get("entry")]
    present = {e["name"] for e in L}
    stale = [r["name"] for r in by_name + corr_rows if r["name"] not in present]
    if stale:
        sys.exit(f"rejected_entries.tsv / form_corrections.tsv name entries the source no longer has: {stale}")
    drop = {r["name"]: r for r in by_name}
    drop_row = {}                            # entry index -> the table row that dropped it
    fix = {r["name"]: r["corrected"] for r in corr_rows}
    dropped = set()
    for i, e in enumerate(L):
        if e["name"] in drop or i in by_entry:
            dropped.add(i)
            drop_row[i] = by_entry.get(i) or drop[e["name"]]
        if e["root"] in drop:
            report.append(("root link removed: the root is a rejected entry", e["name"], e["root"]))
            e["root"] = None
        if e["root"]:
            e["root"] = fix.get(e["root"], e["root"])
        if e["name"] in fix:
            report.append(("headword corrected", e["name"], fix[e["name"]]))
            e["name"] = fix[e["name"]]
        if e["root"] and " " in e["root"]:
            report.append(("root link removed: a root never has a space (V167)", e["name"], e["root"]))
            e["root"] = None
    # tables/headword_fixes.tsv (2026-12-16 page round 19, hw-odd and hw-letter "A"): one source entry per
    # row, checked against its printed name (and the definition named): "names" is the headword (" ‖ ":
    # one S per name, the same meanings; the second and later get the id "<entry>-h<n>"); "label" is a
    # page label the entry gains (likot(S: the S cut from its name); "definition" -> "definition_new" in
    # every sense of the entry so printed, with "note" as its TRANSL note and "equivalent" a word given as
    # its equivalent ("cacikcikan ＝ manaita"). 同 links and roots naming the old spelling follow it.
    hw_rename = {}
    for r in read_tsv(a.tables / "headword_fixes.tsv"):
        n = int(r["entry"]) - 1
        e = L[n] if 0 <= n < len(L) else None
        if e is None or e["name"] != r["name"] or \
                (r["definition"] and not any(s_["definition"] == r["definition"] for s_ in e["senses"])):
            sys.exit(f"headword_fixes.tsv: source entry {r['entry']} is no longer {r['name']!r} {r['definition']!r}")
        names = [q.strip() for q in r["names"].split("‖")]
        if r["definition"]:
            for s_ in e["senses"]:
                if s_["definition"] == r["definition"]:
                    s_["definition"] = r["definition_new"]
                    if r["note"]:
                        s_["note"] = "; ".join([q for q in [s_.get("note")] if q] + [r["note"]])
                    if r["equivalent"]:
                        s_.setdefault("synonyms", []).append({"type": "=", "text": r["equivalent"], "labels": []})
        if r["label"]:
            e["labels"] = e["labels"] + [r["label"]]
        if names[0] != e["name"]:
            hw_rename[e["name"]] = (names[0], r["label"])
        e["name"] = names[0]
        for m_, nm_ in enumerate(names[1:], 1):
            L.append(dict(copy.deepcopy(e), name=nm_, idn=f"{n + 1:05d}-h{m_}", src=n))
        report.append(("headword fixed (round 19, headword_fixes.tsv)", r["name"],
                       " ‖ ".join(names) + (f" | {r['definition']} -> {r['definition_new']}" if r["definition"] else "")
                       + (f" | notes: {r['note']}" if r["note"] else "") + (f" | label: {r['label']}" if r["label"] else "")
                       + (f" | equivalent: {r['equivalent']}" if r["equivalent"] else "")))
    for e in L:
        if e["root"] in hw_rename:
            e["root"] = hw_rename[e["root"]][0]
        for s_ in e["senses"]:
            for y in s_.get("synonyms", []):
                if y.get("text") in hw_rename:
                    new_, lab_ = hw_rename[y["text"]]
                    # a link printed like the name ("同 likot(S") carries the same cut code
                    if lab_ and lab_ not in (y.get("labels") or []):
                        y["labels"] = (y.get("labels") or []) + [lab_]
                    report.append(("同 link follows a corrected headword (round 19)", e["name"],
                                   f"{y['text']} -> {new_}" + (f" ({lab_})" if lab_ else "")))
                    y["text"] = new_
    # marks that are not part of a word (2026-12-16 page round 15, pol028-nonword note: "Definitely don't
    # include the `ⓐ`s or similar in the FORMs"): the site's homograph marks ("ri'iw ⓐ~"), its "~", the
    # circled numbers before the 19 "②halo'afo'afo" headwords, an "＝" left at the end ("liday ＝~"); and
    # a final "?" (one-word note: "Headwords don't end in question marks.")
    MARKS = re.compile(r"[\u2460-\u24ff\u3280-\u32ff~]")

    def unmark(w):
        return re.sub(r"\s{2,}", " ", re.sub(r"[\s＝=]+$", "", MARKS.sub(" ", w or ""))).strip()
    for i, e in enumerate(L):
        if i in dropped:
            continue
        new = unmark(e["name"]).rstrip("?？").strip()
        if new != e["name"]:
            report.append(("headword: marks removed", e["name"], new))
            e["name"] = new
        # 2026-12-16 page round 19, hw-dot "A. Take the "." off (rows as marked)": the site's own headwords
        # typed with a final "." ("hina'orad."); "..." stands for a word and stays
        if e["name"].endswith(".") and not e["name"].endswith("..."):
            report.append(("headword: final '.' removed (round 19, hw-dot)", e["name"], e["name"][:-1].rstrip()))
            e["name"] = e["name"][:-1].rstrip()
        if e["root"] and unmark(e["root"]).rstrip("?？") != e["root"]:
            e["root"] = unmark(e["root"]).rstrip("?？").strip()
        for s in e["senses"]:
            for y in s.get("synonyms", []):
                if MARKS.search(y.get("text") or ""):
                    report.append(("equivalent: marks removed", e["name"], f"{y['text']} -> {unmark(y['text'])}"))
                    y["text"] = unmark(y["text"])
    # entries whose every definition parenthesis goes to the TRANSL notes (round 6, def-labels note)
    note_all = set()
    for r in read_tsv(a.tables / "definition_notes.tsv"):
        n = int(r["entry"]) - 1
        if not (0 <= n < len(L)) or L[n]["name"] != r["name"]:
            sys.exit(f"definition_notes.tsv: source entry {r['entry']} is no longer {r['name']}")
        note_all.add(n)
    # the misa- prefix description (18 entries): checked against the text the source prints with it
    misa = {r["name"]: r for r in read_tsv(a.tables / "misa_patterns.tsv")}
    added_examples = {}                      # entry index -> [(amis, zh)]
    seen = set()
    for i, e in enumerate(L):
        r = misa.get(e["name"])
        if not r:
            continue
        seen.add(e["name"])
        printed = [(x["amis"], x["zh"]) for s in e["senses"] for x in s["examples"]]
        defs = " ".join(s["definition"] or "" for s in e["senses"])
        if r["action"] == "entry":
            if (r["headword"], r["definition"]) not in printed:
                sys.exit(f"misa_patterns.tsv: {e['name']}: the source no longer prints {r['headword']} {r['definition']}")
            e["name"], e["root"], e["labels"] = r["headword"], r["root"], e["labels"]
            e["senses"] = [{"definition": r["definition"], "examples": [], "synonyms": []}]
            report.append(("misa- description: the derived word becomes the entry", r["name"], r["headword"]))
        else:
            if r["action"] == "example":
                if (r["example_amis"], r["example_zh"]) not in printed and \
                        (r["example_amis"] + r["example_zh"]).replace(" ", "") not in defs.replace(" ", ""):
                    sys.exit(f"misa_patterns.tsv: {e['name']}: the source no longer prints {r['example_amis']}")
                added_examples[i] = [(r["example_amis"], r["example_zh"])]
            dropped.add(i)
            drop[e["name"]] = r
            report.append((f"misa- description: {r['action']}", r["name"], r["example_amis"]))
            e["senses"] = [{"definition": "", "examples": [], "synonyms": []}]
    missing = set(misa) - seen
    if missing:
        sys.exit(f"misa_patterns.tsv names entries the source no longer has: {sorted(missing)}")
    canon = {r["code"]: r["label"] for r in labels.values() if r["code"] and "（" in r["label"]}

    # 0c. headword lines the site split (2026-12-15 page round 7). The book prints a sense as
    #     "word(code) = word(code) … 中文" (its 凡例); the site sometimes cut such a line apart.
    #     hw-lines "A. A sense of the headword": an "=" word list among the examples that contains the
    #       headword is a sense: its Chinese becomes a definition (unless the entry already has it), the
    #       other words are kept as equivalents (sense "synonyms", type "="; not written to the XML).
    #     hw-eqdef "A. Put the line back together": a definition "=" takes the first example's Chinese,
    #       whose words become equivalents; "= word 中文" keeps 中文 and the word becomes an equivalent.
    #     hw-code "A. Give the sense to its variety": an example starting with a code the site cut at
    #       "(" ("N)= kecec") is a sense of that variety (a sentence after the code stays an example of
    #       it); a loan code (J, Z) only adds a note. A sense whose variety the entry does not have
    #       becomes its own S ("<file>-<n>-v<m>"), or the entry takes the variety when nothing else is left.
    code_rows = {}
    for r in labels.values():
        if r["code"] and r["kind"] != "drop":
            code_rows.setdefault(r["code"], r)
            code_rows.setdefault(r["code"].rstrip("."), r)
    if "T-A" in code_rows:
        code_rows.setdefault("A", code_rows["T-A"])   # hw-code card: sapay's "A)" is the end of "(T A)"

    def is_hw(w, name):
        """A word of an "=" line is the headword: letter case and the imperative "!" ignored
        ("hawangen = 'awasen" on the page of hawangen!)."""
        return w.lower().rstrip("!").strip() == name.lower().rstrip("!").strip()

    def resolve(codes):
        var, notes, unknown = [], [], []
        for c in codes:
            r = code_rows.get(c)
            if r is None:
                unknown.append(c)
            elif r["kind"] in ("variety", "ritual", "general"):
                var.append(r["label"])
            else:
                notes.append(r["note"] or r["label"])
        return var, notes, unknown

    def where(labs):
        """The (dialect, subdialect) places labels put an entry in, as step 1 files it: an entry
        with no variety label is in the "(no variety label)" row's place (Xiuguluan, 秀姑巒)."""
        out = set()
        for lab in labs:
            r = labels.get(lab)
            if r and r["kind"] in ("variety", "ritual", "general"):
                out |= {(d, r["subdialect"]) for d in r["dialect"].split(",")}
        return out or {(d, none_row["subdialect"]) for d in none_row["dialect"].split(",")}

    # round 18, dialect-inherit (2026-12-16 chat, "Question 2: Yes, covered." = the card's "A. Inherit: take
    # the root's dialect when it is exactly one"): an entry with no dialect label whose root field names a
    # spelling all of whose entries are in one dialect takes that dialect (with their subdialects). The
    # roots in Xiuguluan change nothing (an entry with no label is there already).
    VK = ("variety", "ritual", "general")
    place_label = {}
    for lab, r in labels.items():
        if r["kind"] == "variety":
            for d in r["dialect"].split(","):
                place_label.setdefault((d, r["subdialect"]), lab)
    by_nm = collections.defaultdict(list)
    for i, e in enumerate(L):
        if i not in dropped:
            by_nm[e["name"]].append(i)
    inherit_n = collections.Counter()
    for i, e in enumerate(L):
        if i in dropped or any(labels.get(l, {}).get("kind") in VK for l in e["labels"]):
            continue
        r = e["root"]
        js = [j for j in by_nm.get(r or "", []) if j != i]
        if not r or r == e["name"] or not js:
            continue
        ds = set().union(*({d for d, _ in where(L[j]["labels"])} for j in js))
        if len(ds) != 1 or ds == {none_row["dialect"]}:
            continue
        places = sorted(set().union(*(where(L[j]["labels"]) for j in js)))
        new_labs = list(dict.fromkeys(place_label[p_] for p_ in places if p_ in place_label))
        if not new_labs:
            sys.exit(f"dialect-inherit: no variety label for {places} ({e['name']})")
        e["labels"] = list(e["labels"]) + new_labs
        inherit_n[next(iter(ds))] += 1
        report.append(("dialect-inherit: an entry with no label takes its root's dialect (round 18)", e["name"],
                       f"root {r} -> {', '.join(new_labs)}"))
    print(f"  dialect-inherit: {sum(inherit_n.values())} entries take their root's dialect {dict(inherit_n)}", file=sys.stderr)

    # demak's "N)。㊁" (round 8, hw-demak B): rows checked against the source
    frag_drop = {}
    for r in read_tsv(a.tables / "fragment_drops.tsv"):
        n = int(r["entry"]) - 1
        if not (0 <= n < len(L)) or L[n]["name"] != r["headword"] or \
                (r["example"], r["zh"]) not in [(x["amis"], x["zh"]) for s in L[n]["senses"] for x in s["examples"]]:
            sys.exit(f"fragment_drops.tsv: source entry {r['entry']} no longer prints {r['example']} {r['zh']}")
        frag_drop[(n, r["example"])] = r
    early_dropped_examples = []              # (entry index, headword, example, reason)

    # haherher (round 9, hw-quote A): a definition the site cut at a quotation mark; the "example" after
    # it holds the rest. tables/definition_joins.tsv rows are checked against the source.
    for r in read_tsv(a.tables / "definition_joins.tsv"):
        n = int(r["entry"]) - 1
        hit = None
        if 0 <= n < len(L) and L[n]["name"] == r["headword"]:
            for s in L[n]["senses"]:
                xs = [x for x in s["examples"] if (x["amis"], x["zh"]) == (r["example"], r["zh"])]
                if s["definition"] == r["definition"] and (xs or not r["example"]):
                    hit = (s, xs[0] if xs else None)     # no example: the same cut definition (samoro, round 10)
        if not hit:
            sys.exit(f"definition_joins.tsv: source entry {r['entry']} no longer prints {r['definition']} + {r['example']}")
        hit[0]["definition"] = r["joined"]
        if hit[1] is not None:
            hit[0]["examples"].remove(hit[1])
        report.append(("hw-quote: definition put back together", r["headword"], r["joined"]))

    # definitions and lines the site cut at a quotation mark (2026-12-16 page round 15, one-word note: "All
    # the ones labeled as coming from "other" and having a quotation mark in them (or two) are almost
    # certainly broken parses. Please see if they can be repaired."): tables/quote_joins.tsv, one row per
    # chain, checked against the source. target "def": the pieces end the definition; "prev": they end
    # the Chinese of the example line before them.
    # tables/sentence_joins.tsv, same columns (2026-12-16 page round 16, cut-neg "A"): definitions the site
    # cut around a negation word, "（詞前常置禁止詞" + "aka | 連用表示不要搶奪）。"
    def join_hit(e_, r, pieces):
        hit = None
        for s in e_["senses"]:
            xs = s["examples"]
            for j in range(len(xs) - len(pieces) + 1):
                if [(x_["amis"], x_["zh"]) for x_ in xs[j:j + len(pieces)]] == pieces and \
                        (s["definition"] or "") == r["definition"] and \
                        ((r["target"] == "def" and j == 0) or (r["target"] == "prev" and j > 0 and xs[j - 1]["zh"] == r["head"])):
                    hit = (s, j)
        return hit
    # tables/formula_drops.tsv, same columns but "joined" (2026-12-16 page round 17, cut-formula note: "Drop all of
    # these"): a word-building formula the site cut in the middle ("ci + | 人名 + | an = | 地名。如"); the line
    # it started from (target "prev") or the definition (target "def") leaves with its pieces
    for tbl, r in [(q, r) for q in ("quote_joins.tsv", "sentence_joins.tsv", "formula_drops.tsv") for r in read_tsv(a.tables / q)]:
        n = int(r["entry"]) - 1
        pieces = [tuple(q.split(" | ", 1)) for q in r["pieces"].split(" ‖ ")]
        hit = None
        if 0 <= n < len(L) and L[n]["name"] in (r["headword"], unmark(r["headword"]).rstrip("?？").strip()):
            hit = join_hit(L[n], r, pieces)
        if not hit:
            sys.exit(f"{tbl}: source entry {r['entry']} no longer prints {r['pieces']}")
        hits = [(n, hit)]
        if tbl == "sentence_joins.tsv":
            # the book prints some entries twice word for word (katahafikod 7835 and 7836): every copy
            hits += [(m, h) for m, e_ in enumerate(L) if m != n and e_["name"] == L[n]["name"]
                     for h in [join_hit(e_, r, pieces)] if h]
        if tbl == "formula_drops.tsv":
            (m, (s, j)), = hits
            gone = s["examples"][j - 1:j + len(pieces)] if r["target"] == "prev" else s["examples"][j:j + len(pieces)]
            for x_ in gone:
                early_dropped_examples.append((m, L[m]["name"], x_["amis"], "a piece of a word-building formula; " + r["ruling"]))
            if r["target"] == "prev":
                del s["examples"][j - 1:j + len(pieces)]
                d0 = s["definition"] or ""
                if j == 1 and re.search(r"[（(]\s*即?\s*$", d0):
                    # the formula was a bracket opened at the end of the definition ("哥哥（姊姊）（受格）。（" +
                    # "ci + 親屬稱謂 + -an形成受格）。"): the bracket goes with it
                    s["definition"] = re.sub(r"\s*[（(]\s*即?\s*$", "", d0)
                    if not s["definition"].endswith(("。", "）", ")")):
                        s["definition"] += "。"
                    report.append(("formula: the bracket it opened leaves the definition", L[m]["name"], f"{d0} -> {s['definition']}"))
            else:
                s["definition"] = ""
                del s["examples"][j:j + len(pieces)]
            report.append(("formula: dropped (round 17)", L[m]["name"], f"entry {m + 1}: "
                           + (f"{gone[0]['amis']} | {gone[0]['zh']} ‖ " if r["target"] == "prev" else f"definition {r['definition']} ‖ ")
                           + r["pieces"]))
            continue
        for m, (s, j) in hits:
            if r["target"] == "def":
                s["definition"] = r["joined"]
            else:
                s["examples"][j - 1]["zh"] = r["joined"]
            del s["examples"][j:j + len(pieces)]
            report.append(("quote-cut: pieces put back together" if tbl == "quote_joins.tsv" else
                           "sentence_joins.tsv: definition or line put back together (rounds 16-17)", L[m]["name"],
                           f"entry {m + 1}: {r['pieces']} -> {r['joined']}"))

    # definitions decided on the round-15 page (defs-amis rows r001-r013): tables/definition_fixes.tsv,
    # checked against the source; an "equivalent" becomes one of the sense (pol028: its own entry)
    for r in read_tsv(a.tables / "definition_fixes.tsv"):
        n = int(r["entry"]) - 1
        ss = [s for s in L[n]["senses"] if s["definition"] == r["definition"]] if 0 <= n < len(L) else []
        if not ss:
            sys.exit(f"definition_fixes.tsv: source entry {r['entry']} no longer has the definition {r['definition']}")
        # the card showed one row per TRANSL: every entry so spelled with this definition changes
        ss = [s for e_ in L if e_["name"] == L[n]["name"] for s in e_["senses"] if s["definition"] == r["definition"]]
        for s in ss:
            s["definition"] = r["definition_new"]
        if r["equivalent"]:
            ss[0].setdefault("synonyms", []).append({"type": "又稱", "text": r["equivalent"], "labels": []})
        report.append(("definition fixed (round 15)", L[n]["name"], f"{r['definition']} -> {r['definition_new']}"
                       + (f"; equivalent {r['equivalent']}" if r["equivalent"] else "")))

    # 參閱附錄 pointers in the example lines (round 4, def-eq note: "（參閱附錄Ⅰ.人稱代名詞）。" <-- this phrase
    # is dictionary navigation and can be dropped everywhere"; until round 12 only the definitions had it):
    # the pointer leaves an example's Chinese, and a line that is only the pointer's tail, cut off where
    # the site cut "附錄 I" ("I | 人稱代名詞）。" after "…（參閱附錄"), is dropped.
    for i, e in enumerate(L):
        for s in e["senses"]:
            out, prev = [], s["definition"] or ""
            for x in s["examples"]:
                z = x["zh"] or ""
                if (x["amis"] or "").strip() in ("I", "Ⅰ") and re.fullmatch(r"(人稱)?代名詞）。", z.strip()) \
                        and prev.rstrip().endswith("參閱附錄"):
                    early_dropped_examples.append((i, e["name"], x["amis"], "the tail of a 參閱附錄 pointer; 2026-12-15 "
                                                   "page round 4, def-eq note: \"can be dropped everywhere\""))
                    report.append(("參閱附錄 pointer: tail line dropped", e["name"], f"{x['amis']} | {z}"))
                    prev = z
                    continue
                prev = z
                new = TX.drop_appendix(z)
                if new != z:
                    report.append(("參閱附錄 pointer removed from an example", e["name"], f"{z} -> {new}"))
                    x["zh"] = new
                out.append(x)
            s["examples"] = out

    # lines the site cut at a parenthesis (round 10, ex-cut note: "glue back together and then parse
    # correctly ... If you can't, then drop"): tables/cut_lines.tsv, one row per piece, checked against
    # the source. glue_prev: the piece ends the Chinese of the example before it; head_prev / head_def:
    # its head ("I ）", "pohaw）") ends the example before / the definition, the rest stays an example;
    # move: a "（" left on the Amis side moves to the Chinese; close / stray: the Amis is given whole
    # (an "(=" closed after its "=" words, then dropped like every "(= …)"; a stray ")" removed); drop.
    # Round 12 adds: glue_def (a one-word line ends the definition: cut-glue A); short ("cay | 是" +
    # "cacay | 的簡讀法。": both lines leave, the short form is an equivalent: cut-short A); note (a
    # statement about the headword goes to its TRANSL notes: cut-stmt B); alt (a sentence the book gives
    # with one word two ways, written out as two "="-separated sentences with trailing codes, so that the
    # round-5 split makes one S per variety: split-alt A).
    for r in read_tsv(a.tables / "cut_lines.tsv"):
        n = int(r["entry"]) - 1
        hit = None
        act = r["action"]
        if act == "short_def":
            # round 13, short2 A: "七 = pi, pi是七的簡讀法。" -> 「七。」, pi an equivalent of the headword
            ss = [s for s in L[n]["senses"] if s["definition"] == r["target"]] \
                if 0 <= n < len(L) and L[n]["name"] == r["headword"] else []
            if not ss:
                sys.exit(f"cut_lines.tsv: entry {r['entry']}: the definition is no longer {r['target']}")
            ss[0]["definition"] = r["target_new"]
            ss[0].setdefault("synonyms", []).append({"type": "=", "text": r["example_new"], "labels": []})
            report.append(("ex-cut: short_def", L[n]["name"], f"{r['target']} -> {r['target_new']}; equivalent {r['example_new']}"))
            continue
        if 0 <= n < len(L) and L[n]["name"] == r["headword"]:
            for s in L[n]["senses"]:
                for j, x in enumerate(s["examples"]):
                    if (x["amis"], x["zh"]) == (r["example"], r["zh"]):
                        hit = (s, j, x)
        if not hit:
            sys.exit(f"cut_lines.tsv: source entry {r['entry']} no longer prints {r['example']} | {r['zh']}")
        s, j, x = hit
        if act in ("short1", "absorb", "drop2"):
            # short1 (round 13, short2 A): "nem | 是六的簡讀法。" leaves, nem an equivalent of the headword;
            # absorb (stmt-cont A): the line was joined into the note before it; drop2 (contains-far note)
            s["examples"].pop(j)
            if act == "short1":
                s.setdefault("synonyms", []).append({"type": "=", "text": r["target_new"], "labels": []})
            else:
                early_dropped_examples.append((n, L[n]["name"], x["amis"], r["ruling"]))
            report.append((f"ex-cut: {act}", L[n]["name"], f"{r['example']} | {r['zh']} -> "
                           + (f"equivalent {r['target_new']}" if act == "short1" else "dropped")))
            continue
        if act in ("rewrite", "rewrite_eq", "loan", "split_coded", "contains_add"):
            # round 13: ex-code-cut A (rewrite; rewrite_eq: a word cut onto the sentence is an equivalent
            # of the sense, with its own Chinese; split_coded: one S per part, placed by its code),
            # ex-code-loan A (loan: the Z leaves the text, the FORM is noted), contains-far B (contains_add)
            if act == "split_coded":
                s["examples"][j:j + 1] = [dict(x, amis=part.strip(), zh=r["zh_new"], coded=True)
                                          for part in r["example_new"].split("‖")]
            elif act == "contains_add":
                x["force_contains"] = True
            else:
                x["amis"], x["zh"] = r["example_new"], r["zh_new"]
                if act == "loan":
                    x["fnote"] = r["target_new"]
                if act == "rewrite_eq":
                    (_, w_, c_), = TX.split_sides(r["target_new"])
                    s.setdefault("synonyms", []).append({"type": "=", "text": w_, "labels": c_, "zh": r["target"]})
            report.append((f"ex-cut: {act}", L[n]["name"], f"{r['example']} | {r['zh']} -> "
                           f"{r['example_new']} | {r['zh_new']}" + (f" ({r['target_new']})" if r['target_new'] else "")))
            continue
        if act in ("glue_prev", "head_prev"):
            if j == 0 or s["examples"][j - 1]["zh"] != r["target"]:
                sys.exit(f"cut_lines.tsv: entry {r['entry']}: the line before {r['example']} is no longer {r['target']}")
            s["examples"][j - 1]["zh"] = r["target_new"]
        elif act in ("head_def", "glue_def"):
            if s["definition"] != r["target"] or (act == "glue_def" and j != 0):
                sys.exit(f"cut_lines.tsv: entry {r['entry']}: the definition is no longer {r['target']}")
            s["definition"] = r["target_new"]
        if act in ("glue_prev", "glue_def", "drop"):
            s["examples"].pop(j)
            if act == "drop":
                early_dropped_examples.append((n, L[n]["name"], x["amis"],
                                               f"a piece of a description the site cut at a parenthesis; {r['ruling']}"))
        elif act == "short":
            # round 12, cut-short A: "cay | 是" + "cacay | 的簡讀法。" is one statement, "cay is the short
            # form of cacay"; both lines leave and the short form is an equivalent of the sense (as d-kamo2)
            pair = [q for q in (j - 1, j + 1) if 0 <= q < len(s["examples"]) and
                    f"{s['examples'][q]['amis']} | {s['examples'][q]['zh']}" == r["target"]]
            if not pair:
                sys.exit(f"cut_lines.tsv: entry {r['entry']}: no line {r['target']} next to {r['example']}")
            for q in sorted([j, pair[0]], reverse=True):
                s["examples"].pop(q)
            s.setdefault("synonyms", []).append({"type": "=", "text": r["target_new"], "labels": []})
        elif act == "note":
            # round 12, cut-stmt B: a statement about the headword goes to the TRANSL notes of its sense;
            # round 15, motep A: words it names as equivalents of the headword in example_new ("‖")
            s["examples"].pop(j)
            s.setdefault("stmt_notes", []).append(r["target_new"])
            for w_ in [q.strip() for q in r["example_new"].split("‖") if q.strip()]:
                s.setdefault("synonyms", []).append({"type": "=", "text": w_, "labels": []})
        elif act == "split":
            # round 15, one-word r472: one line holding two words with their meanings ("a∕b | x∕y")
            s["examples"][j:j + 1] = [dict(x, amis=a_.strip(), zh=z_.strip(), keep_case=True) for a_, z_ in
                                      zip(r["example_new"].split("‖"), r["zh_new"].split("‖"))]
        elif act in ("head_prev", "head_def", "move", "close", "stray", "alt"):
            x["amis"], x["zh"] = r["example_new"], r["zh_new"]
        else:
            sys.exit(f"cut_lines.tsv: unknown action {act}")
        report.append((f"ex-cut: {act}", L[n]["name"],
                       f"{r['example']} | {r['zh']} -> " + (r["target_new"] if act in ("glue_prev", "glue_def") else
                                                            "dropped" if act == "drop" else
                                                            f"dropped with {r['target']}; equivalent {r['target_new']}"
                                                            if act == "short" else
                                                            f"TRANSL notes: {r['target_new']}" if act == "note" else
                                                            f"split: {r['example_new']} | {r['zh_new']}" if act == "split" else
                                                            f"{r['example_new']} | {r['zh_new']}")))

    # a sense number cut onto the Amis side ("Caay katama ㊀" | "不對，這不是我的。㊁…"; round 15,
    # pol028-nonword note: "Definitely don't include the `ⓐ`s or similar in the FORMs. And make sure they
    # are handled correctly"): it goes back to the front of the Chinese it numbers (after the tables above)
    for e in L:
        for s in e["senses"]:
            for x in s["examples"]:
                m = re.fullmatch(r"([A-Za-z'^][^\u3280-\u3289]*?)\s*([\u3280-\u3289]+)\s*", x.get("amis") or "", re.S)
                if m and re.search(r"[A-Za-z]{2}", m.group(1)):
                    report.append(("sense number moved from the Amis to the Chinese", e["name"],
                                   f"{x['amis']} | {x['zh']} -> {m.group(1).strip()} | {m.group(2)}{x['zh'] or ''}"))
                    x["amis"], x["zh"] = m.group(1).strip(), m.group(2) + (x["zh"] or "")

    # definitions with Amis text inside (2026-12-16 page round 16, defs-* cards): tables/definition_cuts.tsv,
    # one row per headword and definition as it reads at this point (after the joins above), quotation marks
    # and spaces aside. "cut": TX.cut_definition; the Chinese before the Amis stays the definition and each
    # Amis stretch with its Chinese becomes an example line at the start of the sense, so the rules below
    # treat it like every other line (a one-word line gives its meaning to the word's entry or a new one).
    # A Chinese numbered ㊀ ㊁ is several readings (defs-phrase note: "Handle the ㊀s correctly!"): a word
    # gets one line per reading, a sentence one line with several translations. "tail" (defs-nozh note: "This
    # is a clear misparse. But if you can't glue it back together, go ahead and drop the trailing Amis
    # word."): the definition ends with a word whose line the site cut; the entry's next sense is that line's
    # Chinese, so the word and the next sense become one example line, followed by the next sense's
    # examples; with no next sense the word is dropped. "note": the text in the note column leaves the
    # definition for its TRANSL notes.
    QN = str.maketrans({c: '"' for c in "“”＂‘’「」"})
    def qnorm(t):
        return re.sub(r"\s+", "", (t or "").translate(QN))
    dcuts = {(r["headword"], qnorm(r["definition"])): r for r in read_tsv(a.tables / "definition_cuts.tsv")}
    # tables/definition_rewrites.tsv (2026-12-16 page round 17: cut-wrong, neg-left, sero, nika, miwarih, p27):
    # the definition as it reads here, the definition it becomes, a TRANSL note, example lines put at the start
    # of the sense ("amis | 中文" ‖ …) and equivalents ("= word(code) | 中文 | note" ‖ "同 word" ‖ …; a word's
    # 中文 defaults to the new definition). These then go through every later step like any other.
    for r in read_tsv(a.tables / "definition_rewrites.tsv"):
        k_ = (r["headword"], qnorm(r["definition"]))
        if k_ in dcuts:
            sys.exit(f"definition_rewrites.tsv: {r['headword']} is in definition_cuts.tsv too")
        dcuts[k_] = dict(r, action="rewrite")
    dcuts_used = set()
    def cut_lines_of(pairs):
        out = []
        for am, zh in pairs:
            rd = TX.readings(zh)
            if len(rd) > 1 and len(am.split()) == 1:
                out += [{"amis": am, "zh": z_} for z_ in rd]
            elif len(rd) > 1:
                out.append({"amis": am, "zh": rd[0], "readings": rd})
            else:
                out.append({"amis": am, "zh": zh or None})
        return out
    def apply_dcuts():
        for e in L:
            senses = e["senses"]
            # a one-word example line that became its word's entry with this Chinese as its meaning (moyo':
            # step 0b cut "moyo' | 一瘸一拐地走。Moyo' kora …" from loyo''s definition): the Chinese is cut
            for s in senses:
                new_x = []
                for x in s["examples"]:
                    r = dcuts.get(((x.get("amis") or "").strip(), qnorm(x.get("zh"))))
                    cut = TX.cut_definition(x["zh"]) if r and r["action"] == "cut" else None
                    if cut and cut[0]:
                        dcuts_used.add((r["headword"], qnorm(r["definition"])))
                        new_x += [dict(x, zh=cut[0])] + cut_lines_of(cut[1])
                        report.append(("definition: Amis cut into example lines (round 16)", r["headword"],
                                       f"{x['zh']} -> {cut[0]} | " + " ‖ ".join(f"{am} | {zh}" for am, zh in cut[1])))
                    else:
                        new_x.append(x)
                s["examples"] = new_x
            si = 0
            while si < len(senses):
                s = senses[si]
                r = dcuts.get((e["name"], qnorm(s["definition"])))
                if not r:
                    si += 1
                    continue
                dcuts_used.add((r["headword"], qnorm(r["definition"])))
                old = s["definition"]
                if r["action"] == "rewrite":
                    s["definition"] = r["definition_new"]
                    if r["note"]:
                        s["note"] = "; ".join([q for q in [s.get("note")] if q] + [r["note"]])
                    pairs_ = [[q.strip() for q in (l_ + " | ").split(" | ", 1)] for l_ in r["lines"].split(" ‖ ") if l_.strip()]
                    for am_, zh_ in pairs_:
                        if not zh_.strip(" |"):
                            # round 18 (defs-eq-phrase): a line with no Chinese of its own cannot be an S
                            early_dropped_examples.append((L.index(e), e["name"], am_, "a line with no Chinese of its own "
                                                           "(or a frame with a gap), cut from a definition: cannot be an S; " + r["ruling"]))
                    s["examples"] = cut_lines_of([(am_, zh_.strip(" |").strip()) for am_, zh_ in pairs_ if zh_.strip(" |")]) + s["examples"]
                    added_ = []
                    for q in [q.strip() for q in r["equivalents"].split(" ‖ ") if q.strip()]:
                        typ, rest = q.split(" ", 1)
                        w_, zh_, nt_ = (rest.split(" | ") + ["", ""])[:3]
                        (_, w_, c_), = TX.split_sides(w_.strip())
                        y = {"type": typ, "text": w_, "labels": c_}
                        if zh_.strip():
                            y["zh"] = zh_.strip()
                        if nt_.strip():
                            y["note"] = nt_.strip()
                        if re.sub(r"[!^:?.,]", "", w_.lower()).strip() == re.sub(r"[!^:?.,]", "", e["name"].lower()).strip():
                            # round 18 (defs-eq-phrase): an "=" side that is the headword itself gives the headword
                            # this meaning: in its own entry when the code names its own dialect (or a loan, or
                            # nothing), else an entry of that dialect (joined to the one there, if any)
                            var_, notes_, _ = resolve(c_)
                            if {d_ for d_, _ in where(var_)} <= {d_ for d_, _ in where(e["labels"])} or not var_:
                                ns_ = {"definition": y.get("zh") or s["definition"], "examples": [], "synonyms": []}
                                if notes_ or y.get("note"):
                                    ns_["note"] = "; ".join(notes_ + ([y["note"]] if y.get("note") else []))
                                added_.append(ns_)
                                continue
                            y["self"] = True
                        if "page round 18" in r["ruling"]:
                            # round 18 (defs-eq-phrase, "X gains …"): the word's meanings from this row make one
                            # entry, joined to the entry of its spelling in the file if there is one
                            y["self"], y["group"] = True, f"{r['headword']}|{r['definition']}"
                        s.setdefault("synonyms", []).append(y)
                    for n_, ns_ in enumerate(added_, 1):
                        senses.insert(si + n_, ns_)
                    if added_:
                        report.append(("definition rewritten (round 18): the headword gains meanings", e["name"],
                                       " | ".join(x_["definition"] for x_ in added_)))
                    report.append(("definition rewritten (definition_rewrites.tsv)", e["name"], f"{old} -> {r['definition_new'] or '(none)'}"
                                   + (f" | notes: {r['note']}" if r["note"] else "") + (f" | lines: {r['lines']}" if r["lines"] else "")
                                   + (f" | equivalents: {r['equivalents']}" if r["equivalents"] else "")))
                    if not s["definition"] and not s["examples"] and si + 1 < len(senses):
                        # a sense left with only a note (nika's introduction): the note goes to the next sense
                        nx = senses[si + 1]
                        nx["note"] = "; ".join([q for q in [s.get("note"), nx.get("note")] if q])
                        nx.setdefault("synonyms", []).extend(s.get("synonyms", []))
                        senses.pop(si)
                        report.append(("definition rewritten (round 17): the note goes to the next sense", e["name"], s.get("note") or ""))
                        continue
                    si += 1
                    continue
                if r["action"] == "note":
                    pat = "".join('["“”＂‘’「」]' if c in '"“”＂‘’「」' else re.escape(c) for c in r["note"])
                    m_ = re.search(pat, old)
                    if not m_:
                        sys.exit(f"definition_cuts.tsv: {r['headword']}: the note text is not in {old}")
                    s["definition"] = re.sub(r"\s{2,}", " ", old[:m_.start()] + old[m_.end():]).strip().rstrip("，、,").strip()
                    # round 17 (neg-left note: "is a usage note, goes in a note attribute"): a note printed in
                    # brackets leaves them
                    nt_ = re.sub(r"^（(.*)）$", r"\1", m_.group().strip())
                    s["note"] = "; ".join([q for q in [s.get("note")] if q] + [nt_])
                    report.append(("definition: text to the TRANSL notes (round 16)", e["name"], f"{old} -> {s['definition']} | notes: {r['note']}"))
                    si += 1
                    continue
                cut = TX.cut_definition(old)
                if not cut or not cut[0]:
                    sys.exit(f"definition_cuts.tsv: {r['headword']}: no Chinese before the Amis in {old}")
                head, pairs = cut
                if r["action"] == "tail":
                    word = pairs[-1][0]
                    if pairs[-1][1]:
                        sys.exit(f"definition_cuts.tsv: {r['headword']}: the last Amis in {old} has Chinese after it")
                    lines = cut_lines_of(pairs[:-1])
                    if si + 1 < len(senses):
                        if senses[si + 1].get("synonyms"):
                            sys.exit(f"definition_cuts.tsv: {r['headword']}: the next sense has links (同, =); not glued")
                        nx = senses.pop(si + 1)
                        lines += [{"amis": word, "zh": nx["definition"]}] + nx["examples"]
                        how = f"with the next sense 「{nx['definition']}」 ({len(nx['examples'])} example(s) moved with it)"
                    else:
                        how = "no next sense: the word is dropped"
                    s["definition"] = head
                    s["examples"] = lines + s["examples"]
                    report.append(("definition: trailing word put back with its line (round 16)", e["name"], f"{old} -> {head} | {word} {how}"))
                else:
                    s["definition"] = head
                    s["examples"] = cut_lines_of(pairs) + s["examples"]
                    report.append(("definition: Amis cut into example lines (round 16)", e["name"],
                                   f"{old} -> {head} | " + " ‖ ".join(f"{am} | {zh}" for am, zh in pairs)))
                si += 1

    # first pass here; definitions that only take their printed shape in step 0b below are met there
    apply_dcuts()

    # derived-word headwords printed with a capital at the start of the line (round 9, hw-caps A)
    name_fix = {}
    for r in read_tsv(a.tables / "derived_name_corrections.tsv"):
        n = int(r["root_entry"]) - 1
        if not (0 <= n < len(L)) or L[n]["name"] != r["root"]:
            sys.exit(f"derived_name_corrections.tsv: source entry {r['root_entry']} is no longer {r['root']}")
        name_fix[(n, r["printed"])] = r["corrected"]
    name_fix_used = set()

    # 0d. "=" lines for a derived word printed under its root (2026-12-15 page round 8). The site took
    #     a headword only from bold type, so an unbolded sub-entry line "makori(N) = makodic(Sn) 患皮膚病"
    #     under kori became an example. A "=" word list without the headword whose first word contains
    #     the headword, or whose first word's entry names the headword as root, is such a line.
    #     hw-derived "A. A sense of the derived word; new entries too": the line leaves the root's
    #       examples; its Chinese becomes a sense of the same-spelling entry whose definitions share most
    #       words with it (first in source order on a tie), placed by its code as in 0c, unless that entry
    #       already has it (then equivalents only); a word with no entry gets an S "<file>-<root>-d<m>",
    #       root = the headword, in the file its code names or the root's file.
    #     hw-derived-ex "A. Move the 107": the sentences after the line (to the next "=" line or the end of
    #       the sense) that contain one of its words go with it.
    def norm_w(w):
        return re.sub(r"[!^:]", "", (w or "").lower()).strip()

    def toks(s_):
        return {re.sub(r"[^a-z'^:]", "", w.lower()) for w in re.split(r"[\s,.!?;:，。！？]+", s_ or "")}

    byname = collections.defaultdict(list)
    for j, e in enumerate(L):
        if j not in dropped:
            byname[e["name"].lower()].append(j)

    #     one-word "A. The two clear groups" (round 11): an example that is one word (parentheses aside)
    #       is a sub-entry line the site lost the bold of when the word is the headword itself, or a word
    #       whose own entry names the headword as its root. It is handled as hw-derived above: the line
    #       leaves the examples, its Chinese becomes a sense of that entry (the headword's own, for the
    #       headword itself) unless the entry already has it, a code puts the sense in that variety, and
    #       the sentences after it that use the word go with it. Words are compared as on the round-11
    #       card: letter case and ! ^ : ? . , ignored.
    def nrm1(w):
        return re.sub(r"[!^:?.,]", "", (w or "").lower()).strip()

    byform1 = collections.defaultdict(list)
    for j, e in enumerate(L):
        if j not in dropped:
            byform1[nrm1(e["name"])].append(j)

    def one_word(i, a_):
        """("head" | "derived", word, codes, entries naming the headword as root) or None."""
        if TX.eq_kind(a_) or TX.code_fragment(a_):
            return None
        core = re.sub(r"\s*[(（][^)）]*[)）]", "", a_).strip()
        if len(core.split()) != 1:
            return None
        w, h = nrm1(core), nrm1(L[i]["name"])
        if not w or not h:
            return None
        sides1 = TX.split_sides(a_)
        codes = sides1[0][2] if len(sides1) == 1 else []
        if w == h:      # a dropped entry (an affix) keeps no senses, so its lines stay examples
            return ("head", core, codes, [i]) if i not in dropped else None
        js = [j for j in byform1.get(w, []) if j != i and nrm1(L[j]["root"]) == h]
        if js:
            return "derived", core, codes, js
        if h in w and re.fullmatch(r"[A-Za-z'^:\-]+", core):    # a word, not a cut piece ("po。kinamo^tep") or a "+" line
            # contains A (round 12) + note "only a new meaning if the meaning is similar to one of the
            # existing meanings (use one of our stronger tests for meaning similarity)": a word containing
            # the headword. No entry of its own: a new "-d" entry. An entry of its own: the line goes to
            # it only when similar() finds one of its meanings close; otherwise it stays an example.
            own = [j for j in byform1.get(w, []) if j != i]
            if not own:
                return "contains-new", core, codes, []
            return "contains-entry", core, codes, own
        return None

    neg_seen = set()
    neg_apart = {(r["headword"], r["line"], r["zh"]) for r in read_tsv(a.tables / "negation_apart.tsv")}
    neg_apart_used = set()

    def neg_flag(how, word, mine, j, theirs):
        """negation rule (maintainer, 2026-12-16): "It should be used to flag things that would otherwise
        merge for a double-check. It should not prevent merging." A merge is flagged when a phrase is negated in
        a meaning on one side and present, not negated, in a meaning on the other (round 15); nothing is changed.
        Called where a merge happens: a line becoming a sense of an entry, an entry joined into another."""
        # round 15, negation note: "we are looking for pairs of "X" and "neg X" ... if a phrase appears in
        # both glosses but is negated in one, that is what is flagged" (namoh_text.negation_pair)
        ph = next((p_ for d1 in mine for d2 in theirs if (d1 or "").strip() and (d2 or "").strip()
                   for p_ in [TX.negation_pair(d1, d2)] if p_), None)
        key = (how, word, tuple(mine), j)
        if ph and key not in neg_seen:
            neg_seen.add(key)
            report.append(("negation: merged, X and not-X: flagged for a double-check", word,
                           f"{how} | X = {ph} | 「{' / '.join(mine)}」 -> entry {j + 1} {L[j]['name']} 「{' / '.join(theirs)}」"))

    def similar(z, j):
        """the r-pooled character test (round 4 note: "at least 33% of characters found in the shorter
        gloss set are found in the longer"), one meaning at a time: True when, for some definition of
        entry j, at least 33% of the Chinese characters of the smaller set (function words aside) are in
        the other; an identical definition counts."""
        cz = {c for c in z if "\u3400" <= c <= "\u9fff" and c not in W.stop}
        for s_ in L[j]["senses"]:
            d_ = (s_["definition"] or "").strip()
            if d_ and d_.rstrip("。") == z.strip().rstrip("。"):
                return True
            cd = {c for c in d_ if "\u3400" <= c <= "\u9fff" and c not in W.stop}
            small, big = sorted((cz, cd), key=len)
            if small and len(small & big) >= 0.33 * len(small):
                return True
        return False
    contains_far = {}       # (entry, line, Chinese) -> entries spelled like the word: none similar (a card)

    def starts_line(i, a_, z_=""):
        """an "=" line or a one-word sub-entry line: the end of the sentences that go with the line before
        (a word whose entry has no similar meaning stays an example, so it is not one)"""
        if TX.eq_kind(a_):
            return True
        ow_ = one_word(i, a_)
        if ow_ and ow_[0] == "contains-entry":
            z_ = (z_ or "").strip().rstrip("(（").strip()
            return bool(z_) and any(similar(z_, j) for j in ow_[3])
        return ow_ is not None
    incoming = collections.defaultdict(list)    # target entry -> [(variety labels, sense)]
    derived_new = collections.OrderedDict()     # (root entry, word) -> new entry
    for i in range(len(L)):
        e = L[i]                     # a dropped root's lines are rescued too (sapi, 7 lines)
        h = norm_w(e["name"])
        for s in e["senses"]:
            xs, out, k = s["examples"], [], 0
            while k < len(xs):
                x = xs[k]
                a_ = x["amis"] or ""
                ow = one_word(i, a_)
                hk = (i, a_, (x["zh"] or "").strip()[:5])
                if ow and hk in held:
                    held_used.add(hk)
                    report.append(("one-word: half of a cut line, held back for a card: left as an example",
                                   e["name"], f"{a_} | {x['zh']}"))
                    out.append(x)
                    k += 1
                    continue
                if ow and ow[0] == "contains-entry" and (x["zh"] or "").strip():
                    z0 = (x["zh"] or "").strip().rstrip("(（").strip()
                    near = [j for j in ow[3] if similar(z0, j)] or (ow[3] if x.get("force_contains") else [])
                    if not near:
                        if (i, a_, z0) not in contains_far:
                            contains_far[(i, a_, z0)] = ow[3]
                            report.append(("contains: the word's entry has no similar meaning: left as an example",
                                           e["name"], f"{a_} | {z0} | entries: " +
                                           " ; ".join(f"{j + 1} {L[j]['name']} 「{' / '.join(s_['definition'] for s_ in L[j]['senses'])}」"
                                                      for j in ow[3])))
                        out.append(x)
                        k += 1
                        continue
                    ow = (ow[0], ow[1], ow[2], near)
                if ow and (x["zh"] or "").strip():
                    kind1, word, codes, tgt = ow
                    words_ = {norm_w(word)}
                    moved, k = [], k + 1
                    while k < len(xs) and not starts_line(i, xs[k]["amis"] or "", xs[k]["zh"]):
                        y = xs[k]
                        if words_ & toks(y["amis"]) and not TX.code_fragment(y["amis"] or ""):
                            moved.append(y)
                        else:
                            out.append(y)
                        k += 1
                    var, notes, unk = resolve(codes)
                    if not var:
                        # 2026-12-16 chat ruling: "Derived forms that lack a dialect label and are sitting under a
                        # headword are assumed to have the same dialect as their headword."
                        var = [l for l in e["labels"] if labels.get(l, {}).get("kind") in ("variety", "ritual", "general")]
                    z = (x["zh"] or "").strip().rstrip("(（").strip()
                    ns = {"definition": z, "examples": moved, "synonyms": []}
                    if notes:
                        ns["note"] = "; ".join(notes)
                    if kind1 == "contains-new":
                        if (i, word) in name_fix:           # round 13, caps A: a capital at the line start
                            name_fix_used.add((i, word))
                            report.append(("caps: new entry lower-cased", e["name"], f"{word} -> {name_fix[(i, word)]}"))
                            word = name_fix[(i, word)]
                        # round 15, one-word r472: the two words of a split line are two headwords even
                        # when they differ only in a capital ("cilikesay∕Cilikesay")
                        key = (i, word if x.get("keep_case") else nrm1(word))
                        if key not in derived_new:
                            varlabs = list(var) or [l for l in e["labels"]
                                                    if labels.get(l, {}).get("kind") in ("variety", "ritual", "general")]
                            derived_new[key] = dict(e, name=word, labels=varlabs, senses=[],
                                                    root=None if i in dropped else e["name"],
                                                    idn=f"{i + 1:05d}-d{sum(1 for q in derived_new if q[0] == i) + 1}", src=i)
                        derived_new[key]["senses"].append(ns)
                        report.append(("contains: word with no entry gets one", e["name"],
                                       f"{a_} | {z} | {len(moved)} sentence(s) with it -> {derived_new[key]['idn']} {word}"
                                       f"{' (no root: the headword is a dropped entry)' if i in dropped else ''}"))
                        continue
                    if (e["name"], a_.strip(), z) in neg_apart:
                        # round 15, negation "keep them apart": the line stays an example
                        neg_apart_used.add((e["name"], a_.strip(), z))
                        report.append(("negation: kept apart (round 15): left as an example", e["name"], f"{a_} | {z}"))
                        out.append(x)
                        out.extend(moved)
                        continue
                    if kind1 == "head":
                        best = i
                    else:
                        zw = W.of(z)
                        best = max(tgt, key=lambda j: (len(zw & W.entry(L[j])), -j))
                    detail = (f"{a_} | {z} | {len(moved)} sentence(s) with it"
                              f"{' | unknown code ' + ','.join(unk) if unk else ''}")
                    same = [t_ for t_ in L[best]["senses"]
                            if (t_["definition"] or "").strip().rstrip("。") == z.rstrip("。")]
                    if same and (not var or where(var) <= where(L[best]["labels"])):
                        if same[0] is s:            # this very sense: its sentences stay where they are
                            out.extend(moved)
                        else:
                            same[0]["examples"] = same[0]["examples"] + moved
                        report.append((f"one-word ({kind1}): line whose Chinese the entry already has: nothing added",
                                       e["name"], f"{detail} -> entry {best + 1} {L[best]['name']}"))
                    else:
                        incoming[best].append((var, ns))
                        neg_flag(f"one-word ({kind1}) line becomes a sense of the entry", word, [z], best,
                                 [t_["definition"] for t_ in L[best]["senses"]])
                        report.append((f"one-word ({kind1}): line becomes a sense of the entry", e["name"],
                                       f"{detail} -> entry {best + 1} {L[best]['name']}"))
                    continue
                if ow:
                    report.append(("one-word: line with no Chinese: left as an example", e["name"], a_))
                sides_ = TX.split_sides(a_) if TX.eq_kind(a_) == "W" and not TX.code_fragment(a_) else []
                ws = [w for _, w, _ in sides_]
                if not ws or any(is_hw(w, e["name"]) for w in ws):
                    out.append(x)
                    k += 1
                    continue
                first = ws[0]
                if any(q in a_ for q in '“”"「」'):
                    # a word in quotation marks is quoted in a description the site cut apart
                    # (haherher: "（長光有個地名叫" + "“haherher” = “samoroay”"), not a derived word's line
                    report.append(("hw-derived: quoted words, not a derived word's line: left as built", e["name"], a_))
                    out.append(x)
                    k += 1
                    continue
                js = [j for j in byname.get(first.lower(), []) if j != i]
                if not ((h and h in norm_w(first)) or any((L[j]["root"] or "").lower() == e["name"].lower() for j in js)):
                    out.append(x)
                    k += 1
                    continue
                words_ = {norm_w(w) for w in ws} - {norm_w(e["name"])}
                moved, k = [], k + 1
                while k < len(xs) and not starts_line(i, xs[k]["amis"] or "", xs[k]["zh"]):
                    y = xs[k]
                    if words_ & toks(y["amis"]) and not TX.code_fragment(y["amis"] or ""):
                        moved.append(y)
                    else:
                        out.append(y)
                    k += 1
                var, notes, unk = resolve(sides_[0][2])
                if not var:
                    # 2026-12-16 chat ruling: "Derived forms that lack a dialect label and are sitting under a
                    # headword are assumed to have the same dialect as their headword."
                    var = [l for l in e["labels"] if labels.get(l, {}).get("kind") in ("variety", "ritual", "general")]
                z = (x["zh"] or "").strip().rstrip("(（").strip()
                eqs = [{"type": "=", "text": w, "labels": c} for _, w, c in sides_[1:] if w]
                ns = {"definition": z, "examples": moved, "synonyms": eqs}
                if notes:
                    ns["note"] = "; ".join(notes)
                detail = f"{a_} | {z} | {len(moved)} sentence(s) with it"
                if (e["name"], a_.strip(), z) in neg_apart:
                    # round 16, negation row r003 "keep them apart": the line stays an example
                    neg_apart_used.add((e["name"], a_.strip(), z))
                    report.append(("negation: kept apart (round 16): left as an example", e["name"], f"{a_} | {z}"))
                    out.append(x)
                    out.extend(moved)
                    continue
                if js:
                    zw = W.of(z)
                    best = max(js, key=lambda j: (len(zw & W.entry(L[j])), -j))
                    same = [t_ for t_ in L[best]["senses"]
                            if (t_["definition"] or "").strip().rstrip("。") == z.rstrip("。")]
                    if same and (not var or where(var) <= where(L[best]["labels"])):
                        same[0].setdefault("synonyms", []).extend(eqs)
                        same[0]["examples"] = same[0]["examples"] + moved
                        report.append(("hw-derived: line whose Chinese the derived word's entry already has: equivalents only",
                                       e["name"], f"{detail} -> entry {best + 1} {L[best]['name']}"))
                    else:
                        incoming[best].append((var, ns))
                        neg_flag("hw-derived line becomes a sense of the derived word's entry", first, [z], best,
                                 [t_["definition"] for t_ in L[best]["senses"]])
                        report.append(("hw-derived: line becomes a sense of the derived word's entry", e["name"],
                                       f"{detail} -> entry {best + 1} {L[best]['name']}"))
                else:
                    key = (i, first.lower())
                    if (i, first) in name_fix:
                        name_fix_used.add((i, first))
                        report.append(("hw-caps: derived headword lower-cased", e["name"],
                                       f"{first} -> {name_fix[(i, first)]}"))
                        first = name_fix[(i, first)]
                    if key not in derived_new:
                        varlabs = list(var) or [l for l in e["labels"]
                                                if labels.get(l, {}).get("kind") in ("variety", "ritual", "general")]
                        # root = the headword, unless the headword is a dropped entry (an affix: round 5)
                        derived_new[key] = dict(e, name=first, labels=varlabs, senses=[],
                                                root=None if i in dropped else e["name"],
                                                idn=f"{i + 1:05d}-d{sum(1 for q in derived_new if q[0] == i) + 1}", src=i)
                    derived_new[key]["senses"].append(ns)
                    report.append(("hw-derived: derived word with no entry gets one", e["name"],
                                   f"{detail} -> {derived_new[key]['idn']} {first}"
                                   f"{' (no root: the headword is a dropped entry)' if i in dropped else ''}"))
            s["examples"] = out
    if set(held) - held_used:
        sys.exit(f"one_word_held.tsv: rows the build never met: {sorted(set(held) - held_used)}")
    if set(name_fix) - name_fix_used:
        sys.exit(f"derived_name_corrections.tsv: no derived-word line prints {sorted(set(name_fix) - name_fix_used)}")

    # tables/definition_codes.tsv (2026-12-16 chat rulings on codes inside definitions, Type 3 and the
    # chain rule; applied here, after the repairs of the cut lines): each definition becomes its pieces.
    # A piece with no code, or with a code of a dialect the entry is in (or a loan code: to the notes),
    # stays a meaning of the entry; a piece coded for another dialect becomes a meaning of the word in
    # that dialect (joined to the entry of that spelling there, if there is one); "ex: amis | 中文" is an
    # example line. When nothing stays, the sense's examples and links go with the first piece moved.
    dcodes = {(r["headword"], re.sub(r"\s+", "", r["definition"])): r for r in read_tsv(a.tables / "definition_codes.tsv")}
    dcodes_used = set()
    for i in range(len(L)):
        if i in dropped:
            continue
        e = L[i]
        own_d = {d_ for d_, _ in where(e["labels"])}
        si = 0
        while si < len(e["senses"]):
            s = e["senses"][si]
            k_ = (e["name"], re.sub(r"\s+", "", s["definition"] or ""))
            r = dcodes.get(k_)
            if not r:
                si += 1
                continue
            dcodes_used.add(k_)
            stay, move, exs_ = [], [], []
            for pc in [q.strip() for q in r["pieces"].split(" ‖ ")]:
                if pc.startswith("ex:"):
                    am_, zh_ = [q.strip() for q in pc[3:].split(" | ", 1)]
                    exs_.append({"amis": am_, "zh": zh_})
                    continue
                txt, _, code = pc.rpartition("|")
                txt, code = txt.strip(), code.strip()
                var_, notes_, unk_ = resolve([code] if code else [])
                if unk_:
                    sys.exit(f"definition_codes.tsv: {r['headword']}: unknown code {code}")
                ns_ = {"definition": txt, "examples": [], "synonyms": []}
                if notes_:
                    ns_["note"] = "; ".join(notes_)
                if not var_ or {d_ for d_, _ in where(var_)} <= own_d:
                    stay.append(ns_)
                else:
                    move.append((var_, ns_))
            # the chain rule: the coded meaning goes with this word only, so its links to the other words of
            # the chain do not carry it to them
            drop_ = {q.strip() for q in r["drop_links"].split(",") if q.strip()}
            if drop_:
                s["synonyms"] = [y for y in s.get("synonyms", []) if (y.get("text") or "").strip() not in drop_]
            if stay:
                stay[0]["examples"], stay[0]["synonyms"] = exs_ + s["examples"], s.get("synonyms", [])
                if s.get("note"):
                    stay[0]["note"] = "; ".join([s["note"]] + [stay[0]["note"]] * bool(stay[0].get("note")))
            elif move:
                move[0][1]["examples"], move[0][1]["synonyms"] = exs_ + s["examples"], s.get("synonyms", [])
            for var_, ns_ in move:
                ns_["join_any"] = True
                incoming[i].append((var_, ns_))
            e["senses"][si:si + 1] = stay
            report.append(("code in a definition (round 18, Type 3)", e["name"], f"{s['definition']} -> "
                           + " | ".join([f"stays: {q['definition']}" + (f" (notes: {q['note']})" if q.get("note") else "") for q in stay]
                                        + [f"to {','.join(v)}: {q['definition']}" for v, q in move]
                                        + [f"example: {x_['amis']} | {x_['zh']}" for x_ in exs_])))
            si += len(stay)
    if set(dcodes) - dcodes_used:
        sys.exit(f"definition_codes.tsv: rows the build no longer meets: {sorted(set(dcodes) - dcodes_used)}")

    extra = []
    n_src = len(L)
    for i in range(n_src):
        e = L[i]
        own = where(e["labels"])
        coded = list(incoming.get(i, []))            # (variety labels, sense)
        for s in e["senses"]:
            d = (s["definition"] or "").strip()
            keep, last, had_frag = [], None, False
            s.setdefault("synonyms", [])
            # hw-eqdef
            if d == "=" and s["examples"]:
                x = s["examples"].pop(0)
                s["definition"] = (x["zh"] or "").strip()
                s["synonyms"] += [{"type": "=", "text": w, "labels": c} for w, c in TX.eq_words(x["amis"])]
                report.append(("hw-eqdef: definition \"=\" rebuilt from the first example", e["name"],
                               f"{x['amis']} | {s['definition']}"))
            elif d.startswith("="):
                q = TX.eq_definition(d)
                if q:
                    s["definition"] = q[1]
                    s["synonyms"].append({"type": "=", "text": q[0], "labels": []})
                    report.append(("hw-eqdef: \"= word\" moved out of the definition", e["name"], d))
            for x in s["examples"]:
                a_ = x["amis"] or ""
                frag = TX.code_fragment(a_)
                if (i, a_) in frag_drop:             # hw-demak B
                    r_ = frag_drop[(i, a_)]
                    early_dropped_examples.append((i, e["name"], a_, f"{r_['reason']}; {r_['ruling']}"))
                    report.append(("hw-demak: fragment dropped", e["name"], f"{a_} | {x['zh']}"))
                    had_frag = True
                    continue
                if frag:                             # hw-code
                    had_frag = True
                    codes, rest = frag
                    var, notes, unk = resolve(codes)
                    body = rest.lstrip("。.，, ㊀㊁㊂")
                    if body.startswith("=") or not re.search(r"[A-Za-z]", body):
                        z = (x["zh"] or "").strip().rstrip("(（").strip()
                        ns = {"definition": z, "examples": [], "synonyms":
                              [{"type": "=", "text": w, "labels": c} for w, c in TX.eq_words(body.lstrip("= ").strip()) if w]}
                        if notes:
                            ns["note"] = "; ".join(notes)
                        coded.append((var, ns))
                        last = ns
                        report.append(("hw-code: cut-off code is a sense of that variety", e["name"],
                                       f"{a_} | {z} | codes {','.join(codes)}{' (unknown: ' + ','.join(unk) + ')' if unk else ''}"))
                    else:                            # a sentence after the code: it stays an example
                        x = dict(x, amis=body)
                        if last is not None:
                            last["examples"].append(x)
                        else:
                            s["definition"] = (s["definition"] or "").rstrip().rstrip("(（").rstrip()
                            if notes:
                                s["note"] = "; ".join(notes)
                            if var:
                                ns = {"definition": s["definition"], "examples": [x], "synonyms": s["synonyms"]}
                                s["definition"], s["synonyms"] = "", []
                                coded.append((var, ns))
                                last = ns
                            else:
                                keep.append(x)
                        report.append(("hw-code: sentence after a cut-off code stays an example", e["name"], a_))
                    continue
                if last is not None and TX.eq_kind(a_) != "W":
                    # hw-after "A. With the coded sense" (round 8): a sentence after a coded line is of that sense
                    last["examples"].append(x)
                    report.append(("hw-after: sentence after a cut-off code goes with that sense", e["name"], a_))
                    continue
                if TX.eq_kind(a_) == "W":            # hw-lines
                    sides_ = TX.split_sides(a_)
                    hw = [c for _, w, c in sides_ if is_hw(w, e["name"])]
                    if hw:
                        z = (x["zh"] or "").strip()
                        var, notes, unk = resolve(hw[0])
                        eqs = [{"type": "=", "text": w, "labels": c} for _, w, c in sides_ if not is_hw(w, e["name"])]
                        same = [t_ for t_ in e["senses"] if (t_["definition"] or "").strip() == z]
                        if same and (not var or where(var) <= own):
                            same[0].setdefault("synonyms", []).extend(eqs)
                            report.append(("hw-lines: \"=\" line whose Chinese the entry already has: equivalents only", e["name"], a_))
                        else:
                            ns = {"definition": z, "examples": [], "synonyms": eqs}
                            if notes:
                                ns["note"] = "; ".join(notes)
                            if s is e["senses"][0] and not d:
                                ns["first"] = True       # hw-order A (round 8): the book's first sense
                            coded.append((var, ns))
                            report.append(("hw-lines: \"=\" line in the examples is a sense of the headword", e["name"], f"{a_} | {z}"))
                        continue
                keep.append(x)
            s["examples"] = keep
            if had_frag:                             # the "(" the code was cut from
                s["definition"] = (s["definition"] or "").rstrip().rstrip("(（").rstrip()
        # place the coded senses: in the entry when it already has that variety (or none is named);
        # the entry takes the variety when nothing else is left; otherwise one more S per variety set
        left = [s for s in e["senses"] if (s["definition"] or "").strip() or s["examples"]]
        groups = collections.OrderedDict()
        for var, ns in coded:
            if ns.get("join_any") and var and where(var) > set() and {d_ for d_, _ in where(var)} - {d_ for d_, _ in own}:
                groups.setdefault((tuple(var), True), []).append(ns)
                continue
            ns.pop("join_any", None)
            if not var or where(var) <= own:
                if ns.pop("first", False):
                    e["senses"].insert(0, ns)
                    report.append(("hw-order: restored line is the main translation", e["name"], ns["definition"]))
                else:
                    e["senses"].append(ns)
            else:
                groups.setdefault((tuple(var), False), []).append(ns)
        for g_ in groups.values():
            for ns in g_:
                ns.pop("join_any", None)
        if groups and not left and len(groups) == 1 and not any(not v or where(v) <= own for v, _ in coded):
            ((var, jn), senses_), = groups.items()
            report.append(("hw-code/hw-lines: the entry takes the variety of its only sense", e["name"], ", ".join(var)))
            e["labels"] = [l for l in e["labels"] if labels.get(l, {}).get("kind") not in ("variety",)] + list(var)
            e["senses"] = senses_
            if jn:
                e["join_any"] = True
        else:
            for m, ((var, jn), senses_) in enumerate(groups.items(), 1):
                ne = dict(e, labels=list(var), senses=senses_, idn=f"{i + 1:05d}-v{m}", src=i, join_any=jn)
                extra.append(ne)
                report.append(("hw-code/hw-lines: a sense of another variety becomes its own S", e["name"],
                               f"{ne['idn']}: {', '.join(var)}"))
    L.extend(extra)
    L.extend(derived_new.values())

    # 0b. text printed inside definitions (2026-12-15 page round 4): an Amis phrase after the Chinese
    #     (def-amis A) and Bible verses (def-bible A, trailing text after the last verse dropped) become
    #     example sentences of that sense; grammar formulas in "=" definitions are dropped (def-eq note);
    #     the book's 參閱附錄 pointers are removed everywhere (def-eq note).
    for i, e in enumerate(L):
        for s in e["senses"]:
            d = s["definition"] or ""
            kind = TX.kind_of(d)
            if kind == "B":
                head, verses, junk = TX.cut_bible(d)
                s["definition"] = head
                s["examples"] = s["examples"] + [{"amis": am, "zh": zh, "ref": ref} for am, zh, ref in verses]
                report.append(("Bible verse cut from the definition into an example", e["name"], f"{len(verses)} verse(s)"))
                if junk:
                    report.append(("text after the last Bible verse dropped", e["name"], junk))
            elif kind == "A":
                cut = TX.cut_amis(d)
                if cut:
                    s["definition"] = cut[0]
                    s["examples"] = s["examples"] + [{"amis": cut[1], "zh": cut[2]}]
                    report.append(("Amis phrase cut from the definition into an example", e["name"],
                                   f"{cut[1]} | {cut[2] or '(no translation printed)'}"))
                else:
                    report.append(("Amis phrase in the definition: no clean cut, kept as printed", e["name"], d))
            elif kind == "E" and TX.is_formula(d):
                s["definition"] = ""
                report.append(("grammar formula dropped from the definitions", e["name"], d))
            new = TX.drop_appendix(s["definition"] or "")
            if new != (s["definition"] or ""):
                report.append(("參閱附錄 pointer removed", e["name"], s["definition"]))
                s["definition"] = new
            new, notes = TX.parens_to_note(s["definition"] or "", every=i in note_all)
            if notes:
                report.append(("parentheses moved to the TRANSL notes", e["name"],
                               f"{s['definition']} -> {new} | notes: {'; '.join(notes)}"))
                s["definition"], s["note"] = new, "; ".join(notes)
            # d-kamo2 "A. Equivalent (all 7)" (round 11): "amo是kamo的簡讀法" (amo is the short form of
            # kamo) names an equivalent of the headword, like the "=" words: it leaves the definition and
            # the notes and is kept as an equivalent of the sense (not written to the XML).
            short = re.compile(r"([a-z']+)\s*[是為]\s*([A-Za-z']+)\s*的簡讀法")
            for m in list(re.finditer(r"（\s*" + short.pattern + r"\s*）", s["definition"] or "")):
                if m.group(2).lower() == e["name"].lower():
                    s["definition"] = re.sub(r"([。.])\s*。", r"\1", s["definition"].replace(m.group(0), "")).strip()
                    s.setdefault("synonyms", []).append({"type": "=", "text": m.group(1), "labels": []})
                    report.append(("d-kamo2: short form in the definition becomes an equivalent", e["name"], m.group(0)))
            if s.get("note"):
                kept = []
                for n_ in s["note"].split("; "):
                    m = short.fullmatch(n_.strip())
                    if m and m.group(2).lower() == e["name"].lower():
                        s.setdefault("synonyms", []).append({"type": "=", "text": m.group(1), "labels": []})
                        report.append(("d-kamo2: short form in the notes becomes an equivalent", e["name"], n_))
                    else:
                        kept.append(n_)
                s["note"] = "; ".join(kept)

    # definition_cuts.tsv, second pass: definitions in the shape step 0b leaves them (Bible lines it
    # did not cut, joins of several entries' texts)
    apply_dcuts()
    stale_cuts = set(dcuts) - dcuts_used
    if stale_cuts:
        print("definition_cuts.tsv: rows not met:", len(stale_cuts), file=sys.stderr)
        for k_ in sorted(stale_cuts):
            print("   ", k_[0], "|", dcuts[k_]["definition"], file=sys.stderr)
        if not os.environ.get("NAMOH_DRY"):
            sys.exit("definition_cuts.tsv: rows the build no longer meets")

    # 0e. equivalents (2026-12-16 page round 13, pol028 "A. Follow POL-028: New S for a different word,
    #     variant FORM for a spelling; borderline pairs to you."). POL-028: "A competing lexeme for the
    #     same meaning ... becomes its own S block". Every equivalent a sense keeps (the "=" words of
    #     rounds 7-12, the site's 同 links, the Amis words of a def-eq2 definition) is checked once:
    #     the word already has an entry with this meaning: nothing; a word V150 would call a spelling
    #     of the headword (similarity >= 0.6 and lengths within 2x), or a string that is not a word
    #     (the site's "misa + no + Ngayngay"): held for the maintainer's judgement (report, card);
    #     otherwise a new entry "<n>-e<m>" with the sense's meaning, in its code's variety (else the
    #     headword's), no root. New entries then join same-spelled entries like any other.
    def v150_pass(a_, b_):
        a_, b_ = nrm1(a_), nrm1(b_)
        lo, hi = sorted((len(a_), len(b_)))
        r_ = difflib.SequenceMatcher(None, a_, b_).ratio()
        return not ((r_ < 0.6 and lo > 2) or hi > 2 * lo)
    def vlabs(e):
        return [l_ for l_ in e["labels"] if labels.get(l_, {}).get("kind") in ("variety", "ritual", "general")]

    def files_of(labs):
        return {d_ for d_, _ in where(labs)}
    # tables/eq_lines.tsv (2026-12-16 page round 19, eq-lines "A. As read, line by line (the list)"): every
    # "=" line among a headword's examples, read one by one. Sentences (two wordings of one sentence, or one
    # sentence with a word swapped: POL-027, one S per option) are example S, each written out; words and
    # phrases are headword phrases with the line's Chinese (the headword itself gains it as a meaning); a
    # piece with no Chinese of its own is not written. Codes leave the text: a variety code files the
    # record, a loan code is a note. Rows are checked against the lines as they are here.
    # The list was read from the old build's output, so a line holding "(= x)" is there as its two
    # wordings (the word kept / x put in its place, as the "(= …)" step does), and the Chinese a row shows
    # can be missing or stale: a row is matched on its text, and the line's own Chinese is used.
    eqrows = collections.defaultdict(list)
    eqall = []
    for r in read_tsv(a.tables / "eq_lines.tsv"):
        eqrows[r["line"].strip()].append(r)
        eqall.append(r)
    PEQ = re.compile(r"([A-Za-z'^:\-]+)\s*\(\s*=\s*([^()=]+?)\s*\)")

    def eq_wordings(t):
        if t in eqrows or not PEQ.search(t):
            return [t]
        def put(m):
            w_ = m.group(2).strip()
            return w_[:1].upper() + w_[1:] if m.group(1)[:1].isupper() else w_
        return [PEQ.sub(lambda m: m.group(1), t), PEQ.sub(put, t)]

    def eq_row(t, z, hw):
        rs = eqrows.get(t, [])
        rs = [r for r in rs if nrm1(r["headword"]) == nrm1(hw)] or rs     # the copy under this headword
        same = [r for r in rs if r["zh"].strip() == z]
        if same:
            return same[0]
        if len({r["id"] for r in rs}) > 1 and len({r["records"] for r in rs}) > 1:
            sys.exit(f"eq_lines.tsv: line {t!r} ({z}) matches rows {[r['id'] for r in rs]} read differently")
        return rs[0] if rs else None
    eq_used = set()
    for i, e in enumerate(L):
        gains = []
        for s in e["senses"]:
            keep = []
            for x in s["examples"]:
                xt, xz = (x.get("amis") or "").strip(), (x.get("zh") or "").strip()
                ws_ = [] if x.get("coded") else eq_wordings(xt)
                rows_ = [eq_row(w_, xz, e["name"]) for w_ in ws_]
                if not rows_ or not all(rows_):
                    if any(rows_):
                        sys.exit(f"eq_lines.tsv: {e['name']}: only some wordings of {xt!r} have a row: "
                                 f"{[r and r['id'] for r in rows_]}")
                    keep.append(x)
                    continue
                for r in rows_:
                    eq_used.add(r["id"])
                    if r["zh"].strip() != xz:
                        report.append(("eq-lines: the list's Chinese was missing or stale; the line's own Chinese is used",
                                       e["name"], f"{r['id']} {r['line']} | list: {r['zh'] or '(none)'} | line: {xz or '(none)'}"))
                    for rec in r["records"].split(" ‖ "):
                        as_, form, code, zh = rec.split("|")
                        if as_ != "example" and form[:1].isupper():
                            # 2026-12-16 page round 20, caps "A. Lower-case the first letter (all of them)": the
                            # book starts each line with a capital; a headword phrase does not keep it
                            report.append(("caps: '=' line headword phrase lower-cased (round 20)", e["name"],
                                           f"{r['id']} {form} -> {form[0].lower() + form[1:]}"))
                            form = form[0].lower() + form[1:]
                        if zh == r["zh"]:
                            zh = xz
                        codes = code.split()
                        var_, notes_, unk_ = resolve(codes)
                        if unk_:
                            report.append(("eq-lines: code not in the book's key (left off the text)", e["name"], f"{form} ({code})"))
                        if not zh:
                            early_dropped_examples.append((i, e["name"], form, "a piece of an '=' line with no Chinese of its own: "
                                                           "cannot be an S; " + r["ruling"]))
                            continue
                        if as_ == "example":
                            vc = [c for c in codes if code_rows.get(c) and code_rows[c]["kind"] in ("variety", "ritual", "general")]
                            keep.append({"amis": form, "zh": zh, "eqline": vc, "fnote": "; ".join(notes_) or None})
                            continue
                        if nrm1(form) == nrm1(e["name"]) and \
                                (not var_ or {d_ for d_, _ in where(var_)} <= {d_ for d_, _ in where(e["labels"])}):
                            if zh.rstrip("。") not in {(t_["definition"] or "").strip().rstrip("。") for t_ in e["senses"] + gains}:
                                gains.append({"definition": zh, "examples": [], "synonyms": [],
                                              **({"note": "; ".join(notes_)} if notes_ else {})})
                            continue
                        y = {"type": "=", "text": form, "labels": codes, "zh": zh}
                        # swadesh_id (round 20): a line's pieces are equivalents of each other, and of the
                        # headword only when one piece is the headword itself
                        y["eqline"] = r["id"]
                        y["eqhw"] = any(q_.split("|")[0] != "example" and nrm1(q_.split("|")[1]) == nrm1(e["name"])
                                        for q_ in r["records"].split(" ‖ "))
                        if nrm1(form) == nrm1(e["name"]):
                            y["self"] = True          # the headword's spelling in another dialect: its own entry there
                        s.setdefault("synonyms", []).append(y)
                    report.append(("eq-lines: '=' line read (round 19)", e["name"], f"{r['kind']}: {r['line']} -> {r['records']}"))
            s["examples"] = keep
        if gains:
            e["senses"] = e["senses"] + gains
            report.append(("eq-lines: the headword gains the line's meaning (round 19)", e["name"],
                           " | ".join(g_["definition"] for g_ in gains)))
    unmet = sorted(set(r["id"] for r in eqall) - eq_used)
    if unmet:
        sys.exit(f"eq_lines.tsv: {len(unmet)} rows match no example line: {unmet}")
    # round 18 chat ruling, Question 1 "A" (2026-12-16): a word linked by 同 with no code, under a headword
    # that has a code, whose own page entry has no code and is only the site's copy of the link (one
    # meaning, the same definition, a 同 link back, no examples) is filed only in the headword's dialect:
    # the copy takes the headword's variety labels (several headwords: all of theirs)
    byn0 = collections.defaultdict(list)
    for j, e in enumerate(L):
        if j not in dropped:
            byn0[nrm1(e["name"])].append(j)
    copy_labs = collections.defaultdict(list)
    copy_links = []
    for i, e in enumerate(L):
        hv = vlabs(e)
        if i in dropped or not hv:
            continue
        for s in e["senses"]:
            d = (s["definition"] or "").strip()
            for y in s.get("synonyms", []):
                if y.get("type") != "同" or y.get("labels") or not d:
                    continue
                for j in byn0.get(nrm1(y.get("text")), []):
                    ss = L[j]["senses"]
                    if not vlabs(L[j]) and len(ss) == 1 and not ss[0]["examples"] and (ss[0]["definition"] or "").strip() == d \
                            and any(nrm1(z.get("text")) == nrm1(e["name"]) for z in ss[0].get("synonyms", [])):
                        copy_labs[j] += [l_ for l_ in hv if l_ not in copy_labs[j]]
                        copy_links.append((i, j))
    print(f"  site copies (Question 1 A): {len(copy_links)} links from {len({i_ for i_, _ in copy_links})} headwords "
          f"reach {len(copy_labs)} entries", file=sys.stderr)
    for j, labs_ in copy_labs.items():
        L[j]["labels"] = list(L[j]["labels"]) + labs_
        # the copy takes the headword's dialect, not its ritual-term status: the 同 word of a ritual term is
        # the everyday word (palang 太巴塱祭詞 同 'ak'ak 「烏鴉。」), so a ritual label places it but writes no note
        L[j]["quiet"] = set(L[j].get("quiet", ())) | {l_ for l_ in labs_ if labels[l_]["code"].startswith("R-")}
        report.append(("site copy of a 同 link: filed in the headword's dialect only (round 18, Question 1 A)", L[j]["name"],
                       ", ".join(labs_)))
    # round 18 chat ruling (2026-12-16): "同 links that are not labeled for dialect are assumed to have the
    # same dialect as their headword." The meaning is looked for in each file the word must be in, not
    # anywhere in the dictionary.
    has_meaning = collections.defaultdict(set)
    for j, e in enumerate(L):
        if j not in dropped:
            for f_ in files_of(e["labels"]):
                for s in e["senses"]:
                    has_meaning[(nrm1(e["name"]), f_)].add((s["definition"] or "").strip().rstrip("。"))
    eq_new = collections.OrderedDict()
    # round 15, pol028-spell: the rows marked "different word: own entry" (the rest follow the rule)
    spell_own = {(unmark(r["headword"]).rstrip("?？").strip(), r["word"]): r for r in read_tsv(a.tables / "pol028_spelling.tsv")}
    spell_own_used = set()
    # tables/equivalent_fixes.tsv (2026-12-16 page round 20, held "A"): equivalents the build held as "not a
    # word" (a bracket, stray letters, a curly apostrophe), written as ruled: replace = the forms listed (each
    # "form|meaning", an empty meaning = the printed one), drop = not written
    efix = {(r["headword"], r["printed"]): r for r in read_tsv(a.tables / "equivalent_fixes.tsv")}
    efix_used = set()
    links_log = []         # every 同 / = link: the swadesh_id step reads them at the end
    alt_forms = collections.defaultdict(list)       # entry -> variant FORMs (POL-028)
    for i in range(len(L)):
        if i in dropped:
            continue
        e = L[i]
        for s in e["senses"]:
            d = (s["definition"] or "").strip()
            cands = [(y.get("type"), (y.get("text") or "").strip(), y.get("labels") or [],
                      (y.get("zh") or d).strip(), y.get("note"), y.get("self"), y.get("group")) for y in s.get("synonyms", [])]
            q = EQ_DEF.match(d)
            if q and "=" in q.group(1) and not q.group(2).startswith("的"):
                for _, w_, c_ in TX.split_sides(q.group(1).strip().rstrip("=")):
                    cands.append(("def-eq2", w_, c_, q.group(2).lstrip("。 ").strip(), None, None, None))
            cands2 = []
            for c_ in cands:
                r_ = efix.get((e["name"], c_[1]))
                if not r_:
                    cands2.append(c_)
                    continue
                efix_used.add((e["name"], c_[1]))
                if r_["action"] == "drop":
                    report.append(("equivalent dropped (round 20, held)", e["name"], f"{c_[0]} {c_[1]} | {c_[3]} | {r_['row']}"))
                    continue
                for fm in r_["forms"].split(" ‖ "):
                    f_, m_ = fm.split("|")
                    cands2.append((c_[0], f_, c_[2], m_ or c_[3]) + tuple(c_[4:]))
                    report.append(("equivalent rewritten (round 20, held)", e["name"], f"{c_[0]} {c_[1]} -> {f_} | {m_ or c_[3]} | {r_['row']}"))
            cands = cands2
            for typ, w_, labs_, mean, ynote, self_, grp_ in cands:
                if not re.search(r"[A-Za-z]", w_) or (nrm1(w_) == nrm1(e["name"]) and not self_) or not mean:
                    continue
                if all(l_ in labels for l_ in labs_):
                    var = [l_ for l_ in labs_ if labels[l_].get("kind") in ("variety", "ritual", "general")]
                    notes_ = [labels[l_]["note"] or l_ for l_ in labs_ if labels[l_].get("kind") == "loan"]
                else:
                    var, notes_, _ = resolve(labs_)
                hvar = [l_ for l_ in e["labels"] if labels.get(l_, {}).get("kind") in ("variety", "ritual", "general")]
                same_file = not var or {d_ for d_, _ in where(var)} <= {d_ for d_, _ in where(hvar)}
                # an equivalent with no code of its own takes the headword's dialect, not its ritual-term
                # status (the equivalent of a ritual term is the everyday word): its ritual labels write no note
                quiet_ = set() if var else {l_ for l_ in hvar if labels[l_]["code"].startswith("R-")}
                var = var or hvar
                eqy = next((y for y in s.get("synonyms", []) if (y.get("text") or "").strip() == w_ and "eqline" in y), None)
                links_log.append(dict(i=i, hw=e["name"], hfiles=list(files_of(hvar)), d=d, typ=typ, w=w_,
                                      files=list(files_of(var)), mean=mean, eqline=eqy and eqy["eqline"],
                                      eqhw=bool(eqy and eqy["eqhw"])))
                if all(mean.rstrip("。") in has_meaning.get((nrm1(w_), f_), set()) for f_ in files_of(var)):
                    if (e["name"], w_) in spell_own:          # marked "own entry": it has one with this meaning
                        spell_own_used.add((e["name"], w_))
                    continue
                seg = None
                if "+" in w_ and re.fullmatch(r"[A-Za-z'^:]+(\s*\+\s*[A-Za-z'^:]+)+(\s+[A-Za-z'^:]+)*", w_.strip()):
                    # round 15, pol028-nonword note: "+s should be handled in the usual way (combine with
                    # -s in original, remove the -s in the standard, and have Ms conveying the segmentation)"
                    seg = re.sub(r"\s*\+\s*", "-", w_.strip())
                    if nrm1(seg.replace("-", "")) == nrm1(e["name"]):
                        e["seg_form"] = seg
                        report.append(("pol028: '+' equivalent is the headword in pieces: FORM hyphenated, W/M", e["name"], f"{typ} {w_} -> {seg}"))
                        continue
                    w_ = seg
                elif re.search(r"[^A-Za-z'^:\- ]", w_) or any(not re.search(r"[aeiouAEIOU]", t_) for t_ in w_.split()):
                    report.append(("pol028: not a word: held for a card", e["name"], f"{typ} {w_} | {mean}"))
                    continue
                phrase = " " in w_ and not seg     # nonword note: "intended to have spaces": own entry as printed
                if not phrase and v150_pass(e["name"], w_.replace("-", "")):
                    hit = spell_own.get((e["name"], w_)) or spell_own.get((e["name"], w_.replace("-", " + ")))
                    rev = spell_own.get((w_, e["name"]))      # the same two words marked the other way round
                    if rev and not hit:
                        report.append(("pol028: could be a spelling: your mark (the pair the other way round): own entry",
                                       e["name"], f"{typ} {w_} | {mean}"))
                    rule = TX.spelling_variant(e["name"], w_.replace("-", ""))
                    if hit:
                        spell_own_used.add((e["name"], hit["word"]))
                        why = "your mark: own entry"
                    elif rev:
                        why = None
                    elif not same_file:
                        why = "another file: own entry"
                    elif rule:
                        if w_ not in alt_forms[i]:
                            alt_forms[i].append(w_)
                        report.append(("pol028: spelling of the headword (rule): variant FORM", e["name"], f"{typ} {w_} | {rule}"))
                        continue
                    else:
                        why = "the rule does not apply: own entry"
                    if why:
                        report.append((f"pol028: could be a spelling: {why}", e["name"], f"{typ} {w_} | {rule or '-'} | {mean}"))
                key = (nrm1(w_), tuple(sorted(var)), mean.rstrip("。"))
                gkey = (nrm1(w_), tuple(sorted(var)), "group", grp_)
                if grp_ and gkey in eq_new:
                    ns = {"definition": mean, "examples": [], "synonyms": []}
                    if notes_ or ynote:
                        ns["note"] = "; ".join(notes_ + ([ynote] if ynote else []))
                    eq_new[gkey]["senses"].append(ns)
                    for f_ in files_of(var):
                        has_meaning[(nrm1(w_), f_)].add(mean.rstrip("。"))
                    report.append(("pol028: equivalent's further meaning (same row, round 18)", e["name"], f"{typ} {w_} | {mean} -> {eq_new[gkey]['idn']}"))
                    continue
                if grp_:
                    key = gkey
                if key not in eq_new:
                    b = e.get("src", i)     # a split-off sense or derived word: numbered after its source entry
                    ns = {"definition": mean, "examples": [], "synonyms": []}
                    if notes_ or ynote:
                        ns["note"] = "; ".join(notes_ + ([ynote] if ynote else []))
                    eq_new[key] = dict(e, name=w_, labels=var, quiet=quiet_, senses=[ns], root=None, seg=bool(seg), seg_form=None,
                                       idn=f"{b + 1:05d}-e{sum(1 for v in eq_new.values() if v['src'] == b) + 1}", src=b,
                                       join_any=bool(self_))
                    for f_ in files_of(var):
                        has_meaning[(nrm1(w_), f_)].add(mean.rstrip("。"))
                    report.append(("pol028: equivalent gets its own entry", e["name"],
                                   f"{typ} {w_} | {mean} -> {eq_new[key]['idn']}"))
    L.extend(eq_new.values())
    if set(efix) - efix_used:
        sys.exit(f"equivalent_fixes.tsv: rows the build no longer meets: {sorted(set(efix) - efix_used)}")
    stale_spell = set(spell_own) - spell_own_used
    if stale_spell:
        sys.exit(f"pol028_spelling.tsv: rows the build no longer meets: {sorted(stale_spell)}")

    # 1. files (dialects), subdialects and notes per entry
    ent_files, ent_subs, ent_notes = [], [], []
    unknown_labels = collections.Counter()

    def place(r, subs):
        for d in r["dialect"].split(","):
            subs.setdefault(d, [])
            if r["subdialect"] and r["subdialect"] not in subs[d]:
                subs[d].append(r["subdialect"])

    for i, e in enumerate(L):
        subs, notes = {}, []
        for lab in e["labels"]:
            r = labels.get(lab)
            if r is None:
                unknown_labels[lab] += 1
                continue
            if r["kind"] == "drop":
                continue
            if r["kind"] in ("variety", "ritual", "general"):
                place(r, subs)
                if r["kind"] != "variety" and lab not in e.get("quiet", ()):
                    notes.append(r["note"] or canon.get(r["code"], lab))
            else:
                notes.append(r["note"] or canon.get(r["code"], lab))
        if not subs:
            place(none_row, subs)
        fs = sorted(subs, key=DIALECT_ORDER.index)
        ent_files.append(fs)
        ent_subs.append({d: ",".join(sorted(v, key=sub_order.index)) for d, v in subs.items()})
        ent_notes.append(list(dict.fromkeys(notes)))
        if len(fs) > 1:
            report.append(("entry written to several files", e["name"], " + ".join(fs)))
        for d, v in subs.items():
            if len(v) > 1:
                report.append(("two subdialects of one dialect: one S", e["name"], f"{d}: {','.join(v)}"))
    if unknown_labels:
        sys.exit(f"labels.tsv lacks {len(unknown_labels)} label(s): {list(unknown_labels)[:5]}")

    # 1b. joins: entries with the same spelling in the same file whose definitions share a Chinese word
    #     (or are identical) become one S (maintainer, 2026-12-15, page round 3, r-merge: "B. Join when
    #     the definitions share a Chinese word"). The first in source order is the representative.
    rep, members = {}, collections.defaultdict(list)   # (entry, file) -> representative; (rep, file) -> entries
    byname = collections.defaultdict(list)
    for i, e in enumerate(L):
        if i not in dropped:
            byname[e["name"]].append(i)

    def defs(i):
        return {s["definition"] for s in L[i]["senses"] if (s["definition"] or "").strip()}

    def same_word_other_root(x, y):
        """Entries naming different roots join only when one root is the other plus an affix (a shorter
        root inside the longer) and the meanings agree: at least 1/3 of the glosses of the entry with fewer
        glosses are identical in the other, and at least 33% of the Chinese characters of the smaller
        character set are in the other (maintainer, 2026-12-15, page round 4, r-pooled note)."""
        a, b = sorted((L[x]["root"], L[y]["root"]), key=len)
        if len(a) == len(b) or a not in b:
            return False
        gx, gy = defs(x), defs(y)
        if not gx or not gy or len(gx & gy) < min(len(gx), len(gy)) / 3:
            return False
        cx, cy = sorted((W.chars(L[x]), W.chars(L[y])), key=len)
        return bool(cx) and len(cx & cy) >= 0.33 * len(cx)

    def compatible(x, y):
        rx, ry = L[x]["root"] or "", L[y]["root"] or ""
        return not rx or not ry or rx == ry or same_word_other_root(x, y)

    def joinable(x, y):
        rx, ry = L[x]["root"] or "", L[y]["root"] or ""
        if rx and ry and rx != ry:
            return same_word_other_root(x, y)
        return bool(defs(x) & defs(y) or W.entry(L[x]) & W.entry(L[y]))

    for ids in byname.values():
        for k in DIALECT_ORDER:
            inf = [i for i in ids if k in ent_files[i]]
            par = {i: i for i in inf}

            def find(x):
                while par[x] != x:
                    x = par[x]
                return x
            comp_members = {i: [i] for i in inf}
            # round 18 (chat ruling on codes in definitions: "or it should be added to an existing entry in
            # that dialect"; defs-eq-phrase: the headword's own "=" side): an entry made for that joins the
            # entry of its spelling already in the file (the one sharing most words; the first on a tie)
            forced = set()
            for x in inf:
                if L[x].get("join_any"):
                    others = [y for y in inf if y != x and not L[y].get("join_any")]
                    if others:
                        wx = W.entry(L[x])
                        y = max(others, key=lambda y: (len(wx & W.entry(L[y])), -y))
                        forced.add((min(x, y), max(x, y)))
                        report.append(("joined into the entry of its spelling in the file (round 18)", L[x]["name"],
                                       f"{k}-{L[x].get('idn')} -> {k}-{L[y].get('idn') or f'{y + 1:05d}'}"))
            for x in inf:
                for y in inf:
                    if x < y and ((x, y) in forced or joinable(x, y)):
                        fx, fy = find(x), find(y)
                        if fx == fy:
                            continue
                        # "Otherwise, do not merge": no join may bring together, even through an entry
                        # with no root, two entries whose roots fail the rule
                        if all(compatible(p, q) for p in comp_members[fx] for q in comp_members[fy]):
                            par[fy] = fx
                            comp_members[fx] += comp_members.pop(fy)
            comp = collections.defaultdict(list)
            for i in inf:
                comp[find(i)].append(i)
            for grp in comp.values():
                r0 = min(grp)
                for i in sorted(grp):
                    rep[(i, k)] = r0
                    members[(r0, k)].append(i)
                    if i != r0:
                        neg_flag(f"entry {i + 1} joined into an entry with the same spelling ({k})", L[i]["name"],
                                 sorted(defs(i)), r0, sorted(set().union(*(defs(m) for m in grp if m != i))))
                        report.append(("joined into an entry with the same spelling", L[i]["name"],
                                       f"{k}-{L[i].get('idn') or f'{i + 1:05d}'} -> "
                                       f"{k}-{L[r0].get('idn') or f'{r0 + 1:05d}'}"))

    # 2. roots, chosen in each file the entry is in (2026-12-15 page round 9, r-xfile2 "B. Same file
    #    first; else a placeholder"): among the entries spelled like the root that are in the same file;
    #    if the file has none, a root S in this file (one per spelling per file). r-xfile2 note: "if a
    #    cross-file root has a closely-matching gloss (using the meaning-matcher option F) copy that
    #    gloss for the "placeholder" (which is then no longer a placeholder)": see COPY_MIN_WORDS.
    #    Ties among several same-spelled entries: --root-steps (r-ties3 "F": words, label, grams).
    exact, lower = collections.defaultdict(list), collections.defaultdict(list)
    for i, e in enumerate(L):
        if i in dropped:
            continue
        exact[e["name"]].append(i)
        lower[e["name"].lower()].append(i)

    def home(j, k):
        """The file an entry is looked at in: k if it is there, else its first file."""
        return k if k in ent_files[j] else ent_files[j][0]

    def pick(i, cands, k):
        """The candidate the steps choose; candidates joined into one S count once. -> (entry, step, tied)"""
        group = collections.defaultdict(list)
        for j in cands:
            f = home(j, k)
            group[(f, rep.get((j, f), j))].append(j)
        mem = {min(g): members.get((key[1], key[0]), g) for key, g in group.items()}
        top = sorted(mem)
        if len(top) == 1:
            return top[0], "one", top
        for step in a.root_steps.split(","):
            if step == "words":
                mine = W.entry(L[i])
                score = {j: len(mine & set().union(*(W.entry(L[m]) for m in mem[j]))) for j in top}
            elif step == "chars":
                mine = W.chars(L[i])
                score = {j: len(mine & set().union(*(W.chars(L[m]) for m in mem[j]))) for j in top}
            elif step == "grams":
                score = {j: W.grams(W.runs(L[i]), [r for m in mem[j] for r in W.runs(L[m])]) for j in top}
            elif step == "seq":
                score = {j: W.seq(W.runs(L[i]), [r for m in mem[j] for r in W.runs(L[m])]) for j in top}
            elif step == "label":
                score = {j: int(ent_subs[i] in [ent_subs[m] for m in mem[j]]) for j in top}
            else:
                sys.exit(f"--root-steps: unknown step {step}")
            best = max(score.values())
            if best:                         # 0 / () = nothing shared: the step does not narrow
                top = [j for j in top if score[j] == best]
            if len(top) == 1:
                return top[0], step, top
        return top[0], None, top

    root_in = {}    # (entry, file) -> root entry in that file, or ("placeholder", root, entry in another file or None)
    how = collections.Counter()
    for i, e in enumerate(L):
        r = e["root"]
        if not r or i in dropped:
            continue
        if r == e["name"]:
            for k in ent_files[i]:
                root_in[(i, k)] = i
            how["root is the entry itself"] += 1
            continue
        cands = [j for j in exact.get(r, []) if j != i]
        basis = "exact spelling"
        if not cands:
            cands = [j for j in lower.get(r.lower(), []) if j != i]
            basis = "spelling ignoring letter case"
            if cands:
                report.append(("root matched only ignoring letter case", e["name"], f"{r} -> {L[cands[0]]['name']}"))
        for k in ent_files[i]:
            if not cands:
                root_in[(i, k)] = ("placeholder", r, None, r)
                how["root has no entry anywhere: root S in this file"] += 1
                continue
            here = [j for j in cands if k in ent_files[j]]
            pool = here or cands
            rootlike = [j for j in pool if L[j]["root"] in (None, L[j]["name"])]
            j, step, top = pick(i, rootlike or pool, k)
            where_ = "in its own file" if here else "only in another file: root S in this file"
            how[f"root {where_}; " + ("one entry with that spelling" if step == "one" else
                                       f"settled by {step}" if step else "still tied: first in source order")] += 1
            if step is None:
                report.append(("root still tied", e["name"],
                               f"{k}: root {r}: {len(top)} candidates left; chose {L[j]['name']} "
                               f"'{(L[j]['senses'][0]['definition'] or '')[:20]}'"))
            report.append(("root choice", e["name"], f"{k}: {r} -> entry {j + 1} "
                           f"'{(L[j]['senses'][0]['definition'] or '')[:20]}' by {step or 'source order'} ({basis})"
                           + ("" if here else ", another file: root S in this file")))
            # a root S standing for an entry matched only ignoring capitals is spelled like that entry
            # ("Pangi" for the root "pangi"), as the cross-file link was: V167 lets the exact spelling
            # decide, so a root S spelled "pangi" would pull every "pangi" link to itself
            root_in[(i, k)] = j if here else ("placeholder", r, j, L[j]["name"])
    for j in {v for v in root_in.values() if isinstance(v, int)}:
        if not L[j]["root"]:
            for k in ent_files[j]:
                root_in[(j, k)] = j
            how["no root on the page, but chosen as another entry's root: its own root"] += 1

    # 3. ids: entry n (1-based source order) in file k -> "<k>-<n>"; examples "<k>-<n>-x<m>"
    def sid(k, n):
        return f"{k}-{L[n].get('idn') or f'{n + 1:05d}'}"

    def copy_glosses(m, j, k):
        """r-xfile2 note: the glosses of the same-spelled entry j (another file) that match entry m's
        definitions closely, as [(definition, S id it is copied from)]. Close = at least COPY_MIN_WORDS
        Chinese words (the "words" step of option F) shared with m's definitions."""
        f = ent_files[j][0]
        r0 = rep.get((j, f), j)
        mine = W.entry(L[m])
        out = []
        for x in members.get((r0, f), [j]):
            for s in L[x]["senses"]:
                d = (s["definition"] or "").strip()
                if d and len(W.of(s["definition"]) & mine) >= COPY_MIN_WORDS:
                    out.append((s["definition"], sid(f, r0)))
        return out

    # 4. XML
    heads = collections.defaultdict(list)
    exs = collections.defaultdict(list)
    placeholders = collections.defaultdict(dict)    # file -> root string -> id
    counts = collections.Counter()
    ex_records = collections.defaultdict(list)      # file -> example records, before the repeats go
    xcount = collections.Counter()                  # (file, entry) -> examples numbered so far
    by_code = {}
    alt_sentences, alt_by_name = {}, {}
    ex_code_one = {r["sentence"] for r in read_tsv(a.tables / "ex_code_one.tsv")}
    ex_code_one_used = set()
    for r in read_tsv(a.tables / "alt_sentences.tsv"):
        if L[int(r["entry"]) - 1]["name"] != r["headword"]:
            sys.exit(f"alt_sentences.tsv: entry {r['entry']} is no longer {r['headword']}")
        alt_sentences[(int(r["entry"]), r["example"])] = [q.strip() for q in r["sentences"].split("‖")]
        # same-spelled entries are written together under the first one's number: the headword finds it too
        alt_by_name[(r["headword"].lower(), r["example"])] = alt_sentences[(int(r["entry"]), r["example"])]
    for r in labels.values():
        if r["code"] and r["kind"] in ("variety", "ritual", "general"):
            by_code[r["code"]] = by_code[r["code"].rstrip(".")] = r
    dropped_examples = list(early_dropped_examples)

    def place_side(printed, text, codes, k, sub):
        """[(file, text, subdialects, FORM note)]"""
        if codes and all(c == "Z" for c in codes):
            # ex-code-loan (2026-12-16 page round 13, "A. Z to the notes"): Z is a loan mark, not a variety
            report.append(("ex-code-loan: Z out of an '=' side, FORM noted", text, printed))
            return [(k, text, sub, "撒奇拉亞借詞")]
        if not codes and printed in ex_code_one:
            got = example_sides(printed, k, sub, printed, None)
            return [(d_, t_, s_, n_ or "") for d_, t_, s_, n_ in got]
        rows = [by_code.get(c) for c in codes]
        if codes and all(rows):
            place_ = collections.defaultdict(list)       # dialect -> subdialects (one S per dialect)
            for r in rows:
                for d in r["dialect"].split(","):
                    if r["subdialect"] and r["subdialect"] not in place_[d]:
                        place_[d].append(r["subdialect"])
                    place_.setdefault(d, [])
            return [(d, text, ",".join(sorted(subs_, key=sub_order.index)), "") for d, subs_ in place_.items()]
        return [(k, printed, sub, "")]           # no code, or not a variety code (a loan mark): as printed

    def example_sides(amis, k, sub, name, i):
        """"=" in an example (2026-12-15 page round 4, ex-eq: "C. Split W and S, codes become
        subdialect" + "For the Ps, drop everything in the parentheses, then handle the remainder as
        normal. Drop the Ms."): [(file, text, subdialect)]."""
        kind = TX.eq_kind(amis)
        sents = (alt_sentences.get((i + 1, amis)) or alt_by_name.get(((name or "").lower(), amis))) if kind == "P" else None
        if sents:
            # pol027 rows you decided (tables/alt_sentences.tsv; 2026-12-16 page round 14, pol027-list)
            report.append(("pol027: one S per option (alt_sentences.tsv)", name, f"{amis} -> " + " | ".join(sents)))
            return [q for s_ in sents for q in example_sides(s_, k, sub, name, i)]
        if kind == "P":
            # pol027 (2026-12-16 page round 13, "A. One S per option (414 now)"; the card: "write out the
            # cases where the word before and the alternative share most of their letters or have the same
            # affix, and show you the rest as a list first"): one "(= …)" group of single words after one
            # word -> one sentence per option, the alternative in the word's place (capital kept).
            groups = re.findall(r"\(\s*=", amis)
            m = ALT_EQ.search(amis)
            if len(groups) == 1 and m:
                w0 = m.group(1)
                alts = [q.strip() for q in m.group(3).split("=")]
                if alts and all(ALT_WORD.fullmatch(q) for q in alts):
                    def safe(q):
                        q0, a0 = nrm1(re.sub(r"\s*\(.*", "", q)), nrm1(w0)
                        return (difflib.SequenceMatcher(None, a0, q0).ratio() >= 0.5 or a0[:2] == q0[:2]
                                or a0[-2:] == q0[-2:])
                    if all(safe(q) for q in alts):
                        base = amis[:m.start()] + w0 + (m.group(2) or "") + amis[m.end():]
                        sents = [re.sub(r"\s{2,}", " ", base).strip()]
                        for q in alts:
                            q = q[:1].upper() + q[1:] if w0[:1].isupper() else q
                            sents.append(re.sub(r"\s{2,}", " ", amis[:m.start()] + q + amis[m.end():]).strip())
                        report.append(("pol027: one S per option", name, f"{amis} -> " + " | ".join(sents)))
                        return [q for s_ in sents for q in example_sides(s_, k, sub, name, i)]
                    report.append(("pol027: alternative not like the word: held for a card", name, amis))
            rest = TX.drop_eq_parens(amis)
            if rest != amis:
                report.append(("example: (= …) dropped", name, f"{amis} -> {rest}"))
                amis, kind = rest, TX.eq_kind(rest)
            else:
                report.append(("example: (= … never closed, kept as printed", name, amis))
                return [(k, amis, sub, "")]
        if kind == "M":
            dropped_examples.append((i, name, amis, "a sentence with '=' between some of its words; 2026-12-15 page "
                                                    "round 4, ex-eq note: \"Drop the Ms.\""))
            return []
        if kind is None and amis in ex_code_one:
            # ex-code-one (2026-12-16 page round 14, "A. Code out, S to that file", note "Unless we have
            # evidence that the code is in the middle of the sentence because of a parsing error."; none of
            # the 4 inside a sentence sits at a cut): a sentence whose codes all name varieties of one
            # FormosanBank dialect loses them and goes to that file, with those subdialects
            cs = [c for g in ANY_CODE.findall(amis) for c in re.split(r"[\s,]+", g.strip()) if c]
            rows_ = [by_code.get(c) for c in cs]
            if cs and all(rows_) and all(r_["kind"] in ("variety", "ritual") for r_ in rows_):
                # round 17, codes r006 ("kaemangay(E S)", "both Coastal and unknown: one copy in each file"):
                # codes of several dialects give one copy per dialect
                text = re.sub(r"\s{2,}", " ", ANY_CODE.sub("", amis)).strip()
                text = re.sub(r"\s+([,.!?])", r"\1", text)
                out_ = []
                for d_ in dict.fromkeys(d__ for r_ in rows_ for d__ in r_["dialect"].split(",")):
                    subs_ = sorted({r_["subdialect"] for r_ in rows_ if r_["subdialect"] and d_ in r_["dialect"].split(",")},
                                   key=sub_order.index)
                    report.append(("ex-code-one: code out, S to that file", name, f"{amis} -> {d_}/{','.join(subs_)}: {text}"))
                    out_.append((d_, text, ",".join(subs_), ""))
                ex_code_one_used.add(amis)
                return out_
        if kind not in ("W", "S"):
            return [(k, amis, sub, "")]
        out = []
        for printed, text, codes in TX.split_sides(amis):
            out += place_side(printed, text, codes, k, sub)
        report.append((f"example split at '=' ({kind})", name,
                       f"{amis} -> " + " | ".join(f"{d}:{tx}{'/' + s if s else ''}" for d, tx, s, _ in out)))
        return out
    # r-tapol (2026-12-15 page round 10, "A. Two root S: One per meaning"): the root S of one spelling in
    # one file is split when its glosses come from entries in other files whose copied glosses share no
    # word (tapol 「腐爛的食物」 / 「眺望，鳥瞰」); sources that gave no gloss go with the first meaning
    contrib = collections.defaultdict(lambda: collections.defaultdict(set))  # (file, spelling) -> source -> glosses
    for (m, k), ro in root_in.items():
        if isinstance(ro, tuple) and ro[2] is not None and m not in dropped:
            contrib[(k, ro[3])][ro[2]] |= {d for d, _ in copy_glosses(m, ro[2], k)}
    ph_cluster = {}                     # (file, spelling, source entry) -> meaning number
    for (k, pf), by_src in contrib.items():
        given = sorted(j for j, g in by_src.items() if g)
        cl = {}
        for j in given:
            ws = set().union(*(W.of(d) for d in by_src[j]))
            for j2 in list(cl):
                if ws & set().union(*(W.of(d) for d in by_src[j2])):
                    cl[j] = cl[j2]
                    break
            else:
                cl[j] = len(set(cl.values()))
        for j in by_src:
            ph_cluster[(k, pf, j)] = cl.get(j, 0)
        if len(set(cl.values())) > 1:
            report.append(("r-tapol: root S split by meaning", pf,
                           f"{k}: " + " | ".join(f"{sid(ent_files[j][0], j)} -> meaning {cl[j] + 1}" for j in given)))
    for i, e in enumerate(L):
        # a rejected entry (an affix) gets no headword S, but its example sentences are kept
        for k in ent_files[i]:
            if rep.get((i, k), i) != i:
                continue                      # joined: written with its representative
            mem = members.get((i, k), [i])
            sub = ",".join(sorted({v for m in mem for v in ent_subs[m][k].split(",") if v}, key=sub_order.index))
            S = ET.Element("S", id=sid(k, i))
            if e["name"].strip().startswith(("-", "–")) or e["name"].strip().endswith(("-", "–")):
                S.set("bound", "yes")       # the book's en dash ("mi –") is the hyphen clean_xml makes of it
            # roots: every root the joined entries name, comma-separated (POL-065: "several roots are
            # comma-separated"), in source order; each root once
            roots = []                         # (original_root, root_id or None for a placeholder)
            sources = collections.defaultdict(list)   # placeholder root -> [(entry, same-spelled entry in another file)]
            phform = {}                                # root as the entry names it -> spelling of its root S
            for m in mem:
                ro = root_in.get((m, k))
                if isinstance(ro, int):
                    pair = (L[ro]["name"] if ro == m else (L[m]["root"] or L[ro]["name"]), sid(k, rep.get((ro, k), ro)))
                elif isinstance(ro, tuple):
                    pair = (ro[1], None)
                    phform[ro[1]] = (ro[3], ph_cluster.get((k, ro[3], ro[2]), 0))
                    if ro[2] is not None:
                        sources[ro[1]].append((m, ro[2]))
                else:
                    continue
                if pair[0] not in [p[0] for p in roots] and (pair[1] is None or pair[1] not in [p[1] for p in roots]):
                    roots.append(pair)
            # entries that name different roots were joined only when the shorter root is inside the
            # longer (r-pooled note): "merge and use the shorter root"
            if len(roots) > 1:
                short = min(roots, key=lambda p: len(p[0]))
                if all(short[0] in p[0] for p in roots):
                    report.append(("joined entries name different roots: the shorter kept", e["name"],
                                   f"{k}: " + " | ".join(a for a, b in roots)))
                    roots = [short]
            for n, (r, rid) in enumerate(roots):
                if rid is None and i not in dropped:                # a root with no entry: one placeholder S per spelling per file
                    pf = phform.get(r, (r, 0))      # (spelling of the root S, meaning number)
                    if pf not in placeholders[k]:
                        placeholders[k][pf] = (f"{k}-R{len(placeholders[k]) + 1:04d}", set(), {})
                    placeholders[k][pf][1].update(v for v in sub.split(",") if v)
                    for m, j in sources.get(r, []):
                        for d, src in copy_glosses(m, j, k):
                            placeholders[k][pf][2].setdefault(d, src)
                    roots[n] = (r, placeholders[k][pf][0])
            if roots:
                S.set("original_root", ",".join(p[0] for p in roots))
                S.set("root_id", ",".join(p[1] for p in roots))
            if len(roots) > 1:
                report.append(("joined entries name different roots: all kept (V169)", e["name"],
                               f"{k}: " + " | ".join(f"{a} {b}" for a, b in roots)))
            f = ET.SubElement(S, "FORM", kindOf="original")
            f.text = e["name"]
            notes = list(dict.fromkeys(n for m in mem for n in ent_notes[m]))
            if notes:
                f.set("notes", "; ".join(notes))
            # round 15: a "+" equivalent that is this word in pieces, or a "+" word of its own: the FORM
            # hyphenated, a W with an M per piece (standardize.py removes the hyphens on the standard tier)
            segf = next((L[m].get("seg_form") for m in mem if L[m].get("seg_form")), None) or \
                (e["name"] if any(L[m].get("seg") for m in mem) else None)
            if segf:
                f.text = segf
            # round 15, pol028-spell rule: spellings of the headword as variant FORMs (POL-028)
            for v_ in dict.fromkeys(v_ for m in mem for v_ in alt_forms.get(m, [])):
                if v_ != f.text:
                    ET.SubElement(S, "FORM", kindOf="original", ver="alt").text = v_
            first, seen_defs, orphan = True, set(), []
            all_defs = {(s["definition"] or "").strip().rstrip("。") for m in mem for s in L[m]["senses"]}
            tr_of = {}
            for s in (s for m in mem for s in L[m]["senses"]):
                d = (s["definition"] or "").strip()
                if d and s["definition"] in seen_defs and s.get("note") and s["definition"] in tr_of:
                    # a meaning written already (ti'edap's second 「襯裡，內層。」 once 「見 ti'edap」 left it for the
                    # notes, round 17): its note goes on the TRANSL that is written
                    t_ = tr_of[s["definition"]]
                    if s["note"] not in (t_.get("notes") or "").split("; "):
                        t_.set("notes", "; ".join([q for q in [t_.get("notes"), s["note"]] if q]))
                        report.append(("note of a repeated meaning goes on its TRANSL", e["name"], f"{k}: {d} | notes: {s['note']}"))
                if not d or s["definition"] in seen_defs:
                    orphan += s.get("stmt_notes", [])      # cut-stmt B on a sense with no TRANSL of its own
                    continue
                seen_defs.add(s["definition"])
                text = s["definition"]
                q = EQ_DEF.match(text)
                if q and "=" in q.group(1) and not q.group(2).startswith("的"):
                    # def-eq2 "A. As the round-7 lines": "tomoko = moko棲息。" -> 棲息。, the words are
                    # equivalents (not written); a Chinese the S already has is not written twice
                    zh = q.group(2).lstrip("。 ")
                    dup = zh.rstrip("。") in all_defs
                    report.append(("def-eq2: Amis words before the Chinese are equivalents", e["name"],
                                   f"{k}: {text} -> " + ("(the S already has it)" if dup else zh)))
                    if dup:
                        continue
                    text = zh
                t = ET.SubElement(S, "TRANSL", {"xml:lang": "zho"})
                t.text = text
                tr_of[s["definition"]] = t
                nt = "; ".join([q for q in [s.get("note")] if q] + s.get("stmt_notes", []))
                if nt:
                    t.set("notes", nt)
                if not first:
                    t.set("ver", "alt")
                first = False
            if orphan:
                t0 = S.find("TRANSL")
                if t0 is None:
                    sys.exit(f"cut-stmt notes with no TRANSL to carry them: {e['name']} {orphan}")
                t0.set("notes", "; ".join([q for q in [t0.get("notes")] if q] + orphan))
                report.append(("cut-stmt: notes of a sense with no TRANSL go on the first TRANSL", e["name"],
                               f"{k}: {'; '.join(orphan)}"))
            if sub:
                for el in S:
                    el.set("subdialect", sub)
            if segf:
                # one W per word (round 20: a "+" phrase such as tada-maan ko faloco' has several words);
                # an M per piece of a hyphenated word
                for wn, wd in enumerate(segf.split(), 1):
                    Wh = ET.SubElement(S, "W", id=f"{S.get('id')}-w{wn}")
                    ET.SubElement(Wh, "FORM", kindOf="original").text = wd
                    if "-" in wd:
                        for mn, q in enumerate(wd.split("-"), 1):
                            Mh = ET.SubElement(Wh, "M", id=f"{S.get('id')}-w{wn}-m{mn}")
                            ET.SubElement(Mh, "FORM", kindOf="original").text = q
                    if sub:
                        for el in Wh.iter("FORM"):
                            el.set("subdialect", sub)
            if i not in dropped:
                heads[k].append(S)
                counts[("headword S", k)] += 1
            printed = [x for m in mem for s in L[m]["senses"] for x in s["examples"]]
            printed += [{"amis": am, "zh": zh} for m in mem for am, zh in added_examples.get(m, [])]  # misa-
            for x in printed:
                if "eqline" in x:      # tables/eq_lines.tsv (round 19): written as read, codes already out
                    sides_x = place_side(x["amis"], x["amis"], x["eqline"], k, sub)
                else:
                    sides_x = [q for pr, tx_, cs in TX.split_sides(x["amis"]) for q in place_side(pr, tx_, cs, k, sub)] \
                        if x.get("coded") else example_sides(x["amis"], k, sub, e["name"], i)
                for k2, am, sub2, fn in sides_x:
                    # ex-alt (2026-12-15 page round 10, "A. Drop the parenthesized words"): "Awa(awaay) ko…"
                    new = re.sub(r"\s+", " ", ALT_PAREN.sub(lambda m: m.group(0) if len(m.group(1).strip()) < 2 else " ", am)).strip()
                    if new != am:
                        report.append(("ex-alt: Amis words in parentheses dropped", e["name"], f"{am} -> {new}"))
                        am = new
                    xcount[(k2, i)] += 1
                    ex_records[k2].append({"id": f"{sid(k2, i)}-x{xcount[(k2, i)]}", "amis": am, "zh": x["zh"],
                                           "ref": x.get("ref"), "fnote": fn or x.get("fnote"), "subs": {v for v in sub2.split(",") if v},
                                           "readings": x.get("readings")})
    for k, ph in placeholders.items():
        for (r, _), (pid, subset, copied) in ph.items():
            sub = ",".join(sorted(subset, key=sub_order.index))
            S = ET.Element("S", id=pid, original_root=r, root_id=pid)
            if r.strip().startswith(("-", "–")) or r.strip().endswith(("-", "–")):
                S.set("bound", "yes")
            f = ET.SubElement(S, "FORM", kindOf="original")
            f.text = r
            for n, (d, src) in enumerate(copied.items()):
                t = ET.SubElement(S, "TRANSL", {"xml:lang": "zho"})
                t.text = d
                t.set("notes", f"copied from {src}, the book's entry for {r} in another variety")
                if n:
                    t.set("ver", "alt")
            if sub:
                for el in S:
                    el.set("subdialect", sub)
            if copied:
                counts[("root S with a copied gloss", k)] += 1
                report.append(("root S in this file, gloss copied from another file", r,
                               f"{pid}: " + " / ".join(f"{d} ({src})" for d, src in copied.items())))
            heads[k].append(S)
            counts[("placeholder root S", k)] += 1
    # example sentences: one S per distinct (sentence, translation) in a file (def-amis note: "example
    # sentences doc should be deduped"); the first keeps its id, the subdialects are pooled
    for k, recs in ex_records.items():
        keep = {}
        for x in recs:
            key = (x["amis"], x["zh"] or "")
            if key in keep:
                keep[key]["subs"] |= x["subs"]
                counts[("example repeat dropped", k)] += 1
                continue
            keep[key] = x
        # one-word lines (2026-12-16 page round 15, one-word note: "these all get their meanings added to
        # their headword IF IT ALREADY HAS A HEADWORD and gets a new dictionary entry otherwise. They
        # definitely leave the examples."): an example whose Amis, brackets aside, is one word, with a
        # Chinese meaning and no "+" pieces. A headword in this file spelled the same (case and ! ^ : ? . ,
        # aside) gets the meaning as a TRANSL, unless it has that Chinese already; otherwise a new headword
        # S "<file>-<entry>-o<n>" with this meaning and no root. The line leaves the examples.
        def ow_key(w):
            return re.sub(r"[!^:?.,]", "", (w or "").lower()).strip()
        hidx = collections.defaultdict(list)
        for S_ in heads[k]:
            b_ = S_.find("FORM[@kindOf='original']")
            if b_ is not None and b_.get("ver") is None:
                hidx[ow_key(b_.text)].append(S_)
        onum = collections.Counter()
        root_names = {e_["root"] for j_, e_ in enumerate(L) if j_ not in dropped and e_.get("root")}
        for key, x in list(keep.items()):
            core = re.sub(r"\s*[(（][^)）]*[)）]", "", x["amis"] or "").strip()
            zh_ = (x["zh"] or "").strip()
            if len(core.split()) != 1 or not zh_ or plus_words(x["amis"]) or not re.search(r"[A-Za-z]", core):
                continue
            # a kept-apart line, or one side of a kept-apart "=" line ("sakacaaw = sakaecaaw", split at "=")
            apart_ = [r_ for r_ in neg_apart if r_[2] == x["zh"] and
                      x["amis"].strip() in [q.strip() for q in r_[1].split("=")]]
            if apart_:
                neg_apart_used.update(apart_)
                report.append(("negation: kept apart: the line stays an example", x["id"], f"{x['amis']} | {x['zh']}"))
                continue
            ent = re.match(r"[A-Za-z]+-(\d{5}(?:-[a-z]\d+)?)-x\d+$", x["id"]).group(1)
            own = x["id"].rsplit("-x", 1)[0]
            cands = hidx.get(ow_key(core), [])
            subs_ = ",".join(sorted(x["subs"], key=sub_order.index))
            if cands:
                tgt = next((S_ for S_ in cands if S_.get("id") == own), None) or \
                    max(cands, key=lambda S_: (len(W.of(zh_) & set().union(*[W.of(t.text or "") for t in S_.findall("TRANSL")])), -cands.index(S_)))
                have = [t.text or "" for t in tgt.findall("TRANSL")]
                if zh_.rstrip("。") in {h.strip().rstrip("。") for h in have}:
                    report.append(("one-word: meaning already on the headword: line leaves the examples", x["id"], f"{x['amis']} | {zh_} -> {tgt.get('id')}"))
                else:
                    pos = max([list(tgt).index(t) for t in tgt.findall("TRANSL")] or [list(tgt).index(tgt.find("FORM"))]) + 1
                    t = ET.Element("TRANSL", {"xml:lang": "zho"})
                    t.text = zh_
                    if have:
                        t.set("ver", "alt")
                    if x["ref"]:
                        t.set("notes", x["ref"])
                    if subs_:
                        t.set("subdialect", subs_)
                    tgt.insert(pos, t)
                    m_ = re.fullmatch(r"[A-Za-z]+-(\d{5})(?:-[ev]\d+)?", tgt.get("id"))
                    if m_:
                        neg_flag("one-word line becomes a meaning of the headword (round 15)", core, [zh_],
                                 int(m_.group(1)) - 1, have)
                    report.append(("one-word: meaning added to the headword", x["id"], f"{x['amis']} | {zh_} -> {tgt.get('id')}"))
                counts[("one-word line to a headword", k)] += 1
            else:
                onum[(k, ent)] += 1
                S_ = ET.Element("S", id=f"{k}-{ent}-o{onum[(k, ent)]}")
                if core in root_names:
                    # 2026-12-16 chat ruling: "They do not have roots. Unless they are determined to be some
                    # other entry's root, in which case by policy they become their own root." (POL-065)
                    S_.set("original_root", core)
                    S_.set("root_id", S_.get("id"))
                    report.append(("one-word: new headword is another entry's root: its own root (round 18)", x["id"], core))
                fo = ET.SubElement(S_, "FORM", kindOf="original")
                fo.text = core
                if x.get("fnote"):
                    fo.set("notes", x["fnote"])
                t = ET.SubElement(S_, "TRANSL", {"xml:lang": "zho"})
                t.text = zh_
                if x["ref"]:
                    t.set("notes", x["ref"])
                if subs_:
                    for el in S_:
                        el.set("subdialect", subs_)
                heads[k].append(S_)
                hidx[ow_key(core)].append(S_)
                counts[("one-word line: new headword S", k)] += 1
                report.append(("one-word: new headword", x["id"], f"{x['amis']} | {zh_} -> {S_.get('id')}"))
            del keep[key]
        for x in keep.values():
            X = ET.Element("S", id=x["id"])
            fx = ET.SubElement(X, "FORM", kindOf="original")
            fx.text = x["amis"]
            if x.get("fnote"):
                fx.set("notes", x["fnote"])
            # a Chinese numbered ㊀ ㊁ (round 16, defs-phrase note: "Handle the ㊀s correctly!"): one TRANSL
            # per reading, the second and later marked ver="alt" as a headword's further meanings are
            for rn, z_ in enumerate(x.get("readings") or ([x["zh"]] if x["zh"] else [])):
                tx = ET.SubElement(X, "TRANSL", {"xml:lang": "zho"})
                tx.text = z_
                if rn:
                    tx.set("ver", "alt")
                if x["ref"]:
                    tx.set("notes", x["ref"])
            pw = plus_words(x["amis"])
            if pw:
                fx.text = pw[0]
                for wn, ps in enumerate(pw[1], 1):
                    Wx = ET.SubElement(X, "W", id=f"{x['id']}-w{wn}")
                    ET.SubElement(Wx, "FORM", kindOf="original").text = "-".join(ps)
                    if len(ps) > 1:
                        for mn, q in enumerate(ps, 1):
                            Mx = ET.SubElement(Wx, "M", id=f"{x['id']}-w{wn}-m{mn}")
                            ET.SubElement(Mx, "FORM", kindOf="original").text = q
                report.append(("plus-wm: word hyphenated, pieces as M", x["id"], f"{x['amis']} -> {pw[0]}"))
            elif "+" in (x["amis"] or ""):
                report.append(("plus-wm: '+' line left as printed (formula, doubtful piece or parenthesis)", x["id"], x["amis"]))
            sub = ",".join(sorted(x["subs"], key=sub_order.index))
            if sub:
                for el in X.iter():
                    if el.tag in ("FORM", "TRANSL"):          # W and M FORMs too (POL-067)
                        el.set("subdialect", sub)
            exs[k].append(X)
            counts[("example S", k)] += 1

    if neg_apart - neg_apart_used:
        sys.exit(f"negation_apart.tsv: rows the build no longer meets: {sorted(neg_apart - neg_apart_used)}")
    outdir = a.out / "Amis"
    outdir.mkdir(parents=True, exist_ok=True)
    # numbered readings ㊀ ㊁ left in a TRANSL (2026-12-16 page round 17, circled "A. Split as proposed"):
    # tables/circled_splits.tsv, keyed by the FORM and the TRANSL as built; one TRANSL per reading, the second
    # and later ver="alt", text before ㊀ that describes the readings in the notes
    circ = {(r["form"], r["transl"]): r for r in read_tsv(a.tables / "circled_splits.tsv")}
    circ_used = set()
    for k in DIALECT_ORDER:
        for S in heads.get(k, []) + exs.get(k, []):
            f0 = S.find("FORM")
            for t in list(S.findall("TRANSL")):
                r = circ.get((f0.text, t.text))
                if not r:
                    continue
                circ_used.add((f0.text, t.text))
                pos = list(S).index(t)
                rds = [q.strip() for q in r["readings"].split(" ‖ ")]
                t.text = rds[0]
                if r["note"]:
                    t.set("notes", "; ".join([q for q in [t.get("notes")] if q] + [r["note"]]))
                for n_, z_ in enumerate(rds[1:], 1):
                    t2 = ET.Element("TRANSL", {q: v for q, v in t.attrib.items() if q != "notes"})
                    t2.set("ver", "alt")
                    t2.text = z_
                    S.insert(pos + n_, t2)
                report.append(("circled readings: one TRANSL each (round 17)", S.get("id"), f"{r['transl']} -> " + " | ".join(rds)
                               + (f" | notes: {r['note']}" if r["note"] else "")))
    if set(circ) - circ_used:
        sys.exit(f"circled_splits.tsv: rows the build no longer meets: {sorted(set(circ) - circ_used)}")

    # tables/transl_fixes.tsv (2026-12-16 page round 18, cut-bracket "A"): translations the site cut at a
    # bracket, keyed by the S's FORM and the TRANSL as built, in every file. set = the TRANSL becomes
    # transl_new (removed instead when the S already has that text), with notes; remove = the TRANSL goes;
    # remove_s = the S that has this TRANSL goes (an "example" that was a piece of a cut sentence); add =
    # the S that has this TRANSL gains transl_new. The first TRANSL of an S carries no ver.
    tfix = read_tsv(a.tables / "transl_fixes.tsv")
    tfix_used = set()
    for k in DIALECT_ORDER:
        for lst in (heads.get(k, []), exs.get(k, [])):
            for S in list(lst):
                f0 = S.find("FORM")
                touched = False
                for n_, r in enumerate(tfix):
                    if f0 is None or qnorm(f0.text) != qnorm(r["form"]) or (r["file"] and r["file"] != k):
                        continue
                    hit = [t for t in S.findall("TRANSL") if qnorm(t.text) == qnorm(r["transl"])]
                    act = r["action"]
                    if not r["transl"] and act == "add" and lst is heads.get(k) and not S.findall("TRANSL"):
                        # a record with no meaning yet (a root record): the meaning is its first TRANSL
                        t2 = ET.Element("TRANSL", {"xml:lang": "zho"})
                        t2.text = r["transl_new"]
                        if f0.get("subdialect"):
                            t2.set("subdialect", f0.get("subdialect"))
                        S.insert(max(list(S).index(q) for q in S.findall("FORM")) + 1, t2)
                        tfix_used.add(n_)
                        touched = True
                        report.append(("cut bracket: meaning added (round 18)", S.get("id"), f"{r['form']} + {r['transl_new']} | {r['row']}"))
                        continue
                    if not hit:
                        continue
                    tfix_used.add(n_)
                    touched = True
                    t = hit[0]
                    if act == "remove_s":
                        lst.remove(S)
                        report.append(("cut bracket: S removed (round 18)", S.get("id"), f"{r['form']} | {r['transl']} | {r['row']}"))
                        break
                    if act == "add":
                        if qnorm(r["transl_new"]) not in [qnorm(q.text) for q in S.findall("TRANSL")]:
                            t2 = ET.Element("TRANSL", {q: v for q, v in t.attrib.items() if q != "notes"})
                            t2.set("ver", "alt")
                            t2.text = r["transl_new"]
                            S.insert(max(list(S).index(q) for q in S.findall("TRANSL")) + 1, t2)
                        report.append(("cut bracket: meaning added (round 18)", S.get("id"), f"{r['form']} + {r['transl_new']} | {r['row']}"))
                        continue
                    if act == "set" and qnorm(r["transl_new"]) not in [qnorm(q.text) for q in S.findall("TRANSL")]:
                        t.text = r["transl_new"]
                        if r["notes"]:
                            t.set("notes", "; ".join([q for q in [t.get("notes")] if q] + [r["notes"]]))
                        report.append(("cut bracket: translation repaired (round 18)", S.get("id"),
                                       f"{r['transl']} -> {r['transl_new']}" + (f" | notes: {r['notes']}" if r["notes"] else "") + f" | {r['row']}"))
                    elif act in ("set", "remove"):
                        S.remove(t)
                        report.append(("cut bracket: translation removed (round 18)", S.get("id"),
                                       f"{r['transl']}" + (" (the S has the repaired text already)" if act == "set" else "") + f" | {r['row']}"))
                    else:
                        sys.exit(f"transl_fixes.tsv: unknown action {act}")
                if touched and S in lst:
                    ts = S.findall("TRANSL")
                    if not ts and lst is heads.get(k):
                        sys.exit(f"transl_fixes.tsv: {S.get('id')} would be left with no translation")
                    for n_, t in enumerate(ts):
                        if n_ == 0:
                            t.attrib.pop("ver", None)
                        else:
                            t.set("ver", "alt")
    # 2026-12-16 page round 19, eq-tail "A. Take the "=" off (rows as marked)": the book follows a line with
    # "= another word", and the site put that word on the next line, leaving the "=" at the end of the
    # Chinese. The next line is handled like any other; the "=" goes.
    for k in DIALECT_ORDER:
        for lst in (heads.get(k, []), exs.get(k, [])):
            for S in lst:
                for t in S.findall("TRANSL"):
                    if re.search(r"\s*[=＝]\s*$", t.text or ""):
                        new_ = re.sub(r"\s*[=＝]\s*$", "", t.text)
                        report.append(("translation: trailing '=' removed (round 19, eq-tail)", S.get("id"), f"{t.text} -> {new_}"))
                        t.text = new_
    if len(tfix_used) != len(tfix):
        sys.exit(f"transl_fixes.tsv: rows the build no longer meets: {[tfix[n_]['form'] + ' | ' + tfix[n_]['transl'] for n_ in range(len(tfix)) if n_ not in tfix_used]}")
    dup_gone = dup_joins(a.tables / "dup_joins.tsv", heads, exs, report, qnorm)
    swadesh_ids(links_log, heads, report, a.swadesh_rows, W.of)

    for k in DIALECT_ORDER:
        if k not in heads:
            continue
        # POL-067: a file whose dialect has a single source carries no subdialect. The entries the book
        # gives to no single variety (一般用語) carry none and count as one more source (d-gensub B).
        values = {v for S in heads[k] + exs[k] for el in S for v in el.get("subdialect", "").split(",") if v}
        unmarked = any(el.tag in ("FORM", "TRANSL") and not el.get("subdialect") for S in heads[k] + exs[k] for el in S)
        if len(values) + unmarked <= 1:
            for S in heads[k] + exs[k]:
                for el in S.iter():
                    el.attrib.pop("subdialect", None)
            report.append(("file with one source: no subdialect", k, ",".join(values)))
        counts[("subdialects", k)] = (",".join(sorted(values, key=sub_order.index)) + (" + none" if unmarked else "")) \
            if len(values) + unmarked > 1 else "-"
        dialect = k
        for kind, items, dic in (("headwords", heads[k], True), ("examples", exs[k], False)):
            if not items:
                continue
            tid = f"namoh_{k}_{kind}"
            T = ET.Element("TEXT", {"id": tid, "citation": CITATION, "BibTeX_citation": BIBTEX,
                                    "copyright": LICENCE, "xml:lang": "ami",
                                    "source": f"new-amis.moedict.tw 吳明義阿美族語辭典 (dictionary 11), web pages saved "
                                              f"2026-12-14/15; the entries whose labels place them in this dialect",
                                    "glottocode": GLOTTO[dialect], "dialect": dialect})
            if dic:
                T.set("dictionary", "yes")
            T.extend(items)
            xml = minidom.parseString(ET.tostring(T, encoding="unicode")).toprettyxml(indent="    ")
            (outdir / f"{tid}.xml").write_text(xml, encoding="utf-8")

    joined_all = [i for i in range(len(L)) if i not in dropped and ent_files[i]
                  and all(rep.get((i, k), i) != i for k in ent_files[i])]
    def unit(i):          # a sense split off as its own S is "<entry>-v<m>" (step 0c); an entry is its number
        return L[i]["idn"].lstrip("0") if L[i].get("idn") else str(i + 1)

    gone_to = {}
    for sid_, _, into_, _ in dup_gone:
        gone_to[sid_] = into_
    for sid_ in list(gone_to):                 # a chain (an S merged into one that was merged later)
        while gone_to[sid_] in gone_to:
            gone_to[sid_] = gone_to[gone_to[sid_]]
    with a.rejected.open("w", encoding="utf-8") as f:
        f.write("unit\treason\n")
        for i in joined_all:
            k = ent_files[i][0]
            f.write(f"{unit(i)}\t{L[i]['name']}: joined into {gone_to.get(sid(k, rep[(i, k)]), sid(k, rep[(i, k)]))} (same spelling, the definitions share "
                    f"a Chinese word); 2026-12-15 page round 3, r-merge: \"B. Join when the definitions share a "
                    f"Chinese word\"\n")
        for i in sorted(dropped):
            r = drop_row.get(i) or drop[L[i]["name"]]
            f.write(f"{unit(i)}\t{r['name']}: {r['reason']}; {r['ruling']}\n")
        # round 20 dup-join: an S merged into another (its entry number not written in any other file)
        live = {m_.group(1) for lst in heads.values() for S in lst
                for m_ in [re.fullmatch(r"[A-Za-z]+-(\d{5}(?:-[vdeo]\d+)?)", S.get("id"))] if m_}
        for sid_, form_, into_, why_ in dup_gone:
            m_ = re.fullmatch(r"[A-Za-z]+-(\d{5}(?:-[vdeo]\d+)?)", sid_)
            if m_ and m_.group(1) not in live:
                live.add(m_.group(1))
                u_ = re.sub(r"^0+", "", m_.group(1))
                f.write(f"{u_}\t{form_}: joined into {into_}, {why_}; 2026-12-16 page round 20, dup-join note: "
                        f"\"Then merge the S's and point to that merged root.\"\n")
    if ex_code_one - ex_code_one_used:
        sys.exit(f"ex_code_one.tsv: sentences the build never met: {sorted(ex_code_one - ex_code_one_used)}")
    used_alt = {tuple(r[2].split(" -> ")[0:1]) for r in report if r[0] == "pol027: one S per option (alt_sentences.tsv)"}
    if len(used_alt) != len(alt_sentences):
        for k_ in alt_sentences:
            if (k_[1],) not in used_alt:
                print("   alt_sentences.tsv row not met:", k_[0], k_[1], file=sys.stderr)
        sys.exit(f"alt_sentences.tsv: {len(alt_sentences) - len(used_alt)} rows the build never met")
    with a.rejected_examples.open("w", encoding="utf-8") as f:
        f.write("entry\theadword\texample\treason\n")
        for i, name, amis, reason in dict.fromkeys(dropped_examples):
            f.write(f"{unit(i)}\t{name}\t{amis}\t{reason}\n")
    with a.report.open("w", encoding="utf-8") as f:
        f.write("what\tentry\tdetail\n")
        for row in report:
            f.write("\t".join(str(x).replace("\t", " ") for x in row) + "\n")
    print(f"generate_xml: {len(L):,} source entries -> {outdir}")
    for k in DIALECT_ORDER:
        if k in heads:
            print(f"  {k:10} headwords {counts[('headword S', k)]:6,}  placeholder roots "
                  f"{counts[('placeholder root S', k)]:4,}  examples {counts[('example S', k)]:6,} "
                  f"(repeats dropped {counts[('example repeat dropped', k)]:5,})  "
                  f"subdialects {counts[('subdialects', k)]}")
    print("  how root_id was decided:")
    for k2, v in how.most_common():
        print(f"    {v:6,}  {k2}")
    print(f"  report rows: {collections.Counter(r[0] for r in report)}")


if __name__ == "__main__":
    main()
