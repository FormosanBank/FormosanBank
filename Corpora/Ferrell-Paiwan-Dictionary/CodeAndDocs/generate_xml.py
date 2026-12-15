#!/usr/bin/env python3
"""Build the Ferrell (1982) Paiwan dictionary XML from the verified transcription tables.

Inputs (both in CodeAndDocs/source/, the only build inputs):
  ferrell_dictionary.tsv   one row per printed entry line of the Paiwan-English dictionary
                           (printed pp. 53-364): id, pdf_page, printed_page, n, level, form,
                           labels, definition
  ferrell_sketch.jsonl     the Paiwan material of the grammar sketch (printed pp. 1-48)

Outputs (XML/Paiwan/): original tier only. The standard tier, the standard root and PHON are
added afterwards by the shared FormosanBank tools (see generate_xml.sh). Every record has a W tier
(one W per word); a word gets an M tier from Ferrell's own morpheme marks (see morphemes()).

  One dictionary file per FormosanBank dialect label; every FORM and TRANSL says which of Ferrell's
  sources it is from in `subdialect` (maintainer, 2026-11-30):
  Ferrell_Dictionary_Central.xml   entries with no source label (Ferrell's own Kulalao data): subdialect Kulalao
  Ferrell_Dictionary_Southern.xml  entries labelled Q   (southern Paiwan, from Ogawa): subdialect Q
  Ferrell_Dictionary_Eastern.xml   entries labelled T   (Tjuabar): subdialect T
  Ferrell_Dictionary_Unknown.xml   entries labelled W (western Paiwan, from Whitehorn) or OD: subdialect W, OD
  Ferrell_Dictionary_Phrases_*.xml multi-word entries of the dictionary, by the same dialects (not dictionary files)
  Ferrell_Sketch_Sentences.xml     phrases and sentences of the grammar sketch (word-by-word glosses where printed)
  The single words the grammar sketch cites go into Ferrell_Dictionary_Central.xml: as a further
  translation of the entry with the same form, or as an entry of their own (maintainer, 2026-11-30).

Roots (maintainer, 2026-12-01): a dictionary record names its root in `original_root` and the
S id of the root's own record in `root_id`. A root the book prints without a definition still gets a
record (a FORM and no TRANSL). A record the book files under no other root is its own root only when
it is the root of another record, and has no root attributes otherwise (maintainer, 2026-12-11). Affixes
get no record (maintainer, 2026-11-30: "Affixes do not get entries").

How a printed line becomes records is described rule by rule in the README ("Notation").
Every rule that splits, drops or rewrites something is counted in build_report.json.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import swadesh_sets  # noqa: E402
SRC = HERE / "source"
CONFIG = json.loads((HERE / "corpus_config.json").read_text(encoding="utf-8"))

LETTER = "a-zɫḍáéíúA-Z?"
# One infix `k/m/an`, or several sharing slashes `k/m/in/a-m-aɫi` (= k<m><in>a-m-aɫi).
INFIX = re.compile(r"/((?:[a-zɫ]{1,2}/)+)")
REPORT: collections.Counter = collections.Counter()
# Source units that end up with no record of their own, and why (written to rejected.tsv;
# CodeAndDocs/tests/test_source_accounting.py checks that every source unit is emitted or listed here).
REJECTED: dict[str, str] = {}
LISTS: dict[str, list] = collections.defaultdict(list)
# id(record) -> its swadesh_id (swadesh_sets.py, POL-069)
SWADESH: dict[int, str] = {}
# ids of records made from a labelled sense printed as another source's word with its own
# gloss (`crayfish; Q {taɫumayar} small shrimp or lobster`); see drop_repeated_labelled_forms
LABELLED_FORMS: set[str] = set()


# Ferrell's own focus marks: [AF] (OF) after a gloss, or the short (A) (O) (R) (I) in the sketch's gloss lines.
# The word's own FORM (a W's, or a single-word entry's S FORM) gets voice="AF|OF|RF|IF" only from these marks, never from its affixes (POL-066).
# In a definition or translation only the two-letter marks count: "(I) don't want it" and "(a) large dog"
# are English. The one-letter marks are read only in a gloss line (gloss_line=True).
FOCUS = re.compile(r"[\[(]\s*(AF|OF|RF|IF)\s*[\])]")
FOCUS_GLOSS = re.compile(r"[\[(]\s*(AF|OF|RF|IF|A|O|R|I|a|o|r|i)\s*[\])]\s*$")
FOCUS_FULL = {"A": "AF", "O": "OF", "R": "RF", "I": "IF"}


def strip_focus(text: str) -> str:
    """`to eat [AF]` -> `to eat`: the focus mark lives in the voice attribute."""
    return re.sub(r"\s{2,}", " ", re.sub(r"\s*" + FOCUS.pattern, "", text)).strip(" ;,")


def focus_of(text: str, gloss_line: bool = False) -> str:
    """The one focus Ferrell marks in this gloss; "" when he marks none or more than one."""
    pat = FOCUS_GLOSS if gloss_line else FOCUS
    found = {FOCUS_FULL.get(m.group(1).upper(), m.group(1).upper()) for m in pat.finditer(text or "")}
    if len(found) > 1:
        LISTS["glosses marking more than one focus (no voice written)"].append(text)
    return found.pop() if len(found) == 1 else ""


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", s or "")).strip()


def infix_to_angle(form: str) -> str:
    """Ferrell writes an infix between slashes (k/m/an); FormosanBank's notation is k<m>an."""
    return INFIX.sub(lambda m: "".join(f"<{seg}>" for seg in m.group(1).strip("/").split("/")), form)


def word_forms(form: str) -> list[str]:
    """The words of a FORM, for its W tier: whitespace-separated, without the punctuation at their
    edges (`ɫa,` -> `ɫa`). A token with no letter (`...`, the `(. . .)` of a frame) is not a word.
    `?` is Ferrell's glottal letter and stays."""
    words = []
    for tok in form.split():
        w = tok.strip(",.;:!\"")
        if re.search(r"[^\W\d_?]", w):
            words.append(w)
    return words


def morphemes(word: str) -> list[str]:
    """The M FORMs of one word, from Ferrell's own segmentation marks (maintainer, 2026-12-12:
    "I don't know why Ms weren't being created, but they should be").

    `-` separates morphemes and is not kept on them (`ri-adam-an` -> ri, adam, an). An infix
    (`s<m>an`) follows POL-014: the host is one morpheme with `-` at the infixation point and the
    infix is `-m-` (`s<m>an-adam` -> s-an, -m-, adam). A clitic keeps its `=` (POL-015).
    A word that yields fewer than two morphemes gets no M: a single M would assert that the word
    is monomorphemic, which Ferrell does not say (POL-057). So does a word whose notation is not
    plain segmentation (optional material `aɫ(a)`, a stray slash): it is listed in the report.
    """
    if not re.search(r"[-=<>]", word):
        return []
    if re.search(r"[()/]", word):
        LISTS["words with segmentation marks but other notation too (no M tier written)"].append(word)
        return []
    out: list[str] = []
    for piece in re.split(r"-|(?==)", word):
        if not piece:
            continue
        infixes = re.findall(r"<([^<>]+)>", piece)
        host = re.sub(r"(?:<[^<>]+>)+", "-", piece)
        if re.search(r"[^\W\d_?]", host.replace("-", "").replace("=", "")) or "?" in host:
            out.append(host)
        out.extend(f"-{x}-" for x in infixes)
    if len(out) < 2:
        return []
    return out


def gets_w_tier(words: list[str]) -> bool:
    return bool(words) and not any(re.search(r"[()/]", w) for w in words)


def write_words(parts: list[str], sid: str, words: list[str], sub: str, voice: str = "",
                indent: str = "    ") -> None:
    """A W per word, with Ms where the word is segmented. `voice` goes on the W's FORM (POL-066).

    Ids are `<S id>.W1` and `<W id>.M1`: `_W1` is already the ending of record ids here (Ferrell's
    dialect label W), and no record id contains a dot.
    A record with a word that carries Ferrell's optional material `(e)` or a stray slash gets no W
    tier: a W FORM may not hold parentheses or slashes (V121), and rewriting the word would invent
    a form. Such records are listed in the report."""
    if not gets_w_tier(words):
        LISTS["records with parentheses or a slash in a word (no W tier written)"].append(sid + ": " + " ".join(words))
        return
    for wi, w in enumerate(words, 1):
        wid = f"{sid}.W{wi}"
        parts.append(f"{indent}<W id={quoteattr(wid)}>\n")
        parts.append(f'{indent}  <FORM kindOf="original"{sub}{voice}>{escape(w)}</FORM>\n')
        ms = morphemes(w)
        for mi, m in enumerate(ms, 1):
            parts.append(f"{indent}  <M id={quoteattr(f'{wid}.M{mi}')}>\n")
            parts.append(f'{indent}    <FORM kindOf="original"{sub}>{escape(m)}</FORM>\n')
            parts.append(f"{indent}  </M>\n")
        parts.append(f"{indent}</W>\n")
        REPORT["W written"] += 1
        if ms:
            REPORT["W with an M tier (segmented by Ferrell's marks)"] += 1
            REPORT["M written"] += len(ms)


