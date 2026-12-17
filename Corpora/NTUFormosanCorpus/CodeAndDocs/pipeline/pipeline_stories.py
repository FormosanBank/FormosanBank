#!/usr/bin/env python3
"""pipeline_stories — the NTU *Stories* pipeline (standalone).

The story sources share the sentence sources' JSON shape ({"glosses", "meta"},
two glosses per row), so the sentence pipeline's steps are reused wholesale.
Two things are specific to stories and are handled here first:

  C  Stories are published one XML file per story text (187 files matching the
     187 source JSONs), not one per language as Grammar and Sentences are. The
     TEXT id is the story name, so each text keeps its own identity, metadata
     and audio.

  A  A record is an intonation unit, and a sentence spans several of them
     (mean 2.86, max 20), closed by "s_end": true. The records of a group are
     merged into ONE S, as main does -- 11,625 S for 33,209 records. An S is
     then a sentence rather than a fragment, and the free translation, recorded
     once on the closing record, belongs to exactly one S.

     Audio survives this: main gives each grouped S a single contiguous span
     covering the sentence, and the schema allows AUDIO under W if the per-unit
     timings are ever wanted at that level.

    python pipeline_stories.py --json <story dir> --out <dir> [--steps ...]
"""
from __future__ import annotations

import argparse
import json
import os
import html
import csv
import re
import unicodedata
import shutil
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
_REPO_ROOT = Path(__file__).resolve().parents[4]   # <bank>/Corpora/<C>/CodeAndDocs/pipeline/
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
from pipeline_grammar import (SPLIT, XML_LANG, add_transl as _add_transl,  # noqa: E402
                       step1_brackets, step7_align_separator, drop_starred_alternatives, drop_starred_readings, free_entries, unwrap_translation,
                   load_free_repairs,
                   conform_sentence,
                       build_attestation, load_malformed_translations,
                       unglossed_optional, prune_unsupported, _OPTIONAL,
                       load_record_repairs, apply_record_repairs,
                       load_cell_restorations, apply_cell_restorations, step1_realign_sentence, normalize_gloss_cell)
from QC.cleaning.clean_xml import swap_punctuation  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
# The gloss/word test helpers live in qa/, which is their single home;
# the builders reuse them rather than carrying a second copy.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qa"))
from utils import (code_switch_gloss, expand_infixes, realign_infix_glosses, linearize_pseudo_infixes, l2_letter, strip_l2m,  # noqa: E402
                   strip_prosodic_markers, resolve_ungrammatical_parens)
from gloss_shift import apply_to_records as apply_shift_repairs  # noqa: E402
from gloss_shift import load_table as load_shift_repairs  # noqa: E402
from gloss_shift import EVENT_CLOSE, EVENT_OPEN  # noqa: E402
import gloss_shift as gs  # noqa: E402
import pol028  # noqa: E402

STEPS = {
    0: "rebuild the sentence form from the gloss forms",
    1: "put the gloss columns in the right language slots",
    2: "split a record that holds several sentences",
    3: "expand infix notation into its own morphemes",
    4: "drop sentences the source marks ungrammatical",
    5: "strip transcription markup from forms",
    7: "resolve POL-017 grammaticality parentheses (both tiers, before the form is rebuilt)",
    8: "canonicalize punctuation (POL-010/011/013) via clean_xml",
    9: "convert a gloss separator when it makes the morpheme counts match",
   10: "repair truncated free translations (MALFORMED_TRANSLATIONS)",
   11: "split an unglossed WHOLE-WORD optional parenthetical into a second sentence",
   12: "withdraw a word or morpheme analysis the tiers do not support",
   13: "give an unsegmented word a single mirror morpheme (POL-023)",
   14: "record word-internal optional material as an alternate form",
   15: "drop rows that are transcription apparatus, not words",
   18: "reassign glosses stranded on a form-less morpheme, then drop the shell",
   19: "write x/xx/XX/XXX/XXXX glosses as X; fully capitalize a mis-cased label (rulings 2026-10-14)",
}

# The six agreed classes of gloss row that carry no word. A "_" is the sources'
# placeholder for an absent gloss and counts as empty throughout. A seventh
# class -- CJK in the form column -- is deliberately NOT dropped: in the stories
# most of it is genuine Mandarin code-switching, where the Chinese IS the word.
_SPEAKER = re.compile(r"^\s*[A-Z]\s*[:.：]*\s*$")
# Several speakers at once, 'Y,M:', 'W,G,S:' (24 rows, all in the Tsou
# conversations). Ruling 2026-10-18: "Any number of single capital letters
# followed by a colon, ignore intervening commas => speaker label." They are NOT
# dropped here: dropping a row renumbers the words after it, and published ids
# are never renumbered (POL-037). drop_speaker_label_words.py removes the W
# after ids are assigned, using multi_speaker_labels on the raw cells.
_MULTI_SPEAKER = re.compile(r"^\s*[A-Z](?:\s*,\s*[A-Z])+\s*[:：]\s*$")
_LABEL_ECHO = re.compile(r"^\s*([A-Z])\s*[:.…]*\s*(?:\([^)]*\))?\s*[.…]*\s*$")
_PUNCT_ONLY = re.compile(r"^[^\w’'ʉ]+$")
_PAUSE = re.compile(r"^\s*[（(]?\d+(?:\.\d+)?[）)]?\s*$|^\.{2,}$|^=+$")
_NONVERBAL = re.compile(r"^\s*[（(]\s*[A-Z]{2,}\s*[）)]\s*$")


def multi_speaker_labels(rows: list) -> set:
    """The multi-speaker labels among raw rows, as step 5 leaves them ('Y,M:' -> 'Y,M')."""
    return {re.sub(r"[\s:：]", "", str(r[0])) for r in rows if r and _MULTI_SPEAKER.match(str(r[0]))}


def apparatus_class(row: list):
    """Which of the six apparatus classes this row is, or None if it is a word."""
    form = str(row[0]).strip()
    glosses = [str(c).strip() for c in row[1:]]
    blank = all(g in ("", "_") for g in glosses)
    if _SPEAKER.match(form):
        if blank:
            return "1 speaker label, no gloss"
        if any(_LABEL_ECHO.match(g) for g in glosses if g):
            return "2 speaker label glossed as a label"
    if _PUNCT_ONLY.match(form):
        if blank:
            return "3 punctuation, no gloss"
        if all(_PUNCT_ONLY.match(g) for g in glosses if g and g != "_"):
            return "4 punctuation glossed as punctuation"
    if _PAUSE.match(form) and blank:
        return "5 pause marker, no gloss"
    if _NONVERBAL.match(form):
        return "6 non-verbal annotation"
    return None


# A numbered overlap marker's index standing alone on a row: '[1', '1],\\',
# '2].\\' (the Kavalan conversations number overlaps so the two speakers'
# halves pair up). remove_annotation_codes cleans the index off a word, but a
# row with nothing else would publish as the word '1,' or '2.'.
_OVERLAP_INDEX_ROW = re.compile(r"^\s*(\[\d+|\d+\])[.,!?;:\\/_\s]*$")


def drop_overlap_indices(rows: list, stats: dict) -> list:
    """Drop a row that holds only an overlap index and its bracket (and no
    gloss). Punctuation after the bracket ends the utterance before it, so it
    goes onto the preceding word ('maiseng' + '2].' -> 'maiseng.'; maintainer,
    2026-10-14: "isn't that exactly where the period should go? Isn't "ala"
    starting a new utterance?"), ahead of any source markup that word ends with."""
    out = []
    for r in rows:
        m = _OVERLAP_INDEX_ROW.match(str(r[0]))
        if m and all(str(c).strip() in ("", "_") for c in r[1:]):
            stats["15 dropped: 8 overlap index alone on a row"] = stats.get(
                "15 dropped: 8 overlap index alone on a row", 0) + 1
            punct = re.sub(r"[\\/_\s]", "", str(r[0])[m.end(1):])
            prev = next((p for p in reversed(out) if gs.is_word(str(p[0]))), None)
            if punct and prev is not None:
                form = str(prev[0])
                core = form.rstrip("\\/_ ")
                if not core.endswith(tuple(".,!?;:")):
                    prev[0] = core + punct + form[len(core):]
                    stats["15   overlap punctuation moved onto the word before"] = stats.get(
                        "15   overlap punctuation moved onto the word before", 0) + 1
            continue
        out.append(r)
    return out


