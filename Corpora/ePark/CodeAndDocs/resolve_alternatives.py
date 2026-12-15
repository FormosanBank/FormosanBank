#!/usr/bin/env python3
"""Resolve the alternatives the source prints inside ePark sentences and words, drop word
rows that are only punctuation, and tidy the space before punctuation. Runs on the original
tier only, after the audio layer (step 8) and before the standard tier exists (step 11):
standardize.py mirrors each original ver="alt" FORM into the standard tier, and
add_phonology reads base FORMs only. Word-list rows are left alone (the vocabulary step
handles their slashes, r11-split); they are recognised with split_word_lists.py's own tests.

The maintainer's words behind each part (decision page "ePark re-port: build questions"):

1. Punctuation-only word rows are dropped (r3-punct, 2026-12-14: "Drop the words."). A
   dropped word's recording becomes untranscribed audio (r2-d: "That audio should still
   be used as untranscribed audio."): it is moved to the top of TEXT here, and
   untranscribed_companions.py later moves it into a file of its own.

2. "x/y" in a sentence. The 25% rule (r14-alt: "a") decides whether x and y are spelling
   variants (fewer than 25% of the letters of both differ) or different words.
   - Spelling variants: the sentence takes x (r3-slash: "A but the sentence just takes
     the first variant (x)"); a word row takes x plus a FORM kindOf="original" ver="alt"
     y (r3-markup: "Use ver="alt" on both tiers (POL-028)"). A sentence with no word rows
     carries y as a ver="alt" FORM of its own (r4-noW: "The sentence takes x and carries
     y as a ver="alt" FORM").
   - Different words: one S per option (r4-diff: "Reading 1: different words make their
     own S; recordings become untranscribed TEXT-level audio"), pairing first with first
     (r4-pair: "First-with-first"). The second S is "<id>-alt", a third "<id>-alt2"; its
     word rows are "<word id>-alt"/"-alt2". The sentence recording and the recordings of
     the words that change become untranscribed audio; the other words keep theirs.
   Applies to the nine-level materials and to the sentences of the other sections
   (r3-other: "Yes: the same rules as card 1 (and card 2) in this re-port"). A slash
   between digits (dates, fractions) is not an alternative.

3. "x(y)" word rows in the nine-level materials (r3-paren: "Variable. "Nguhuw
   Ruma(Te'ang)" the paranthetical is a translation. For (a)X, the variants are X and aX.
   Others as you suggested."):
   - "(a)X": X plus ver="alt" aX; the sentence takes X.
   - "Nguhuw Ruma(Te'ang)": the bracket leaves the text and becomes notes="Te'ang" on the
     sentence's and the word's original FORM (r4-teang).
   - the others: x and y are different words, so one S per option as in part 2.
   - two sentences print "x(y)" with no bracket in any word row; they are split the same
     way (r5-br-alt: "Split both, like the other bracket alternatives"): BRACKET_ONLY_IN_S.
   Copies after the first carry no word recordings: each unchanged word's recording stays
   on the first copy only (r5-wclips: "Only in the first copy").

4. Whitespace before ; : ! ? , in a sentence's original FORM is removed, but not before
   "…" (r4-space: "Remove the space before ; : ! ? , and keep it before …"). Where the
   source put the space after the word instead of after the mark ("tu ;isu"), the space
   moves after the mark ("tu; isu"; r5-glue: "Move the space after the mark").

5. Brackets the source added to a nine-level sentence, with matching bracketed Chinese
   (r5-br-added: "Drop the content in the brackets, too, unless there is matching
   bracketed Chinese (in which case, resurface)"). Five were ruled "Two sentences, one per
   part" (r6-b-jianhe0, r6-b-jianhe638, r6-b-xiqun651, r6-b-zhiben663, r6-b-maolin281):
   BRACKET_TWO_PARTS. The first part keeps the S id, the second is "<id>-part2"; each part
   gets its own Formosan and Chinese, with a final mark added where the source has none;
   the word rows and their recordings go with their part, and the sentence recording
   becomes untranscribed audio. Zhiben Puyuma S 663 is one of the 248 sentences the site
   rewrote (r10-r3, "Take all 248"); the site's sentence is part 1 alone, so it gets part
   1's Chinese and no part 2 is made. Wenshui Atayal S 3682 and Sakizaya S 617 were ruled "Keep
   as printed" and are not touched.

Every change is printed as a count; --report writes each one as a TSV row.
"""
import argparse
import copy
import csv
import glob
import os
import re
import sys
import unicodedata
from pathlib import Path

