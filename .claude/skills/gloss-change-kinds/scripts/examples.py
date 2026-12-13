"""Aggregate rewrites.tsv: counts, and every distinct change with one example sentence (page_data.json)."""
import argparse, sys, csv, json, collections, pathlib, re
from lxml import etree as ET
csv.field_size_limit(10**9)
_ap = argparse.ArgumentParser(description=__doc__)
_ap.add_argument('--fb', type=pathlib.Path, required=True, help='FormosanBank checkout the run used')
_ap.add_argument('--out', type=pathlib.Path, required=True, help='classify.py output folder; page_data.json is written there')
_a = _ap.parse_args(); FB = _a.fb; OUT = _a.out
XL = '{http://www.w3.org/XML/1998/namespace}lang'
txt = lambda e: re.sub(r'\s+', ' ', ''.join(e.itertext())).strip() if e is not None else ''
rows = list(csv.DictReader(open(OUT / 'rewrites.tsv', encoding='utf-8'), delimiter='\t'))
KINDS = ['typo', 'standardization', 'elaboration', 'splitting', 'collapsing', 'reanalysis', 'unplaced']
by_ck = collections.Counter((r['corpus'], r['kind']) for r in rows)
by_sk = collections.Counter((r['step'], r['kind']) for r in rows)
dist = collections.OrderedDict()
for r in rows:
    k = (r['kind'], r['corpus'], r['lang'], r['glang'], r['step'], r['frm'], r['to'])
    if r['step'] == '0': k = k + (r['reason'],)
    d = dist.setdefault(k, dict(n=0, reasons=collections.Counter(), ex=r))
    d['n'] += 1; d['reasons'][re.sub(r'\d+/\d+', '#', r['reason'])] += 1
need = collections.defaultdict(set)
for k, d in dist.items():
    r = d['ex']
    if r['step'] != '0' and r['file']: need[(r['corpus'], r['file'])].add(r['element'])
sent = {}
for (corpus, f), els in need.items():
    p = FB / 'Corpora' / corpus / 'XML' / f
    root = ET.parse(str(p)).getroot()
    for s in root.iter('S'):
        ids = {e.get('id') for e in s.iter('W', 'M')}
        hit = ids & els
        if not hit: continue
        so = s.find("FORM[@kindOf='original']")
        if so is None: so = s.find('FORM')
        tr = {t.get(XL): txt(t) for t in s.findall('TRANSL')}
        for h in hit: sent[(corpus, f, h)] = dict(sid=s.get('id'), text=txt(so), eng=tr.get('eng', ''), zho=tr.get('zho', ''))
out = []
for k, d in dist.items():
    r = d['ex']
    ex = dict(file=r['file'], element=r['element'], form=r['form'], original=r['original'], published=r['published'])
    if r['step'] != '0': ex.update(sent.get((r['corpus'], r['file'], r['element']), {}))
    out.append(dict(kind=k[0], corpus=k[1], lang=k[2], glang=k[3], step=int(k[4]), frm=k[5], to=k[6], n=d['n'],
                    reason=d['reasons'].most_common(1)[0][0], reason_ex=r['reason'], mech=r['mechanism'], ex=ex))
out.sort(key=lambda x: (KINDS.index(x['kind']), -x['n']))
data = dict(kinds=KINDS, total=len(rows),
            corpus_kind={f'{c}|{k}': v for (c, k), v in by_ck.items()},
            step_kind={f'{s}|{k}': v for (s, k), v in by_sk.items()},
            distinct=out, notes=json.load(open(OUT / 'notes.json')))
json.dump(data, open(OUT / 'page_data.json', 'w'), ensure_ascii=False)
print('rows', len(rows), 'distinct', len(out), 'with sentence', sum(1 for x in out if x['ex'].get('text')),
      'steps1-3 without sentence', sum(1 for x in out if x['step'] and not x['ex'].get('text')))
print(collections.Counter(x['kind'] for x in out))