def drop_split_events(rows: list, stats: dict, tokens: bool = False) -> list:
    """Drop a non-verbal event NTU wrote across two rows, both halves at once.

    '((CLEARS' + 'THROAT))', '(PHONE' + 'RINGS)._': read row by row, step 5
    keeps the opening half as a word (published '(PHONE', '((CLEAR') while
    the closing half goes as punctuation. The pair is one transcription mark
    (maintainer, 2026-09-30: "treat both halves as a mark"), so both rows go,
    with any gloss on them ('(CLEAR' XX | XX); punctuation after the closing
    bracket stays as a row of its own. All 9 such openers in NTU's gloss rows
    are followed by their closer, and no closer stands alone.

    With *tokens*, the same for a transcript line's tokens: NTU writes the
    event there too ('(WHITE' 'NOISE).', 3 lines), and a sentence whose
    transcript kept the half its words dropped would lose its word tier.
    """
    form = (lambda r: str(r)) if tokens else (lambda r: str(r[0]))
    out, k = [], 0
    while k < len(rows):
        m = (k + 1 < len(rows) and EVENT_OPEN.match(form(rows[k]))
             and EVENT_CLOSE.match(form(rows[k + 1])))
        if not m:
            out.append(rows[k])
            k += 1
            continue
        key = "15 dropped: 7 non-verbal event split across two " + ("transcript tokens" if tokens else "rows")
        stats[key] = stats.get(key, 0) + 1
        punct = m.group(1).strip()
        if punct:
            out.append(punct if tokens else [punct] + [""] * (len(rows[k + 1]) - 1))
        k += 2
    return out

# Optional material written INSIDE a word: 'ka(z)', '(s)aiv=ik', 'kangavas(=an)',
# '(na=)ma-hansiap'. Distinguished from a free-standing optional word by having
# other characters outside the parentheses.
_INLINE_OPTIONAL = re.compile(r"\(([^()*]*)\)")


def has_inline_optional(form: str) -> bool:
    text = (form or "").strip()
    # A whole optional word may carry the sentence's punctuation after its
    # parenthesis ('(ngi-palay).'); it is still a whole word (POL-026), not
    # optional material inside one (POL-026; Ryan S_19, item D2 on the 2026-10-16 follow-ups
    # page, listed there as a fix under existing policy, not a separate ruling).
    return bool(_INLINE_OPTIONAL.search(text)) and not re.fullmatch(
        r"\([^()]*\)\W*", text)


def inline_readings(form: str) -> tuple:
    """(without the optional material, with it) -- both parenthesis-free."""
    return (_INLINE_OPTIONAL.sub("", form).strip(),
            _INLINE_OPTIONAL.sub(r"\1", form).strip())


def spans_slash_alternation(form: str) -> bool:
    """True when the form encodes a real multi-way slash alternation.

    Optional material inside such a form belongs to ONE of the readings, and
    which reading survives is not decided until resolve_slash_alternatives
    runs, long after this builder. The source writes
    ``ngu-/mu-(a-)drusa``: the ``(a-)`` sits inside the second reading, and
    that reading is the one later discarded as a competing lexeme (POL-027).
    Recording a word-level variant here therefore asserts an alternation the
    word does not have -- the variant collapses onto its base, becoming a
    variant of nothing (POL-028) -- and it keeps the slash, which V121 (HARD)
    forbids in a W/M FORM.

    A trailing or empty slash (``hinolaong(-an),/``) is not an alternation:
    there is one real reading, so the optional material is unambiguous and
    step 14 applies as usual.
    """
    return len([p for p in (form or "").split("/") if p.strip()]) > 1


SUFFIXES = "abcdefghijklmnopqrstuvwxyz"


# A speaker label opening a turn ('T:', 'D:...', 'P:..') and a bare intonation
# unit number, which marks where the next turn begins.
_TURN_LABEL = re.compile(r"^\s*[A-Z]\s*[:：]")
_IU_NUMBER = re.compile(r"^\s*\d+\s*$")


def split_groups(rows: list, ori: list) -> tuple:
    """Split gloss rows and ori tokens into per-sentence groups.

    A record can hold more than one sentence; the source separates them with a
    bare '/' -- a ["/", "", ""] gloss row, and a "/" ori token. main gives the
    resulting sentences 'a'/'b'/'c' suffixes on the record id.
    """
    gloss_groups, current = [], []
    for row in rows:
        form = str(row[0])
        if form == "/" and not any(str(c).strip() for c in row[1:]):
            if current:
                gloss_groups.append(current)
            current = []
            continue
        # A second speaker label starts a second turn: the record holds two
        # sentences by two speakers. The bare IU number that precedes it is the
        # boundary marker, not a word, so it is dropped with the split. Without
        # this the later turn is silently lost -- sdqCon-dialog2 rec 187's
        # answer ('m-uda icin ...') appeared nowhere in the built corpus.
        if _TURN_LABEL.match(form) and current:
            while current and _IU_NUMBER.match(str(current[-1][0])):
                current.pop()
            if current:
                gloss_groups.append(current)
            current = []
        current.append(row)
    if current:
        gloss_groups.append(current)

    ori_groups, current_ori = [], []
    for token in ori:
        if str(token) == "/":
            ori_groups.append(current_ori)
            current_ori = []
        else:
            current_ori.append(token)
    ori_groups.append(current_ori)
    return gloss_groups, ori_groups

HAN = re.compile(r"[㐀-䶿一-鿿豈-﫿]")
WORDY = re.compile(r"[^\W\d_]")
# Characters XML forbids outright. Seven backspaces (0x08) occur in Sakizaya
# story glosses ('\x08PREP', '去\x08外面'); left in, they make the file
# unparseable, so they are removed wherever text is emitted rather than in an
# optional step.
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def clean_text(text):
    return _CONTROL.sub("", text) if isinstance(text, str) else text


def add_transl(parent, lang, text):
    """Wrap pipeline_grammar's add_transl so no XML-illegal control character escapes."""
    return _add_transl(parent, lang, clean_text(text))


def gloss_rows(body: dict) -> list:
    return [r for r in (body.get("gloss") or []) if isinstance(r, list) and r]


# Two prosodic markers main's strip_prosodic_markers does not remove:
#   '=='/'==='  vowel lengthening. borrow_segmentation.py: "the NTU
#               transcriptions use ==/=== as a prosodic-lengthening marker,
#               which the parsers strip". Left in, the splitter reads it as two
#               clitic boundaries -- 6,660 of 6,822 test-6 failures.
#   trailing '/' the intonation-unit terminal, pairing with '\' which IS
#               stripped. 1,633 of 1,634 story cases are the last row of a
#               record, following sentence punctuation ('ru,/', 'ha?/').
_LENGTHENING = re.compile(r"={2,}")
_IU_TERMINAL = re.compile(r"/+\s*$")
_IU_LEADING = re.compile(r"^\s*/+")
# A run of two or more dots is a pause marker, not punctuation: strip_prosodic_
# markers removes the single-character ellipsis U+2026 and the "--" break, but
# never the ASCII run. Left in place it survives in the sentence FORM (which the
# word tier never carries), so the word tier cannot account for the sentence --
# 890 of the 925 stories test-3 failures. A single "." is real punctuation.
_PAUSE_DOTS = re.compile(r"\.{2,}")


_BRACKET_NOTE = re.compile(r"\[[^\]]*\]")
# A transcriber's note: Han characters (no Latin letters) in parentheses.
_SOURCE_NOTE = re.compile(r"[（(][^()（）A-Za-z]*[\u3400-\u9fff][^()（）A-Za-z]*[)）][.,]?")
# The one bracketed note a gloss keeps: the code-switch label, spelled out
# (rulings 2026-10-15: "Let's rewrite them as [Mandarin] and [Japanese]";
# Saisiyat's Hakka labels "spell out as [Hakka]"; gloss_cell_decisions.tsv does
# the respelling). It stands at either end of the gloss ('[Mandarin]matter',
# 'anyway[Japanese]'). clean_xml then writes the brackets as parentheses.
_LANGUAGE_LABEL_HEAD = re.compile(r"^(?:\[(?:Mandarin|Japanese|Hakka)\])+")
_LANGUAGE_LABEL_TAIL = re.compile(r"(?:\[(?:Mandarin|Japanese|Hakka)\])+$")


# A one-letter bracket marker ('<A' ... 'A>', '<F' ... 'F>', '<M' ... 'M>')
# brackets a stretch of speech in NTU's transcription. It is apparatus, like
# '<L2J' (ruling 2026-09-29): removed from the text, letter included, so a
# marker-only row is dropped and the sentence form never shows a stray 'A'.
# Markers can be stacked ('<X<A') or glued to a word ("'nay==(0.6)A>X>"). The
# lookarounds keep '<L2J...L2J>' tags and infixes like 's<en>aqay' intact.
_BRACKET_MARKER = re.compile(r"<[A-Z]\d?(?![A-Za-z0-9])|(?<![A-Za-z0-9<])[A-Z]\d?>")


