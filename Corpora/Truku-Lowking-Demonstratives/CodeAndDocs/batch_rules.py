#!/usr/bin/env python3
"""Corpus-wide rules the maintainer ruled for every record, applied as code.

Run by apply_review.py after the record-specific rows (the student's
corrections and CodeAndDocs/review/review_adjudication.tsv), on the original tiers only.
In order:

1. capitalise_appendix: an appendix S (the game dialogues and the two stories)
   whose sentence starts with a lower-case letter is capitalised, and its S
   FORM notes get "The original left the sentence beginning uncapitalized."
   (maintainer 2026-11-29, rounds 11 and 13).
2. copy_punctuation: where the sentence line and the word line match word for
   word (same number of words, each pair spelled alike), the word forms take
   the sentence line's punctuation (maintainer 2026-11-29, round 12: "as long as
   you can match words one-to-one to the free text, you can ignore the
   punctuation on the gloss line and use the punctuation from the free text
   line").
3. split_sentences: an S holding more than one sentence becomes one S per
   sentence (<id>_s1, <id>_s2, ...) when every translation, every alternate
   FORM and the word line divide the same way (maintainer 2026-11-29: "Our Ss
   should be individual sentences (that is, ending at the first sentence-final
   punctuation) unless the glosses or translations cannot be matched
   sentence-by-sentence to the text"). An ellipsis is a pause, not a sentence
   end; punctuation inside quotation marks does not end a sentence. Records the
   maintainer ruled "Leave as one S" carry a keep_one_s row and are skipped.
4. capitalise_appendix and copy_punctuation again, for the new sentences.

Not folding repeats in texts and dialogues is a rule of build_xml.py
(number_appendix, consolidate_main_records).
"""

from __future__ import annotations

import difflib
import re

UNCAP_NOTE = "The original left the sentence beginning uncapitalized."
LEAD = '"“「(（'
TRAIL = '.,?!;:…"”」)）。，'
OPEN = {"「": "」", "“": "”"}
TOGGLE = {'"', "＂"}
CLOSE_AFTER = "\"”」＂’'）)"
S_FINAL = ".?!…"
T_FINAL = "。？！?!.…"


# ---------------------------------------------------------------- helpers
def flat_notes(notes: list[str]) -> list[str]:
    out: list[str] = []
    for entry in notes:
        out.extend(n for n in entry.split("; ") if n)
    return out


def split_edges(token: str) -> tuple[str, str, str]:
    i = 0
    while i < len(token) and token[i] in LEAD:
        i += 1
    j = len(token)
    while j > i and token[j - 1] in TRAIL:
        j -= 1
    return token[:i], token[i:j], token[j:]


def norm(core: str) -> str:
    return re.sub(r"[^\w']", "", core.replace("<UNCLEAR/>", "")).lower().replace("_", "")


def similar(a: str, b: str) -> bool:
    if not a or not b:
        return False
    if a == b or a in b or b in a:
        return True
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.5


def sentence_tokens(text: str) -> list[str]:
    text = re.sub(r"(…+|\.{2,})(?=\w)", r"\1 ", text)
    return text.split()


def align(sentence: str, words: list[str]):
    st = sentence_tokens(sentence)
    wt = [(wi, t) for wi, form in enumerate(words) for t in form.split()]
    if len(st) != len(wt):
        return None
    pairs = []
    for s_tok, (wi, w_tok) in zip(st, wt):
        ok = similar(norm(split_edges(s_tok)[1]), norm(split_edges(w_tok)[1]))
        pairs.append((wi, s_tok, ok))
    return pairs


def boundaries(text: str, finals: str, latin: bool) -> list[int]:
    """Offsets where a new sentence starts (see the module docstring)."""
    cuts: list[int] = []
    depth, toggled = 0, False
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch in OPEN:
            depth += 1
        elif ch in OPEN.values():
            depth = max(0, depth - 1)
        elif ch in TOGGLE:
            toggled = not toggled
        if ch in finals:
            if ch == "…" or (ch == "." and ((i + 1 < n and text[i + 1] == ".") or (i > 0 and text[i - 1] in ".…"))):
                j = i
                while j < n and text[j] in ".…":
                    j += 1
                i = j
                continue
            j = i + 1
            while j < n and text[j] in finals and text[j] not in ".…":
                j += 1
            while j < n and text[j] in CLOSE_AFTER:
                if text[j] in TOGGLE:
                    toggled = not toggled
                elif text[j] in OPEN.values():
                    depth = max(0, depth - 1)
                j += 1
            rest = text[j:]
            if (not latin or rest[:1].isspace()) and rest.strip() and depth == 0 and not toggled:
                k = j
                while k < n and text[k].isspace():
                    k += 1
                if re.search(r"\w", text[k:]):
                    cuts.append(k)
            i = j
            continue
        i += 1
    return cuts


def pieces(text: str, cuts: list[int]) -> list[str]:
    starts, ends = [0] + cuts, cuts + [len(text)]
    return [text[a:b].strip() for a, b in zip(starts, ends)]