def split_alternatives(form: str) -> list[str]:
    """`au / ?au`, `sabulu/tsabulu`, `kineḍi, kinḍi`: one record per alternative (POL-027).

    Slashes that delimit an infix are not separators.
    """
    masked = INFIX.sub(lambda m: m.group(0).replace("/", "\x01"), form)
    parts = [p.strip() for p in re.split(r"\s+/\s+|[,;]\s+", masked) if p.strip()]
    if len(parts) > 1 and re.search(r"[,;]", masked) and any(" " in p for p in parts):
        parts = [masked]          # a comma inside a phrase is punctuation, not a list of alternatives
    out: list[str] = []
    for part in parts:
        bare = part.split("/")
        # an unspaced slash separates alternatives only between whole words (sabulu/tsabulu);
        # a stray single slash inside a word (ḍ/alemḍem) is kept as printed and listed
        if len(bare) > 1 and all(len(re.sub(r"[^a-zɫḍ]", "", b)) >= 3 for b in bare):
            out.extend(b.strip() for b in bare)
        else:
            if len(bare) > 1:
                LISTS["forms with a slash that is neither an infix nor an alternative"].append(form)
            out.append(part)
    return [p.replace("\x01", "/") for p in out]


def expand_optional(form: str) -> list[tuple[str, str]]:
    """`mar(e)-aɫak` -> [("mar-aɫak", ""), ("mare-aɫak", "-opt")] (POL-026, POL-028).

    A parenthesised ellipsis is the source's "something goes here", not optional text.
    """
    if "(" not in form or re.search(r"\(\s*[. …]+\s*\)", form):
        return [(form, "")]
    without = nfc(re.sub(r"\([^()]*\)", "", form))
    with_ = nfc(re.sub(r"\(([^()]*)\)", r"\1", form))
    without = re.sub(r"-{2,}", "-", without)
    REPORT["optional material expanded into two records"] += 1
    return [(without, ""), (with_, "-opt")]


SENSE_LABEL = re.compile(r"^(\(\d\)\s*)?((?:W|Q|T|OD)(?:\s*[/,-]\s*(?:W|Q|T|OD))*)\s+(?=\S)")


def top_level_parts(text: str) -> list[str]:
    """Split at semicolons that are not inside brackets."""
    parts, depth, cur = [], 0, ""
    for ch in text:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth = max(0, depth - 1)
        if ch == ";" and depth == 0:
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    parts.append(cur.strip())
    return [x for x in parts if x]


def split_labelled_senses(defn: str, entry_label: str) -> list[tuple[str, str]]:
    """`small bird (sp.); W puppy` -> [("", "small bird (sp.)"), ("W", "puppy")].

    A source label after a semicolon marks the senses that follow it, up to the next label, as
    belonging to that source and not to the entry's own (maintainer, 2026-11-30: "the meaning of
    X is gloss1 in the main dialect but gloss2 in Z dialect"). Labels inside brackets are left.
    """
    runs: list[tuple[str, list[str]]] = [(entry_label, [])]
    for part in top_level_parts(defn):
        m = SENSE_LABEL.match(part)
        if m:
            label = m.group(2).replace(",", "/").replace("-", "/").replace(" ", "")
            runs.append((label, [(m.group(1) or "") + part[m.end():]]))
        else:
            runs[-1][1].append(part)
    out = [(label, "; ".join(parts)) for label, parts in runs if parts]
    if len(out) > 1 or (out and out[0][0] != entry_label):
        REPORT["definitions with a sense labelled for another source (split)"] += 1
    return out or [(entry_label, "")]


def clean_gloss(text: str, strip_outer_parens: bool = False) -> str:
    text = nfc(text.replace("{", "").replace("}", ""))
    if strip_outer_parens:
        m = re.fullmatch(r"\(([^()]*(?:\([^()]*\)[^()]*)*)\)", text)
        if m:
            text = m.group(1).strip()
    return text


def top_marks(defn: str) -> list[tuple[int, int, int]]:
    """Sense numbers `(1)` `(2)` that are not inside another bracket: (start, end, number)."""
    out, depth, i = [], 0, 0
    while i < len(defn):
        m = re.match(r"\((\d)\)\s*", defn[i:]) if depth == 0 else None
        if m:
            out.append((i, i + m.end(), int(m.group(1))))
            i += m.end()
            continue
        if defn[i] in "([":
            depth += 1
        elif defn[i] in ")]":
            depth = max(0, depth - 1)
        i += 1
    return out


def split_senses(defn: str) -> list[str]:
    """`(1) a; (2) b` -> ["a", "b"] (POL-025: senses are ver="alt"). Sense numbers are notation, not text.

    A single number at the start (`(2) monkey`, what is left of `(1) lynx; W (2) monkey` after the
    W sense became its own record, or a homograph number) is removed. `a; (2) b`, where the print
    leaves out the (1), is two senses. Anything else is left as printed and listed.
    """
    marks = top_marks(defn)
    nums = [n for _, _, n in marks]
    if not marks:
        return [defn]
    if len(marks) == 1 and marks[0][0] == 0:
        REPORT["single sense or homograph numbers removed from a translation"] += 1
        return [defn[marks[0][1]:].strip()]
    if nums == [2] and defn[:marks[0][0]].rstrip().endswith(";"):
        REPORT["definitions split into numbered senses"] += 1
        return [defn[:marks[0][0]].rstrip().rstrip(";").strip(), defn[marks[0][1]:].strip()]
    if len(marks) < 2 or nums != list(range(1, len(nums) + 1)) or marks[0][0] != 0:
        LISTS["sense numbers left as printed"].append(defn)
        return [defn]
    out = []
    for i, (_, end, _) in enumerate(marks):
        stop = marks[i + 1][0] if i + 1 < len(marks) else len(defn)
        part = defn[end:stop].strip().rstrip(";").strip()
        if part:
            out.append(part)
    REPORT["definitions split into numbered senses"] += 1
    return out or [defn]


def split_cross_targets(defn: str) -> list[tuple[str, str]]:
    """The further forms of a cross-listing line: `(bridge); {likezaɫ} (trivet)` -> [("", "(bridge)"), ("likezaɫ", "(trivet)")].

    A new form starts after a semicolon, or after a comma when its gloss is in parentheses
    (`(enter), {ledep} (dive, plunge)`), and only outside brackets: in
    `testicles (cf. {qamuḍu} abdomen; {puḍu} swollen pudenda)` the second word is part of the note.
    A form printed as two underlined words (`{ɫa} {laulian}`) is one form.
    """
    out, depth, start, form, i = [], 0, 0, "", 0
    while i < len(defn):
        ch = defn[i]
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        elif depth == 0 and ch in ";,":
            m = re.match(r"[;,]\s*((?:\{[^}]+\}\s*)+)(?=\S)", defn[i:])
            if m and (ch == ";" or defn[i + m.end()] == "("):
                out.append((form, defn[start:i].strip()))
                form = " ".join(re.findall(r"\{([^}]+)\}", m.group(1)))
                i += m.end()
                start = i
                continue
        i += 1
    out.append((form, defn[start:].strip()))
    return out


def unparen(text: str) -> str:
    m = re.fullmatch(r"\(([^()]*(?:\([^()]*\)[^()]*)*)\)", text.strip())
    return m.group(1).strip() if m else text


EQUIV = re.compile(r"^\(=\s*(.+)\)$")


def resolve_equivalents(rows: list[dict]) -> None:
    """`kuḍemel W (= keḍemel thick)`: X is the equivalent of Y and means what Y means.

    Maintainer, 2026-11-30: X "is the Z-dialect equivalent to Y, and they both mean gloss";
    on the decision card he chose to give such entries the translation, with the reference after
    it. Where the line prints the gloss (`(= keḍemel thick)`), the definition becomes
    `thick (= keḍemel)`. Where it prints only the reference (`(= dut, q.v.)`), the definition of
    Y is looked up in this table and written before the reference; this copies a translation the
    book does not print on that line, so every case is listed in build_report.json. Left as
    printed when Y has no entry, has more than one definition, or is itself only a reference.
    """
    def own_part(defn: str) -> str:
        parts = []
        for part in top_level_parts(re.sub(r"^\(\d\)\s*", "", defn)):
            if SENSE_LABEL.match(part):
                break
            parts.append(part)
        return "; ".join(parts)

    by_form: dict[str, set[str]] = collections.defaultdict(set)
    for r in rows:
        d = nfc(r["definition"])
        if not d or EQUIV.match(d) or re.fullmatch(r"\((cf\.|see)[^()]*\)", d):
            continue
        own = own_part(d)
        # only a plain gloss is copied: not a bracketed cross-listing gloss, not another
        # reference, not a footnoted or numbered definition
        if not own or own.startswith("(") or "(=" in own or "*" in own or re.search(r"\(\d\)", own):
            continue
        for f in re.split(r"\s*[:,]\s*|\s+/\s+", nfc(r["form"])):
            if f and not nfc(r["labels"]):
                by_form[f].add(own)
    for r in rows:
        m = EQUIV.match(nfc(r["definition"]))
        if not m:
            continue
        inner = m.group(1)
        g = re.fullmatch(r"((?:\{[^}]+\}\s*)+)([a-z][^{}]*)", inner)
        if g:                                   # the gloss is printed
            r["definition"] = f"{g.group(2).strip()} (= {g.group(1).strip()})"
            REPORT["equivalents whose printed gloss was put first"] += 1
            continue
        first = re.match(r"\{([^}]+)\}", inner)
        target = first.group(1) if first else ""
        found = by_form.get(target, set())
        if len(found) == 1:
            r["definition"] = f"{next(iter(found))} (= {inner})"
            REPORT["equivalents given the translation of the word they point to"] += 1
            LISTS["equivalents given the translation of the word they point to"].append(
                {"id": r["id"], "form": r["form"], "printed": f"(= {inner})", "now": r["definition"]})
        else:
            REPORT["equivalents left as printed"] += 1
            LISTS["equivalents left as printed"].append(
                {"id": r["id"], "form": r["form"], "printed": f"(= {inner})",
                 "why": "no entry for that word" if not found else f"{len(found)} different definitions"})