def step5_strip_markup(text: str, gloss: bool = False) -> tuple:
    """Return (cleaned text, whether a code-switch tag was removed).

    Entities are decoded FIRST. strip_prosodic_markers treats '&' and ';' as
    single-character annotation markers, so '&lt;RED&gt;swim' fed to it straight
    comes out as the literal text 'ltREDgtswim' -- 554 of the 558 entity-bearing
    glosses in Sentences were damaged this way.

    In a gloss, a bracketed annotation is dropped whole. The same marker class
    strips '[' and ']' but leaves their contents, turning '[TVH1][u2]talk' into
    'TVH1u2talk'. A form keeps its brackets' contents, because there they are
    constituent bracketing that other steps resolve.
    """
    text = html.unescape(text or "")
    head = tail = ""
    if gloss:
        # A language label is set aside, or the two passes below would remove it.
        head = "".join(_LANGUAGE_LABEL_HEAD.findall(text))
        tail = "".join(_LANGUAGE_LABEL_TAIL.findall(text[len(head):]))
        text = text[len(head):len(text) - len(tail)]
        text = _BRACKET_NOTE.sub("", text)
    else:
        # '<日' ... '日>' is how two Saisiyat records mark a Japanese word (日 =
        # Japanese; kathethel_parain glosses the same span '<JapwaJap>'). It is
        # read as NTU's own tag, so the marker leaves the form and the word is a
        # Japanese code-switch (review page round 9, card nichi: approve).
        text = text.replace("<日", "<L2J").replace("日>", "L2J>")
        text = _BRACKET_MARKER.sub("", text)
    clean, is_code_switch = strip_l2m(strip_prosodic_markers(text))
    # Lengthening first: in 'putu<vaka>va^kaan/==' the IU terminal is only
    # trailing once the '==' is gone (otherwise the '/' survived into the
    # morpheme the infix expansion builds -- V121, kkvNr_millet_Muu S_138).
    clean = _LENGTHENING.sub("", clean)
    # Strip the IU terminal only when it sits against a word, at either end. A
    # form that is nothing but "/" is the sentence-split separator step 2 keys
    # on, and step 5 runs first -- removing it silently disabled splitting.
    if clean.strip().strip("/"):
        clean = _IU_TERMINAL.sub("", clean)
        clean = _IU_LEADING.sub("", clean)
    clean = _PAUSE_DOTS.sub("", clean)
    clean = drop_starred_alternatives(clean)
    return head + clean.strip() + tail, is_code_switch


# Only the MARKERS come off, never the material between them: an infix is
# part of the surface form, so 'h<in>ud-an' is 'hinudan', not 'hudan'.
_SEG_MARKERS = re.compile(r"[-=<>]")


def step0_form_from_gloss(rows: list) -> str:
    """Join the gloss forms into a sentence form, as main does when ori is empty.

    Segmentation markers come OFF. The sentence form is the running text; the
    analysis lives on W and M. Joining the word forms verbatim carried '-', '='
    and '<in>' up into the sentence, which the published corpus never does --
    894 sentences differed from main for this reason alone.
    """
    joined = " ".join(str(r[0]).strip() for r in rows if str(r[0]).strip())
    text = " ".join(_SEG_MARKERS.sub("", joined).split())
    # The word forms carry no sentence-final punctuation, so a rebuilt sentence
    # ends bare. The published corpus closes it; matching that keeps the two
    # builds comparable (894 sentences differed by this alone). Only ever added
    # to a REBUILT form -- a form taken from the source's own ori is left exactly
    # as the source wrote it.
    if text and text[-1] not in ".!?。！？,，":
        text += "."
    return text





def language_for(path) -> str:
    """Language of a source JSON file: the '<Language>_<Dialect>' directory."""
    return path.parent.name.split("_")[0]


_OTHER_NAMES = {}


def other_dialect_names(registry, language, official) -> set:
    """Other names of one registered dialect, for matching a source directory.

    Read from the dialect's `other_names` in docs/site/dialect_sources.yaml, in
    the same checkout as the registry. Empty when the file or the dialect is
    absent.
    """
    path = Path(registry).parent / "docs" / "site" / "dialect_sources.yaml"
    if path not in _OTHER_NAMES:
        import yaml
        table = {}
        if path.exists():
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            for entry in data.get("languages") or []:
                for dialect in entry.get("dialects") or []:
                    table[(entry.get("language"), dialect.get("name"))] = {
                        item["name"] for item in dialect.get("other_names") or []}
        _OTHER_NAMES[path] = table
    return _OTHER_NAMES[path].get((language, official), set())