from lxml import etree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import split_word_lists as swl  # noqa: E402
from epark_dialects import edition_names  # noqa: E402

NINE = 'jiu_jie_jiao_cai_nine_level_materials'
SLASH_TOKEN = re.compile(r'\S*[^\s/]/[^\s/]\S*')
OPTIONAL_A = re.compile(r'^\(a\)(\w\S*)$')
PAREN_W = re.compile(r'^(.*?)(\s?)\(([^()]+)\)$')        # "A(B)", "A (B)", "(B)"
TEANG = ("Nguhuw Ruma(Te'ang)", "Nguhuw Ruma", "Te'ang")
SPACE_BEFORE = re.compile(r'\s+(?=[;:!?,])')
GLUED = re.compile(r'(\S)\s+([;:!?,])(?=[^\s;:!?,.…"”」）)])')     # "tu ;isu": space on the wrong side
# r5-br-alt: sentences whose "x(y)" is in the sentence only. Value: what the word rows need
# so that the ordinary bracket handling applies -- ('own-row', w_id) marks the row that
# holds y; ('in-row', w_id) is the row holding x, which gains "(y)".
BRACKET_ONLY_IN_S = {
    (NINE + '/Bunun/Junqun_Bunun.xml', '577'): ('own-row', '577-583', 'tamahudas'),
    (NINE + '/Puyuma/Jianhe_Puyuma.xml', '326'): ('in-row', '326-329', 'takesiyan'),
}
# r6 bracket cards, "Two sentences, one per part". Value: (the sentence as printed, its
# Chinese as printed, (part 1, its Chinese), (part 2, its Chinese)).
BRACKET_TWO_PARTS = {
    (NINE + '/Puyuma/Jianhe_Puyuma.xml', '0'): (
        "sinsi, 'inava u diya? (sinsi, 'inavayan!)", '老師還好嗎？（老師好！）',
        ("sinsi, 'inava u diya?", '老師還好嗎？'), ("sinsi, 'inavayan!", '老師好！')),
    (NINE + '/Puyuma/Jianhe_Puyuma.xml', '638'): (
        "tu pakavi'asaw ku. (nana ku canguru', nana ku tiyalr.)", '我發燒了。（我頭痛，我肚子痛。）',
        ("tu pakavi'asaw ku.", '我發燒了。'), ("nana ku canguru', nana ku tiyalr.", '我頭痛，我肚子痛。')),
    (NINE + '/Puyuma/Xiqun_Puyuma.xml', '651'): (
        "zemelretr ku. (nana ku tranguru', nana ku tiyalr.)", '我發燒了（我頭痛，我肚子痛）。',
        ('zemelretr ku.', '我發燒了。'), ("nana ku tranguru', nana ku tiyalr.", '我頭痛，我肚子痛。')),
    (NINE + '/Puyuma/Zhiben_Puyuma.xml', '663'): (
        "tu pakavi'asaw ku(nana ku tranguru', nana ku tiyalr).", '我發燒了（我頭痛，我肚子痛）。',
        ("tu pakavi'asaw ku.", '我發燒了。'), ("nana ku tranguru', nana ku tiyalr.", '我頭痛，我肚子痛。')),
    (NINE + '/Rukai/Maolin_Rukai.xml', '281'): (
        'denga ni(cengla daderane).', '再見了（路上小心）。',
        ('denga ni.', '再見了。'), ('cengla daderane.', '路上小心。')),
}
# Of the sentences above, those whose text the site has since rewritten to part 1 alone
# (r10-r3, "Take all 248, after the site's recordings are downloaded and checked").
SITE_REWROTE_TO_PART1 = {(NINE + '/Puyuma/Zhiben_Puyuma.xml', '663')}
EDGE = '.,!?;:"“”'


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


def split_token(tok):
    """'kmal/kmayal.' -> ('', ['kmal', 'kmayal'], '.'); punctuation at the edges stays outside."""
    lead = len(tok) - len(tok.lstrip(EDGE))
    trail = len(tok) - len(tok.rstrip(EDGE))
    core = tok[lead:len(tok) - trail]
    return tok[:lead], core.split('/'), tok[len(tok) - trail:]


