#!/usr/bin/env python3
"""Add corrections recorded in the corpora's own build tables to the original-tier repair lists step 0 of the count reads.

    ntu_cell_decision_rows.py --fb <FormosanBank checkout> [--write]

Reads Corpora/NTUFormosanCorpus/CodeAndDocs/pipeline/gloss_cell_decisions.tsv and
data/original-tier/NTUFormosanCorpus.tsv. Every row of the table that changes a gloss cell (column 1 or 2)
and whose line number no row of the list cites yet becomes one row of the list: before = the cell as NTU
has it, after = the cell as built. A row that changes the word itself (column 0) is added only when it
corrects a - / = and no gloss cell of that word was corrected (gloss_lang `word`). The same for the other corpora:
every row of a CodeAndDocs/**/gloss_sign_corrections.tsv, and the sign corrections in Chang's Kavalan decision tables. category is `sign` when the two cells differ only in `-`, `=` and the period (a period comes in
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

# The list of 2026-12-12 covers the table through line 163. Its rows are kept as they are; every row this script
# made for a later line is dropped and made again, so a table row edited since then is followed.
FROZEN_THROUGH = 163
kept_lines, cited = [], set()
for line in open(LIST, encoding='utf-8'):
    ev = line.rstrip('\n').split('\t')[-1]
    nums = {int(n) for n in re.findall(r'\d+', ev.split(EV, 1)[1])} if EV in ev else set()
    if nums and min(nums) > FROZEN_THROUGH:
        continue
    kept_lines.append(line)
    cited |= nums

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
    if n in cited:
        continue
    if col == 0 and (found == restore or signless(found) != signless(restore)
                     or any(x[3] == row and x[4] != 0 for x in by_rec[(f, rid)])):
        continue        # a word cell counts only as a sign correction, and only when no gloss cell of that word was corrected
    lines = sorted(x[0] for x in by_rec[(f, rid)] if x[0] not in cited)
    cat = 'sign' if found != restore and signless(found) == signless(restore) else 'repair'
    new.append(['NTUFormosanCorpus', f, f"{f}#record{rid}:row{row}:col{col} (form '{word(f, rid, row, by_rec[(f, rid)])}')",
                'word' if col == 0 else gloss_lang(f, col), found, restore, cat, EV + str(lines if col else [n])])

# ---- the other corpora: CodeAndDocs/**/gloss_sign_corrections.tsv (element_id, tier, language, printed, published,
# basis), and Chang's Kavalan grammar, whose sign corrections are rows of its own decision tables.
others = collections.defaultdict(list)
for t in sorted((a.fb / 'Corpora').glob('*/CodeAndDocs/**/gloss_sign_corrections.tsv')):
    corpus = t.relative_to(a.fb / 'Corpora').parts[0]
    for r in csv.DictReader(open(t, encoding='utf-8'), delimiter='\t'):
        others[corpus].append([corpus, '', r['element_id'], 'word' if r['tier'] == 'word' else r['language'], r['printed'],
                               r['published'], 'sign', f"{t.relative_to(a.fb / 'Corpora' / corpus)} ({r['element_id']})"])
# Nowbucyang: the thesis prints host and clitic under one gloss token joined with a hyphen (AF-吃-我); the build
# joins the clitic's piece with = (data/manual/clitic_merges.tsv: merged_gloss is the printed token).
NB = a.fb / 'Corpora/Nowbucyang-Truku-Thesis/CodeAndDocs/data/manual/clitic_merges.tsv'
if NB.exists():
    for r in csv.DictReader(open(NB, encoding='utf-8'), delimiter='\t'):
        others['Nowbucyang-Truku-Thesis'].append(['Nowbucyang-Truku-Thesis', '', r['host_w_id'], 'zho', r['merged_gloss'],
                                                  f"{r['host_gloss']}={r['clitic_gloss']}", 'sign', f"data/manual/clitic_merges.tsv ({r['host_w_id']})"])
KAV = a.fb / 'Corpora/Kavalan-Chang-Reference-Grammar/CodeAndDocs'
if KAV.exists():
    corr = {(r['unit_id'], r['field']): r for r in csv.DictReader(open(KAV / 'review_corrections.tsv', encoding='utf-8'), delimiter='\t')}
    for r in csv.DictReader(open(KAV / 'review_adjudication.tsv', encoding='utf-8'), delimiter='\t'):
        c = corr.get((r['unit_id'], r['field']))
        if r['action'] == 'keep_transcription' and r['field'] == 'glosses' and c:
            for b, af in zip(json.loads(c['now']), json.loads(c['was'])):       # printed (the reviewer's reading) -> published
                if b != af and signless(b) == signless(af):
                    others['Kavalan-Chang-Reference-Grammar'].append(['Kavalan-Chang-Reference-Grammar', '', r['unit_id'], 'zho', b, af, 'sign',
                                                                    f"review_adjudication.tsv ({r['unit_id']} glosses)"])
    for r in csv.DictReader(open(KAV / 'decisions_spellings.tsv', encoding='utf-8'), delimiter='\t'):
        if r['action'] == 'respell' and r['was'] != r['now'] and re.sub('[-=]', '', r['was']) == re.sub('[-=]', '', r['now']) and 'Case or Voice' in r['ruling']:
            others['Kavalan-Chang-Reference-Grammar'].append(['Kavalan-Chang-Reference-Grammar', '', r['sentence'], 'word', r['was'], r['now'], 'sign',
                                                            f"decisions_spellings.tsv ({r['sentence']} {r['was']})"])
HEAD = 'corpus\tfile\telement_id\tgloss_lang\tbefore\tafter\tcategory\tevidence\n'
for corpus, rs in sorted(others.items()):
    lst = LIST.parent / f'{corpus}.tsv'
    seen = {l.rstrip('\n').split('\t')[-1] for l in open(lst, encoding='utf-8')} if lst.exists() else set()
    add = [r for r in rs if r[7] not in seen]
    print(corpus, len(add), 'rows to add')
    for r in add:
        print('  ', r[2], r[3], r[4], '->', r[5])
    if a.write and add:
        if not lst.exists():
            lst.write_text(HEAD, encoding='utf-8')
        with open(lst, 'a', encoding='utf-8', newline='') as h:
            for r in add:
                h.write('\t'.join(r) + '\n')

print(len(new), 'NTU rows after line', FROZEN_THROUGH, ':', dict(collections.Counter(r[6] for r in new)))
for r in new:
    if r[6] == 'sign':
        print('  ', r[2], r[3], r[4], '->', r[5])
if a.write:
    with open(LIST, 'w', encoding='utf-8', newline='') as h:
        h.writelines(kept_lines)
        for r in new:
            h.write('\t'.join(r) + '\n')
    print('wrote', LIST)