class Entry:
    __slots__ = ("id", "form", "root", "homonym", "labels", "glosses", "pdf_page", "printed_page", "kind", "voice",
                 "notes", "head", "key", "sub", "sid",
                 "row", "level", "is_cross", "head_row", "alts", "roots", "extra_transl", "printed_root", "noroot")

    def __init__(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)


def is_affix(form: str) -> bool:
    """A bare affix as the book writes one: `ka-`, `-an`, `-a-`, an infix alone, or `ka- + -an`."""
    f = form.strip()
    return bool(f) and (f.startswith("-") or f.endswith("-") or " + " in f or "-+-" in f
                        or re.fullmatch(r"(<[^<>]+>)+", f) is not None or re.fullmatch(r"/[^/]+/", f) is not None
                        or re.fullmatch(r"\S+-\s*:\s*\S+-", f) is not None)


def is_bound_form(form: str) -> bool:
    """A published form the book writes as bound: a hyphen at either edge, or an infix alone."""
    f = form.strip()
    return bool(f) and (f.startswith("-") or f.endswith("-") or re.fullmatch(r"(<[^<>]+>)+", f) is not None)


PRONOUN_WORDS = {"i", "me", "my", "mine", "we", "us", "our", "ours", "you", "your", "yours", "he", "she",
                 "him", "her", "his", "hers", "they", "them", "their", "theirs", "it", "its"}


AFFIX_RULINGS: dict[str, tuple[str, str]] = {}   # unit -> (form, "affix" | "entry"); source/affix_rulings.tsv
AFFIX_RULINGS_USED: set[str] = set()
HEADWORD_NOTES: dict[str, str] = {}             # source row id -> note for the FORM; source/headword_rulings.tsv


def affix_reason(form: str, glosses: list[str], unit: str = "") -> str:
    """Why a hyphen-edged or infix-only form gets no record; "" if it gets one.

    Maintainer, 2026-12-01 (affix-rule card: "Apply the narrower rule to Ferrell too"; the rule, from
    his answer on the ILRDF dictionaries: "3 or fewer characters, gloss code or textual equivalent as
    gloss"; and his note: "\"pa-sa-\" should be considered a circumfix and be excluded for that
    reason. Where the meaning consists entirely of pronouns, that is also an affix."). A bound form
    that fits none of the three is an entry like any other.

    The short bound forms glossed in plain words, which the rule cannot sort, were ruled one by one
    (maintainer, decisions page, 2026-12-10): `source/affix_rulings.tsv`, looked up first.
    """
    if not is_affix(form):
        return ""
    if unit in AFFIX_RULINGS:
        ruled_form, ruling = AFFIX_RULINGS[unit]
        if nfc(ruled_form) != nfc(form.strip()):
            raise SystemExit(f"affix_rulings.tsv: {unit} no longer reads {ruled_form!r} (now {form!r})")
        AFFIX_RULINGS_USED.add(unit)
        return "ruled an affix, one form at a time" if ruling == "affix" else ""
    pieces = [x for x in re.split(r"[-\s+:]+", re.sub(r"<[^>]*>|\([^)]*\)", "", form)) if x]
    infix_only = re.fullmatch(r"(<[^<>]+>)+", form.strip()) is not None
    if len(pieces) > 1 or (infix_only and form.count("<") > 1):
        return "a combination of affixes"
    plain = [re.sub(r"[\[(][^\])]*[\])]", " ", g) for g in glosses]
    words = [w.lower() for g in plain for w in re.findall(r"[A-Za-z]+", g)]
    if words and all(w in PRONOUN_WORDS for w in words):
        return "an affix whose meaning is only pronouns"
    n_letters = len(re.sub(r"[^a-zɫḍ?]", "", form.lower()))
    functional = not glosses or all(re.fullmatch(r"\s*[\[(].*[\])]\s*", g) for g in glosses)
    if n_letters <= 3 and functional:
        return "an affix: 3 letters or fewer, glossed with a description of its function"
    return ""


def letters(form: str) -> str:
    return re.sub(r"[-\s]", "", re.sub(r"<[^>]*>", "", form))


# Printed line -> the file its records go to instead of the one its source mark gives (dialect_overrides.tsv).
DIALECT_FILE: dict[str, str] = {}
# Margin line with no mark -> the one mark every line printed under it carries (find_headings_of_one_source).
HEADING_SOURCE: dict[str, str] = {}


def find_headings_of_one_source(rows: list[dict]) -> None:
    """A margin word printed with no mark and no meaning of its own, under which only one other
    source's words are printed, is that source's word, not a Kulalao one (maintainer, 2026-12-15:
    "Refile them, as described"). Ferrell prints such a heading, e.g. `pitseq (= OD {pitsuq})` with
    only `W ma-pitse-pitseq` under it, to hold another source's derived forms; it carries no mark
    because the mark is printed on each line under it. "No meaning of its own": no definition, or a
    definition that is only a pointer to another word (`(cf. X)`, `(= X)`, `(variant X)`).
    Every line printed under it must carry one and the same single mark.
    """
    i = 0
    while i < len(rows):
        if rows[i]["level"] != "0":
            i += 1
            continue
        j = i + 1
        while j < len(rows) and rows[j]["level"] != "0":
            j += 1
        r, under = rows[i], rows[i + 1:j]
        defn = nfc(r["definition"]).strip()
        marks = {nfc(x["labels"]).replace(",", "/").replace(" ", "") for x in under}
        if (r["form"] and not nfc(r["labels"]).strip() and (not defn or POINTER.match(defn)) and len(marks) == 1):
            m = next(iter(marks))
            if m in CONFIG["labels"] and m:
                HEADING_SOURCE[r["id"]] = m
                REPORT[f"margin words with no mark filed under the one mark of the lines under them ({m})"] += 1
                LISTS["margin words with no mark filed under the one mark of the lines under them"].append(
                    {"id": r["id"], "form": nfc(r["form"]), "definition": defn, "mark": m, "lines under it": len(under)})
        i = j
# One row per printed line: what the heading of its block is (filled by parse_dictionary).
ROW_INFO: dict[str, dict] = {}
PRINTED_ROOT = re.compile(r"\(\{([^}]+)\}\s*[^()]*(?:\([^()]*\)[^()]*)*\)\s*$")


