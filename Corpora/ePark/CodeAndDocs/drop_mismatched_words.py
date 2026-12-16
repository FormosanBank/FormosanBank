#!/usr/bin/env python3
"""Drop the word rows of nine-level sentences whose word rows are not the sentence's words. Runs after
resolve_alternatives.py (step 10b), on the original tier, before the standard tier exists (step 11).

The maintainer's words (decision page "ePark Update List", card r9-a, 2026-12-13): chose "Keep the word tier;
drop the words only in the 31 sentences whose words are different words". The 31 came from a rough sort; the
build finds them with this written rule instead, and the pull request lists every sentence it drops words from.
A dropped word's recording becomes untranscribed audio (r2-d: "That audio should still be used as untranscribed
audio."): it is moved to the top of TEXT, and untranscribed_companions.py (step 16b) moves it to a file of its own.

The rule. Both sides are compared as lists of words written with letters and digits only, lower case (so
punctuation, capitals, ' and ^ do not count). A leading speaker label in the sentence ("Lituk:") is set aside
when that leaves fewer words unpaired (the word rows may or may not include it). The word rows match the sentence when every word on both sides is
paired, in order, where a group of one to three words on one side may pair with a group of one to three on the
other (word division) and a pair matches when it is equal or a spelling variant by the 25% rule (r14-alt: "a";
resolve_alternatives.is_variant's edit distance test). If any word on either side is left unpaired, the word
rows are dropped. Word-list rows (split_word_lists.py's tests) are left alone.

    python drop_mismatched_words.py --xml-dir Final_XML [--report drops.tsv]
"""
import argparse, csv, functools, glob, os, sys, unicodedata
from pathlib import Path
from lxml import etree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from resolve_alternatives import lev, word_list_test  # noqa: E402

NINE = 'jiu_jie_jiao_cai_nine_level_materials'


def base_original(el):
    f = [x for x in el.findall('FORM') if x.get('kindOf') == 'original' and not x.get('ver')]
    return (f[0].text or '') if f else ''


def norm(t):
    return ''.join(c for c in t.lower() if unicodedata.category(c)[0] in 'LN')


def matches(a, b):
    if a == b:
        return True
    d = lev(a, b)
    return bool(a and b and d < 0.25 * len(a) and d < 0.25 * len(b))


def unpaired(S, W):
    """Fewest words left unpaired when groups of 1-3 words pair in order."""
    @functools.lru_cache(None)
    def f(i, j):
        if i == len(S):
            return len(W) - j
        if j == len(W):
            return len(S) - i
        best = min(1 + f(i + 1, j), 1 + f(i, j + 1))
        for a in range(1, 4):
            for b in range(1, 4):
                if i + a <= len(S) and j + b <= len(W) and matches(''.join(S[i:i + a]), ''.join(W[j:j + b])):
                    best = min(best, f(i + a, j + b))
        return best
    return f(0, 0)


def sentence_words(s):
    """The sentence's words; with a leading speaker label ("Lituk:"), also the words without it."""
    st = base_original(s).split()
    full = tuple(n for n in map(norm, st) if n)
    if st and st[0].endswith(':'):
        return [full, tuple(n for n in map(norm, st[1:]) if n)]
    return [full]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--xml-dir', required=True)
    ap.add_argument('--report')
    a = ap.parse_args()
    rows, n_words, n_audio = [], 0, 0
    xml_dir = Path(a.xml_dir).resolve()
    for path in sorted(glob.glob(str(xml_dir / NINE / '**' / '*.xml'), recursive=True)):   # incl. Seediq/East_Toda/
        tree = etree.parse(path)
        root = tree.getroot()
        is_word = word_list_test(xml_dir, path)
        changed = False
        for s in root.findall('S'):
            ws = s.findall('W')
            if not ws or is_word(s):
                continue
            wt = [base_original(w) for w in ws]
            W = tuple(n for n in map(norm, wt) if n)
            alts = sentence_words(s)
            if any(S == W or ''.join(S) == ''.join(W) for S in alts):
                continue
            u = min(unpaired(S, W) for S in alts)
            if u == 0:
                continue
            for w in ws:
                for au in w.iter('AUDIO'):
                    au.getparent().remove(au)
                    au.tail = '\n    '
                    root.find('S').addprevious(au)
                    n_audio += 1
                s.remove(w)
            n_words += len(ws)
            changed = True
            rows.append([os.path.relpath(path, xml_dir), s.get('id'), u, base_original(s), ' | '.join(wt)])
        if changed:
            tree.write(path, encoding='utf-8', xml_declaration=True)
    if a.report:
        with open(a.report, 'w', encoding='utf-8', newline='') as f:
            w = csv.writer(f, delimiter='\t', lineterminator='\n')
            w.writerow(['path', 's_id', 'unpaired_words', 'sentence', 'word_rows'])
            w.writerows(rows)
    print(f'nine-level sentences whose word rows were dropped: {len(rows)}; word rows dropped: {n_words}; '
          f'their recordings -> untranscribed: {n_audio}')
    for r in rows:
        print('  ', r[0], 'S', r[1], f'({r[2]} unpaired)')


if __name__ == '__main__':
    main()
