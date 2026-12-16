#!/usr/bin/env python3
"""Put the ePark website's current text into the original tier where the maintainer ruled to take it. Runs after
the audio layer (step 8b), before the alternatives step (10b); the later steps (10b, 10c, 14 clean_xml) treat the
new text like any other.

site_text.tsv (path, s_id, ruling, published, site, site_words) holds every such sentence: the text FormosanBank
published, the site's text (2026-12-11 site comparison; nine-level: the 2026-12-12 fetch of levels 1-9) with the
site's curly apostrophes and quotation marks written straight, and for nine-level sentences the site's word list
as JSON [[form, Chinese], ...] (punctuation-only words left out, as in step 10b).

A row applies when the sentence's original FORM is the published text, or differs from it only in whitespace or
punctuation (this step runs before the cleaning steps that respace and tidy punctuation, e.g. Sakizaya 'Kolas, :"'
published as 'Kolas: "'), or when the published text was cut short at a quotation mark and the build now has the
whole sentence (Duda Seediq S 2, published 'Tpuyaq nami rmngaw kana, :Mputsa'). A sentence whose letters already
are the site's is counted and left alone; anything else stops the build. The printout counts each kind of match.

The maintainer's words (decision page "ePark Update List"):
- r6-h (2026-12-11): "The Duda Seediq corrections should be used." (1,392 sentences)
- r10-h (2026-12-13): chose "Take the site's Ortho113 spelling into the original tier for these 1,815 sentences
  (as for Duda Seediq)": Bunun, Nanwang Puyuma and Sakizaya sentences whose only change is the 2024 spelling.
- r9-m (2026-12-13): "Go ahead and accept the 121 from the register." (ePark's own correction registers)
- r10-m2 (2026-12-13): chose "Take all 1,168" (756 here; the other 412 are in the vocabulary section and are taken
  by the vocabulary step)
- nine-level, levels 1-9 only (r8-n: "Only use levels 1-9, which we were previously given permission for."):
  r10-r1 chose "Take the 136 improvements, keeping our straight quote marks; keep ours for the other 93", note "But
  be careful about glottal stops. Obviously we are still using '."; r10-r2 chose "Take all except Wutai Rukai"
  (1,243); r11-wr chose "Take the site's text for all 332" (Wutai Rukai). The card said: "Taking a sentence means
  taking the site's word list for it too."
- r10-r3 (2026-12-13) chose "Take all 248, after the site's recordings are downloaded and checked": the 248
  nine-level sentences the site rewrote (text and word list here; their recordings in step 8e2,
  apply_rewritten_recordings.py).
- Missed site changes (decision page "ePark re-port: build questions", round 10, 2026-12-15): the 2026-12-11
  comparison covered only some dialects of the culture, contextual-language, reading-writing and essay sections; the
  2026-12-12 scrape covers all 42, and these rows come from it. r10-site-spell chose "Apply r10-h to these too (take
  the site's text)" (1,854, 2024 spelling only); r10-site-other chose "Take them all, as r10-m2" (1,815 other letter
  changes); r10-site-wdiv chose "Take the site's word division" (291); r10-site-punct chose "Take only the 9
  improvements and 34 quote fixes, as r10-r1" (43 of the 3,605 punctuation-only changes; of the rest, 3,045 end
  identical after cleaning and 517 are not taken). One more Duda Seediq sentence is under r6-h.
Other punctuation-only and spacing-only differences are not taken (no ruling takes them). The site's text is
trimmed and runs of spaces made one, and in a site word row (one word) the spaces around a slash are dropped, in the
word and in the sentence ('mimia / mimza' -> 'mimia/mimza', Tsou S 9), so step 10b treats it like any other slash
alternative; the maintainer's words on the vocabulary card r13-v-space: "spaces at the edges and around / are not
text". A slash between phrases of a sentence without word rows stays as the site writes it.

Word rows of a nine-level sentence are rebuilt from the site's word list, in the site's order. The old rows and the
site's words are aligned in order: a group of one to three old words faces a group of one to three site words when
their letters are equal or a spelling variant by the 25% rule (as in step 10c); one old word facing one site word
that is neither, or a differing word at the same place inside a group of as many old as site words, is a word the
site replaced or respelled in place; any other word is unpaired. The alignment has the lowest cost (an unpaired or respelled
word 1, each word of a group beyond one a side 1/2: joining 'la' + 'pakalrwalrumale' beats leaving 'la' unpaired,
a group of three old and two site words loses to leaving one word unpaired), then the fewest letter differences
inside matching groups, then the most one-to-one pairs. A recording stays on a word row only when its old
word faces exactly that site word (one to one, or identical at the same place inside a group of as many old as site
words): a recording of 'pakalrwalrumale' is not put on the site's 'lapakalrualrumale' (old 'la' + 'pakalrwalrumale'),
and a word the site replaced or respelled in place does not keep its recording. A row that keeps its recording keeps its id; a new row gets the
next number after the sentence's highest (S 920's rows are 920-921 ... 920-925, a new row is 920-926). Each row takes
the site's form, and its Chinese where the site gives one. Recordings of old rows that stay on no row become
untranscribed audio (r2-d: "That audio should still be used as untranscribed audio.").

    python apply_site_text.py --xml-dir Final_XML --table site_text.tsv
"""
import argparse, collections, csv, functools, json, os, re, sys, unicodedata
from pathlib import Path
from lxml import etree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from resolve_alternatives import lev  # noqa: E402