def parse_dictionary(rows: list[dict], alt_spellings: dict[str, str]) -> list[Entry]:
    entries: list[Entry] = []
    root = ""
    homonym = ""
    head_row = ""              # id of the margin line the current lines are printed under
    for row in rows:
        form = nfc(row["form"])
        defn = nfc(row["definition"])
        level = int(row["level"])
        labels = nfc(row["labels"]).replace(",", "/").replace(" ", "")
        cross = False
        sub_hom = ""
        extra: list[tuple[str, str]] = []
        ncross = 0
        targets: list[tuple[str, str]] = []          # (form, gloss)
        alts: list[str] = []
        if not form:
            REPORT["rows with no form (skipped)"] += 1
            LISTS["rows with no form"].append(row["id"])
            continue
        if level == 0:
            head, sep, tail = form.partition(":")
            head = head.strip()
            homonym = ""
            m = re.search(r"\((\d)\)", head)
            if m:
                homonym = m.group(1)
                head = nfc(head.replace(m.group(0), ""))
            head = nfc(re.sub(r"\(=[^)]*\)", "", head))
            # `miang (1) (juvenile feminine name) (2) : samiang W figurine`: sense (2) is a cross-listing
            m = re.search(r"\s*\(\d\)\s*:\s*\{([^}]+)\}\s*(.*)$", defn)
            if m and not sep:
                extra = [(m.group(1), m.group(2))]
                defn = defn[:m.start()].strip()
                REPORT["cross-listings printed as a numbered sense of a root"] += 1
            marks = top_marks(defn)
            if len(marks) == 1 and marks[0][0] == 0:
                homonym = str(marks[0][2])
                defn = defn[marks[0][1]:].strip()
                REPORT["root homonym numbers"] += 1
            root = split_alternatives(head)[0] if head else root
            head_row = row["id"]
            ROW_INFO[head_row] = {"cross": bool(sep), "left": infix_to_angle(root), "labels": labels,
                                  "printed_page": row["printed_page"], "pdf_page": row["pdf_page"]}
            if sep:
                cross = True
                REPORT["cross-listing lines (root : form)"] += 1
                # `root : form1 (gloss1); {form2} (gloss2); {form3} gloss3`
                segs = split_cross_targets(defn)
                first_forms = split_alternatives(tail.strip())
                targets = [(f, segs[0][1]) for f in first_forms] + segs[1:]
                # the brackets round a cross-listing's gloss say "more under that word"; a source
                # label inside them (`(W to spit with force)`) is still the record's label
                targets = [(f, unparen(g)) for f, g in targets]
                if len(targets) > 1:
                    REPORT["cross-listing lines with several forms"] += 1
                    LISTS["cross-listing lines with several forms"].append(
                        {"id": row["id"], "printed": f"{form} {defn}", "records": targets})
            else:
                if not defn and not extra:
                    # the book prints the root and nothing after it: a record with a FORM and no TRANSL
                    REPORT["root headings with no definition (record with no translation)"] += 1
                    targets = [(split_alternatives(head)[0], "")]
                else:
                    targets = [(f, defn) for f in split_alternatives(head)] if defn else []
                ncross = len(targets)          # targets from this index on are cross-listed forms
                targets += [(f, unparen(g)) for f, g in extra]
        else:
            targets = [(f, defn) for f in split_alternatives(form)]
            marks = top_marks(defn)
            # a sub-entry printed twice with one number each (`m-aya (1) be thus` ... `m-aya (2) do not!`)
            sub_hom = str(marks[0][2]) if len(marks) == 1 and marks[0][0] == 0 else ""
            ncross = len(targets)
        if cross:
            ncross = 0
        # Two spellings of one word printed on one line: one record, the second spelling a variant
        # FORM (maintainer, 2026-11-30, the four spelling pairs). Content-gated table.
        if row["id"] in alt_spellings:
            if not (len(targets) == 2 and not cross and not extra) or form != alt_spellings[row["id"]]:
                raise SystemExit(f"alternate_spellings.tsv: {row['id']} is no longer the two-form line {alt_spellings[row['id']]!r}")
            alts = [infix_to_angle(targets[1][0])]
            targets = targets[:1]
            ncross = 1
            REPORT["lines with two spellings made one record with a variant FORM"] += 1
        if len(targets) > 1 and not cross and not extra:
            REPORT["lines with alternative forms split (POL-027)"] += 1
            LISTS["lines with alternative forms"].append({"id": row["id"], "printed": form, "records": [t[0] for t in targets]})
        for ti, (tform, tgloss_all) in enumerate(targets):
          senses = split_labelled_senses(tgloss_all, labels)
          for si, (slabel, tgloss) in enumerate(senses):
            is_cross = cross or ti >= ncross
            # `ḍemel : keḍemel (thick); W {kuḍemel}`: the label introduces that source's form of the
            # word, not another meaning, so the record is that form with the entry's own gloss
            # (as with `(= Y gloss)`, maintainer 2026-11-30). Listed in build_report.json.
            vm = re.fullmatch(r"\{([^}]+)\}", tgloss.strip())
            if si and vm and senses[0][1]:
                LISTS["labelled variant forms given the entry's gloss"].append(
                    {"id": row["id"], "printed": f"{form} {defn}", "record": f"{slabel} {vm.group(1)}: {senses[0][1]}"})
                tform, tgloss = vm.group(1), senses[0][1]
            # `mayar : saɫumayar crayfish; Q {taɫumayar} small shrimp or lobster`: the label introduces
            # that source's word with a gloss of its own, so the record is that word with that gloss
            wm = re.fullmatch(r"\{([^}]+)\}\s+([^{}]+)", tgloss.strip())
            labelled_form = bool(si and wm)
            if labelled_form:
                LISTS["labelled forms printed with their own gloss"].append(
                    {"id": row["id"], "printed": f"{form} {defn}", "record": f"{slabel} {wm.group(1)}: {wm.group(2)}"})
                tform, tgloss = wm.group(1), wm.group(2)
            glosses = [clean_gloss(g, strip_outer_parens=is_cross) for g in split_senses(tgloss)] if tgloss else []
            glosses = [g for g in glosses if g]
            # A line that prints no meaning, only a reference to another word: the reference is a
            # note on the FORM and the record has no translation (maintainer, 2026-11-30: "Pointer
            # goes into notes. No translation.").
            notes = []
            if glosses and all(POINTER.match(g) for g in glosses):
                notes = [re.sub(r"^\((.*)\)(\??)$", r"\1\2", g) for g in glosses]
                LISTS["pointer-only lines (reference kept as a note, no translation)"].append(
                    {"id": row["id"], "form": tform, "note": "; ".join(notes)})
                glosses = []
            kept_glosses = []
            for g in glosses:
                g, refs = pull_references(g)
                for r_ in refs:
                    if r_ not in notes:
                        notes.append(r_)
                    REPORT["references (cf., =, see) moved from a translation to the FORM's note"] += 1
                g = number_free(g)
                if g:
                    kept_glosses.append(g)
            glosses = kept_glosses
            if si:
                REPORT["records made from a sense labelled for another source"] += 1
            for oform, osuffix in expand_optional(tform):
                rid = row["id"] + (f"_{'abcdefgh'[ti]}" if len(targets) > 1 else "") \
                    + (f"_{slabel.replace('/', '')}{si}" if si else "") + osuffix
                pm = PRINTED_ROOT.search(defn) if level else None
                if labelled_form:
                    LABELLED_FORMS.add(rid)
                entries.append(Entry(
                    notes=list(notes), head=None, key="", sub="", sid="",
                    row=row["id"], level=level, is_cross=is_cross, head_row=head_row, alts=list(alts), roots=[],
                    extra_transl=[], printed_root=(infix_to_angle(pm.group(1)) if pm else ""), noroot=False,
                    id=rid, form=infix_to_angle(oform), root=infix_to_angle(root),
                    homonym=(homonym if level == 0 and not is_cross else sub_hom if len(targets) == 1 and not si else ""),
                    labels=slabel, glosses=glosses, pdf_page=row["pdf_page"], printed_page=row["printed_page"],
                    voice=focus_of(tgloss),
                    kind=("" if is_cross else ("root" if level == 0 else "sub-entry"))
                         + (f"; sense labelled {slabel} inside the entry" if si else "")))
                if not glosses and not notes and (level or is_cross):
                    REPORT["records with no definition"] += 1
                    LISTS["records with no definition"].append(rid)
    # A numbered sub-entry is a homograph only when the same form is printed again under the same
    # root with another number; otherwise its number pointed at a sense of the root and is just dropped.
    twice = collections.Counter((e.root, e.form) for e in entries if "sub-entry" in e.kind and e.homonym)
    for e in entries:
        if "sub-entry" in e.kind and e.homonym and twice[(e.root, e.form)] < 2:
            e.homonym = ""
    return entries


# `(see X)`, `(restructured from X ?)`, and (maintainer, 2026-11-30, "Same treatment") `(cf. X)`,
# `(= X)`, `(variant X)`: a line whose whole definition is a reference to another word.
POINTER = re.compile(r"^\((?:see also|see|restructured from|cf\.|=|variants?)\s.*\)\??$")


def place(entries: list[Entry]) -> list[Entry]:
    """Give every record its file and its subdialect from Ferrell's source mark.

    One file per FormosanBank dialect label (maintainer, 2026-11-30). A line printed with two marks
    (`T/Q`, `W-OD`) is one record per mark (maintainer, 2026-11-30: "W/OD should be interpreted as
    W, OD and have an entry for W and an entry for OD"). Affixes get no record.
    """
    out: list[Entry] = []
    for e in entries:
        why = affix_reason(e.form, e.glosses, "dict:" + e.row)
        if why:
            REPORT["affix lines left out (affixes get no record)"] += 1
            LISTS["affix lines left out"].append({"id": e.id, "form": e.form, "translation": "; ".join(e.glosses), "why": why})
            REJECTED["dict:" + e.row] = why + "; affixes get no record (POL-065)"
            continue
        if is_affix(e.form):
            LISTS["bound forms kept as entries"].append({"id": e.id, "form": e.form, "translation": "; ".join(e.glosses)})
        labs = e.labels.split("/")
        if e.row in HEADING_SOURCE and e.level == 0 and not e.labels:
            labs = [HEADING_SOURCE[e.row]]
            e.kind = (e.kind + "; " if e.kind else "") + f"filed under {labs[0]}, the mark of every line printed under it"
        phrase = " " in e.form.strip()
        for lab in labs:
            key, sub = CONFIG["labels"][lab]
            if e.row in DIALECT_FILE:
                key = DIALECT_FILE[e.row]
                REPORT["records placed in another dialect's file by dialect_overrides.tsv"] += 1
            c = e if len(labs) == 1 else Entry(**{k: getattr(e, k) for k in Entry.__slots__})
            if len(labs) > 1:
                c.id = e.id + "_" + sub
                c.notes, c.alts, c.extra_transl, c.roots = list(e.notes), list(e.alts), list(e.extra_transl), []
                c.kind = (e.kind + "; " if e.kind else "") + f"printed with the marks {e.labels.replace('/', ', ')}"
            c.key = ("Phrases" if phrase else "") + key
            c.sub = sub
            c.sid = CONFIG["texts"][c.key]["id"] + "_" + c.id
            out.append(c)
        if len(labs) > 1:
            REPORT["lines printed with two source marks (one record per mark)"] += 1
            LISTS["lines printed with two source marks"].append({"id": e.id, "form": e.form, "marks": e.labels})
    return out


