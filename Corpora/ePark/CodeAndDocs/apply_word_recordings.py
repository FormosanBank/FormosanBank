#!/usr/bin/env python3
"""Recordings for the nine-level words the ePark website respelled or replaced in place. Runs right after step 8c
(apply_site_text.py), which gives such a word a new row with no recording and makes the old recording untranscribed.

The maintainer's words (decision page "ePark re-port: build questions", card r9-wordrec, 2026-12-15): "If the site
changed the audio, use the new audio. Otherwise, keep the old audio."

word_recordings.tsv has one row per word (515). Each of our recordings was compared with the site's current recording
of the word at the same place (claudeplans/2026-12-15-epark-word-audio/compare_word_audio.py: mono, silence-trimmed,
same sample rate, best normalized cross-correlation; 0.9 or more = the same recording; 183 scored 0.918-1.000, the
other 327 at most 0.86, and a control of different words has median 0.105):
- decision "ours": the site kept our recording (or has none: 1 word). The old recording, which step 8c made
  untranscribed (an AUDIO directly under TEXT), is moved back onto the word's new row.
- decision "site": the site's recording differs (327) or we had none (4). The word's row gets the site's recording,
  converted to WAV (file named <subcorpus>_<dialect>_<W id>.wav, as the other word recordings), start 0, end its
  length; the old recording stays untranscribed (r2-d: "That audio should still be used as untranscribed audio.").
- decision "skip: ...": the word has no row by the end of the build (Southern Amis S 3135: step 10c drops that
  sentence's word rows), so there is nothing to put a recording on.
Anything unexpected (row, sentence or word missing; the word already has a recording; an "ours" recording not
found among the untranscribed) stops the build.

    python apply_word_recordings.py --xml-dir Final_XML --table word_recordings.tsv
"""
import argparse, collections, csv, sys
from pathlib import Path
from lxml import etree


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--xml-dir', required=True)
    ap.add_argument('--table', required=True)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.table, encoding='utf-8', newline=''), delimiter='\t'))
    by_xml = collections.defaultdict(list)
    for r in rows:
        by_xml[r['xml']].append(r)
    counts, errors = collections.Counter(), []
    for rel, rs in sorted(by_xml.items()):
        path = Path(a.xml_dir) / 'jiu_jie_jiao_cai_nine_level_materials' / rel
        tree = etree.parse(str(path))
        root = tree.getroot()
        loose = {au.get('file'): au for au in root.findall('AUDIO')}
        changed = False
        for r in rs:
            if r['decision'].startswith('skip'):
                counts['skipped (no word row at the end of the build)'] += 1
                continue
            s = root.find(f"S[@id='{r['s_id']}']")
            w = s.find(f"W[@id='{r['w_id']}']") if s is not None else None
            if w is None:
                errors.append(f"{rel} S {r['s_id']} W {r['w_id']}: no such word row")
                continue
            if w.find('AUDIO') is not None:
                errors.append(f"{rel} W {r['w_id']}: already has a recording")
                continue
            if r['decision'] == 'ours':
                au = loose.pop(r['file'], None)
                if au is None:
                    errors.append(f"{rel} W {r['w_id']}: {r['file']} is not among the untranscribed recordings")
                    continue
                root.remove(au)
                counts['our recording moved back onto the word'] += 1
            elif r['decision'] == 'site':
                au = etree.Element('AUDIO')
                au.set('file', r['file'])
                au.set('url', r['url'])
                au.set('start', r['start'])
                au.set('end', r['end'])
                counts["the site's recording put on the word"] += 1
            else:
                errors.append(f"{rel} W {r['w_id']}: unknown decision {r['decision']!r}")
                continue
            last = w[-1]
            au.tail = last.tail
            last.tail = w.text
            w.append(au)
            changed = True
        if changed:
            tree.write(str(path), xml_declaration=True, encoding='UTF-8')
    for k, v in counts.items():
        print(f'  {k}: {v}')
    if errors:
        print(f'{len(errors)} problem(s):', *errors[:20], sep='\n  ')
        sys.exit(1)


if __name__ == '__main__':
    main()
