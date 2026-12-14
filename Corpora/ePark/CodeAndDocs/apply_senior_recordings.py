#!/usr/bin/env python3
"""Give every senior-high sentence its own recording where the published data gave one recording to two
different sentences (validate_xml V162). Runs after the audio layer (step 8).

The maintainer's words (decision page "ePark Update List", card r7-g, 2026-12-12): chose "Download both
recordings of every pair from the website and give each sentence its own (3,090 new audio files; no sentence id
changes)", note: "Keep the audio file names the same where possible. That is, if two Ss both used the same audio,
then use the old audio file name for one of them. This helps minimize differences in huggingface, etc."

senior_high_recordings.tsv has two rows per pair:
- the sentence whose recording the published file is keeps it (file unchanged) and gains the site URL of that
  recording (start/end empty = unchanged);
- the other sentence gets its own recording: file "<S id>.wav", its site URL, start 0, end = its length.
Which of the two the published file belongs to was decided by comparing it with both site recordings
(1,506 pairs: the first sentence; 29: the second). Pairs where it matches neither, or where a site
recording is missing, are not in the table yet and keep the shared file.

    python apply_senior_recordings.py --xml-dir Final_XML --table senior_high_recordings.tsv
"""
import argparse, collections, csv, sys
from pathlib import Path
from lxml import etree

SENIOR = 'ju_xing_pian_gao_zhong_sentence_patterns_senior_high'


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--xml-dir', required=True)
    ap.add_argument('--table', required=True)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.table, encoding='utf-8', newline=''), delimiter='\t'))
    by_file = collections.defaultdict(list)
    for r in rows:
        by_file[r['xml']].append(r)
    shared = {}                                    # (xml, published file) -> sentences in the table using it
    kept = new = 0
    for xml, rs in sorted(by_file.items()):
        path = Path(a.xml_dir) / SENIOR / xml
        tree = etree.parse(str(path))
        sents = {s.get('id'): s for s in tree.getroot().iter('S')}
        for r in rs:
            s = sents.get(r['s_id'])
            if s is None:
                sys.exit(f'{xml}: no S {r["s_id"]}')
            au = s.findall('AUDIO')
            if len(au) != 1:
                sys.exit(f'{xml} S {r["s_id"]}: expected one AUDIO, found {len(au)}')
            x = au[0]
            shared.setdefault((xml, x.get('file')), []).append(r['s_id'])
            if x.get('url'):
                sys.exit(f'{xml} S {r["s_id"]}: AUDIO already has a url')
            if r['start'] == '':                   # keeps the published file
                if x.get('file') != r['file']:
                    sys.exit(f'{xml} S {r["s_id"]}: file {x.get("file")!r}, table says {r["file"]!r}')
                attrs = [('file', x.get('file')), ('url', r['url']), ('start', x.get('start')), ('end', x.get('end'))]
                kept += 1
            else:
                attrs = [('file', r['file']), ('url', r['url']), ('start', r['start']), ('end', r['end'])]
                new += 1
            x.attrib.clear()
            for k, v in attrs:
                x.set(k, v)
        tree.write(str(path), encoding='utf-8', xml_declaration=True)
    bad = {k: v for k, v in shared.items() if len(v) != 2}
    if bad:
        sys.exit(f'each published file must be shared by exactly the two sentences of its pair: {list(bad.items())[:3]}')
    print(f'senior-high pairs: {len(shared)}; sentences keeping the published file: {kept}; '
          f'sentences given their own recording: {new}')


if __name__ == '__main__':
    main()