def assign_roots(entries: list[Entry]) -> list[Entry]:
    """Set every dictionary record's roots (maintainer, 2026-12-01).

    - A line printed under a margin heading has that heading as its root; `root_id` is the S id of
      the heading's own record, which also tells numbered homograph headings apart.
    - A cross-listing `x : y` gives the record made from that line the root x. Where y also has an
      entry of its own, that entry's root is x too; cross-listed under several roots, it lists them
      all. Not where x contains y (`mapu : apu`): there the margin word is the longer one.
    - A heading the book files under no other root is its own root for now; merge_sketch_words, the
      last step, removes that from every record that is the root of no other (maintainer, 2026-12-11).
    - A root with no record of its own (only the left side of a cross-listing) gets one, with no TRANSL.
    - Lines under an affix heading have no root unless the line prints one in parentheses
      (maintainer, 2026-11-30: "Use the root the line prints in parentheses, none otherwise").
    """
    head: dict[str, Entry] = {}            # margin line -> the first record made from its heading
    for e in entries:
        if e.level == 0 and not e.is_cross and e.row not in head and "sketch" not in e.kind:
            head[e.row] = e
    by_form: dict[str, list[Entry]] = collections.defaultdict(list)
    for e in head.values():
        by_form[e.form].append(e)

    def margin_is_longer(e: Entry) -> bool:
        """`mapu : apu`: the margin word contains the word the line points to."""
        x = ROW_INFO[e.head_row]["left"]
        return e.is_cross and ROW_INFO[e.head_row]["cross"] and letters(e.form) != letters(x) and letters(e.form) in letters(x)

    # a margin line needs a record of its own only if some line names it as root
    needs_head = {e.head_row for e in entries if e.head_row in ROW_INFO and (e.level > 0 or e.is_cross) and not margin_is_longer(e)}
    out: list[Entry] = []
    made: dict[str, Entry] = {}
    row_head: dict[str, Entry | None] = {}
    for e in entries:
        info = ROW_INFO.get(e.head_row)
        if info and e.head_row not in row_head:
            x = info["left"]
            if is_affix(x) and info["cross"]:
                row_head[e.head_row] = None
            elif not info["cross"]:
                row_head[e.head_row] = head.get(e.head_row)
            else:
                cands = by_form.get(x, [])
                if len(cands) > 1:
                    LISTS["cross-listings under a spelling that has several numbered headings (first taken)"].append(
                        {"line": e.head_row, "root": x, "headings": [c.id for c in cands]})
                if cands:
                    row_head[e.head_row] = cands[0]
                elif e.head_row not in needs_head:
                    row_head[e.head_row] = None
                else:
                    if x not in made:
                        phrase = " " in x.strip()
                        lab = HEADING_SOURCE.get(e.head_row, "")
                        key = ("Phrases" if phrase else "") + CONFIG["labels"][lab][0]
                        r = Entry(id=e.head_row + "_root", form=x, root=x, homonym="", labels=lab, glosses=[],
                                  pdf_page=info["pdf_page"], printed_page=info["printed_page"], voice="",
                                  kind="root; printed only as the left side of a cross-listing", notes=[], head=None,
                                  key=key, sub=CONFIG["labels"][lab][1], sid=CONFIG["texts"][key]["id"] + "_" + e.head_row + "_root",
                                  row=e.head_row, level=0, is_cross=False, head_row=e.head_row, alts=[], roots=[],
                                  extra_transl=[], printed_root="", noroot=False)
                        made[x] = r
                        by_form[x].append(r)
                        out.append(r)
                        REPORT["roots printed only as the left side of a cross-listing (record with no translation)"] += 1
                    row_head[e.head_row] = made[x]
        out.append(e)
    entries = out
    any_form: dict[str, Entry] = {}
    for e in entries:
        if not e.key.startswith("Phrases"):
            any_form.setdefault(e.form, e)
    cross_roots: dict[str, list[Entry]] = collections.defaultdict(list)
    for e in entries:
        if e.is_cross and margin_is_longer(e):
            LISTS["cross-listings whose margin word contains the word listed (the record is its own root)"].append(
                f"{ROW_INFO[e.head_row]['left']} : {e.form}")
        elif e.is_cross and row_head.get(e.head_row) is not None:
            r = row_head[e.head_row]
            if r not in cross_roots[e.form]:
                cross_roots[e.form].append(r)
    for e in entries:
        if e.key.startswith("Phrases") or e.noroot:
            continue
        if e.is_cross and margin_is_longer(e):
            # maintainer, 2026-12-01: "That record is its own root"
            e.roots = [e]
        elif e.level == 0 and not e.is_cross:
            others = [r for r in cross_roots.get(e.form, []) if r.form != e.form]
            e.roots = others or [e]
            if others and e.homonym:
                LISTS["numbered homograph headings given a cross-listing's root (the book does not say which one is meant)"].append(e.id)
        else:
            r = row_head.get(e.head_row)
            if r is not None:
                e.roots = [r]
            elif e.printed_root:
                t = (by_form.get(e.printed_root) or [any_form.get(e.printed_root)])[0]
                if t is not None:
                    e.roots = [t]
                LISTS["lines under an affix heading that print their root"].append(
                    {"id": e.id, "form": e.form, "printed root": e.printed_root, "record": t.sid if t is not None else "none found"})
            if not e.roots:
                REPORT["records with no root (under an affix heading)"] += 1
        # Homographs are not each other's root (maintainer, 2026-12-01): a line with the same form as
        # the heading it is printed under (indented `kina` "bees" under `kina` "mother") is its own root.
        if any(r is not e and r.form == e.form for r in e.roots):
            LISTS["lines with the same form as their heading (their own root)"].append(
                {"id": e.id, "form": e.form, "translation": "; ".join(e.glosses), "heading": [r.id for r in e.roots if r is not e and r.form == e.form]})
            e.roots = [r for r in e.roots if r is e or r.form != e.form] or [e]
        if len(e.roots) > 1:
            REPORT["records with more than one root"] += 1
            LISTS["records with more than one root"].append({"id": e.id, "form": e.form, "roots": [r.form for r in e.roots]})
    # A word printed under an affix heading and again, with the same definition, as an entry that has
    # a root: one record, the rooted one (maintainer, 2026-12-01: "Unless the word shows up elsewhere
    # as a headword with the same definition and a root, in which case, merge those entries").
    rooted: dict[tuple[str, str], list[Entry]] = collections.defaultdict(list)
    for e in entries:
        if e.roots and not e.key.startswith("Phrases"):
            rooted[(e.key, e.form)].append(e)
    # the same definition: wording identical apart from a focus mark, a leading "to" and final punctuation
    plain = lambda e: {same_definition(g) for g in e.glosses}
    same = lambda a, b: plain(a) == plain(b)
    kept: list[Entry] = []
    for e in entries:
        under_bound = e.head_row in ROW_INFO and is_affix(ROW_INFO[e.head_row]["left"]) and e.level > 0
        if under_bound and not e.noroot and not e.key.startswith("Phrases"):
            twins = [t for t in rooted.get((e.key, e.form), []) if t is not e
                     and not (t.head_row in ROW_INFO and is_affix(ROW_INFO[t.head_row]["left"]) and t.level > 0)]
            match = next((t for t in twins if same(e, t)), None)
            if match is not None:
                if e.voice and not match.voice:
                    match.voice = e.voice          # the focus mark printed on the affix-heading line
                REPORT["lines under an affix heading merged into the entry with the same form, definition and a root"] += 1
                REJECTED["dict:" + e.row] = f"printed again under its root with the same definition; one record, {match.sid}"
                LISTS["lines under an affix heading merged into a rooted entry"].append(
                    {"dropped": e.id, "form": e.form, "kept": match.id, "definition": "; ".join(e.glosses)})
                continue
            if twins:
                # worded differently: still one record, with both wordings as translations
                # (maintainer, 2026-12-01: "Merge all 59: one record with the root, both wordings as translations")
                t = twins[0]
                have = plain(t) | {same_definition(x) for x, _ in t.extra_transl}
                added = [g for g in e.glosses if same_definition(g) not in have]
                t.extra_transl.extend((g, "") for g in added)
                if e.voice and not t.voice:
                    t.voice = e.voice
                REPORT["lines under an affix heading merged into the rooted entry with the same form, both wordings kept"] += 1
                REJECTED["dict:" + e.row] = f"printed again under its root; one record with both wordings, {t.sid}"
                LISTS["lines under an affix heading merged into a rooted entry, both wordings kept"].append(
                    {"dropped": e.id, "form": e.form, "its wording": "; ".join(e.glosses),
                     "kept": t.id, "kept entry's wording": "; ".join(t.glosses), "added as translations": added})
                continue
        kept.append(e)
    return kept


def drop_repeated_labelled_forms(entries: list[Entry]) -> list[Entry]:
    """A labelled word printed with its own gloss inside another entry (`mayar : saɫumayar crayfish;
    Q {taɫumayar} small shrimp or lobster`) that the book also prints as an entry of its own, in the
    same source with the same definition (`taɫumayar Q small shrimp or lobster`), is one record: the
    entry of its own, which takes the root of the line it was cited on where it has none.
    """
    mine = [e for e in entries if e.id in LABELLED_FORMS or e.id.rsplit("_", 1)[0] in LABELLED_FORMS]
    plain = lambda e: {same_definition(g) for g in e.glosses}
    drop = set()
    for e in mine:
        twin = next((t for t in entries if t is not e and t not in mine and t.key == e.key
                     and t.form == e.form and plain(t) == plain(e)), None)
        if twin is None:
            continue
        drop.add(id(e))
        if e.roots and twin.roots in ([], [twin]):
            twin.roots = list(e.roots)
        REPORT["labelled forms printed with their own gloss that repeat an entry (one record)"] += 1
        LISTS["labelled forms printed with their own gloss that repeat an entry"].append(
            {"dropped": e.id, "form": e.form, "kept": twin.id, "root given to the kept entry": [r.form for r in twin.roots if r is not twin]})
    return [e for e in entries if id(e) not in drop]