def slash_tokens(text):
    """Slash alternatives in text: (token, lead, parts, trail, kind). Digits = not an alternative."""
    out = []
    for tok in SLASH_TOKEN.findall(text or ''):
        lead, parts, trail = split_token(tok)
        if len(parts) < 2 or not all(parts) or any(ch.isdigit() for ch in tok) or '://' in tok or 'www.' in tok:
            continue
        kind = 'variant' if all(is_variant(parts[0], p) for p in parts[1:]) else 'different'
        out.append((tok, lead, parts, trail, kind))
    return out


def base_form(el):
    hits = [f for f in el.findall('FORM') if f.get('kindOf') == 'original' and f.get('ver') is None]
    if len(hits) != 1:
        sys.exit(f'{el.tag} id={el.get("id")!r}: expected one original base FORM, found {len(hits)}')
    return hits[0]


def refuse_derived_tiers(el, where):
    if el.find("FORM[@kindOf='standard']") is not None or el.findall('.//PHON'):
        sys.exit(f'{where}: a standard FORM or PHON already exists; this step must run before step 11')


def add_alts(el, alts):
    form = base_form(el)
    anchor = form
    for alt in alts:
        new = etree.Element('FORM', kindOf='original', ver='alt')
        new.text = alt
        new.tail = form.tail
        anchor.addnext(new)
        anchor = new


def pick(parts, i):
    return parts[min(i, len(parts) - 1)]


def apply_slashes(text, i):
    """Text for option i: a variant takes x; a different-word slash takes option i."""
    out = text
    for tok, lead, parts, trail, kind in slash_tokens(text):
        out = out.replace(tok, lead + (parts[0] if kind == 'variant' else pick(parts, i)) + trail, 1)
    return out


def variant_alts(text):
    """The ver="alt" readings of text's spelling-variant slashes (each other form in turn)."""
    toks = [t for t in slash_tokens(text) if t[4] == 'variant']
    if not toks:
        return []
    n = max(len(t[2]) for t in toks) - 1
    alts = []
    for k in range(1, n + 1):
        out = text
        for tok, lead, parts, trail, kind in slash_tokens(text):
            out = out.replace(tok, lead + (pick(parts, k) if kind == 'variant' else parts[0]) + trail, 1)
        alts.append(out)
    return alts


class Leftover:
    """Recordings that no longer belong to any sentence: moved to the top of TEXT."""
    def __init__(self, root):
        self.root = root
        self.count = 0

    def take(self, audio):
        audio.getparent().remove(audio)
        first_s = self.root.find('S')
        audio.tail = '\n    '
        first_s.addprevious(audio)
        self.count += 1


def paren_options(w_text):
    """'A(B)' -> ('A', 'B', sep); '(B)' -> ('', 'B', '')."""
    m = PAREN_W.match(w_text or '')
    return (m.group(1), m.group(3), m.group(2)) if m else None


def build_option(s, i, n, rel, leftover, log, paren_words):
    """Return a deep copy of S as option i of n (0 = the first)."""
    new = copy.deepcopy(s)
    suffix = '' if i == 0 else ('-alt' if i == 1 else f'-alt{i}')
    new.set('id', s.get('id') + suffix)
    sform = base_form(new)
    text = sform.text or ''
    # sentence text: brackets first, then slashes
    for w in s.findall('W'):
        wt = base_form(w).text or ''
        if w.get('id') not in paren_words:
            continue
        a, b, sep = paren_options(wt)
        group = f'{sep}({b})'
        if a and (a + group) in text:                    # "nitu balivun(nitu mahlis)"
            text = text.replace(a + group, a if i == 0 else b, 1)
        elif not a:                                       # "(ikadalraman)" after its own word row
            prev = w.getprevious()
            pa = base_form(prev).text or ''
            if (pa + group) not in text:
                sys.exit(f'{rel} S {s.get("id")}: cannot find {pa + group!r} in the sentence')
            text = text.replace(pa + group, pa if i == 0 else b, 1)
        else:                                             # the sentence's bracket is wider: "x y z(b c d)"
            inside = re.search(r'\(([^()]+)\)', text).group(1)
            k = len(inside.split())
            words = text[:text.index('(')].split(' ')
            span = ' '.join(words[-k:])
            if not text.count('(') == 1:
                sys.exit(f'{rel} S {s.get("id")}: unexpected brackets in {text!r}')
            text = text.replace(span + '(' + inside + ')', span if i == 0 else inside, 1)
    text = apply_slashes(text, i)
    sform.text = text
    for alt in reversed([f for f in new.findall('FORM') if f.get('ver') == 'alt']):
        new.remove(alt)
    if not new.findall('W'):
        alts = variant_alts(apply_slashes_keep_variants(base_form(s).text or '', i))
        add_alts(new, alts)
    # recordings: the sentence's own
    a = new.find('AUDIO')
    if a is not None:
        new.remove(a)
    # word rows
    drop = set()
    ws = new.findall('W')
    for j, w in enumerate(ws):
        wf = base_form(w)
        wt = wf.text or ''
        changes = False
        if w.get('id') in paren_words:
            a_, b_, _ = paren_options(wt)
            if not a_ and i == 0:
                drop.add(j)
            elif not a_:
                wf.text = b_
                drop.add(j - 1)
            else:
                wf.text = a_ if i == 0 else b_
            changes = True
        else:
            toks = slash_tokens(wt)
            if any(t[4] == 'different' for t in toks):
                changes = True
            if toks:
                wf.text = apply_slashes(wt, i)
                add_alts(w, variant_alts(apply_slashes_keep_variants(wt, i)))
        if changes or i:
            wa = w.find('AUDIO')
            if wa is not None:
                w.remove(wa)
        if i:
            w.set('id', w.get('id') + suffix)
    for j in sorted(drop, reverse=True):
        new.remove(ws[j])
    log.append((rel, s.get('id'), new.get('id'), f'sentence: option {i + 1} of {n}', base_form(s).text or '', text))
    return new