def dialect_for(path) -> str:
    """Canonical dialect for a source JSON file, via dialects.csv.

    Source directories are '<Language>_<Dialect>' and the source's own dialect
    name is not always the registry's: 'Tgdaya' is registered as 'Tegudaya',
    'Isbukun' as 'Junqun', 'Mayrinax' as 'Wenshui'. Match on the Official name
    or any other name recorded for the dialect (other_dialect_names) and return
    the Official form. A name neither file knows becomes 'unknown' -- V036
    sanctions that, and guessing a mapping would be inventing data.
    """
    import csv
    raw = path.parent.name.split("_", 1)
    if len(raw) < 2 or not raw[1]:
        return "unknown"
    language, name = raw[0], raw[1]
    # FB_DIALECTS lets a build read a registry that is not yet merged --
    # the same escape hatch CTABLES gives the conversion tables.
    registry = Path(os.environ.get("FB_DIALECTS")
                    or Path(__file__).resolve().parents[4] / "dialects.csv")
    if not registry.exists():
        return "unknown"
    with open(registry, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["Language"] != language:
                continue
            official = (row.get("Official") or "").strip()
            if not official:
                # A single-variety language: the registry row exists with no
                # Official column, and the dialect label is the language name
                # (which is how the published corpus labels Kanakanavu and
                # Sakizaya).
                return language
            if name == official or name in other_dialect_names(registry, language, official):
                return official
    return "unknown"


def language_code(name: str) -> str:
    """ISO 639-3 code for a language directory name, via the canonical map.

    languages.csv is the single source of truth (POL-039); every consumer goes
    through QC.corpus_counts.load_language_codes. The pipelines used to hardcode
    "ami" on every TEXT regardless of language, which mislabelled every
    non-Amis file in the build.
    """
    from QC.corpus_counts import load_language_codes
    for code, label in load_language_codes().items():
        if str(label).lower() == (name or "").lower():
            return code
    return "und"


FREE_REPAIRS = load_free_repairs()


def load_note_sentences(path=None) -> dict:
    """Story stem -> its rows of note_sentences.tsv, in file order."""
    p = Path(path) if path else Path(__file__).with_name("note_sentences.tsv")
    if not p.exists():
        return {}
    lines = [l for l in p.read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")]
    out: dict = {}
    for row in csv.DictReader(lines, delimiter="\t"):
        out.setdefault(row["story"], []).append(row)
    return out


NOTE_SENTENCES = load_note_sentences()


def append_note_sentences(root, text_id: str, stats: dict) -> None:
    """Example sentences NTU wrote in a sentence's notes, as sentences of their own at
    the end of the story (maintainer, review page round 13: "Add to the end of the file
    new sentence blocks ..."). The text drops the segmentation marks, as every sentence
    text does; NTU's segmented form is kept in the FORM's notes."""
    for row in NOTE_SENTENCES.get(text_id, []):
        s = ET.SubElement(root, "S")
        s.set("id", f"{text_id}_S_{row['from_sentence']}-note{row['seq']}")
        form = ET.SubElement(s, "FORM")
        form.set("kindOf", "original")
        text = " ".join(_SEG_MARKERS.sub("", row["form"]).split())
        form.text = clean_text(text)
        note = f"An example from NTU's notes on S_{row['from_sentence']}, not part of the recording."
        if text != row["form"]:
            note += f" NTU's segmented form: {row['form']}"
        form.set("notes", note)
        for lang in ("zho", "eng"):
            if row[lang].strip():
                add_transl(s, lang, row[lang])
        for lang in ("zho", "eng"):
            if (row.get(f"{lang}_alt") or "").strip():
                add_transl(s, lang, row[f"{lang}_alt"]).set("ver", "alt")
        stats["0 example sentences from NTU's notes appended"] = stats.get(
            "0 example sentences from NTU's notes appended", 0) + 1

def build(records: list, text_id: str, steps: set, stats: dict,
          attested: dict | None = None, malformed: dict | None = None, language: str = "", dialect: str = "unknown",
          audio_shift: float | None = None) -> ET.Element:
    root = ET.Element("TEXT")
    root.set("id", text_id)
    root.set("citation", "NTU Corpus of Formosan Languages")
    root.set("BibTeX_citation", "")
    root.set("copyright", "CC BY-NC 4.0")
    root.set(XML_LANG, language_code(language))
    # V036 requires @dialect; "unknown" is the sanctioned value when the
    # source does not record one. For trv that reads as Seediq, correctly.
    root.set("dialect", dialect)

    for rec in records:
        if not (isinstance(rec, list) and len(rec) > 1 and isinstance(rec[1], dict)):
            continue
        rid, body = str(rec[0]), rec[1]
        all_rows = gloss_rows(body)
        all_ori = list(body.get("ori") or [])

        code_switch = {}          # word form -> its code-switch tag letter (None if the tag had none)
        if 7 in steps:
            # BOTH tiers, and before step 0 rebuilds the sentence form from the
            # gloss forms -- otherwise the rebuilt sentence keeps '(*sua)' while
            # the word tier drops it, and the tiers disagree. main resolves
            # gloss_group and ori_tokens together for the same reason. A token
            # that resolves to nothing is dropped, taking its gloss with it.
            resolved_rows = []
            for r in all_rows:
                cells = [resolve_ungrammatical_parens(str(c)) for c in r]
                if cells[0].strip() != str(r[0]).strip():
                    stats["7 grammaticality parens resolved"] = stats.get(
                        "7 grammaticality parens resolved", 0) + 1
                if not cells[0].strip():
                    stats["7   rows dropped (forbidden material)"] = stats.get(
                        "7   rows dropped (forbidden material)", 0) + 1
                    continue
                resolved_rows.append(cells)
            all_rows = resolved_rows
            all_ori = [t for t in (resolve_ungrammatical_parens(str(t)) for t in all_ori)
                       if t.strip()]

        if 15 in steps:
            # Before step 5, which would keep the opening half as a word.
            all_rows = drop_split_events(all_rows, stats)
            all_ori = drop_split_events(all_ori, stats, tokens=True)
            all_rows = drop_overlap_indices(all_rows, stats)

        if 5 in steps:
            before = (list(all_ori), [list(r) for r in all_rows])
            all_ori = [t for t, _ in (step5_strip_markup(str(t)) for t in all_ori) if t]
            cleaned = []
            for r in all_rows:
                form, is_cs = step5_strip_markup(str(r[0]))
                if not form.strip():
                    if (_BRACKET_MARKER.search(str(r[0]))
                            and any(str(c).strip() not in ("", "_") for c in r[1:])):
                        # Dropped with its row; a gloss NTU put on a marker is
                        # lost, so count it (none after the 2026 repairs).
                        stats["5   glossed bracket-marker rows dropped"] = stats.get(
                            "5   glossed bracket-marker rows dropped", 0) + 1
                    continue
                if is_cs:
                    code_switch[form] = l2_letter(str(r[0]))
                    stats["5   code-switched words marked"] = stats.get(
                        "5   code-switched words marked", 0) + 1
                # The glosses carry the tags too -- repair_l2_markers notes that
                # "tags inside gloss strings (TRANSL) were never stripped at
                # all" -- so they get the same treatment.
                glosses = []
                for cell in r[1:]:
                    g, g_cs = step5_strip_markup(str(cell), gloss=True)
                    if g != str(cell):
                        stats["5   gloss cells cleaned"] = stats.get(
                            "5   gloss cells cleaned", 0) + 1
                    glosses.append(g)
                cleaned.append([form] + glosses)
            all_rows = cleaned
            if (all_ori, [list(r) for r in all_rows]) != before:
                stats["5 records with markup stripped"] = stats.get(
                    "5 records with markup stripped", 0) + 1

        if 15 in steps:
            kept = []
            dropped_labels = set()
            for r in all_rows:
                cls = apparatus_class(r)
                if cls:
                    stats[f"15 dropped: {cls}"] = stats.get(f"15 dropped: {cls}", 0) + 1
                    if cls.startswith(("1 speaker label", "2 speaker label")):
                        # Remember WHICH label, so only that one is taken out of
                        # the sentence form.
                        dropped_labels.add(str(r[0]).strip().rstrip(":.：").strip())
                    continue
                kept.append(r)
            all_rows = kept
            if dropped_labels:
                # A label dropped from the word tier must go from the sentence
                # form too, or the form carries a token no W will ever account
                # for. Step 5 has already taken the colon off, so the ori token
                # is a bare capital. 556 of the 705 stories test-3 failures were
                # exactly this.
                before_ori = len(all_ori)
                all_ori = [t for t in all_ori
                           if str(t).strip().rstrip(":.：").strip() not in dropped_labels]
                if len(all_ori) != before_ori:
                    stats["15   speaker labels removed from the sentence form"] = stats.get(
                        "15   speaker labels removed from the sentence form", 0) + (
                        before_ori - len(all_ori))

        if 2 in steps:
            groups, ori_groups = split_groups(all_rows, all_ori)
            if not groups:
                # A record with no gloss rows still has a sentence and its
                # translations; it must not vanish just because it has no words.
                groups, ori_groups = [[]], [all_ori]
            if len(groups) > 1:
                stats["2 records split into several sentences"] = stats.get(
                    "2 records split into several sentences", 0) + 1
                stats["2   extra sentences emitted"] = stats.get(
                    "2   extra sentences emitted", 0) + len(groups) - 1
        else:
            groups, ori_groups = [all_rows], [all_ori]

        for gi, rows in enumerate(groups):
            suffix = SUFFIXES[gi] if len(groups) > 1 else ""
            ori = ori_groups[gi] if gi < len(ori_groups) else []
            if 4 in steps and (any(str(t).startswith("*") for t in ori)
                               or any(str(r[0]).startswith("*") for r in rows)):
                stats["4 ungrammatical sentences dropped"] = stats.get(
                    "4 ungrammatical sentences dropped", 0) + 1
                continue
            split = pol028.readings(rows, ori, body, pol028.overrides_for(language, text_id, rid)) if 14 in steps else None
            if split:
                # POL-028 (glossed optional morpheme) and POL-026 (optional
                # phrase): each reading is a sentence of its own, with its own
                # word and morpheme tiers. See pol028.py. Only the base reading
                # keeps AUDIO: the recording has that reading only.
                for sfx, r_rows, r_ori, r_free, notes, keep_audio in split:
                    emit_sentence(root, text_id, rid + suffix + sfx, dict(body, free=r_free),
                                  r_rows, r_ori, steps, stats, code_switch, attested, malformed, language=language, audio_shift=audio_shift)
                    s_new = root.findall("S")[-1]
                    if not keep_audio:
                        for a in s_new.findall("AUDIO"):
                            s_new.remove(a)
                    if notes:
                        f = s_new.find("FORM[@kindOf='original']")
                        f.set("notes", " ".join(x for x in (notes, f.get("notes")) if x))
                stats["14 records split into readings (POL-028 / POL-026)"] = stats.get(
                    "14 records split into readings (POL-028 / POL-026)", 0) + 1
                continue
            emit_sentence(root, text_id, rid + suffix, body, rows, ori, steps, stats,
                          code_switch, attested, malformed, language=language, audio_shift=audio_shift)
    append_note_sentences(root, text_id, stats)
    # POL-053: the closed attribute surface, plus V017/V085 conformance.
    conform_sentence(root, stats)
    return root


def reassign_glosses(sentence, stats: dict) -> None:
    """Recover glosses stranded on form-less M, then drop the empty shells.

    Ported from repair_empty_morphemes.py's guarded branch. A repair happens
    only when the glosses are recoverable by position: for EVERY gloss
    language, the number of non-empty glosses must equal the number of M that
    carry a form. The i-th gloss then goes to the i-th form-bearing M and the
    shells are removed.

    Where the word carries an infix, a form-M and the gloss assigned to it must
    agree on whether they are bracketed; otherwise the word is left alone,
    because there the mapping is not positional and redistributing would
    scramble it. A word that fails either guard keeps its shells for the later
    prune to judge.
    """
    def orig(el):
        node = el.find("FORM[@kindOf='original']")
        return "".join(node.itertext()) if node is not None else ""

    for w in sentence.findall("W"):
        ms = w.findall("M")
        if not ms or not any(not orig(m).strip() for m in ms):
            continue
        formed = [m for m in ms if orig(m).strip()]
        if not formed:
            continue
        tiers: dict = {}
        for m in ms:
            for t in m.findall("TRANSL"):
                text = (t.text or "").strip()
                if text and text != "_":
                    tiers.setdefault(t.get(XML_LANG), []).append(text)
        if not tiers or any(len(v) != len(formed) for v in tiers.values()):
            continue
        if "<" in orig(w):
            bad = False
            for glosses in tiers.values():
                for m, g in zip(formed, glosses):
                    if ("<" in orig(m)) != ("<" in g):
                        bad = True
            if bad:
                continue
        for lang, glosses in tiers.items():
            for i, m in enumerate(formed):
                el = next((t for t in m.findall("TRANSL")
                           if t.get(XML_LANG) == lang), None)
                if el is None:
                    el = ET.SubElement(m, "TRANSL")
                    el.set(XML_LANG, lang)
                el.text = glosses[i]
        for m in ms:
            if not orig(m).strip():
                w.remove(m)
                stats["18 stranded glosses reassigned, shell dropped"] = stats.get(
                    "18 stranded glosses reassigned, shell dropped", 0) + 1


def emit_sentence(root, text_id, sid, body, rows, ori, steps, stats,
                  code_switch=None, attested=None, malformed=None,
                  language="", audio_shift=None):
        attested = attested or {}
        malformed = malformed or {}
        s = ET.SubElement(root, "S")
        s.set("id", f"{text_id}_S_{sid}")
        form = ET.SubElement(s, "FORM")
        form.set("kindOf", "original")
        # A transcriber's note in Han characters inside parentheses ('(需再確認)',
        # "needs re-checking") is not speech: it leaves the sentence text and is
        # kept on the FORM as the source's note (review page round 9, card note:
        # "Put it in the notes attribute, ascribe to original source.").
        source_notes = [str(t).strip() for t in ori if _SOURCE_NOTE.fullmatch(str(t).strip())]
        if source_notes:
            ori = [t for t in ori if not _SOURCE_NOTE.fullmatch(str(t).strip())]
            form.set("notes", "NTU source note: " + " ".join(source_notes))
            stats["0 source notes moved from the text to notes"] = stats.get(
                "0 source notes moved from the text to notes", 0) + len(source_notes)
        if body.get("code_switch_sentence"):
            # No translation: the source gives this speech none (round 10, card mzho: "none").
            form.set("notes", ((form.get("notes") or "") + " Mandarin speech (code-switch), split from the "
                               "sentence it was transcribed in: the source's translation does not cover it").strip())
        s_form = " ".join(str(t) for t in ori)
        # The source withholds the running sentence in two ways: 'ori' absent
        # (1039 records) and 'ori' holding nothing but punctuation, typically a
        # lone '.' (2280 records). Only 1111 of 4430 carry real words, so the
        # gate gets a word-character test rather than a truthiness test.

        if 0 in steps and not WORDY.search(s_form) and rows:
            s_form = step0_form_from_gloss(rows)
            stats["0 sentence forms rebuilt from the gloss"] = stats.get(
                "0 sentence forms rebuilt from the gloss", 0) + 1
        alt_s_form = None
        if 14 in steps and any(has_inline_optional(str(r[0])) for r in rows):
            # Ruling 2026-10-16 (r2~rukai): NTU's sentence line where there is
            # one; otherwise rebuilt from the gloss forms with the segmentation
            # marks removed (see pipeline_sentences.emit_sentence).
            if WORDY.search(" ".join(str(t) for t in ori)):
                s_form = " ".join(str(t) for t in pol028.reading_ori(ori, False))
                alt_s_form = " ".join(str(t) for t in pol028.reading_ori(ori, True))
            else:
                def _reading(i):
                    return [[inline_readings(str(r[0]))[i]] + list(r[1:])
                            if has_inline_optional(str(r[0])) else r for r in rows]
                s_form = step0_form_from_gloss(_reading(0))
                alt_s_form = step0_form_from_gloss(_reading(1))
            stats["14 sentences given an alternate form"] = stats.get(
                "14 sentences given an alternate form", 0) + 1

        if 8 in steps:
            canon = swap_punctuation(s_form)
            if canon != s_form:
                stats["8 S FORMs canonicalized"] = stats.get(
                    "8 S FORMs canonicalized", 0) + 1
                s_form = canon
        form.text = clean_text(s_form)
        if alt_s_form and alt_s_form != s_form:
            alt = ET.SubElement(s, "FORM")
            alt.set("kindOf", "original")
            alt.set("ver", "alt")
            alt.text = swap_punctuation(alt_s_form) if 8 in steps else alt_s_form

        # emit_sentence sees the id with any split suffix ('12a'); the repair
        # table keys on the source record, so the suffix comes off first.
        base_rid = re.sub(r"[a-z]$", "", str(sid).removesuffix("-opt"))
        entries, free_notes = free_entries(body.get("free") or [], text_id,
                                           base_rid, FREE_REPAIRS)
        for lang, text, ver, note in entries:
            el = add_transl(s, lang, text)
            if ver:
                el.set("ver", ver)
            if note:
                el.set("notes", note)
        for note in free_notes:
            s.set("notes", ((s.get("notes") or "") + " " + note).strip())

        # AUDIO: the sentence's span within the story recording. _merge already
        # reduced the group's intonation-unit spans to [min, max], and meta.video
        # names the source recording. main writes a per-sentence clip filename
        # alongside the whole-story url, which is what its downloader slices.
        span = body.get("iu_a_span") or []
        video = (body.get("meta") or {}).get("video") if isinstance(body.get("meta"), dict) else None
        # meta.video is a JSON string field: an absent recording arrives as
        # the literal "None", not as null, and publishing it yields a url
        # ending in /None that resolves to nothing.
        if isinstance(video, str) and video.strip().lower() in ("", "none"):
            video = None
        # A zero-length span is not a clip: four intonation units in the
        # source carry start == end, and V054 HARD requires end > start.
        if (video and len(span) == 2 and all(x is not None for x in span)
                and float(span[1]) > float(span[0])):
            audio = ET.SubElement(s, "AUDIO")
            audio.set("url", f"https://formosanbank.linguistics.ntu.edu.tw/files/audio/{video}")
            # Timestamps are normalised so the story starts at 0.0, which is
            # what the published corpus does and what its slicer expects. Bunun
            # is the exception: its stamps are already absolute.
            shift = 0.0 if language == "Bunun" else float(audio_shift or 0.0)
            start_s = str(round(float(span[0]) - shift, 3))
            end_s = str(round(float(span[1]) - shift, 3))
            audio.set("start", start_s)
            audio.set("end", end_s)
            # The clip name is looked up by span, after normalisation, so that
            # renumbering sentences never renames an unchanged clip.
            audio.set("file", clip_name(text_id, start_s, end_s))
            stats["AUDIO elements written"] = stats.get("AUDIO elements written", 0) + 1

        if 11 in steps:
            # Only a WHOLE-word parenthetical counts here. The sentence sources
            # also mark optional material INSIDE a word -- 'ka(z)',
            # '(s)aiv=ik', 'kangavas(=an)' -- which has no W of its own and
            # must not be treated as an optional word; that is what main's
            # resolve_inline_parentheticals.py is for, run as a post-XML step.
            whole = any(re.fullmatch(r"\([^()]*\)", str(r[0]).strip()) for r in rows)
            optional = unglossed_optional(s_form, rows) if whole else None
            if optional:
                def _resolve(text, keep):
                    out = _OPTIONAL.sub(
                        lambda m: (m.group(1) if keep else "")
                        if m.group(1).strip() == optional else m.group(0), text)
                    return " ".join(out.split())
                source_form = s_form
                s_form = _resolve(source_form, keep=False)
                form.text = s_form
                variant = ET.SubElement(root, "S")
                variant.set("id", f"{text_id}_S_{sid}-alt")
                variant.set("notes", f"optional element '{optional}' present; the "
                                     "source gives it no gloss, so this reading "
                                     "carries no word tier")
                vform = ET.SubElement(variant, "FORM")
                vform.set("kindOf", "original")
                vform.text = _resolve(source_form, keep=True)
                for line in body.get("free") or []:
                    if line.startswith("#c"): add_transl(variant, "zho", drop_starred_readings(
                        unwrap_translation(line[2:].strip())
                        if FREE_REPAIRS.get((text_id, "*", "zho")) == "unwrap" else line[2:]))
                    elif line.startswith("#e"): add_transl(variant, "eng", drop_starred_readings(
                        unwrap_translation(line[2:].strip())
                        if FREE_REPAIRS.get((text_id, "*", "eng")) == "unwrap" else line[2:]))
                stats["11 unglossed optional parentheticals split"] = stats.get(
                    "11 unglossed optional parentheticals split", 0) + 1

        if 10 in steps and malformed:
            for transl in s.findall("TRANSL"):
                case = malformed.get((s.get("id"), transl.get(XML_LANG)))
                if case and (swap_punctuation((transl.text or "").strip())
                             == swap_punctuation(case[0].strip())):
                    transl.text = case[1]
                    stats["10 truncated translations repaired"] = stats.get(
                        "10 truncated translations repaired", 0) + 1

        cells = []
        for row in rows:
            w_form = str(row[0])
            zho = str(row[1]) if len(row) > 1 else ""
            eng = str(row[2]) if len(row) > 2 else ""

            # ORDERING: after step 6. swap_punctuation maps "[" -> "(" and
            # "]" -> ")", so canonicalising first would hide the brackets from
            # step 6 and merge them with the POL-017 parentheses.
            if 8 in steps:
                for nm, val in (("f", w_form), ("z", zho), ("e", eng)):
                    canon = swap_punctuation(val)
                    if canon != val:
                        stats["8 word cells canonicalized"] = stats.get(
                            "8 word cells canonicalized", 0) + 1
                        if nm == "f": w_form = canon
                        elif nm == "z": zho = canon
                        else: eng = canon

            if 9 in steps and attested:
                for nm, val in (("z", zho), ("e", eng)):
                    new = step7_align_separator(w_form, val, attested)
                    if new != val:
                        stats["9 gloss separators converted"] = stats.get(
                            "9 gloss separators converted", 0) + 1
                        if nm == "z": zho = new
                        else: eng = new

            if 19 in steps:
                zho, eng = normalize_gloss_cell(zho, stats), normalize_gloss_cell(eng, stats)
            cells.append((w_form, zho, eng))

        # Step 1 decides per sentence: whether a word's glosses may change
        # slots depends on its neighbours (see step1_realign_sentence).
        if 1 in steps:
            realigned = step1_realign_sentence([(z, e) for _, z, e in cells], stats,
                                               forms=[f for f, _, _ in cells])
            cells = [(f, z, e) for (f, _, _), (z, e) in zip(cells, realigned)]

        for i, (row, (w_form, zho, eng)) in enumerate(zip(rows, cells)):
            w = ET.SubElement(s, "W")
            w.set("id", f"{text_id}_S_{sid}_W{i}")
            w_alt = None
            if (14 in steps and has_inline_optional(w_form)
                    and spans_slash_alternation(w_form)):
                # The optional material sits inside one reading of an
                # unresolved alternation; resolve_slash_alternatives decides
                # which reading survives. See spans_slash_alternation.
                stats["14   optional material inside a slash alternation"] = stats.get(
                    "14   optional material inside a slash alternation", 0) + 1
            elif 14 in steps and has_inline_optional(w_form):
                base, alt = inline_readings(w_form)
                # POL-028/V150: an alternate is a SPELLING VARIANT of its
                # sibling. When removing the optional material leaves nothing
                # but punctuation, the whole WORD was optional -- the sentence's
                # word inventory changes, so POL-026 makes it a separate S
                # block, not an alternate. Writing one here produced pairs like
                # base ',' / alternate 'ia,'.
                if any(unicodedata.category(c)[0] in ("L", "N") for c in base):
                    w_form, w_alt = base, alt
                    stats["14   words given an alternate form"] = stats.get(
                        "14   words given an alternate form", 0) + 1
                else:
                    stats["14   whole-word optional left for POL-026"] = stats.get(
                        "14   whole-word optional left for POL-026", 0) + 1

            _reparse_note = None
            if 3 in steps:
                w_form, eng, zho, _reparse_note = linearize_pseudo_infixes(w_form, eng, zho)
            wf = ET.SubElement(w, "FORM")
            wf.set("kindOf", "original")
            wf.text = clean_text(w_form)
            if w_alt and w_alt != w_form:
                wa = ET.SubElement(w, "FORM")
                wa.set("kindOf", "original")
                wa.set("ver", "alt")
                wa.text = w_alt
            if w_form in (code_switch or {}):
                wf.set("notes", "code-switch")
            if _reparse_note:
                _prev = wf.get("notes")
                wf.set("notes", f"{_prev}; {_reparse_note}" if _prev else _reparse_note)
            zho, eng = code_switch_gloss(w_form, (code_switch or {}).get(w_form), zho, eng)
            add_transl(w, "zho", zho)
            add_transl(w, "eng", eng)

            parts = [p for p in SPLIT.split(w_form) if p]
            zparts = [p for p in SPLIT.split(zho) if p]
            eparts = [p for p in SPLIT.split(eng) if p]
            if 3 in steps:
                # card 4 (maintainer 2026-12-16): brackets written on the other
                # side of a hyphen from their infix go back to the infix's piece
                eparts, zparts = realign_infix_glosses(parts, eparts, zparts, report=stats)
            # A bracket group is an infix only if the word has host letters
            # outside it. '<L2J...L2J>' and '<BREATH>' are code-switch and
            # non-verbal markers, and convert_infix_notation declines them for
            # exactly this reason; expanding them invents a form-less morpheme.
            has_infix = (3 in steps and bool(re.search(r"<[^>]+>", w_form))
                         and bool(WORDY.search(re.sub(r"<[^>]*>", "", w_form))))
            # A monomorphemic word is ANALYSED too: one morpheme, carrying the
            # word's gloss. Emitting the M records that, and withholding it
            # would make "analysed as monomorphemic" look identical to "never
            # analysed" -- the distinction POL-054 exists to protect. The M is
            # written whenever the word is glossed; an unglossed word gets
            # nothing, because there the M really would be invented.
            is_glossed = bool(zho.strip() or eng.strip())
            if (len(parts) > 1 or len(zparts) > len(parts) > 0 or has_infix
                    or (len(parts) == 1 and is_glossed)):
                for j in range(max(len(parts), len(zparts), len(eparts))):
                    piece = parts[j] if j < len(parts) else ""
                    mz = zparts[j] if j < len(zparts) else ""
                    me = eparts[j] if j < len(eparts) else ""
                    expandable = (3 in steps and bool(re.search(r"<[^>]+>", piece))
                                  and bool(WORDY.search(re.sub(r"<[^>]*>", "", piece))))
                    sub = (expand_infixes(piece, me, mz, ca_reduplication=(language == "Kanakanavu"), report=stats)
                           if expandable else [])
                    if len(sub) > 1:
                        stats["3 infixes expanded"] = stats.get("3 infixes expanded", 0) + 1
                        for n, (sf_, se_, sc_) in enumerate(sub):
                            m = ET.SubElement(w, "M")
                            m.set("id", f"{text_id}_S_{sid}_W{i}M{j}_{n}")
                            mf = ET.SubElement(m, "FORM")
                            mf.set("kindOf", "original")
                            mf.text = clean_text(sf_)
                            add_transl(m, "zho", sc_)
                            add_transl(m, "eng", se_)
                        continue
                    m = ET.SubElement(w, "M")
                    m.set("id", f"{text_id}_S_{sid}_W{i}M{j}")
                    if piece:
                        mf = ET.SubElement(m, "FORM")
                        mf.set("kindOf", "original")
                        mf.text = clean_text(piece)
                    add_transl(m, "zho", mz)
                    add_transl(m, "eng", me)

        if 18 in steps:
            reassign_glosses(s, stats)

        if 12 in steps:
            prune_unsupported(s, stats)
        if 13 in steps and any(w.findall("M") for w in s.findall("W")):
            for w in s.findall("W"):
                if w.findall("M"):
                    continue
                node = w.find("FORM[@kindOf='original']")
                wf = "".join(node.itertext()) if node is not None else ""
                if not wf.strip():
                    continue
                m = ET.SubElement(w, "M")
                m.set("id", f"{w.get('id')}M0")
                mf = ET.SubElement(m, "FORM")
                mf.set("kindOf", "original")
                mf.text = wf
                for t in w.findall("TRANSL"):
                    add_transl(m, t.get(XML_LANG), t.text or "")
                stats["13 mirror morphemes added"] = stats.get(
                    "13 mirror morphemes added", 0) + 1



STEPS[16] = "merge each s_end group of records into one sentence"



def load_timing_grafts(path) -> dict:
    """{source file: {record id: (start, end, video)}} from audio_timing_grafts.tsv."""
    lines = [l for l in Path(path).read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")]
    out: dict = {}
    for r in csv.DictReader(lines, delimiter="\t"):
        out.setdefault(r["source_file"], {})[int(r["record"])] = (float(r["start"]), float(r["end"]), r["video"])
    return out


def apply_timing_grafts(recs: list, src_key: str, grafts: dict, stats: dict) -> list:
    """Give untimed records the time span and recording of NTU's timed
    transcription of the same text (ruling 2026-10-16; see
    make_audio_timing_grafts.py). Fails if a record already has timing: the
    graft must never overwrite NTU's own."""
    table = next((v for k, v in grafts.items() if src_key.endswith(k)), None)
    if not table:
        return recs
    out = []
    for r in recs:
        if isinstance(r, list) and len(r) > 1 and isinstance(r[1], dict) and r[0] in table:
            span = r[1].get("iu_a_span") or [None, None]
            if span[0] is not None:
                raise RuntimeError(f"{src_key} record {r[0]} already has timing {span}")
            start, end, video = table[r[0]]
            body = dict(r[1], iu_a_span=[start, end], meta=dict(r[1].get("meta") or {}, video=video))
            r = [r[0], body] + list(r[2:])
            stats["audio timing grafted from NTU's timed transcription"] = stats.get(
                "audio timing grafted from NTU's timed transcription", 0) + 1
        out.append(r)
    return out


def _first_span(records: list) -> float:
    """The story's earliest intonation-unit start, used to normalise timestamps.

    The published corpus writes each story's audio spans relative to the story,
    not to the source recording, so the first sentence begins at 0.0.
    """
    for rec in records:
        if not (isinstance(rec, list) and len(rec) > 1 and isinstance(rec[1], dict)):
            continue
        span = rec[1].get("iu_a_span") or []
        if span and span[0] is not None:
            return float(span[0])
    return 0.0


def merge_groups(records: list, stats: dict, stem: str = "") -> list:
    """Merge each s_end group of intonation units into one record.

    A unit that carries its own translation also closes a sentence (maintainer,
    2026-10-15: "A unit that has its own translation should be treated as its own S
    and not combined with another"): the untranslated units before it are what its
    translation renders (RukaiNr-frog_Baqingyi units 59-62, "when... when seeing
    that... when going to the dry land, (they) then saw the wood floating.").
    """
    out, group = [], []
    for rec in records:
        group.append(rec)
        body = rec[1] if isinstance(rec, list) and len(rec) > 1 else {}
        if not isinstance(body, dict):
            continue
        own = _has_translation(rec, stem) and not body.get("s_end")
        if body.get("s_end") or own:
            if own:
                stats["16 sentences closed at a unit with its own translation"] = stats.get(
                    "16 sentences closed at a unit with its own translation", 0) + 1
            out.extend(_merge_pieces(group, stem, stats))
            group = []
    if group:
        out.extend(_merge_pieces(group, stem, stats))
    return out


# A '#e' line that is a note, not a translation (it explains two words).
NOT_A_TRANSLATION = {("sdqNr-mother_iwan 2020s", "224")}


def _has_translation(rec, stem: str) -> bool:
    if (stem, str(rec[0])) in NOT_A_TRANSLATION:
        return False
    return any(str(l)[:2] in ("#e", "#c") and str(l)[2:].strip()
               for l in rec[1].get("free") or [])


# Code-switched speech the translation does not cover (maintainer 2026-10-15: "these
# really should go into distinct <S> blocks, since otherwise the translations
# mismatches the text"; review page round 10, card split: approve). An all-Mandarin
# unit whose Mandarin the sentence's Chinese translation does not contain (fewer than
# half of its character pairs) is a sentence of its own; consecutive such units by one
# speaker stay together, and the stretches between them are sentences too. Mid-utterance
# code-switching stays whole (card whole: "yes").
_HAN_CS = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
_SPEAKER_RAW = re.compile(r"^\s*([A-Z])\s*[:：]")
_LATIN_WORD = re.compile(r"[A-Za-z]{2,}")
KEEP_WHOLE = {("sdqCon-plum_uma_robo 2020s", "7"), ("sdqCon-dialog5_dakis_takun 2020s", "98"),
              ("sdqCon-dialog5_dakis_takun 2020s", "212"), ("sdqCon-dialog5_dakis_takun 2020s", "296")}


def _speaker(rec) -> str:
    for t in rec[1].get("ori") or []:
        m = _SPEAKER_RAW.match(str(t))
        if m:
            return m.group(1)
    return ""


def _all_mandarin(rec) -> bool:
    toks = [str(t) for t in rec[1].get("ori") or [] if not _SPEAKER_RAW.match(str(t))]
    return (any(_HAN_CS.search(t) for t in toks)
            and not any(not _HAN_CS.search(t) and _LATIN_WORD.search(t) for t in toks))


def _covered(rec, zho: str) -> bool:
    han = "".join(c for t in rec[1].get("ori") or [] for c in str(t) if _HAN_CS.match(c))
    pairs = {han[i:i + 2] for i in range(len(han) - 1)} or {han}
    return sum(1 for p in pairs if p in zho) / len(pairs) >= 0.5


def _mandarin_rows(rec, stats: dict):
    """An all-Mandarin unit with no gloss rows, inside a sentence that stays whole, gets a
    word per Mandarin stretch: mid-utterance code-switching (maintainer 2026-10-15: "can be
    treated as complete <S>-blocks with mid-utterance code-switching"), glossed by
    code_switch_gloss like every other code-switched word."""
    body = rec[1]
    if body.get("gloss") or not _all_mandarin(rec):
        return rec
    rows = [[str(t), "", ""] for t in body.get("ori") or []
            if _HAN_CS.search(str(t)) and not _SPEAKER_RAW.match(str(t))]
    stats["16   words given to Mandarin units of a whole sentence"] = stats.get(
        "16   words given to Mandarin units of a whole sentence", 0) + len(rows)
    return [rec[0], dict(body, gloss=rows)]


def _merge_pieces(group: list, stem: str, stats: dict) -> list:
    """The sentence(s) one group of units becomes."""
    pieces = [(False, group)]
    if group and (stem, str(group[0][0])) not in KEEP_WHOLE:
        free = next((r[1]["free"] for r in reversed(group) if r[1].get("free")), [])
        zho = " ".join(str(l)[2:] for l in free if str(l).startswith("#c"))
        cut = [_all_mandarin(r) and not _covered(r, zho) for r in group]
        if any(cut):
            pieces = []
            for r, c in zip(group, cut):
                if pieces and pieces[-1][0] == c and (not c or _speaker(pieces[-1][1][-1]) == _speaker(r)):
                    pieces[-1][1].append(r)
                else:
                    pieces.append((c, [r]))
            stats["16 sentences split at code-switched speech"] = stats.get(
                "16 sentences split at code-switched speech", 0) + 1
    out = []
    for is_cs, piece in pieces:
        if not is_cs:
            piece = [_mandarin_rows(r, stats) for r in piece]
        merged = _merge(piece, stats, stem)
        body = merged[1]
        # A speaker label (capital + colon) is not speech, whether or not the gloss
        # table has a row for it (review page round 10, card labels: approve). Only the
        # label comes off: 'D:wada' keeps its word.
        kept, n = [], 0
        for t in body["ori"]:
            if _SPEAKER_RAW.match(str(t)):
                t, n = _SPEAKER_RAW.sub("", str(t), count=1).strip(), n + 1
            if str(t).strip():
                kept.append(t)
        if n:
            stats["16   speaker labels taken out of the text"] = stats.get(
                "16   speaker labels taken out of the text", 0) + n
        body["ori"] = kept
        if is_cs:
            body["code_switch_sentence"] = True
            stats["16   Mandarin sentences split out"] = stats.get("16   Mandarin sentences split out", 0) + 1
        out.append(merged)
    return out


def _merge(group: list, stats: dict, stem: str = "") -> list:
    """One record from a group: gloss rows concatenated, free translation kept."""
    first_id = group[0][0]
    merged = {"ori": [], "gloss": [], "free": [], "s_end": True}
    notes_kept = []
    spans = []
    # A record with no transcript line (none, or punctuation only) would leave
    # its words out of the sentence text, and the whole sentence would then
    # publish no words. When another record of the sentence has a line, such a
    # record contributes its own word cells instead, segmentation marks off, as
    # a sentence built entirely from word cells does (review page round 6, card
    # noori: "apply the rule").
    # A line holding nothing but sound annotations ((H), (COUGHS), (WHITE NOISE)),
    # sounds without letters ([@@]) and speaker labels (M:) is not a transcript line.
    def annotations_off(tokens):
        return re.sub(r"\([^()]*\)", " ", " ".join(map(str, tokens))).split()

    def wordy_line(tokens):
        return any(WORDY.search(tok) for tok in annotations_off(tokens)
                   if not re.fullmatch(r"[^\s:]+:", tok))

    has_line = any(wordy_line(r[1].get("ori") or []) for r in group)
    for rec in group:
        body = rec[1]
        ori = body.get("ori") or []
        cells = []
        if has_line and not wordy_line(ori):
            raw = [str(row[0]).strip() for row in body.get("gloss") or []
                   if isinstance(row, list) and row and str(row[0]).strip()]
            if wordy_line(raw):
                # Cleaned as one string, as the word cells are (step 5), before the
                # segmentation marks come off: markup can span cells (<Xta n'a
                # aʉmtaX>), and taking '<' '>' off first would break <X..X>, <L2M..L2M>.
                joined = step5_strip_markup(" ".join(annotations_off(raw)))[0]
                cells = _SEG_MARKERS.sub("", joined).split()
        if cells:
            merged["ori"].extend(cells)
            stats["16   transcript-less record's word cells joined to the sentence text"] = stats.get(
                "16   transcript-less record's word cells joined to the sentence text", 0) + 1
        else:
            merged["ori"].extend(ori)
        merged["gloss"].extend(body.get("gloss") or [])
        if body.get("free"):
            # The last unit's lines are the sentence's translation and notes. An
            # earlier unit's notes join them, in order (review page round 12, card
            # notes: "keep"); 1,066 were dropped. A unit with its own translation
            # already ends its sentence (merge_groups), so an earlier unit holds
            # notes only. Two notes are under another tag: '#ma的標記不確定。'
            # (dialog4 unit 56) and mother_iwan unit 224's '#e' line.
            if merged["free"]:
                earlier = []
                for line in merged["free"]:
                    line = str(line)
                    if line.startswith("#m") or (stem, str(merged.get("_free_unit"))) in NOT_A_TRANSLATION:
                        line = "#n " + line[2:].strip()
                    if line.startswith("#n"):
                        earlier.append(line)
                notes_kept.extend(earlier)
                if earlier:
                    stats["16 notes kept from a sentence's earlier units"] = stats.get(
                        "16 notes kept from a sentence's earlier units", 0) + len(earlier)
            merged["free"] = list(body["free"])
            merged["_free_unit"] = rec[0]
        span = body.get("iu_a_span") or []
        # 18 source units give only one endpoint ([18.56, None] or
        # [None, 20.94]). Requiring both would discard them, and with them
        # the sentence's true start: it is the first unit that carries the
        # start, half-specified or not.
        if len(span) == 2:
            spans.append((span[0], span[1]))
        if body.get("meta") and "meta" not in merged:
            merged["meta"] = body["meta"]
    if spans:
        # The sentence runs from the FIRST intonation unit's start to the
        # LAST one's end, in document order -- not [min, max] over all the
        # endpoints. The source's units form a contiguous chain, each unit's
        # end being the next one's start, so document order is what carves
        # the recording into non-overlapping sentences.
        #
        # [min, max] looks safer and is not: 40 of the source's 31,756 units
        # carry an inverted span (end before start, e.g. [217.3, 215.84]),
        # and on those the minimum reaches back behind the previous
        # sentence's end. That produced 28 sentences whose clip re-covered
        # audio already published as the preceding sentence, capturing no
        # extra words. Seven sentences reduce to end <= start under this
        # rule; all seven are single-unit sentences whose own span is
        # degenerate, and the guard at the AUDIO emit drops them.
        starts = [a for a, _ in spans if a is not None]
        ends = [b for _, b in spans if b is not None]
        if starts and ends:
            merged["iu_a_span"] = [starts[0], ends[-1]]
    merged.pop("_free_unit", None)
    if notes_kept:
        # NTU often repeats a note on several units of a sentence (and sometimes twice
        # on one unit); an exact repeat is kept once, where it first appears.
        seen, lines = set(), []
        for line in notes_kept + merged["free"]:
            key = str(line).strip() if str(line).startswith("#n") else None
            if key is not None and key in seen:
                stats["16   repeated notes kept once"] = stats.get("16   repeated notes kept once", 0) + 1
                continue
            if key is not None:
                seen.add(key)
            lines.append(line)
        merged["free"] = lines
    if len(group) > 1:
        stats["16 intonation units merged into a sentence"] = stats.get(
            "16 intonation units merged into a sentence", 0) + len(group) - 1
    return [first_id, merged]



def _attestation_clean(cell: str) -> str:
    """Normalize a gloss cell exactly as the pipeline does before the flip."""
    text, _ = strip_l2m(strip_prosodic_markers(cell or ""))
    return swap_punctuation(text)



def load_clip_names(path=None) -> dict:
    """{(story_stem, start, end, occurrence): clip filename} from
    audio_clip_names.tsv.

    A per-sentence clip is sliced out of the whole-story recording, so the
    span identifies it, not the sentence id. Naming the clip after the id
    means renumbering sentences renames every clip and invalidates what is
    already published; keying on the span means a clip whose audio has not
    changed keeps its name.
    """
    p = Path(path) if path else Path(__file__).with_name("audio_clip_names.tsv")
    out: dict = {}
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != 5 or parts[0] == "story_stem":
            continue
        stem, start, end, occ, clip = parts
        out[(stem, start, end, int(occ))] = clip
    return out


_CLIP_NAMES = None
_CLIP_USED: dict = {}


def clip_name(stem, start, end) -> str:
    """The published name for this span, or a new span-derived one.

    A span with no published clip gets a name built from the span itself.
    That cannot collide with the id-based names already in use -- 28 of the
    96 new spans in this build would have, had they been named after their
    sentence -- and it stays stable if the sentences are renumbered again.
    """
    global _CLIP_NAMES
    if _CLIP_NAMES is None:
        _CLIP_NAMES = load_clip_names()
    key = (stem, start, end)
    n = _CLIP_USED.get(key, 0)
    _CLIP_USED[key] = n + 1
    published = _CLIP_NAMES.get((stem, start, end, n))
    return published if published else f"{stem}_{start}-{end}.mp3"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--steps", default="all")
    ap.add_argument("--list-steps", action="store_true")
    args = ap.parse_args()

    if args.list_steps:
        for n, desc in sorted(STEPS.items()):
            print(f"  {n}  {desc}")
        return 0
    if not args.json or not args.out:
        ap.error("--json and --out are required unless --list-steps")

    if args.steps == "all":
        steps = set(STEPS)
    elif args.steps == "none":
        steps = set()
    else:
        steps = {int(x) for x in args.steps.split(",") if x.strip()}

    attested = build_attestation(args.json, _attestation_clean) if 9 in steps else {}
    malformed = load_malformed_translations(args.json) if 10 in steps else {}
    stats: dict = {}
    # Clear the output first: a previous run's files would otherwise
    # survive alongside the new ones and be scored twice.
    if args.out.exists():
        shutil.rmtree(args.out)
    args.out.mkdir(parents=True, exist_ok=True)
    count = 0
    shift_repairs = load_shift_repairs()
    here = Path(__file__).resolve().parent
    record_repairs = load_record_repairs(here / "p2_source_repairs.xml")
    cell_restorations = load_cell_restorations(here / "bc_restorations.tsv")
    # The maintainer's per-cell decisions on the review page, applied after the shifts.
    cell_decisions = load_cell_restorations(here / "gloss_cell_decisions.tsv")
    timing_grafts = load_timing_grafts(here / "audio_timing_grafts.tsv")
    for path in sorted(args.json.rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        recs = data if isinstance(data, list) else (list(data.values())[0] if data else [])
        if not isinstance(recs, list):
            continue
        # Pinned repairs, in memory; the source JSON is never written. Each pins
        # the raw record it targets, so no two of them touch the same record.
        src_key = "/".join(path.parts[-3:])
        recs = apply_record_repairs(recs, src_key, record_repairs, stats)
        recs = apply_cell_restorations(recs, src_key, cell_restorations, stats)
        recs = apply_shift_repairs(recs, src_key, shift_repairs, stats)
        recs = apply_cell_restorations(recs, src_key, cell_decisions, stats,
                                       label="cells set by the maintainer's decisions")
        recs = apply_timing_grafts(recs, src_key, timing_grafts, stats)
        # The story's zero point is taken from the SOURCE units, before any
        # merging: it must not depend on how a sentence reduces its units'
        # spans, or changing that reduction silently re-times whole stories.
        shift = _first_span(recs)
        if 16 in steps:
            recs = merge_groups(recs, stats, path.stem)
        root = build(recs, path.stem, steps, stats, attested, malformed, language=language_for(path), dialect=dialect_for(path),
                     audio_shift=shift)
        language = path.parent.name.split("_")[0]
        # main publishes the TEXT id as NTU_Stry_<Language>_<story stem>, which
        # is the output file stem. Keeping its spelling keeps every downstream
        # reference to this text working (POL-037).
        root.set("id", f"NTU_Stry_{language}_{path.stem}")
        dest = args.out / language
        dest.mkdir(parents=True, exist_ok=True)
        # One file per story, as the published corpus does.
        ET.ElementTree(root).write(dest / f"{language}_{path.stem}.xml",
                                   encoding="utf-8", xml_declaration=True)
        count += 1

    print(f"wrote {count} files; steps applied: {sorted(steps) or 'none'}")
    for k in sorted(stats):
        print(f"  {k}: {stats[k]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