REFERENCE = re.compile(r"^(?:cf\.|=|see\b)")


def pull_references(text: str) -> tuple[str, list[str]]:
    """`prison (cf. qatsang pigpen)` -> ("prison", ["cf. qatsang pigpen"]).

    A bracketed group that is a pointer to another entry (`cf. X`, `= X`, `see X`) is not part of
    the definition: it goes to the FORM's note (maintainer, 2026-12-01: "we shouldn't have Paiwan
    words in the definition unless they are being cited within English text"; decisions page:
    move all three kinds). Only groups at the top level of the definition; a reference inside an
    English comment stays where it is.
    """
    out, refs, i, n = [], [], 0, len(text)
    pairs = {"(": ")", "[": "]"}
    while i < n:
        ch = text[i]
        if ch in pairs:
            depth, j = 0, i
            while j < n:
                if text[j] in "([":
                    depth += 1
                elif text[j] in ")]":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            if j < n:
                inner = text[i + 1:j].strip()
                if REFERENCE.match(inner):
                    refs.append(nfc(inner.replace("{", "").replace("}", "")))
                    i = j + 1
                    continue
                out.append(text[i:j + 1])
                i = j + 1
                continue
        out.append(ch)
        i += 1
    rest = re.sub(r"\s+([;,.?!])", r"\1", re.sub(r"\s{2,}", " ", "".join(out))).strip(" ;,")
    return rest, refs


def number_free(text: str) -> str:
    """`x: (1) a (2) b` -> `x: a; b`. Sense numbers are notation, not part of a definition
    (maintainer, 2026-12-01: "The numbers should be removed from the definitions")."""
    if not re.search(r"\(\d\)", text):
        return text
    parts = [p.strip(" ;") for p in re.split(r"\s*\(\d\)\s*", text)]
    head, rest = parts[0], [p for p in parts[1:] if p]
    joined = "; ".join(rest)
    REPORT["sense numbers removed from inside a translation"] += 1
    return (head + (" " if head and not head.endswith(" ") else "") + joined).strip() if head else joined


def same_text(t: str) -> str:
    return re.sub(r"[.,;]+$", "", t.strip()).lower()


def same_definition(t: str) -> str:
    """Wording compared apart from a focus mark, a leading "to" and final punctuation."""
    return re.sub(r"^to\s+", "", same_text(strip_focus(t)))


def meaning_words(t: str) -> set[str]:
    """The words of a translation, without bracketed comments, focus marks or 'to'."""
    t = re.sub(r"[\[(][^\])]*[\])]", " ", t.lower())
    return {w for w in re.findall(r"[a-z']+", t) if w not in ("to", "a", "an", "the", "be")}


def merge_sketch_words(items: list[dict], entries: list[Entry]) -> list[Entry]:
    """The single words the grammar sketch cites join the Central dictionary file.

    Maintainer, 2026-11-30: "If the only thing that differs is the definition, it goes in as an
    alternate definition, Kulalao subdialect ... If the form is not in the Central dictionary, then
    add it as a new entry. No root unless root is listed in the sketch." Exact repeats are dropped.
    """
    key, sub = CONFIG["labels"][""]
    central: dict[str, list[Entry]] = collections.defaultdict(list)
    for e in entries:
        if e.key == key:
            central[e.form].append(e)
    alive = set(entries)
    replaced: dict[int, Entry] = {}
    new: list[Entry] = []
    for it in items:
        if it.get("exclude") or it["type"] == "sentence":
            continue
        form = infix_to_angle(nfc(it["form"]))
        transl = [g for t in re.split(r"\s+~\s+", it.get("transl", "")) if nfc(t) for g in split_senses(nfc(t)) if g]
        sketch_refs: list[str] = []
        cleaned = []
        for t in transl:
            t, refs = pull_references(t)
            sketch_refs += refs
            t = number_free(t)
            if t:
                cleaned.append(t)
        transl = cleaned
        where = f'grammar sketch, printed p. {it["printed_page"]}'
        why = affix_reason(form, transl, "sketch:" + it["id"])
        if why:
            REJECTED["sketch:" + it["id"]] = why + "; affixes get no record (POL-065)"
            REPORT["sketch words: affixes left out (affixes get no record)"] += 1
            LISTS["affix lines left out"].append({"id": "sketch " + it["id"], "form": form, "translation": "; ".join(transl), "why": why})
            continue
        sv = focus_of(it.get("transl", "")) if " " not in form.strip() else ""
        recs = [r for r in central.get(form, []) if r in alive]
        # the word's own entry before a record made from a cross-listing line
        own = [r for r in recs if not r.is_cross]
        recs = own + [r for r in recs if r.is_cross]
        target = None
        if recs:
            have = {same_definition(g) for r in recs for g in r.glosses} | {same_definition(t) for r in recs for t, _ in r.extra_transl}
            fresh = [t for t in transl if same_definition(t) not in have]
            if not fresh:
                REJECTED["sketch:" + it["id"]] = f"same form and translation as the dictionary entry {recs[0].sid}"
                REPORT["sketch words: same form and translation as a dictionary entry (dropped)"] += 1
                continue
            if len(own) <= 1:
                target = recs[0]
            else:
                # Maintainer, 2026-12-01: "If the two entries are actually the same and should be combined
                # (same root, same meaning), combine them ... If they are homographs, add to the one with
                # the same meaning. Otherwise, it should be a new entry."
                first = own[0]
                if all([x.form for x in r.roots] == [x.form for x in first.roots]
                       and {same_text(g) for g in r.glosses} == {same_text(g) for g in first.glosses} for r in own[1:]):
                    for dup in own[1:]:
                        alive.discard(dup)
                        replaced[id(dup)] = first
                        REPORT["entries with the same form, root and meaning combined (found through a sketch word)"] += 1
                        LISTS["entries combined (same form, root and meaning)"].append({"kept": first.id, "dropped": dup.id, "form": form})
                        REJECTED["dict:" + dup.row] = f"the same form, root and meaning as another line; one record, {first.sid}"
                    target = first
                else:
                    want = set().union(*[meaning_words(t) for t in fresh])
                    hits = [r for r in own if want and want <= set().union(*[meaning_words(g) for g in r.glosses] or [set()])]
                    outcome = "added to the one entry with that meaning" if len(hits) == 1 else "new entry"
                    LISTS["sketch words whose form has several entries"].append(
                        {"sketch": it["id"], "form": form, "sketch translation": "; ".join(fresh), "outcome": outcome,
                         "entries": [{"id": r.id, "translations": r.glosses} for r in own],
                         "chosen": hits[0].id if len(hits) == 1 else ""})
                    REPORT["sketch words whose form has several entries: " + outcome] += 1
                    target = hits[0] if len(hits) == 1 else None
        if target is not None:
            for r_ in sketch_refs:
                if r_ not in target.notes:
                    target.notes.append(r_)
            for t in fresh:
                target.extra_transl.append((t, where))
            if sv and not target.voice:
                target.voice = sv
            REJECTED["sketch:" + it["id"]] = f"its translation was added to the dictionary entry {target.sid}"
            REPORT["sketch words: translation added to the dictionary entry with the same form"] += 1
            LISTS["sketch translations added to a dictionary entry"].append(
                {"sketch": it["id"], "form": form, "added": fresh, "entry": target.id, "entry has": target.glosses})
            continue
        phrase = " " in form.strip()
        k = ("Phrases" if phrase else "") + key
        new.append(Entry(id="sketch_" + it["id"], form=form, root="", homonym=it.get("homonym") or "", labels="",
                         glosses=transl, pdf_page=it["page"], printed_page=it["printed_page"], voice=sv,
                         kind="grammar sketch" + (f', section {it["section"]}' if it.get("section") else ""),
                         notes=list(sketch_refs), head=None, key=k, sub=sub, sid=CONFIG["texts"][k]["id"] + "_sketch_" + it["id"],
                         row="", level=0, is_cross=False, head_row="", alts=[], roots=[], extra_transl=[],
                         printed_root="", noroot=True))
        REPORT["sketch words: new entry"] += 1
    # entries combined above: whatever named the dropped one as its root now names the kept one
    out = [e for e in entries if e in alive]
    for e in out:
        e.roots = [replaced.get(id(r), r) for r in e.roots]
    # A phrase is never a root (maintainer, 2026-12-12: "multiword phrases shouldn't be roots"): a line
    # printed under a multi-word margin heading (`ɫaku a`) has no root.
    for e in out:
        if any(" " in r.form.strip() for r in e.roots):
            REPORT["root is a multi-word heading, so no root"] += 1
            e.roots = [r for r in e.roots if " " not in r.form.strip()]
    # An entry the book gives no root to is its own root only when it is the root of another entry
    # (maintainer, 2026-12-11: "An entry the source gives no root to but which is the root of other
    # entires is its own root."); otherwise it has no root attributes.
    named = {id(r) for e in out for r in e.roots if r is not e}
    for e in out:
        if len(e.roots) == 1 and e.roots[0] is e and id(e) not in named:
            e.roots = []
            what = ("cross-listing whose margin word contains the word listed" if e.is_cross
                    else "line with the same form as its heading" if e.level > 0 else "heading")
            REPORT[f"own root and the root of no other entry, so no root attributes ({what})"] += 1
        elif len(e.roots) == 1 and e.roots[0] is e:
            REPORT["own root: the root of another entry"] += 1
    return out + new


