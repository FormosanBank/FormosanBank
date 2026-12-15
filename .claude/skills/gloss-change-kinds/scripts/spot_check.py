"""Spot-check classified rewrites against the published XML: stratified random sample (per kind) of step 1-3 rows."""
import argparse, sys, csv, random, re, collections, pathlib
from lxml import etree as ET
csv.field_size_limit(10**9)
_ap = argparse.ArgumentParser(description=__doc__)
_ap.add_argument('--fb', type=pathlib.Path, required=True, help='FormosanBank checkout the run used')
_ap.add_argument('--rewrites', required=True, help='rewrites.tsv from classify.py')
_ap.add_argument('--per-kind', type=int, default=6, help='rows drawn per kind (default 6)')
_a = _ap.parse_args(); FB = _a.fb; TSV = _a.rewrites; N = _a.per_kind
XL = '{http://www.w3.org/XML/1998/namespace}lang'
SPLIT = re.compile(r"[.\-=<>\s()/（）~]+"); pl = lambda s: [a for a in SPLIT.split(s or '') if a]
txt = lambda t: ''.join(t.itertext()).strip() if t is not None else None
rows = [r for r in csv.DictReader(open(TSV, encoding='utf-8'), delimiter='\t') if r['step'] in '123']
by = collections.defaultdict(list)
for r in rows: by[r['kind']].append(r)
later = collections.defaultdict(set)   # (file, element, glang, ver) -> {(step, frm)}: a later step may replace this step's result
for r in rows: later[(r['file'], r['element'], r['glang'], r['ver'])].add((r['step'], r['frm']))
random.seed(20261212); cache = {}; ok = bad = 0
for kind in sorted(by):
    for r in random.sample(by[kind], min(N, len(by[kind]))):
        f = FB / 'Corpora' / r['corpus'] / 'XML' / r['file']
        if f not in cache: cache[f] = {e.get('id'): e for e in ET.parse(str(f)).getroot().iter('W', 'M')}
        el = cache[f].get(r['element'])
        tr = [t for t in el.findall('TRANSL') if t.get(XL) == r['glang'] and (t.get('ver') or '') == r['ver']]
        o = txt(next((t for t in tr if t.get('kindOf') in (None, 'original')), None))
        s = txt(next((t for t in tr if t.get('kindOf') == 'standard'), None))
        form = txt(el.find("FORM[@kindOf='original']")) or txt(el.find('FORM'))
        replaced = any(st > r['step'] and fr == r['to'] for st, fr in later[(r['file'], r['element'], r['glang'], r['ver'])])
        # a missing TRANSL (None) is written as '' in rewrites.tsv (e.g. a gloss_fixes row that adds a gloss)
        good = ((o or '') == r['original'] and (s or '') == r['published'] and (not r['to'] or r['to'] == '[format]' or replaced or set(pl(r['to'])) <= set(pl(s))))
        ok += good; bad += (not good)
        print(f"{'OK ' if good else 'BAD'} {kind:15} {r['corpus'][:22]:22} {r['element'][:34]:34} form={form!r:14} XML orig={o!r} std={s!r} | row {r['frm']!r}->{r['to']!r} step {r['step']} | {r['reason'][:60]}")
print('checked', ok + bad, 'ok', ok, 'bad', bad)