XL = '{http://www.w3.org/XML/1998/namespace}lang'


def letters(t):
    t = unicodedata.normalize('NFKC', t or '')
    t = re.sub(r"[’‘ʼ`]", "'", t)
    return ''.join(c for c in t.lower() if c.isalnum() or c == "'")


def nospace(t):
    return re.sub(r'\s+', '', t or '')


def tidy(t):
    """Spaces are not text (r13-v-space: "spaces at the edges and around / are not text"): trimmed, runs made one."""
    return re.sub(r'\s+', ' ', t or '').strip()


def wnorm(t):
    return ''.join(c for c in (t or '').lower() if unicodedata.category(c)[0] in 'LN')


def matches(a, b):
    if a == b:
        return True
    d = lev(a, b)
    return bool(a and b and d < 0.25 * len(a) and d < 0.25 * len(b))


def align(old, new):
    """(pairs, respelled): pairs maps an old word's index to the site word whose recording it is (see the module
    docstring); respelled maps an old word's index to the site word that respells it in place. Cost, in halves: an
    unpaired or respelled word 2, each word of a matching group beyond one a side 1; then the fewest letter
    differences inside matching groups; then the most pairs."""
    O, N = [wnorm(x) for x in old], [wnorm(x) for x in new]

    @functools.lru_cache(None)
    def f(i, j):
        # (cost, letter differences, -pairs, pairs, respelled) for O[i:], N[j:]
        if i == len(O) or j == len(N):
            return (2 * (len(O) - i + len(N) - j), 0, 0, (), ())
        c, d, p, ps, rs = f(i + 1, j)
        cands = [(c + 2, d, p, ps, rs)]
        c, d, p, ps, rs = f(i, j + 1)
        cands.append((c + 2, d, p, ps, rs))
        c, d, p, ps, rs = f(i + 1, j + 1)
        cands.append((c + 2, d, p, ps, ((i, j),) + rs))
        for a in range(1, 4):
            for b in range(1, 4):
                if i + a <= len(O) and j + b <= len(N) and matches(''.join(O[i:i + a]), ''.join(N[j:j + b])):
                    c, d, p, ps, rs = f(i + a, j + b)
                    d += lev(''.join(O[i:i + a]), ''.join(N[j:j + b]))
                    if a == b == 1:
                        cands.append((c, d, p - 1, ((i, j),) + ps, rs))
                        continue
                    same = tuple((i + k, j + k) for k in range(a) if a == b and O[i + k] == N[j + k])
                    diff = tuple((i + k, j + k) for k in range(a) if a == b and O[i + k] != N[j + k])
                    cands.append((c + a + b - 2, d, p - len(same), same + ps, diff + rs))
        return min(cands, key=lambda x: x[:3])
    _, _, _, ps, rs = f(0, 0)
    return dict(ps), dict(rs)


def base_original(el):
    f = [x for x in el.findall('FORM') if x.get('kindOf') == 'original' and not x.get('ver')]
    return f[0] if len(f) == 1 else None


def set_zho(el, text):
    if not text:
        return
    t = [x for x in el.findall('TRANSL') if x.get(XL) == 'zho']
    if t:
        t[0].text = text
    else:
        x = etree.SubElement(el, 'TRANSL')
        x.set(XL, 'zho')
        x.text = text
        x.tail = el[-2].tail if len(el) > 1 else None