def text_open(key: str, n: int) -> str:
    c = CONFIG["texts"][key]
    attrs = {
        "id": c["id"], "citation": CONFIG["citation"], "BibTeX_citation": CONFIG["bibtex"],
        "copyright": CONFIG["copyright"], "xml:lang": "pwn", "dialect": c["dialect"],
        "glottocode": CONFIG["glottocode"], "source": c["source"],
    }
    if c.get("dictionary"):
        attrs["dictionary"] = "yes"
    return "<?xml version='1.0' encoding='UTF-8'?>\n<TEXT " + " ".join(f"{k}={quoteattr(v)}" for k, v in attrs.items()) + ">\n"


def write_dictionary(entries: list[Entry], out_dir: Path) -> None:
    by_file: dict[str, list[Entry]] = collections.defaultdict(list)
    for e in entries:
        # POL-065: a source's phrases and sentences are not word-list entries; they go to
        # separate files that are not dictionary="yes" and carry no root (maintainer, 2026-11-30).
        by_file[e.key].append(e)
    for key, items in by_file.items():
        c = CONFIG["texts"][key]
        if not c.get("dictionary"):
            REPORT["multi-word entries moved to phrase files"] += len(items)
        parts = [text_open(key, len(items))]
        for e in items:
            src = f"printed p. {e.printed_page} (PDF p. {e.pdf_page})" + (f"; {e.kind.lstrip('; ')}" if e.kind else "")
            attrs = f'id={quoteattr(e.sid)} source={quoteattr(src)}'
            if e.roots and c.get("dictionary"):
                attrs += f' original_root={quoteattr(", ".join(r.form for r in e.roots))}'
                attrs += f' root_id={quoteattr(", ".join(r.sid for r in e.roots))}'
            if id(e) in SWADESH:
                attrs += f" swadesh_id={quoteattr(SWADESH[id(e)])}"
            if c.get("dictionary") and is_bound_form(e.form):
                # A bound form that has a record (the affixes were left out above) is tagged
                # (maintainer, 2026-12-11: "Let's add a "bound" attribute specifically for dictionary
                # XMLs. Then tag the appropriate Blust entries accordingly. And also Ferrell.").
                attrs += ' bound="yes"'
                REPORT["bound forms tagged bound=yes"] += 1
            parts.append(f"  <S {attrs}>\n")
            all_notes = (["Homograph " + e.homonym + " of " + e.form] if e.homonym else []) + e.notes
            if e.row in HEADWORD_NOTES and HEADWORD_NOTES[e.row] not in all_notes:
                all_notes.append(HEADWORD_NOTES[e.row])
            if e.voice:
                # the mark is in the voice attribute (or, for a phrase, in the FORM's note), not in the text
                # (maintainer, 2026-12-01)
                e.glosses = [g for g in (strip_focus(g) for g in e.glosses) if g]
                seen = {same_text(g) for g in e.glosses}
                cleaned = []
                for t, tn in e.extra_transl:
                    t = strip_focus(t)
                    if t and same_text(t) not in seen:
                        seen.add(same_text(t))
                        cleaned.append((t, tn))
                e.extra_transl = cleaned
                if " " in e.form.strip():
                    all_notes.append(f"voice: {e.voice}")
            notes = f' notes={quoteattr("; ".join(all_notes))}' if all_notes else ""
            single = " " not in e.form.strip()
            # POL-066: the voice of a single-word entry is on its W's FORM; on the S's FORM only
            # where the record has no W tier
            voice = f" voice={quoteattr(e.voice)}" if e.voice and single else ""
            words = word_forms(e.form)
            s_voice = "" if gets_w_tier(words) else voice
            # POL-067: only in a file whose dialect has several subdialects (maintainer, 2026-12-01)
            sub = f" subdialect={quoteattr(e.sub)}" if key in CONFIG["subdialect_files"] else ""
            parts.append(f'    <FORM kindOf="original"{sub}{s_voice}{notes}>{escape(e.form)}</FORM>\n')
            for a in e.alts:
                parts.append(f'    <FORM kindOf="original" ver="alt"{sub}>{escape(a)}</FORM>\n')
            for i, (g, tnote) in enumerate([(g, "") for g in e.glosses] + e.extra_transl):
                tn = f" notes={quoteattr(tnote)}" if tnote else ""
                parts.append(f'    <TRANSL xml:lang="eng"{sub}{" ver=" + chr(34) + "alt" + chr(34) if i else ""}{tn}>{escape(g)}</TRANSL>\n')
            if e.voice and single:
                REPORT["dictionary entries with a focus mark (voice written)"] += 1
            elif e.voice:
                LISTS["phrases with a focus mark (no voice written: the mark is not on one word)"].append(e.id + ": " + e.form)
            # Every record gets a W tier (one W per word), so no file is partly word-segmented (POL-041);
            # the Ms come from Ferrell's own marks (see morphemes()).
            write_words(parts, e.sid, words, sub, voice)
            parts.append("  </S>\n")
        parts.append("</TEXT>\n")
        (out_dir / c["file"]).write_text("".join(parts), encoding="utf-8")
        REPORT[f"records written: {c['file']}"] = len(items)


def sketch_words(form: str) -> list[str]:
    return [w for w in form.split(" ") if w]


