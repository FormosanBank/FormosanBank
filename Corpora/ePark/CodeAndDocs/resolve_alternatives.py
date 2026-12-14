#!/usr/bin/env python3
"""Resolve the alternatives the source prints inside ePark sentences and words, and drop
word rows that are only punctuation. Runs on the original tier only, after the audio layer
(step 8) and before the standard tier exists (step 11): standardize.py mirrors each original
ver="alt" FORM into the standard tier, and add_phonology reads base FORMs only.

What it does, and the maintainer's words behind each part:

1. Punctuation-only word rows are dropped (card r3-punct, 2026-12-14: "Drop the words.").
   A dropped word's recording becomes untranscribed audio: an AUDIO directly under TEXT
   (card r2-d, 2026-12-12: "Drop the word audio only where Ws themselves are dropped. That
   audio should still be used as untranscribed audio.").

2. Slash alternatives "x/y" that the 25% rule calls spelling variants (card r14-alt: "a",
   the rule ruled for Safolu on 2026-10-16: fewer than 25% of the letters of both forms
   differ) are resolved in the nine-level materials: the sentence takes the first form
   (card r3-slash, 2026-12-14: "A but the sentence just takes the first variant (x)"), and
   the word row takes the first form as its FORM plus each other form as a
   FORM kindOf="original" ver="alt" (card r3-markup: "Use ver="alt" on both tiers
   (POL-028)"). Only sentences whose every slash is a spelling variant are resolved here;
   sentences with a slash between different words are left for the maintainer's answer to
   round 4.

3. "(a)X" word rows (Wanshan Rukai) are variants X and aX (card r3-paren, 2026-12-14:
   "For (a)X, the variants are X and aX."): the word row takes X plus ver="alt" aX, and the
   sentence takes X.

Every change is printed; --report writes them as a TSV.
"""
import argparse
import csv
import glob
import os
import re
import sys
import unicodedata

from lxml import etree

NINE = 'jiu_jie_jiao_cai_nine_level_materials'
SLASH_TOKEN = re.compile(r'\S*[^\s/]/[^\s/]\S*')
OPTIONAL_A = re.compile(r'^\(a\)(\w\S*)$')


def has_letter_or_digit(text):
    return any(unicodedata.category(ch)[0] in 'LN' for ch in text or '')


def lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def letters(s):
    return re.sub(r"[\s'’\-.~…?]", '', s.lower())


def is_variant(a, b):
    """The 25% rule (r14-alt): edit distance under 25% of both forms' letter counts."""
    la, lb = len(letters(a)), len(letters(b))
    d = lev(letters(a), letters(b))
    return bool(la and lb and d < 0.25 * la and d < 0.25 * lb)


EDGE = '.,!?;:"“”'


def split_token(tok):
    """'kmal/kmayal.' -> ('', ['kmal', 'kmayal'], '.'); punctuation at the edges stays outside."""
    lead = len(tok) - len(tok.lstrip(EDGE))
    trail = len(tok) - len(tok.rstrip(EDGE))
    core = tok[lead:len(tok) - trail] if trail else tok[lead:]
    return tok[:lead], [p for p in core.split('/')], tok[len(tok) - trail:] if trail else ''


def base_form(el):
    hits = [f for f in el.findall('FORM') if f.get('kindOf') == 'original' and f.get('ver') is None]
    if len(hits) != 1:
        sys.exit(f'{el.tag} id={el.get("id")!r}: expected one original base FORM, found {len(hits)}')
    return hits[0]


def refuse_derived_tiers(el, where):
    if el.find("FORM[@kindOf='standard']") is not None or el.find('PHON') is not None:
        sys.exit(f'{where}: a standard FORM or PHON already exists; this step must run before step 11')


def add_alt(word, alts):
    form = base_form(word)
    anchor = form
    for alt in alts:
        new = etree.Element('FORM', kindOf='original', ver='alt')
        new.text = alt
        new.tail = form.tail
        anchor.addnext(new)
        anchor = new