# ---------------------------------------------------------------- rules
def capitalise_appendix(states, order) -> int:
    count = 0
    for sid in order:
        state = states[sid]
        first = state.sentence[:1]
        if sid.startswith("appendix_") and first.isalpha() and first.islower():
            state.sentence = first.upper() + state.sentence[1:]
            state.form_notes.append(UNCAP_NOTE)
            count += 1
        if sid.startswith("appendix_") and state.sentence[:1].isupper():
            # Alternate readings of a capitalised line are capitalised too
            # (maintainer, port audit card F13: "Capitalise alternates too").
            state.alternates = [
                (text[:1].upper() + text[1:] if text[:1].isalpha() and text[:1].islower() else text, notes)
                for text, notes in state.alternates
            ]
    return count


def copy_punctuation(states, order) -> int:
    count = 0
    for sid in order:
        state = states[sid]
        if not state.words or "<UNCLEAR/>" in state.sentence:
            continue
        pairs = align(state.sentence, state.words)
        if pairs is None or not all(ok for _, _, ok in pairs):
            continue
        by_word: dict[int, list[str]] = {}
        for wi, s_tok, _ in pairs:
            by_word.setdefault(wi, []).append(s_tok)
        for wi, tokens in by_word.items():
            lead = split_edges(tokens[0])[0]
            trail = split_edges(tokens[-1])[2]
            w_lead, core, w_trail = split_edges(state.words[wi])
            if (w_lead, w_trail) != (lead, trail):
                state.words[wi] = lead + core + trail
                state.w_forms[wi] = state.words[wi]
                count += 1
    return count


def uncertain_words(state) -> set[int]:
    out = {k for k, v in state.w_notes.items() if any("uncertain" in n for n in v)}
    for i, word in enumerate(state.original_words):
        form = word.find("FORM[@kindOf='original']")
        if form is not None and "uncertain" in (form.get("notes") or ""):
            out.add(i)
    return out


def plan_split(sid, state):
    """The parts of one S, or None when it stays one S."""
    if state.keep_one_s:
        return None
    cuts = boundaries(state.sentence, S_FINAL, latin=True)
    if not cuts:
        return None
    parts = pieces(state.sentence, cuts)
    k = len(parts)
    tr_parts = []
    for t in state.translations:
        tp = pieces(t.text, boundaries(t.text, T_FINAL, latin=(t.lang == "eng")))
        if len(tp) != k:
            return None
        tr_parts.append(tp)
    alt_parts = []
    for text, _ in state.alternates:
        ap = pieces(text, boundaries(text, S_FINAL, True))
        if len(ap) != k:
            return None
        alt_parts.append(ap)
    word_cuts: list[int] = []
    if state.words:
        plain = not any(state.glosses)
        if plain and sid.startswith("appendix_"):
            tokens = []
            for p in parts:
                tk = [c.replace("<UNCLEAR/>", "").strip('.,?!;:"「」') for c in p.replace("…", " ").split()]
                tokens.append([c for c in tk if c])
            if [t.lower() for t in sum(tokens, [])] != [w.strip('.,?!;:"「」…').lower() for w in state.words]:
                return None
            acc = 0
            for tk in tokens[:-1]:
                acc += len(tk)
                word_cuts.append(acc)
        else:
            enders = [i + 1 for i, f in enumerate(state.words[:-1])
                      if re.search(r'[.?!]["”」’]?$', f) and not re.search(r'(\.\.|…)["”」’]?$', f)]
            if len(enders) != k - 1:
                return None
            word_cuts = enders
    bounds = [0] + word_cuts + [len(state.words)] if state.words else [0] * (k + 1)
    # notes travel with the sentence they concern
    part_notes: list[list[str]] = [[] for _ in parts]
    unc = uncertain_words(state)
    for note in flat_notes(state.form_notes):
        if note == UNCAP_NOTE:
            hits = [0]
        elif "uncertain" in note.lower() and unc:
            hits = [i for i in range(k) if any(bounds[i] <= w < bounds[i + 1] for w in unc)]
        else:
            tokens = set(re.findall(r"[A-Za-z][A-Za-z'-]{2,}", note))
            hits = []
            for i, p in enumerate(parts):
                text = p + " " + " ".join(state.words[bounds[i]:bounds[i + 1]])
                if any(re.search(r"\b" + re.escape(t) + r"\b", text, re.I) for t in tokens):
                    hits.append(i)
            if len(hits) != 1:
                hits = list(range(k))
        for i in hits:
            part_notes[i].append(note)
    return [
        {
            "id": f"{sid}_s{i + 1}",
            "sentence": parts[i],
            "words_from": bounds[i],
            "words_to": bounds[i + 1],
            # a translation's notes go with the first sentence
            "translations": [{"text": tr_parts[ti][i], "lang": t.lang, "notes": list(t.notes) if i == 0 else []}
                             for ti, t in enumerate(state.translations)],
            "notes": part_notes[i],
            "alternates": [ap[i] for ap in alt_parts],
        }
        for i in range(k)
    ]


def split_sentences(states, order, split_record) -> list[tuple[str, int]]:
    done = []
    for sid in list(order):
        state = states[sid]
        parts = plan_split(sid, state)
        if parts:
            split_record(states, order, state, parts, f"{sid} batch split")
            done.append((sid, len(parts)))
    return done


def apply(states, order, split_record) -> dict[str, int]:
    counts = {"capitalised": capitalise_appendix(states, order)}
    counts["punctuation"] = copy_punctuation(states, order)
    counts["split"] = len(split_sentences(states, order, split_record))
    counts["capitalised"] += capitalise_appendix(states, order)
    counts["punctuation"] += copy_punctuation(states, order)
    return counts
