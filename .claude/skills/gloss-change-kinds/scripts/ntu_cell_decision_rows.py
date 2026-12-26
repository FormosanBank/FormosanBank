#!/usr/bin/env python3
"""Add NTU's newer gloss-cell decisions to the original-tier repair list that step 0 of the count reads.

    ntu_cell_decision_rows.py --fb <FormosanBank checkout> [--write]

Reads Corpora/NTUFormosanCorpus/CodeAndDocs/pipeline/gloss_cell_decisions.tsv and
data/original-tier/NTUFormosanCorpus.tsv. Every row of the table that changes a gloss cell (column 1 or 2)
and whose line number no row of the list cites yet becomes one row of the list: before = the cell as NTU
has it, after = the cell as built. Rows that change the word itself (column 0) are not glosses and are
left out. category is `sign` when the two cells differ only in `-`, `=` and the period (a period comes in
only where NTU typed `---` for it: 孩子--遠距---主格 -> 孩子=遠距.主格), otherwise `repair`.
Without --write it only prints what it would add.
"""
import argparse, collections, csv, json, pathlib, re

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--fb', type=pathlib.Path, required=True, help='FormosanBank checkout')
ap.add_argument('--write', action='store_true', help='append the rows to the list')
a = ap.parse_args()
CD = a.fb / 'Corpora/NTUFormosanCorpus/CodeAndDocs'
TABLE = CD / 'pipeline/gloss_cell_decisions.tsv'
LIST = pathlib.Path(__file__).resolve().parent.parent / 'data/original-tier/NTUFormosanCorpus.tsv'
EV = 'pipeline/gloss_cell_decisions.tsv line '

cited = set()
for r in csv.DictReader(open(LIST, encoding='utf-8'), delimiter='\t'):
    if EV in r['evidence']:
        cited |= {int(n) for n in re.findall(r'\d+', r['evidence'].split(EV, 1)[1])}

table = []
for n, line in enumerate(TABLE.read_bytes().decode('utf-8').split('\n'), 1):
    line = line.rstrip('\r')
    if not line or line.startswith('#') or line.startswith('source_file\t'):
        continue
    c = next(csv.reader([line], delimiter='\t'))
    table.append((n, c[0], c[1], int(c[2]), int(c[3]), c[4], c[5]))


def gloss_lang(source_file, column):
    kind = source_file.split('/', 1)[0]
    if kind == 'story':
        return 'eng' if column == 1 else 'zho'
    return 'zho' if column == 1 else 'eng'      # sentence: 1 = zho, 2 = eng; grammar: 1 = zho


def word(source_file, record_id, row, by_record):
    for n, f, rid, rw, col, found, restore in by_record:
        if rw == row and col == 0:
            return restore
    for rid, rec in json.load(open(CD / source_file, encoding='utf-8'))['glosses']:
        if str(rid) == record_id:
            g = rec.get('gloss') or []
            return g[row][0] if row < len(g) else ''
    return ''


signless = lambda s: re.sub(r'[-=.]', '', s)
by_rec = collections.defaultdict(list)
for t in table:
    by_rec[(t[1], t[2])].append(t)
new = []
for n, f, rid, row, col, found, restore in table:
    if n in cited or col == 0:
        continue
    lines = sorted(x[0] for x in by_rec[(f, rid)] if x[0] not in cited)
    cat = 'sign' if found != restore and signless(found) == signless(restore) else 'repair'
    new.append(['NTUFormosanCorpus', f, f"{f}#record{rid}:row{row}:col{col} (form '{word(f, rid, row, by_rec[(f, rid)])}')",
                gloss_lang(f, col), found, restore, cat, EV + str(lines)])

print(len(new), 'rows to add:', dict(collections.Counter(r[6] for r in new)))
for r in new:
    if r[6] == 'sign':
        print('  ', r[2], r[3], r[4], '->', r[5])
if a.write and new:
    with open(LIST, 'a', encoding='utf-8', newline='') as h:
        for r in new:
            h.write('\t'.join(r) + '\n')
    print('appended to', LIST)
