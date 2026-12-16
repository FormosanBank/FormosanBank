#!/usr/bin/env python3
"""The site's recordings for the 248 nine-level sentences the ePark website rewrote. Runs right after step 8e
(apply_word_recordings.py); step 8c (apply_site_text.py, rows with ruling r10-r3) has already put the site's text and
word list on these sentences.

The maintainer's words (decision page "ePark Update List", card r10-r3, 2026-12-13): chose "Take all 248, after the
site's recordings are downloaded and checked". The recordings were downloaded on the Mac (2026-12-15,
claudeplans/2026-12-15-epark-mac-batch) and checked (every file decodes and is longer than 0.1 s; 171 that the site
serves as MP3 under a .wav name were converted to WAV) by claudeplans/2026-12-16-epark-rewritten/gen_rewritten.py.

rewritten_recordings.tsv has one row per recording: index 0 is the sentence, index k the k-th word with letters in
the site's word list (the word rows step 8c built, in the same order). For each of the 248 sentences:
- every recording the sentence and its words had before is moved to the top of TEXT, so step 16b
  (untranscribed_companions.py) puts it in the <name>_untranscribed.xml file (card r2-d: "Keep sentence and word
  clips"; "That audio should still be used as untranscribed audio.");
- the sentence and each word get the site's recording: file <subcorpus>_<dialect>_<S id>[_wNN]_2026.wav (the S keeps
  its id, so its old file name stays with the old recording), the site URL, start 0, end its length;
- a word the site gives no recording (3) gets none.
Anything unexpected (sentence missing; word count or a word's letters not as in the table) stops the build.

    python apply_rewritten_recordings.py --xml-dir Final_XML --table rewritten_recordings.tsv
"""
import argparse, collections, csv, sys, unicodedata
from pathlib import Path
from lxml import etree

SUB = 'jiu_jie_jiao_cai_nine_level_materials'


def letters(t):
    return ''.join(c for c in unicodedata.normalize('NFC', t or '').lower() if unicodedata.category(c)[0] in 'LN')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--xml-dir', required=True)
    ap.add_argument('--table', required=True)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.table, encoding='utf-8', newline=''), delimiter='\t'))
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows:
        by[r['xml']][r['s_id']].append(r)
    c, errors = collections.Counter(), []
    for rel, sents in sorted(by.items()):
        path = Path(a.xml_dir) / SUB / rel
        tree = etree.parse(str(path))
        root = tree.getroot()
        index = {s.get('id'): s for s in root.iter('S')}
        moved = []
        for sid, rs in sents.items():
            s = index.get(sid)
            if s is None:
                errors.append(f'{rel} S {sid}: not found'); continue
            words = s.findall('W')
            rs = sorted(rs, key=lambda r: int(r['index']))
            if len(rs) - 1 != len(words):
                errors.append(f'{rel} S {sid}: {len(words)} word rows, table has {len(rs) - 1}'); continue
            for w, r in zip(words, rs[1:]):
                f = w.find("FORM[@kindOf='original']")
                if letters(f.text if f is not None else '') != letters(r['site_form']):
                    errors.append(f'{rel} S {sid} W {w.get("id")}: {f.text if f is not None else None!r} '
                                  f'vs table {r["site_form"]!r}')
            if errors:
                continue
            for el, r in zip([s] + words, rs):
                for au in el.findall('AUDIO'):
                    el.remove(au); moved.append(au); c['old recording -> untranscribed'] += 1
                if not r['file']:
                    c['no site recording (word)'] += 1; continue
                etree.SubElement(el, 'AUDIO', file=r['file'], url=r['url'], start='0', end=r['end'])  # last, as in the corpus
                c['site recording on the sentence' if r['index'] == '0' else 'site recording on a word'] += 1
        for au in reversed(moved):
            au.tail = None
            root.insert(0, au)
        tree.write(str(path), encoding='UTF-8', xml_declaration=True)
    if errors:
        print('\n'.join(errors[:40]))
        sys.exit(f'apply_rewritten_recordings: {len(errors)} problems')
    for k, v in sorted(c.items()):
        print(f'  {v:6}  {k}')


if __name__ == '__main__':
    main()