def apply_slashes_keep_variants(text, i):
    """Different-word slashes take option i; spelling-variant slashes stay as printed."""
    out = text
    for tok, lead, parts, trail, kind in slash_tokens(text):
        if kind == 'different':
            out = out.replace(tok, lead + pick(parts, i) + trail, 1)
    return out


def bracket_only_in_s(s, rel, log):
    """Put the sentence's "x(y)" into the word rows (BRACKET_ONLY_IN_S)."""
    spec = BRACKET_ONLY_IN_S.get((rel, s.get('id')))
    if not spec:
        return
    kind, wid, y = spec
    w = [x for x in s.findall('W') if x.get('id') == wid]
    if len(w) != 1:
        sys.exit(f'{rel} S {s.get("id")}: no single word row {wid}')
    wf = base_form(w[0])
    old = wf.text
    if kind == 'own-row':
        if old != y:
            sys.exit(f'{rel} S {s.get("id")}: word row {wid} reads {old!r}, expected {y!r}')
        wf.text = f'({y})'
    else:
        if f'{old}({y})' not in (base_form(s).text or ''):
            sys.exit(f'{rel} S {s.get("id")}: {old}({y}) not in the sentence')
        wf.text = f'{old}({y})'
    log.append((rel, s.get('id'), wid, 'word: bracket only in the sentence, put in the word row', old, wf.text))


def bracket_two_parts(s, rel, leftover, log, counts):
    """Split a sentence into the two parts of BRACKET_TWO_PARTS. True if it did."""
    spec = BRACKET_TWO_PARTS.get((rel, s.get('id')))
    if not spec:
        return False
    printed, printed_zho, parts = spec[0], spec[1], spec[2:]
    where = f'{rel} S {s.get("id")}'
    refuse_derived_tiers(s, where)
    if (rel, s.get('id')) in SITE_REWROTE_TO_PART1 and (base_form(s).text or '') == parts[0][0]:
        # r10-r3 put the site's sentence in, and the site's sentence is part 1 alone:
        # part 1 keeps its own Chinese (r6); the site has no part 2, so none is made.
        zho = [t for t in s.findall('TRANSL') if t.get('{http://www.w3.org/XML/1998/namespace}lang') == 'zho']
        if len(s.findall('TRANSL')) != 1 or len(zho) != 1 or zho[0].text != printed_zho:
            sys.exit(f'{where}: expected one TRANSL, zho {printed_zho!r}')
        zho[0].text = parts[0][1]
        log.append((rel, s.get('id'), s.get('id'), 'sentence: the site now has part 1 only (r10-r3); its Chinese (r6)',
                    printed_zho, parts[0][1]))
        counts['sentences the site rewrote to part 1 only: Chinese of part 1'] += 1
        return True
    if (base_form(s).text or '') != printed:
        sys.exit(f'{where}: reads {base_form(s).text!r}, expected {printed!r}')
    zho = [t for t in s.findall('TRANSL') if t.get('{http://www.w3.org/XML/1998/namespace}lang') == 'zho']
    if len(s.findall('TRANSL')) != 1 or len(zho) != 1 or zho[0].text != printed_zho:
        sys.exit(f'{where}: expected one TRANSL, zho {printed_zho!r}')
    words = s.findall('W')
    wanted = [[w.strip(EDGE) for w in p[0].split()] for p in parts]
    if [base_form(w).text for w in words] != wanted[0] + wanted[1]:
        sys.exit(f'{where}: word rows {[base_form(w).text for w in words]} do not match the parts')
    sa = s.find('AUDIO')
    if sa is not None:
        leftover.take(sa)
    new = []
    k = len(wanted[0])
    for n, ((form, zh), ws) in enumerate(zip(parts, (words[:k], words[k:]))):
        part = copy.deepcopy(s)
        part.set('id', s.get('id') + ('' if n == 0 else '-part2'))
        base_form(part).text = form
        part.find('TRANSL').text = zh
        keep = {w.get('id') for w in ws}
        for w in part.findall('W'):
            if w.get('id') not in keep:
                part.remove(w)
        log.append((rel, s.get('id'), part.get('id'), f'sentence: bracket part {n + 1} of 2 (r6)', printed, form))
        new.append(part)
    parent = s.getparent()
    idx = parent.index(s)
    for n, part in enumerate(new):
        part.tail = s.tail
        parent.insert(idx + n, part)
    parent.remove(s)
    counts['sentences split in two at a bracket'] += 1
    return True