def write_sketch(items: list[dict], out_dir: Path) -> None:
    sent, words = [], []
    for it in items:
        if it.get("exclude"):
            REJECTED["sketch:" + it["id"]] = "not included: " + it["exclude"]
            REPORT[f"sketch items excluded: {it['exclude']}"] += 1
            continue
        (sent if it["type"] == "sentence" else words).append(it)
    # Glossed and unglossed sentences are one file, in printed order (maintainer, 2026-11-30: "I don't
    # know why sentences and glossed sentences are in different files; please combine").
    for key, group in (("SketchSentences", sent),):
        c = CONFIG["texts"][key]
        sub = ""
        parts = [text_open(key, len(group))]
        for it in group:
            sid = f'{c["id"]}_{it["id"]}'
            src = f'printed p. {it["printed_page"]} (PDF p. {it["page"]})' + (f'; section {it["section"]}' if it.get("section") else "") + (f'; {it["label"]}' if it.get("label") else "")
            parts.append(f"  <S id={quoteattr(sid)} source={quoteattr(src)}>\n")
            form = infix_to_angle(nfc(it["form"]))
            hom = f' notes={quoteattr("Homograph " + it["homonym"] + " of " + form)}' if it.get("homonym") else ""
            sv = focus_of(it.get("transl", "")) if not it.get("gloss_line") and " " not in form.strip() else ""
            pv = focus_of(it.get("transl", "")) if not it.get("gloss_line") and not sv else ""
            if pv:      # a phrase: the mark goes into the FORM's note, out of the translation
                hom = f' notes={quoteattr((("Homograph " + it["homonym"] + " of " + form + "; ") if it.get("homonym") else "") + "voice: " + pv)}'
            # A single word's voice is on its W's FORM (POL-066), on the S's FORM only without a W tier.
            s_voice = f" voice={quoteattr(sv)}" if sv and not gets_w_tier(word_forms(form)) else ""
            parts.append(f'    <FORM kindOf="original"{sub}{s_voice}{hom}>{escape(form)}</FORM>\n')
            transl = [nfc(t) for t in re.split(r"\s+~\s+", it.get("transl", "")) if nfc(t)]
            if sv or pv:
                transl = [t for t in (strip_focus(t) for t in transl) if t]
            for i, t in enumerate(transl):
                parts.append(f'    <TRANSL xml:lang="eng"{sub}{" ver=" + chr(34) + "alt" + chr(34) if i else ""}>{escape(t)}</TRANSL>\n')
            gl = it.get("gloss_line") or []
            ws = [infix_to_angle(w) for w in it["word_forms"]] if it.get("word_forms") else sketch_words(form)
            if gl and len(gl) == len(ws):
                for wi, (w, g) in enumerate(zip(ws, gl), 1):
                    v = focus_of(g, gloss_line=True)
                    if v:
                        REPORT["sketch gloss-line words with a focus mark (voice written)"] += 1
                    parts.append(f"    <W id={quoteattr(f'{sid}_W{wi}')}>\n")
                    parts.append(f'      <FORM kindOf="original"{sub}{" voice=" + quoteattr(v) if v else ""}>{escape(w)}</FORM>\n')
                    if nfc(g):
                        parts.append(f'      <TRANSL xml:lang="eng"{sub}>{escape(nfc(g))}</TRANSL>\n')
                    ms = morphemes(w)
                    for mi, m in enumerate(ms, 1):
                        parts.append(f"      <M id={quoteattr(f'{sid}_W{wi}.M{mi}')}>\n")
                        parts.append(f'        <FORM kindOf="original"{sub}>{escape(m)}</FORM>\n')
                        parts.append("      </M>\n")
                    parts.append("    </W>\n")
                    REPORT["W written"] += 1
                    if ms:
                        REPORT["W with an M tier (segmented by Ferrell's marks)"] += 1
                        REPORT["M written"] += len(ms)
                REPORT["sketch sentences with a word-by-word gloss tier"] += 1
            else:
                # No word-by-word gloss: still one W per word, so the file is not partly
                # word-segmented (POL-041), with Ms from Ferrell's marks.
                if gl:
                    REPORT["sketch gloss lines not matching the word count (W tier written without glosses)"] += 1
                    LISTS["sketch gloss lines not matching"].append(it["id"])
                write_words(parts, sid, word_forms(form), sub, f" voice={quoteattr(sv)}" if sv else "")
                if sv:
                    REPORT["sketch words with a focus mark (voice written)"] += 1
                elif focus_of(it.get("transl", "")):
                    LISTS["phrases with a focus mark (no voice written: the mark is not on one word)"].append(it["id"] + ": " + form)
            parts.append("  </S>\n")
        parts.append("</TEXT>\n")
        (out_dir / c["file"]).write_text("".join(parts), encoding="utf-8")
        REPORT[f"records written: {c['file']}"] = len(group)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(HERE.parent / "XML" / "Paiwan"))
    ap.add_argument("--record-provenance", metavar="FORMOSANBANK",
                    help="write provenance.json with the commit of the FormosanBank checkout used (POL-052) and exit")
    args = ap.parse_args()
    if args.record_provenance:
        import subprocess
        commit = subprocess.run(["git", "-C", args.record_provenance, "rev-parse", "HEAD"],
                                capture_output=True, text=True, check=True).stdout.strip()
        (HERE / "provenance.json").write_text(json.dumps(
            {"_note": "FormosanBank tools this build actually used; informational, never a build pin.",
             "formosanbank_commit": commit}, indent=2) + "\n", encoding="utf-8")
        return
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.xml"):
        old.unlink()
    with open(SRC / "ferrell_dictionary.tsv", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    REPORT["dictionary lines read"] = len(rows)
    # The maintainer's answers on the scan-check page. Content-gated: a row is refused unless the
    # table still holds the form the answer was given on.
    with open(SRC / "scan_review_rulings.tsv", encoding="utf-8", newline="") as f:
        for c in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            row = {r["id"]: r for r in rows}.get(c["id"])
            if row is None or nfc(row["form"]) != nfc(c["transcribed_form"]):
                raise SystemExit(f"scan_review_rulings.tsv: {c['id']} no longer reads {c['transcribed_form']!r}")
            if nfc(row["definition"]) != nfc(c["transcribed_definition"]):
                raise SystemExit(f"scan_review_rulings.tsv: the definition of {c['id']} has changed since the answer")
            changed = False
            if c["ruled_form"] != c["transcribed_form"]:
                row["form"] = c["ruled_form"]
                REPORT["forms changed by a scan-check ruling"] += 1
                changed = True
            if c["ruled_definition"] != c["transcribed_definition"]:
                row["definition"] = c["ruled_definition"]
                REPORT["definitions changed by a scan-check ruling"] += 1
                changed = True
            if "Cannot tell" in c["maintainer_answer"].split("|")[-1]:
                REPORT["entries the maintainer could not decide from the scan (left as transcribed)"] += 1
            elif not changed:
                REPORT["entries confirmed by a scan-check ruling"] += 1
    # Printed English misspellings corrected (maintainer, 2026-11-30). Content-gated: a row is
    # refused unless the misspelt word is still in that line's definition.
    by_id = {r["id"]: r for r in rows}
    sk = SRC / "ferrell_sketch.jsonl"
    items = [json.loads(x) for x in sk.read_text(encoding="utf-8").splitlines() if x.strip()]
    sketch_by_id = {it["id"]: it for it in items}
    with open(SRC / "english_corrections.tsv", encoding="utf-8", newline="") as f:
        for c in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            if c["id"].startswith("sketch:"):          # a misspelling in a translation of the grammar sketch
                it = sketch_by_id.get(c["id"][7:])
                pat = re.compile(r"(?<![A-Za-z])" + re.escape(c["printed"]) + r"(?![A-Za-z])")
                if it is None or not pat.search(it.get("transl", "")):
                    raise SystemExit(f"english_corrections.tsv: {c['printed']!r} not found in {c['id']}")
                it["transl"] = pat.sub(c["corrected"], it["transl"])
                REPORT["English misspellings corrected"] += 1
                continue
            row = by_id.get(c["id"])
            pat = re.compile(r"(?<![A-Za-z])" + re.escape(c["printed"]) + r"(?![A-Za-z])")
            if row is None or not pat.search(row["definition"]):
                raise SystemExit(f"english_corrections.tsv: {c['printed']!r} not found in {c['id']}")
            row["definition"] = pat.sub(c["corrected"], row["definition"])
            REPORT["English misspellings corrected"] += 1
    # Definitions printed with an unbalanced bracket, mended (maintainer, 2026-12-01). Content-gated.
    with open(SRC / "bracket_corrections.tsv", encoding="utf-8", newline="") as f:
        for c in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            row = by_id.get(c["id"])
            if row is None or nfc(row["definition"]) != nfc(c["printed_definition"]):
                raise SystemExit(f"bracket_corrections.tsv: the definition of {c['id']} is no longer the one the correction was made on")
            row["definition"] = c["corrected_definition"]
            REPORT["definitions with an unbalanced bracket mended"] += 1
    with open(SRC / "affix_rulings.tsv", encoding="utf-8", newline="") as f:
        for c in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            AFFIX_RULINGS[c["unit"]] = (c["form"], c["ruling"])
    # Headwords written otherwise than printed, on the maintainer's word. Content-gated.
    with open(SRC / "headword_rulings.tsv", encoding="utf-8", newline="") as f:
        for c in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            row = by_id.get(c["id"])
            if row is None or nfc(row["form"]) != nfc(c["printed_form"]):
                raise SystemExit(f"headword_rulings.tsv: {c['id']} no longer reads {c['printed_form']!r}")
            row["form"] = c["form"]
            if c.get("note"):
                HEADWORD_NOTES[c["id"]] = c["note"]
            REPORT["headwords written otherwise than printed (headword_rulings.tsv)"] += 1
    # Forms the book leaves unprinted, supplied on the maintainer's word. Content-gated.
    with open(SRC / "supplied_forms.tsv", encoding="utf-8", newline="") as f:
        for c in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            row = by_id.get(c["id"])
            if row is None or row["form"] or nfc(row["definition"]) != nfc(c["printed_definition"]):
                raise SystemExit(f"supplied_forms.tsv: {c['id']} is no longer a form-less line reading {c['printed_definition']!r}")
            row["form"], row["level"] = c["supplied_form"], c["level"]
            REPORT["forms supplied for a line printed without one"] += 1
    # Lines whose definition names a village of a known dialect (maintainer, 2026-12-01). Content-gated.
    with open(SRC / "dialect_overrides.tsv", encoding="utf-8", newline="") as f:
        for c in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            row = by_id.get(c["id"])
            if row is None or nfc(row["form"]) != nfc(c["form"]) or nfc(row["labels"]) != c["mark"] or c["names"] not in row["definition"]:
                raise SystemExit(f"dialect_overrides.tsv: {c['id']} is no longer {c['form']!r} marked {c['mark']} naming {c['names']}")
            DIALECT_FILE[c["id"]] = c["file"]
    # before resolve_equivalents: the rule reads the definition as the book prints it
    find_headings_of_one_source(rows)
    # Ferrell's equivalence statements, read from the definitions as printed (before resolve_equivalents)
    stmts = swadesh_sets.statements(rows)
    resolve_equivalents(rows)
    with open(SRC / "alternate_spellings.tsv", encoding="utf-8", newline="") as f:
        alt_spellings = {c["id"]: nfc(c["printed_form"]) for c in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}
    entries = drop_repeated_labelled_forms(assign_roots(place(parse_dictionary(rows, alt_spellings))))
    REPORT["sketch items read"] = len(items)
    entries = merge_sketch_words(items, entries)
    source = {(lab_key, lab_sub): lab or "K" for lab, (lab_key, lab_sub) in CONFIG["labels"].items()}
    SWADESH.update(swadesh_sets.assign(
        entries, stmts, swadesh_sets.read_rulings(SRC / "swadesh_rulings.tsv"),
        source_of=lambda e: source[(e.key.removeprefix("Phrases"), e.sub)],
        gloss_of=lambda e: [g for g in (strip_focus(t) for t in e.glosses + [x for x, _ in e.extra_transl]) if g],
        to_form=lambda x: infix_to_angle(nfc(x)), report=REPORT, lists=LISTS))
    ids = [e.id for e in entries]
    dup = [i for i, n in collections.Counter(ids).items() if n > 1]
    if dup:
        raise SystemExit(f"duplicate record ids: {dup[:5]}")
    unused = sorted(set(AFFIX_RULINGS) - AFFIX_RULINGS_USED)
    if unused:
        raise SystemExit(f"affix_rulings.tsv: {len(unused)} rulings matched no bound form: {unused[:5]}")
    write_dictionary(entries, out)
    write_sketch(items, out)
    # a printed line that gave several records is emitted if any of them survives
    emitted = {"dict:" + e.row for e in entries if e.row}
    with open(HERE / "rejected.tsv", "w", encoding="utf-8", newline="") as f:
        f.write("unit\treason\n")
        for unit in sorted(REJECTED):
            if unit not in emitted:
                f.write(f"{unit}\t{REJECTED[unit]}\n")
    REPORT["source units with no record of their own (rejected.tsv)"] = sum(1 for u in REJECTED if u not in emitted)
    (HERE / "build_report.json").write_text(
        json.dumps({"counts": dict(sorted(REPORT.items())), "lists": LISTS}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for k, v in sorted(REPORT.items()):
        print(f"{v:7d}  {k}")


if __name__ == "__main__":
    main()