def resolve_sentence_variants(s, rel, log):
    """Part 2. Returns True if the sentence was resolved."""
    sform = base_form(s)
    text = sform.text or ''
    tokens = SLASH_TOKEN.findall(text)
    if not tokens:
        return False
    for tok in tokens:
        _, parts, _ = split_token(tok)
        if len(parts) < 2 or not all(parts) or not all(is_variant(parts[0], p) for p in parts[1:]):
            return False   # a slash between different words, or not a clean x/y: round 4
    refuse_derived_tiers(s, f'{rel} S {s.get("id")}')
    new_text = text
    for tok in tokens:
        lead, parts, trail = split_token(tok)
        new_text = new_text.replace(tok, lead + parts[0] + trail, 1)
    for w in s.findall('W'):
        wf = base_form(w)
        wtext = wf.text or ''
        wtokens = SLASH_TOKEN.findall(wtext)
        if not wtokens:
            continue
        refuse_derived_tiers(w, f'{rel} W {w.get("id")}')
        nalts = max(len(split_token(t)[1]) for t in wtokens) - 1
        alts = [wtext] * nalts
        base = wtext
        for tok in wtokens:
            lead, parts, trail = split_token(tok)
            base = base.replace(tok, lead + parts[0] + trail, 1)
            for i in range(nalts):
                pick = parts[i + 1] if i + 1 < len(parts) else parts[0]
                alts[i] = alts[i].replace(tok, lead + pick + trail, 1)
        wf.text = base
        add_alt(w, alts)
        log.append((rel, s.get('id'), w.get('id'), 'word: slash spelling variant', wtext, base + ' | alt: ' + ' | '.join(alts)))
    log.append((rel, s.get('id'), '', 'sentence: takes the first form', text, new_text))
    sform.text = new_text
    return True


def resolve_optional_a(s, rel, log):
    """Part 3. (a)X word rows."""
    sform = base_form(s)
    for w in s.findall('W'):
        wf = base_form(w)
        m = OPTIONAL_A.match(wf.text or '')
        if not m:
            continue
        refuse_derived_tiers(w, f'{rel} W {w.get("id")}')
        x = m.group(1)
        old_w = wf.text
        wf.text = x
        add_alt(w, ['a' + x])
        log.append((rel, s.get('id'), w.get('id'), 'word: (a)X -> X, ver="alt" aX', old_w, x + ' | alt: a' + x))
        old_s = sform.text or ''
        if old_s.count('(a)') != 1:
            sys.exit(f'{rel} S {s.get("id")}: expected one "(a)" in the sentence, found {old_s.count("(a)")}')
        sform.text = old_s.replace('(a)', '', 1)
        log.append((rel, s.get('id'), '', 'sentence: (a)X -> X', old_s, sform.text))


def drop_punctuation_words(root, rel, log):
    """Part 1. Returns (words dropped, recordings moved)."""
    dropped = moved = 0
    first_s = root.find('S')
    for s in list(root.iter('S')):
        for w in s.findall('W'):
            if has_letter_or_digit(base_form(w).text):
                continue
            audio = w.find('AUDIO')
            if audio is not None:
                w.remove(audio)
                audio.tail = first_s.text if first_s is not None and first_s.text else '\n    '
                first_s.addprevious(audio)
                moved += 1
            log.append((rel, s.get('id'), w.get('id'), 'word: punctuation only, dropped'
                        + ('; recording -> TEXT-level AUDIO' if audio is not None else ''),
                        base_form(w).text or '', ''))
            prev = w.getprevious()
            if prev is not None:
                prev.tail = w.tail
            s.remove(w)
            dropped += 1
    return dropped, moved


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--xml-dir', required=True)
    ap.add_argument('--report', help='TSV of every change')
    args = ap.parse_args()
    log = []
    counts = {'files changed': 0, 'words dropped': 0, 'recordings moved to TEXT': 0,
              'sentences resolved (spelling variants)': 0}
    for path in sorted(glob.glob(os.path.join(args.xml_dir, '**', '*.xml'), recursive=True)):
        rel = os.path.relpath(path, args.xml_dir)
        tree = etree.parse(path)
        root = tree.getroot()
        before = len(log)
        d, m = drop_punctuation_words(root, rel, log)
        counts['words dropped'] += d
        counts['recordings moved to TEXT'] += m
        if rel.startswith(NINE):
            for s in root.iter('S'):
                if resolve_sentence_variants(s, rel, log):
                    counts['sentences resolved (spelling variants)'] += 1
                resolve_optional_a(s, rel, log)
        if len(log) > before:
            counts['files changed'] += 1
            tree.write(path, encoding='utf-8', xml_declaration=True)
    kinds = {}
    for row in log:
        kinds[row[3]] = kinds.get(row[3], 0) + 1
    for k, v in counts.items():
        print(f'{v:7d}  {k}')
    for k, v in sorted(kinds.items()):
        print(f'{v:7d}  {k}')
    if args.report:
        with open(args.report, 'w', encoding='utf-8', newline='') as fh:
            wr = csv.writer(fh, delimiter='\t', lineterminator='\n')
            wr.writerow(['path', 's_id', 'w_id', 'change', 'before', 'after'])
            wr.writerows(log)


if __name__ == '__main__':
    main()