def resolve_sentence(s, rel, root, leftover, log, counts):
    sform = base_form(s)
    text = sform.text or ''
    words = s.findall('W')
    paren_words = set()
    if rel.startswith(NINE):
        for w in words:
            wt = base_form(w).text or ''
            if OPTIONAL_A.match(wt) or wt == TEANG[0]:
                continue
            if paren_options(wt):
                paren_words.add(w.get('id'))
    toks = slash_tokens(text)
    word_toks = [t for w in words for t in slash_tokens(base_form(w).text)]
    different = [t for t in toks + word_toks if t[4] == 'different']
    if not toks and not word_toks and not paren_words:
        return
    refuse_derived_tiers(s, f'{rel} S {s.get("id")}')
    if not different and not paren_words:
        # spelling variants only
        sform.text = apply_slashes(text, 0)
        for w in words:
            wf = base_form(w)
            wt = wf.text or ''
            if slash_tokens(wt):
                wf.text = apply_slashes(wt, 0)
                alts = variant_alts(wt)
                add_alts(w, alts)
                log.append((rel, s.get('id'), w.get('id'), 'word: slash spelling variant', wt, wf.text + ' | alt: ' + ' | '.join(alts)))
        if not words:
            alts = variant_alts(text)
            add_alts(s, alts)
            log.append((rel, s.get('id'), '', 'sentence without word rows: x, ver="alt" y', text, sform.text + ' | alt: ' + ' | '.join(alts)))
        else:
            log.append((rel, s.get('id'), '', 'sentence: takes the first form', text, sform.text))
        counts['sentences: spelling variants only'] += 1
        return
    n = max([len(t[2]) for t in different] + [2 if paren_words else 1])
    # recordings that leave: the sentence's, and those of the words that change
    sa = s.find('AUDIO')
    if sa is not None:
        leftover.take(sa)
    for w in words:
        wt = base_form(w).text or ''
        if w.get('id') in paren_words or any(t[4] == 'different' for t in slash_tokens(wt)):
            wa = w.find('AUDIO')
            if wa is not None:
                leftover.take(wa)
    options = [build_option(s, i, n, rel, leftover, log, paren_words) for i in range(n)]
    parent = s.getparent()
    idx = parent.index(s)
    tail = s.tail
    parent.remove(s)
    for k, o in enumerate(options):
        o.tail = tail
        parent.insert(idx + k, o)
    counts['sentences split'] += 1
    counts['sentences made by splitting'] += n


def resolve_optional_a(s, rel, log):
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
        add_alts(w, ['a' + x])
        log.append((rel, s.get('id'), w.get('id'), 'word: (a)X -> X, ver="alt" aX', old_w, x + ' | alt: a' + x))
        old_s = sform.text or ''
        if old_s.count('(a)') != 1:
            sys.exit(f'{rel} S {s.get("id")}: expected one "(a)" in the sentence, found {old_s.count("(a)")}')
        sform.text = old_s.replace('(a)', '', 1)
        log.append((rel, s.get('id'), '', 'sentence: (a)X -> X', old_s, sform.text))


