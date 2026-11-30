#!/usr/bin/env python3
"""Apply the student's proofreading and the maintainer's rulings to the built XML.

    python CodeAndDocs/apply_review.py      # right after build_xml.py

Input (committed): CodeAndDocs/review/review_adjudication.tsv, one row per record-specific
change, applied in file order. `reason` quotes who decided it.

  * `correct` rows come first: the student proofreader's corrections from
    CodeAndDocs/review/truku_updated.json that change the XML. `value` is what she typed,
    `expected` what the page showed her; a row whose `expected` no longer
    matches the built XML is refused (stale review).
  * every other row is one of the maintainer's record-specific rulings; its
    `expected` holds the part of the record it reads, as it stands just before
    the row (POL-039), and the row is refused when that drifts.

Three rulings are rules here, not rows (each applies to every record it fits):

  unclear glosses (card tg-xx: "Yes, <UNCLEAR/> (POL-061)"; round 13: "Gloss =
              <UNCLEAR/> (POL-061)"): right after the student's corrections, a
              gloss that is only the source's X or ? marks (XX, ??) becomes <UNCLEAR/>.

  loanwords   (card tp-l2: "Remove the markup and tags; keep the word; W notes =
              \"loanword (Mandarin/Japanese/Saisiyat)\""): right after the
              student's corrections, a word written <L2…L2> or a gloss tagged
              [日語]/[華語]/[賽夏語]/[英語] loses the markup and the tag, and the W
              gets the note "loanword (<language>)".
  uncertainty (card tp-uncertain; round 9: "When it is attached to a word, it is
              expressing uncertainty about that word. It is removed and a note
              states \"uncertain\"."; card r3-uncertain-where: "go ahead and make
              a W tier. It just won't have any glosses."): every appendix line the
              parser marked [UNCERTAIN] (CodeAndDocs/extraction_report.csv) gets a
              word tier without glosses, and each marked word the note "uncertain".

It runs right after build_xml.py and edits the original tiers only (no
standard tier or PHON exists yet). The standard tier is never hand-edited: it
is what standardize.py, add_phonology.py and apply_gloss_standard.py produce
(maintainer, 2026-11-29: "Standard tier is never edited except under special
circumstances, which nothing we have discussed about Lowking meets.").

Adjudication actions (field, value):

  set            sentence|words|glosses|translations|notes|gloss_lang, JSON value
  keep           sentence|words|glosses|translations: the student's edit is not
                 applied; the pre-review value stays
  replace        sentence|translation.N, ["old", "new"]: old must occur once
  add_translation  {"text": ..., "lang": ..., "notes": ...}: appended
  translation_split translation.N, [t1, t2, ...]: N becomes t1, the rest follow
                 it as ver="alt"
  paren_to_notes translation.N, "（…）": the parenthesis (exactly once) leaves the
                 text; its inner text goes to that TRANSL's notes
  paren_to_alt   translation.N, "（…）": as above, but the inner text becomes a
                 ver="alt" translation of its own, after N
  optional_word  translation.N, "（…）": N becomes the text without the word; a
                 ver="alt" translation with the word (parentheses removed)
                 follows it
  transl_note    translation.N, text: added to that TRANSL's notes
  s_note         text: added to the sentence FORM's notes
  w_note         [index, word, note]: added to that W FORM's notes (1-based)
  w_set          [index, old, new]: the word's form
  w_delete       [index, word, gloss]: the word box is removed
  w_tier_plain   [word, ...]: a word tier without glosses for a sentence that
                 had none
  drop_alternate text: an alternate FORM is removed (it became its own S)
  drop_record    the S is removed
  gloss_set      [index, word, old gloss, new gloss]
  w_insert       [index, word, gloss]: a word box inserted at that position
  add_ledger_record  {"id", "after"}: a record of the reviewed ledgers that the
                 build had folded into an earlier identical one becomes its own S
                 again, built exactly as build_xml.py builds any record
  keep_one_s     the S is not split into one S per sentence (batch_rules.py)
  drop_w_alternates  the word tier is rebuilt without word-level alternate FORMs
  w_punct        [index, old, new]: the word box's punctuation is the sentence
                 line's (maintainer 2026-11-29: "use the punctuation from the free
                 text line")
  capitalize     the sentence's first letter (must be lower case) is capitalised
  split_record   {"parts": [{"id", "sentence", "words_from", "words_to",
                 "translations": [{"text", "lang", "notes"}], "notes", "alternates"}]}:
                 one S becomes one S per sentence (maintainer 2026-11-29); the
                 parts must add up exactly to the S they replace
  add_record     {"id", "from"?, "after"?, "source"?, fields...}: a new S,
                 copied from "from" as it stands at this row; "set_words"
                 {index: [word, gloss]}, "drop_words" [index, ...] and
                 "alternates" [text, ...] adjust the copy
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

import batch_rules
import build_xml
from linguistic_extract import Morpheme, Word, aligned_morphemes


ROOT = Path(__file__).resolve().parents[1]
XML_PATH = ROOT / "XML/Truku/lowking_2019_truku_demonstratives.xml"
LEDGER_REPORT = ROOT / "CodeAndDocs/extraction_report.csv"
ADJUDICATION = ROOT / "CodeAndDocs/review/review_adjudication.tsv"
XML_LANG = f"{{{build_xml.XML_NS}}}lang"
UNCLEAR_TEXT = "<UNCLEAR/>"
NOTE_JOIN = "; "

REVIEW_ACTIONS = {
    "set", "keep", "replace", "add_translation", "translation_split",
    "paren_to_notes", "paren_to_alt", "optional_word", "transl_note", "s_note",
    "w_note", "w_set", "w_delete", "w_tier_plain", "correct",
    "drop_alternate", "drop_record", "add_record", "gloss_set", "w_insert",
    "capitalize", "split_record", "w_punct", "drop_w_alternates", "add_ledger_record",
    "keep_one_s",
}
QUOTES = str.maketrans({"「": '"', "」": '"', "“": '"', "”": '"', "＂": '"',
                        "‘": "'", "’": "'"})


class ReviewError(RuntimeError):
    pass


def inner(element: ET.Element | None) -> str:
    """Element text with <UNCLEAR/> written out, whitespace collapsed (as the
    review page's exporter read it)."""
    if element is None:
        return ""
    out = [element.text or ""]
    for child in element:
        body = inner(child)
        out.append(f"<{child.tag}>{body}</{child.tag}>" if body else f"<{child.tag}/>")
        out.append(child.tail or "")
    return re.sub(r"\s+", " ", "".join(out)).strip()


def comparable(text: str) -> str:
    # The page was exported from the post-QC XML, where clean_xml had written
    # Chinese quotation marks as ＂ and ’ as ', and had dropped the space before
    # an inline <UNCLEAR/>; the raw build still has 「」 and the space.
    # The parser deleted Chinese characters and ellipses from appendix lines
    # until 2026-11-29, so the page showed them without; compare without them.
    text = " ".join(text.translate(QUOTES).split())
    text = re.sub(r"\s*<UNCLEAR/>\s*", UNCLEAR_TEXT, text)
    return build_xml.repeat_key(text)


@dataclass
class Translation:
    text: str
    lang: str
    notes: list[str] = field(default_factory=list)


@dataclass
class SentenceState:
    sid: str
    source: str
    sentence: str
    form_notes: list[str]
    alternates: list[tuple[str, str]]
    translations: list[Translation]
    words: list[str]
    glosses: list[str]
    gloss_lang: str
    original_words: list[ET.Element]
    base_words: list[str]
    base_glosses: list[str]
    w_notes: dict[int, list[str]] = field(default_factory=dict)
    plain_tier: bool = False
    rebuild: bool = False
    after: str | None = None
    renumber: bool = False
    w_forms: dict[int, str] = field(default_factory=dict)
    keep_one_s: bool = False


def first_gloss(word: ET.Element) -> ET.Element | None:
    for transl in word.findall("TRANSL"):
        if transl.get("ver") != "alt" and transl.get("kindOf") != "standard":
            return transl
    return None


def read_state(sentence: ET.Element) -> SentenceState:
    form = sentence.find("FORM[@kindOf='original']")
    words = sentence.findall("W")
    word_forms = [inner(w.find("FORM[@kindOf='original']")) for w in words]
    glosses = [inner(first_gloss(w)) for w in words]
    gloss_lang = next(
        (t.get(XML_LANG) for w in words for t in w.findall("TRANSL")), "zho"
    )
    notes = form.get("notes") if form is not None else None
    return SentenceState(
        sid=sentence.get("id"),
        source=sentence.get("source", ""),
        sentence=inner(form),
        form_notes=[notes] if notes else [],
        alternates=[
            (inner(alt), alt.get("notes", ""))
            for alt in sentence.findall("FORM")
            if alt.get("ver") == "alt" or alt.get("kindOf") == "alternate"
        ],
        translations=[
            Translation(inner(t), t.get(XML_LANG), [t.get("notes")] if t.get("notes") else [])
            for t in sentence.findall("TRANSL")
        ],
        words=list(word_forms),
        glosses=list(glosses),
        gloss_lang=gloss_lang,
        original_words=words,
        base_words=list(word_forms),
        base_glosses=list(glosses),
    )


def load_tsv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def translation_index(state: SentenceState, field_name: str) -> int:
    match = re.fullmatch(r"translation\.(\d+)", field_name)
    if not match:
        raise ReviewError(f"{state.sid}: {field_name!r} is not translation.N")
    index = int(match.group(1)) - 1
    if not 0 <= index < len(state.translations):
        raise ReviewError(
            f"{state.sid}: {field_name} does not exist "
            f"({len(state.translations)} translations)"
        )
    return index


def apply_corrections(states: dict[str, SentenceState], rows: list[dict[str, str]]) -> None:
    """The student's edits, refusing any whose `was` is not what the XML has."""
    problems: list[str] = []
    pending: dict[str, dict[int, str]] = {}
    for row in rows:
        state = states.get(row["record"])
        if state is None:
            problems.append(f"{row['record']}: not in the built XML")
            continue
        name, was, now = row["field"], row["was"], row["now"]
        if name == "sentence":
            current = state.sentence
            if comparable(current) != comparable(was):
                problems.append(f"{state.sid} sentence: XML has {current!r}, review saw {was!r}")
                continue
            state.sentence = " ".join(now.split())
        elif name in {"words", "glosses"}:
            current = getattr(state, name)
            if current != json.loads(was):
                problems.append(f"{state.sid} {name}: XML has {current!r}, review saw {was!r}")
                continue
            setattr(state, name, json.loads(now))
            state.rebuild = True
        elif name.startswith("translation."):
            index = int(name.split(".")[1]) - 1
            if index >= len(state.translations) and not now.strip():
                # She removed a translation that a folded repeat had brought in;
                # the build no longer folds that repeat, so it is not there.
                continue
            index = translation_index(state, name)
            current = state.translations[index].text
            if comparable(current) != comparable(was):
                problems.append(f"{state.sid} {name}: XML has {current!r}, review saw {was!r}")
                continue
            pending.setdefault(state.sid, {})[index] = " ".join(now.split())
        else:
            problems.append(f"{state.sid}: unknown field {name!r}")
    for sid, by_index in pending.items():
        state = states[sid]
        for index, text in by_index.items():
            state.translations[index].text = text
        state.translations = [t for t in state.translations if t.text]
    for sid in {row["record"] for row in rows}:
        state = states.get(sid)
        if state and len(state.words) != len(state.glosses):
            problems.append(f"{sid}: {len(state.words)} words but {len(state.glosses)} glosses")
    if problems:
        raise ReviewError("Stale or inconsistent review rows:\n  " + "\n  ".join(problems))


def remove_once(text: str, part: str, where: str) -> str:
    count = text.count(part)
    if count != 1:
        raise ReviewError(f"{where}: {part!r} occurs {count} times in {text!r}")
    return text.replace(part, "", 1)


def paren_inner(paren: str) -> str:
    if len(paren) < 2 or paren[0] not in "（(" or paren[-1] not in "）)":
        raise ReviewError(f"{paren!r} is not one parenthesis")
    return paren[1:-1].strip()


def check_word(state: SentenceState, index: int, word: str, gloss: str | None = None) -> int:
    position = index - 1
    if not 0 <= position < len(state.words) or state.words[position] != word:
        found = state.words[position] if 0 <= position < len(state.words) else None
        raise ReviewError(f"{state.sid}: word {index} is {found!r}, expected {word!r}")
    if gloss is not None and state.glosses[position] != gloss:
        raise ReviewError(
            f"{state.sid}: gloss {index} is {state.glosses[position]!r}, expected {gloss!r}"
        )
    return position


_LEDGER: dict[str, object] = {}


def ledger_record(record_id: str):
    if not _LEDGER:
        for record in build_xml.load_linguistic_report(
            build_xml.LINGUISTIC_REPORT_PATH, build_xml.INTERLINEAR_TIERS_PATH
        ):
            _LEDGER[record.stable_id] = record
    if record_id not in _LEDGER:
        raise ReviewError(f"{record_id}: not in the reviewed ledgers")
    return _LEDGER[record_id]


SENTENCE_ACTIONS = {"capitalize", "drop_record", "keep_one_s", "split_record"}
WORD_ACTIONS = {"w_note", "w_set", "w_delete", "w_tier_plain",
                "drop_w_alternates", "gloss_set", "w_insert", "w_punct"}
TRANSLATION_ACTIONS = {"add_translation", "translation_split", "paren_to_notes", "paren_to_alt",
                       "optional_word", "transl_note"}


def expected_input(states: dict[str, SentenceState], row: dict[str, str]) -> str:
    """What the row expects to find (POL-039): the part of the record it reads
    or changes, as it stands just before the row is applied. A row whose
    `expected` no longer matches is refused (the build drifted under it)."""
    action, name = row["action"], row["field"]
    if action in {"add_record", "add_ledger_record"}:
        value = json.loads(row["value"]) if row["value"].strip()[:1] == "{" else {}
        source = states.get(value.get("from", row["record"]))
        return json.dumps(None if source is None else
                          [source.sentence, source.words, source.glosses], ensure_ascii=False)
    state = states.get(row["record"])
    if state is None:
        return json.dumps(None)
    if action in SENTENCE_ACTIONS or name == "sentence":
        snap = state.sentence
    elif action in WORD_ACTIONS or name in {"words", "glosses"}:
        snap = [state.words, state.glosses]
    elif action in TRANSLATION_ACTIONS or name == "translations" or name.startswith("translation."):
        snap = [[t.text, t.lang, t.notes] for t in state.translations]
    elif action == "s_note" or name == "notes":
        snap = [n for entry in state.form_notes for n in entry.split("; ") if n]
    elif action == "drop_alternate" or name == "alternates":
        snap = [text for text, _ in state.alternates]
    elif name == "gloss_lang":
        snap = state.gloss_lang
    else:
        raise ReviewError(f"{row['record']} {action} {name}: no expected-input rule")
    return json.dumps(snap, ensure_ascii=False)


def apply_row(states: dict[str, SentenceState], order: list[str], baseline: dict[str, SentenceState],
              row: dict[str, str]) -> None:
    sid, name, action = row["record"], row["field"], row["action"]
    raw_value = row["value"]
    value = json.loads(raw_value) if raw_value.strip()[:1] in {"[", "{", '"'} else raw_value
    where = f"{sid} {action} {name}"
    if action == "add_ledger_record":
        new_id = value["id"]
        if new_id in states:
            raise ReviewError(f"{where}: {new_id} already exists")
        holder = ET.Element("TEXT")
        element = build_xml.write_main_sentence(holder, ledger_record(new_id))
        new = read_state(element)
        states[new_id] = new
        order.insert(order.index(value["after"]) + 1, new_id)
        return
    if action == "add_record":
        new_id = value["id"]
        if new_id in states:
            raise ReviewError(f"{where}: {new_id} already exists")
        source = states[value.get("from", sid)]
        new = copy.deepcopy(source)
        new.sid = new_id
        new.after = value.get("after", sid)
        new.alternates = []
        new.original_words = []
        new.rebuild = True
        for key in ("sentence", "words", "glosses", "gloss_lang", "source"):
            if key in value:
                setattr(new, key, value[key])
        if "translations" in value:
            new.translations = [
                Translation(t["text"], t.get("lang", "zho"), list(t.get("notes", [])))
                for t in value["translations"]
            ]
        if "notes" in value:
            new.form_notes = list(value["notes"])
        new.w_notes = {int(k): list(v) for k, v in value.get("w_notes", {}).items()}
        if "w_notes" not in value:
            new.w_notes = {}
        new.w_forms = {}
        for index, (word, gloss) in value.get("set_words", {}).items():
            new.words[int(index) - 1], new.glosses[int(index) - 1] = word, gloss
        for index in sorted(value.get("drop_words", []), reverse=True):
            del new.words[index - 1]
            del new.glosses[index - 1]
        if "alternates" in value:
            new.alternates = [(text, "") for text in value["alternates"]]
        if len(new.words) != len(new.glosses):
            raise ReviewError(f"{where}: {len(new.words)} words, {len(new.glosses)} glosses")
        states[new_id] = new
        order.insert(order.index(new.after) + 1, new_id)
        return
    state = states.get(sid)
    if state is None:
        raise ReviewError(f"{where}: no such record")
    if action == "drop_record":
        del states[sid]
        order.remove(sid)
    elif action == "keep":
        base = baseline[sid]
        if name == "translations":
            state.translations = copy.deepcopy(base.translations)
        elif name in {"sentence", "words", "glosses"}:
            setattr(state, name, copy.deepcopy(getattr(base, name)))
            if name in {"words", "glosses"}:
                state.words, state.glosses = list(base.words), list(base.glosses)
                state.rebuild = False
        else:
            raise ReviewError(f"{where}: cannot keep {name}")
    elif action == "set":
        if name == "translations":
            state.translations = [
                Translation(t["text"], t.get("lang", "zho"), list(t.get("notes", [])))
                for t in value
            ]
        elif name == "notes":
            state.form_notes = list(value)
        elif name in {"sentence", "gloss_lang"}:
            setattr(state, name, value)
            state.rebuild = state.rebuild or name == "gloss_lang"
        elif name in {"words", "glosses"}:
            setattr(state, name, list(value))
            state.rebuild = True
        else:
            raise ReviewError(f"{where}: cannot set {name}")
    elif action == "replace":
        old, new = value
        if name == "sentence":
            if state.sentence.count(old) != 1:
                raise ReviewError(f"{where}: {old!r} occurs {state.sentence.count(old)} times")
            state.sentence = state.sentence.replace(old, new, 1)
        else:
            index = translation_index(state, name)
            text = state.translations[index].text
            if text.count(old) != 1:
                raise ReviewError(f"{where}: {old!r} occurs {text.count(old)} times in {text!r}")
            state.translations[index].text = text.replace(old, new, 1)
    elif action == "add_translation":
        state.translations.append(
            Translation(value["text"], value.get("lang", "zho"), list(value.get("notes", [])))
        )
    elif action == "translation_split":
        index = translation_index(state, name)
        current = state.translations[index]
        readings = [Translation(text, current.lang, list(current.notes)) for text in value]
        state.translations[index:index + 1] = readings
    elif action in {"paren_to_notes", "paren_to_alt", "optional_word"}:
        index = translation_index(state, name)
        current = state.translations[index]
        words = paren_inner(value)
        without = " ".join(remove_once(current.text, value, where).split())
        if action == "optional_word":
            with_word = current.text.replace(value, words, 1)
            current.text = without
            state.translations.insert(
                index + 1, Translation(with_word, current.lang, list(current.notes))
            )
        elif action == "paren_to_alt":
            current.text = without
            state.translations.insert(index + 1, Translation(words, current.lang, []))
        else:
            current.text = without
            current.notes.append(words)
    elif action == "transl_note":
        state.translations[translation_index(state, name)].notes.append(value)
    elif action == "s_note":
        state.form_notes.append(value)
    elif action == "w_note":
        index, word, note = value
        position = check_word(state, index, word)
        state.w_notes.setdefault(position, []).append(note)
    elif action == "w_set":
        index, old, new = value
        position = check_word(state, index, old)
        state.words[position] = new
        state.rebuild = True
    elif action == "w_delete":
        index, word, gloss = value
        position = check_word(state, index, word, gloss)
        del state.words[position]
        del state.glosses[position]
        state.w_notes = {
            (k if k < position else k - 1): v for k, v in state.w_notes.items() if k != position
        }
        state.rebuild = True
    elif action == "gloss_set":
        index, word, old, new = value
        position = check_word(state, index, word, old)
        state.glosses[position] = new
        state.rebuild = True
    elif action == "w_insert":
        index, word, gloss = value
        if not 1 <= index <= len(state.words) + 1:
            raise ReviewError(f"{where}: cannot insert at {index}")
        state.words.insert(index - 1, word)
        state.glosses.insert(index - 1, gloss)
        state.w_notes = {(k if k < index - 1 else k + 1): v for k, v in state.w_notes.items()}
        state.rebuild = True
    elif action == "keep_one_s":
        state.keep_one_s = True
    elif action == "drop_w_alternates":
        # the word tier is rebuilt from the word boxes, which carry no alternates
        state.rebuild = True
    elif action == "w_punct":
        index, old, new = value
        position = check_word(state, index, old)
        state.words[position] = new
        state.w_forms[position] = new
    elif action == "split_record":
        split_record(states, order, state, value["parts"], where)
    elif action == "capitalize":
        first = state.sentence[:1]
        if not (first.isalpha() and first.islower()):
            raise ReviewError(f"{where}: sentence does not start with a lower-case letter: {state.sentence!r}")
        state.sentence = first.upper() + state.sentence[1:]
    elif action == "w_tier_plain":
        if state.words:
            raise ReviewError(f"{where}: the sentence already has a word tier")
        state.words = list(value)
        state.glosses = [""] * len(value)
        state.plain_tier = True
        state.rebuild = True
    elif action == "drop_alternate":
        texts = [text for text, _ in state.alternates]
        if value not in texts:
            raise ReviewError(f"{where}: no alternate {value!r} (have {texts})")
        state.alternates = [alt for alt in state.alternates if alt[0] != value]
    else:
        raise ReviewError(f"{where}: unknown action")


def squash(text: str) -> str:
    return "".join(text.split())


def split_record(states: dict[str, SentenceState], order: list[str], state: SentenceState,
                 parts: list[dict], where: str) -> None:
    if " ".join(p["sentence"] for p in parts) != " ".join(state.sentence.split()):
        raise ReviewError(f"{where}: the parts do not add up to {state.sentence!r}")
    if [p["words_from"] for p in parts][0] != 0 or parts[-1]["words_to"] != len(state.words) or any(
            a["words_to"] != b["words_from"] for a, b in zip(parts, parts[1:])):
        raise ReviewError(f"{where}: word ranges do not cover the {len(state.words)} words")
    for ti, translation in enumerate(state.translations):
        joined = "".join(p["translations"][ti]["text"] for p in parts)
        if squash(joined) != squash(translation.text):
            raise ReviewError(f"{where}: translation {ti + 1} parts do not add up to {translation.text!r}")
        notes = sorted(n for p in parts for n in p["translations"][ti]["notes"])
        if sorted(set(notes)) != sorted(set(translation.notes)):
            raise ReviewError(f"{where}: translation {ti + 1} notes differ: {notes} vs {translation.notes}")
    if any(len(p["alternates"]) != len(state.alternates) for p in parts):
        raise ReviewError(f"{where}: alternates not split")
    for ai, (alternate, _) in enumerate(state.alternates):
        # an empty part means "the same as this part's sentence"
        joined = " ".join(p["alternates"][ai] or p["sentence"] for p in parts)
        if joined != " ".join(alternate.split()):
            raise ReviewError(f"{where}: alternate {ai + 1} parts do not add up to {alternate!r}")
    position = order.index(state.sid)
    new_ids = []
    for p in parts:
        new = copy.deepcopy(state)
        a, b = p["words_from"], p["words_to"]
        new.sid = p["id"]
        new.sentence = p["sentence"]
        new.form_notes = list(p["notes"])
        new.alternates = [(text, state.alternates[i][1]) for i, text in enumerate(p["alternates"]) if text]
        seen, translations = set(), []
        for t in p["translations"]:
            if not t["text"] or t["text"] in seen:
                continue  # an alt reading identical to the main one in this sentence
            seen.add(t["text"])
            translations.append(Translation(t["text"], t["lang"], list(t["notes"])))
        new.translations = translations
        new.words, new.glosses = state.words[a:b], state.glosses[a:b]
        new.original_words = state.original_words[a:b] if not state.rebuild else []
        new.w_notes = {k - a: v for k, v in state.w_notes.items() if a <= k < b}
        new.w_forms = {k - a: v for k, v in state.w_forms.items() if a <= k < b}
        new.renumber = not state.rebuild
        states[new.sid] = new
        new_ids.append(new.sid)
    del states[state.sid]
    order[position:position + 1] = new_ids


def word_objects(state: SentenceState) -> tuple[Word, ...]:
    out = []
    for word, gloss in zip(state.words, state.glosses, strict=True):
        if gloss == UNCLEAR_TEXT:
            single = not re.search(r"[-=~<>]", word)
            morphemes = (Morpheme(word, UNCLEAR_TEXT),) if single else ()
        elif gloss:
            morphemes = aligned_morphemes(word, gloss)
        else:
            morphemes = ()
        out.append(Word(form=word, segmented=word, gloss=gloss, morphemes=morphemes))
    return tuple(out)


def set_unclear_translation(element: ET.Element) -> None:
    for transl in element.iter("TRANSL"):
        if transl.text == UNCLEAR_TEXT:
            transl.text = None
            ET.SubElement(transl, "UNCLEAR")


def add_notes(element: ET.Element, notes: list[str]) -> None:
    existing = [element.get("notes")] if element.get("notes") else []
    combined = existing + [note for note in notes if note not in existing]
    if combined:
        element.set("notes", NOTE_JOIN.join(combined))


def write_sentence(state: SentenceState) -> ET.Element:
    attrs = {"id": state.sid}
    if state.source:
        attrs["source"] = state.source
    sentence = ET.Element("S", attrs)
    form = ET.SubElement(sentence, "FORM", {"kindOf": "original"})
    add_notes(form, state.form_notes)
    build_xml.set_mixed_content(
        form, state.sentence.replace(UNCLEAR_TEXT, build_xml.UNCLEAR_MARKER)
    )
    for text, notes in state.alternates:
        alternate = ET.SubElement(sentence, "FORM", {"kindOf": "original", "ver": "alt"})
        if notes:
            alternate.set("notes", notes)
        build_xml.set_mixed_content(
            alternate, text.replace(UNCLEAR_TEXT, build_xml.UNCLEAR_MARKER)
        )
    seen_languages: set[str] = set()
    for translation in state.translations:
        attrs = {XML_LANG: translation.lang}
        if translation.lang in seen_languages:
            attrs["ver"] = "alt"
        seen_languages.add(translation.lang)
        if translation.notes:
            attrs["notes"] = NOTE_JOIN.join(translation.notes)
        ET.SubElement(sentence, "TRANSL", attrs).text = translation.text
    if state.rebuild:
        record = type("Record", (), {})()
        record.stable_id = state.sid
        record.words = word_objects(state)
        record.gloss_language = state.gloss_lang
        build_xml.add_interlinear_tiers(sentence, record)
        set_unclear_translation(sentence)
    else:
        for index, word in enumerate(state.original_words, start=1):
            word = copy.deepcopy(word)
            if state.renumber:
                word_id = f"{state.sid}w{index:03d}"
                word.set("id", word_id)
                for m_index, morpheme in enumerate(word.findall("M"), start=1):
                    morpheme.set("id", f"{word_id}m{m_index:02d}")
            sentence.append(word)
    for position, text in state.w_forms.items():
        sentence.findall("W")[position].find("FORM[@kindOf='original']").text = text
    for position, notes in state.w_notes.items():
        word = sentence.findall("W")[position]
        add_notes(word.find("FORM[@kindOf='original']"), notes)
    return sentence


def serialize(root: ET.Element, path: Path) -> None:
    tree = ET.ElementTree(root)
    # A pretty-printer (lxml, in the shared tools) indents inside an element that
    # holds <UNCLEAR/>; whitespace-only text there is layout, not content.
    for element in root.iter():
        if element.find("UNCLEAR") is None:
            continue
        if element.text is not None and not element.text.strip():
            element.text = None
        for child in element:
            if child.tail is not None and not child.tail.strip():
                child.tail = None
    mixed = [
        (element, element.text, [(child, child.tail) for child in element])
        for element in root.iter()
        if element.find("UNCLEAR") is not None
    ]
    ET.indent(tree, space="    ")
    for element, text, tails in mixed:
        element.text = text
        for child, tail in tails:
            child.tail = tail
    tree.write(path, encoding="utf-8", xml_declaration=True)


def adjudication_rows(stage_actions: set[str]) -> list[dict[str, str]]:
    rows = load_tsv(ADJUDICATION)
    known = REVIEW_ACTIONS
    for number, row in enumerate(rows, start=2):
        if row["action"] not in known:
            raise ReviewError(f"adjudication line {number}: unknown action {row['action']!r}")
        if not row["reason"].strip():
            raise ReviewError(f"adjudication line {number}: no reason")
    return [row for row in rows if row["action"] in stage_actions]


L2_LANGUAGES = {"日語": "Japanese", "華語": "Mandarin", "賽夏語": "Saisiyat", "英語": "English"}
L2_TAG = re.compile(r"(.+?)\[?(" + "|".join(L2_LANGUAGES) + r")\]?")


def loanword_rule(states: dict[str, SentenceState]) -> int:
    """Card tp-l2, as a rule: <L2…L2> on the word and the language tag on its
    gloss are dropped, and the W gets "loanword (<language>)"."""
    count = 0
    for state in states.values():
        for position, (word, gloss) in enumerate(zip(state.words, state.glosses)):
            markup = re.fullmatch(r"<L2(.+?)L2>(.*)", word)
            tag = L2_TAG.fullmatch(gloss)
            if not markup and not tag:
                continue
            if not tag:
                raise ReviewError(f"{state.sid}: word {position + 1} {word!r} is marked L2 but its gloss "
                                  f"{gloss!r} names no language")
            if markup:
                state.words[position] = markup.group(1) + markup.group(2)
            state.glosses[position] = tag.group(1)
            state.w_notes.setdefault(position, []).append(f"loanword ({L2_LANGUAGES[tag.group(2)]})")
            state.rebuild = True
            count += 1
    return count


def unclear_gloss_rule(states: dict[str, SentenceState]) -> int:
    """Cards tg-xx and round 13 (POL-061), as a rule: a gloss that is only the
    source's X or ? marks becomes <UNCLEAR/>."""
    count = 0
    for state in states.values():
        for position, gloss in enumerate(state.glosses):
            if re.fullmatch(r"X+|\?+", gloss.strip()):
                state.glosses[position] = UNCLEAR_TEXT
                state.rebuild = True
                count += 1
    return count


def plain_words(text: str) -> list[str]:
    """The words of a sentence for a word tier without glosses (batch_rules' tokenizer)."""
    return [core for token in batch_rules.sentence_tokens(text.replace(UNCLEAR_TEXT, " "))
            for core in [batch_rules.split_edges(token)[1]] if core]


def uncertainty_rule(states: dict[str, SentenceState]) -> int:
    """Card tp-uncertain and round 9, as a rule: a line the parser marked
    [UNCERTAIN] gets a word tier without glosses and "uncertain" on each marked word."""
    count = 0
    for row in load_csv(LEDGER_REPORT):
        if "[UNCERTAIN]" not in row["form"] or row["id"] not in states:
            continue
        state = states[row["id"]]
        marked: list[bool] = []
        for token in batch_rules.sentence_tokens(row["form"].replace("[UNCLEAR]", " ")):
            if token == "[UNCERTAIN]":
                marked[-1] = True
                continue
            if batch_rules.split_edges(token.replace("[UNCERTAIN]", ""))[1]:
                marked.append("[UNCERTAIN]" in token)
        words = plain_words(state.sentence)
        if state.words or len(words) != len(marked):
            raise ReviewError(f"{state.sid}: cannot build the uncertainty word tier "
                              f"(has {len(state.words)} W; {len(words)} words vs {len(marked)} in the ledger)")
        state.words, state.glosses = words, [""] * len(words)
        state.plain_tier = state.rebuild = True
        for position, flag in enumerate(marked):
            if flag:
                state.w_notes.setdefault(position, []).append("uncertain")
                count += 1
    return count


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def apply_review_to_root(root: ET.Element) -> dict[str, int]:
    """Stage "review" on an in-memory TEXT element; returns counts."""
    sentences = root.findall("S")
    states = {s.get("id"): read_state(s) for s in sentences}
    baseline = copy.deepcopy(states)
    order = [s.get("id") for s in sentences]
    all_rows = adjudication_rows(REVIEW_ACTIONS)
    corrections = [row for row in all_rows if row["action"] == "correct"]
    if all_rows[:len(corrections)] != corrections:
        raise ReviewError("the student's `correct` rows must all come before the rulings")
    apply_corrections(states, [{"record": r["record"], "field": r["field"], "was": r["expected"],
                                "now": r["value"]} for r in corrections])
    loanwords = loanword_rule(states)
    unclear_glosses = unclear_gloss_rule(states)
    rows = all_rows[len(corrections):]
    drift = []
    for row in rows:
        expected = expected_input(states, row)
        if RECORD_EXPECTED:
            row["expected"] = expected
        elif row.get("expected", "") != expected:
            drift.append(f"{row['record']} {row['action']} {row['field']}: expected {row.get('expected')!r}, "
                         f"found {expected!r}")
            continue
        apply_row(states, order, baseline, row)
    if drift:
        raise ReviewError(f"{len(drift)} adjudication rows refused (input changed):\n  " + "\n  ".join(drift[:20]))
    uncertain = uncertainty_rule(states)
    batch = batch_rules.apply(states, order, split_record)
    if RECORD_EXPECTED:
        write_adjudication(corrections + rows)
    for sentence in sentences:
        root.remove(sentence)
    for sid in order:
        root.append(write_sentence(states[sid]))
    return {
        "corrections": len(corrections),
        "adjudications": len(rows),
        "loanwords": loanwords,
        "unclear_glosses": unclear_glosses,
        "uncertain": uncertain,
        "sentences": len(order),
        **batch,
    }


RECORD_EXPECTED = False
ADJUDICATION_COLUMNS = ["record", "field", "action", "value", "expected", "reason"]


def write_adjudication(rows: list[dict[str, str]]) -> None:
    with ADJUDICATION.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, ADJUDICATION_COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows({key: row.get(key, "") for key in ADJUDICATION_COLUMNS} for row in rows)


def main() -> None:
    global RECORD_EXPECTED
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--xml", type=Path, default=XML_PATH)
    parser.add_argument("--record-expected", action="store_true",
                        help="maintenance: (re)write the `expected` column from this build")
    args = parser.parse_args()
    RECORD_EXPECTED = args.record_expected
    tree = ET.parse(args.xml)
    root = tree.getroot()
    try:
        counts = apply_review_to_root(root)
    except ReviewError as error:
        raise SystemExit(f"apply_review: {error}")
    serialize(root, args.xml)
    print(
        f"apply_review: applied {counts['corrections']} student corrections and "
        f"{counts['adjudications']} ruling rows; rules: {counts['loanwords']} loanwords, "
        f"{counts['unclear_glosses']} XX/?? glosses as <UNCLEAR/>, "
        f"{counts['uncertain']} uncertain words, {counts['capitalised']} sentence starts "
        f"capitalised, {counts['punctuation']} word punctuation marks copied, {counts['split']} S split; "
        f"{counts['sentences']} S"
    )


if __name__ == "__main__":
    main()