def take_words(s, words, root, counts):
    ws = s.findall('W')
    if not ws or not words:
        return
    pairs, respelled = align([base_original(w).text for w in ws], [f for f, _ in words])
    counts['word rows replaced or respelled by the site in place (recording not kept)'] += len(respelled)
    nums = [int(w.get('id').rsplit('-', 1)[1]) for w in ws]
    nxt = max(nums) + 1
    anchor = ws[0].getprevious()
    tail = ws[0].tail
    inner, close = ws[0].text, ws[0][-1].tail
    for i, w in enumerate(ws):
        if i not in pairs:
            for au in w.findall('AUDIO'):
                w.remove(au)
                au.tail = '\n    '
                root.find('S').addprevious(au)
                counts['word recordings -> untranscribed'] += 1
        s.remove(w)
    inv = {j: i for i, j in pairs.items()}
    new = []
    for j, (form, zho) in enumerate(words):
        if j in inv:
            w = ws[inv[j]]
            counts['word rows keeping their recording and id'] += 1
        else:
            w = etree.Element('W')
            w.set('id', f'{s.get("id")}-{nxt}')
            nxt += 1
            f = etree.SubElement(w, 'FORM')
            f.set('kindOf', 'original')
            counts['word rows new (no recording)'] += 1
        base_original(w).text = form
        set_zho(w, zho)
        if j not in inv:  # indent a new row like the old ones
            w.text = inner
            for k, x in enumerate(w):
                x.tail = inner if k < len(w) - 1 else close
        w.tail = tail
        new.append(w)
    pos = list(s).index(anchor) + 1 if anchor is not None else 0
    for k, w in enumerate(new):
        s.insert(pos + k, w)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--xml-dir', required=True)
    ap.add_argument('--table', required=True)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.table, encoding='utf-8', newline=''), delimiter='\t', quoting=csv.QUOTE_NONE))
    by_path = collections.defaultdict(list)
    for r in rows:
        by_path[r['path']].append(r)
    counts = collections.Counter()
    for rel, rs in sorted(by_path.items()):
        path = Path(a.xml_dir) / rel
        tree = etree.parse(str(path))
        root = tree.getroot()
        sents = {s.get('id'): s for s in root.iter('S')}
        for r in rs:
            s = sents.get(r['s_id'])
            f = None if s is None else base_original(s)
            if f is None:
                sys.exit(f'{rel} S {r["s_id"]}: no sentence with one original FORM')
            now, pub = letters(f.text), letters(r['published'])
            if f.text == r['published']:
                how = 'same text'
            elif nospace(f.text) == nospace(r['published']):
                how = 'same but for spacing'
            elif now == pub:
                how = 'same letters, punctuation not yet cleaned'
            elif len(pub) >= 5 and now.startswith(pub) and not letters(r['site']).startswith(now):
                how = 'published text was cut short at a quotation mark'
            else:
                how = None
            if how:
                text, words = tidy(r['site']), [[tidy(w), z] for w, z in json.loads(r['site_words'] or '[]')]
                for k, (w, z) in enumerate(words):
                    if re.search(r'\s/|/\s', w):  # one word row: its slash joins spellings of one word
                        parts = [x.strip() for x in w.split('/')]
                        text, n = re.subn(r'\s*/\s*'.join(map(re.escape, parts)), '/'.join(parts), text)
                        words[k][0] = '/'.join(parts)
                        counts['word slash written without spaces (word, and the sentence ' + str(n) + 'x)'] += 1
                if text != r['site']:
                    counts['site text tidied (spaces)'] += 1
                f.text = text
                counts[r['ruling']] += 1
                counts['matched: ' + how] += 1
                if words:
                    take_words(s, words, root, counts)
            elif letters(f.text) == letters(r['site']) and not r.get('site_words'):
                counts['already the site\'s letters'] += 1
            else:
                sys.exit(f'{rel} S {r["s_id"]}: original FORM is not the published text:\n'
                         f'  now:       {f.text}\n  published: {r["published"]}\n  site:      {r["site"]}')
        tree.write(str(path), encoding='utf-8', xml_declaration=True)
    print('site text taken: ' + '; '.join(f'{k} {v}' for k, v in sorted(counts.items())))


if __name__ == '__main__':
    main()
