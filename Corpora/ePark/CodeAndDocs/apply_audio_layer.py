"""Replace every sentence- and word-level AUDIO in the built XML with the frozen audio layer.

The table (frozen/audio_layer.tsv.gz, written by snapshot_audio_layer.py) holds the AUDIO elements of the
XML published before the 2026-12 re-port. Each S/W gets exactly the AUDIO the table gives it, appended as its
last child (where every AUDIO sits in the published XML); an S/W the table does not name gets none.

Fails if a table row names a file, S or W the build did not produce, so a lost sentence cannot pass silently. The
only exception is a sentence deleted by a "delete" row of the correction table (--corrections): its recording is
kept, directly under TEXT (untranscribed_companions.py later moves it to <name>_untranscribed.xml), and counted.
Maintainer, 2026-12-14, card r5-deleted: "Keep the 4 recordings in the files' _untranscribed.xml companions",
note: "True for anything else that gets deleted."
"""
import argparse, csv, gzip, os, sys, collections
from lxml import etree

def load(path):
    tab = collections.defaultdict(dict)
    with gzip.open(path, 'rt', encoding='utf-8', newline='') as fh:
        for r in csv.DictReader(fh, delimiter='\t'):
            attrs = [kv.split('=', 1) for kv in r['attrs'].split('\x1f')]
            tab[r['path']][(r['s_id'], r['w_id'])] = attrs
    return tab

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--xml-dir', required=True)
    ap.add_argument('--table', required=True)
    ap.add_argument('--corrections', required=True)
    a = ap.parse_args()
    tab = load(a.table)
    deleted = {(r['path'], r['s_id']) for r in csv.DictReader(open(a.corrections, encoding='utf-8', newline=''),
                                                             delimiter='\t', quoting=csv.QUOTE_NONE)
               if r['action'] == 'delete'}
    n_deleted = 0
    seen_files, problems, n_set, n_removed = set(), [], 0, 0
    for dirpath, _, files in sorted(os.walk(a.xml_dir)):
        for f in sorted(files):
            if not f.endswith('.xml'):
                continue
            p = os.path.join(dirpath, f)
            rel = os.path.relpath(p, a.xml_dir)
            seen_files.add(rel)
            tree = etree.parse(p)
            want = tab.get(rel, {})
            used = set()
            for s in tree.getroot().iter('S'):
                for el, wid in [(s, '')] + [(x, x.get('id')) for x in s.findall('W')]:
                    for x in el.findall('AUDIO'):
                        el.remove(x); n_removed += 1
                    key = (s.get('id'), wid)
                    if key in want:
                        if key in used:
                            problems.append(f'{rel}: S {key[0]} W {key[1]} occurs twice in the build')
                        used.add(key)
                        x = etree.SubElement(el, 'AUDIO')
                        for k, v in want[key]:
                            x.set(k, v)
                        n_set += 1
            root = tree.getroot()
            for key in sorted(set(want) - used):
                if (rel, key[0]) in deleted:
                    x = etree.Element('AUDIO')
                    for k, v in want[key]:
                        x.set(k, v)
                    first_s = root.find('S')
                    if first_s is None:
                        root.append(x)
                    else:
                        first_s.addprevious(x)
                    n_deleted += 1; continue
                problems.append(f'{rel}: table names S {key[0]} W {key[1]!r}, not in the build')
            etree.indent(tree, space="    ")
            tree.write(p, encoding="utf-8", xml_declaration=True)
    for rel in sorted(set(tab) - seen_files):
        problems.append(f'{rel}: in the table, not in the build')
    print(f'AUDIO removed from build: {n_removed}; set from table: {n_set}; '
          f'kept under TEXT from sentences the correction table deletes: {n_deleted}')
    if problems:
        print(f'{len(problems)} problems:'); [print('  ' + x) for x in problems[:50]]
        sys.exit(1)

if __name__ == '__main__':
    main()
