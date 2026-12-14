"""Write the frozen audio layer: every AUDIO element of the published ePark XML, keyed by file, S id and W id.

Run once, against the XML published on main before the 2026-12 re-port (maintainer, 2026-12-11: ids, paths
and audio files frozen from main). The build (generate_xml.sh) never downloads audio: it applies this table
with apply_audio_layer.py instead, because which recordings the original build kept depended on which
downloads succeeded in 2025.

    python snapshot_audio_layer.py --xml-dir ../XML --out frozen/audio_layer.tsv.gz

Columns: path (relative to XML/, and for the word lists split_word_lists.py moved into <file>_vocabulary.xml, the
lesson file they were moved out of: the audio layer is applied before that split), s_id, w_id (empty for a sentence's own AUDIO), attrs (the AUDIO
attributes in document order, as key=value joined by TAB-free \x1f separators).
"""
import argparse, csv, gzip, os, sys
from lxml import etree

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--xml-dir', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    rows = 0
    seen = set()
    with gzip.open(a.out, 'wt', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_MINIMAL)
        w.writerow(['path', 's_id', 'w_id', 'attrs'])
        for dirpath, _, files in sorted(os.walk(a.xml_dir)):
            for f in sorted(files):
                if not f.endswith('.xml'):
                    continue
                p = os.path.join(dirpath, f)
                rel = os.path.relpath(p, a.xml_dir)
                if rel.endswith('_vocabulary.xml') and not rel.startswith('xue_xi_ci_biao_learning_vocabulary/'):
                    rel = rel[:-len('_vocabulary.xml')] + '.xml'
                root = etree.parse(p).getroot()
                if root.findall('AUDIO'):
                    sys.exit(f'{rel}: TEXT-level AUDIO is not expected in the frozen layer')
                for s in root.iter('S'):
                    for el, wid in [(s, '')] + [(x, x.get('id')) for x in s.findall('W')]:
                        aud = el.findall('AUDIO')
                        if len(aud) > 1:
                            sys.exit(f'{rel} S {s.get("id")} W {wid}: more than one AUDIO')
                        if aud:
                            if (rel, s.get('id'), wid) in seen:
                                sys.exit(f'{rel} S {s.get("id")} W {wid}: id occurs twice once word lists are merged back')
                            seen.add((rel, s.get('id'), wid))
                        for x in aud:
                            w.writerow([rel, s.get('id'), wid, '\x1f'.join(f'{k}={v}' for k, v in x.attrib.items())])
                            rows += 1
    print(f'{rows} AUDIO rows -> {a.out}')

if __name__ == '__main__':
    main()