def resolve_teang(s, rel, log):
    sform = base_form(s)
    if TEANG[0] not in (sform.text or ''):
        return
    old = sform.text
    sform.text = old.replace(TEANG[0], TEANG[1], 1)
    sform.set('notes', TEANG[2])
    log.append((rel, s.get('id'), '', 'sentence: bracketed translation -> notes', old, sform.text + f' | notes="{TEANG[2]}"'))
    for w in s.findall('W'):
        wf = base_form(w)
        if wf.text == TEANG[0]:
            wf.text = TEANG[1]
            wf.set('notes', TEANG[2])
            log.append((rel, s.get('id'), w.get('id'), 'word: bracketed translation -> notes', TEANG[0], TEANG[1] + f' | notes="{TEANG[2]}"'))


def drop_punctuation_words(root, rel, leftover, log):
    dropped = 0
    for s in list(root.iter('S')):
        for w in s.findall('W'):
            if has_letter_or_digit(base_form(w).text):
                continue
            audio = w.find('AUDIO')
            log.append((rel, s.get('id'), w.get('id'), 'word: punctuation only, dropped'
                        + ('; recording -> untranscribed' if audio is not None else ''),
                        base_form(w).text or '', ''))
            if audio is not None:
                leftover.take(audio)
            prev = w.getprevious()
            if prev is not None:
                prev.tail = w.tail
            s.remove(w)
            dropped += 1
    return dropped


def word_list_test(xml_dir, path):
    """split_word_lists.py's own test: is this S a word-list row?"""
    section = Path(path).relative_to(xml_dir).parts[0]
    if section == swl.VOCABULARY:
        return lambda s: True
    if section in swl.CSV_SECTIONS:
        editions = {name.strip('_'): number for number, name in edition_names().items()}
        rows = swl.csv_word_rows(swl.CSV_SECTIONS[section], swl.edition_of(Path(path), editions))
        return lambda s: (m := re.match(r'\d+', s.get('id') or '')) is not None and int(m.group()) in rows
    if section in swl.ITEM_SECTIONS:
        keys = swl.item_word_keys(swl.ITEM_SECTIONS[section])
        return lambda s: '_'.join((s.get('id') or '').split('_')[:2]) in keys
    return lambda s: False


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--xml-dir', required=True)
    ap.add_argument('--report', help='TSV of every change')
    args = ap.parse_args()
    xml_dir = Path(args.xml_dir).resolve()
    log = []
    counts = {'files changed': 0, 'words dropped': 0, 'recordings -> untranscribed': 0,
              'sentences: spelling variants only': 0, 'sentences split': 0, 'sentences made by splitting': 0,
              'sentences: space before ; : ! ? , removed': 0, 'sentences split in two at a bracket': 0,
              'sentences the site rewrote to part 1 only: Chinese of part 1': 0}
    for path in sorted(glob.glob(str(xml_dir / '**' / '*.xml'), recursive=True)):
        rel = os.path.relpath(path, xml_dir)
        tree = etree.parse(path)
        root = tree.getroot()
        before = len(log)
        leftover = Leftover(root)
        counts['words dropped'] += drop_punctuation_words(root, rel, leftover, log)
        is_word = word_list_test(xml_dir, path)
        for s in list(root.iter('S')):
            if is_word(s):
                continue
            if rel.startswith(NINE):
                if bracket_two_parts(s, rel, leftover, log, counts):
                    continue
                resolve_teang(s, rel, log)
                resolve_optional_a(s, rel, log)
                bracket_only_in_s(s, rel, log)
            resolve_sentence(s, rel, root, leftover, log, counts)
        for s in root.iter('S'):
            for f in s.findall('FORM'):
                if f.get('kindOf') == 'original' and f.text and SPACE_BEFORE.search(f.text):
                    old = f.text
                    if GLUED.search(old):
                        log.append((rel, s.get('id'), '', 'sentence: space moved after ; : ! ? ,', old, GLUED.sub(r'\1\2 ', old)))
                    f.text = SPACE_BEFORE.sub('', GLUED.sub(r'\1\2 ', old))
                    log.append((rel, s.get('id'), '', 'sentence: space before ; : ! ? , removed', old, f.text))
                    counts['sentences: space before ; : ! ? , removed'] += 1
        counts['recordings -> untranscribed'] += leftover.count
        if len(log) > before:
            counts['files changed'] += 1
            tree.write(path, encoding='utf-8', xml_declaration=True)
    kinds = {}
    for row in log:
        k = re.sub(r'option \d+ of \d+', 'option k of n', row[3])
        kinds[k] = kinds.get(k, 0) + 1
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
