"""Rebuild one corpus's standard gloss tier under several rule sets and save every unit gloss.

Variants (same tool, QC/glossing/apply_gloss_standard.py, run unmodified on stripped copies):
  full            all table rows and rules (what the tool writes)
  mech            judgment rules off (CONTEXT-CONVERT, CONTEXT-ADD, TWIN-VOICE, WHOLE-GLOSS): table + format only
  no_<m>          full minus one judgment mechanism (attribution)
Also records the published standard tier (full + post-tool corrections) and the original tier.
Unit = M glosses, plus W glosses of words with no M (same unit as the typo audit).
Output: <out>/<corpus>.json.gz
"""
import sys, json, gzip, shutil, pathlib, argparse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import gloss_kinds_common as T

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('--fb', type=pathlib.Path, required=True)
ap.add_argument('--corpus', required=True); ap.add_argument('--out', type=pathlib.Path, required=True)
a = ap.parse_args(); fb = a.fb.resolve()
xml_root = fb / 'Corpora' / a.corpus / 'XML'
table = fb / 'Glossing/ConversionTables' / f'{a.corpus}.tsv'
rules = fb / 'Glossing/ConversionTables' / f'{a.corpus}.rules.tsv'
files = sorted(xml_root.glob('**/*.xml')); rel = [f.relative_to(xml_root) for f in files]
work = a.out / f'work_{a.corpus}'
if work.exists(): shutil.rmtree(work)
T.strip_copy(files, xml_root, work / 'stripped')
variants = {'full': set(), 'mech': set(T.TOKEN_MECHS)} | {f'no_{m}': {m} for m in T.TOKEN_MECHS}
res = {}
for name, off in variants.items():
    d = work / name; shutil.copytree(work / 'stripped', d / 'xml')
    tv, rv = T.write_variant(table, rules, off, d)
    T.run_tool(fb, d / 'xml', tv, rv, a.out / f'log_{a.corpus}_{name}.txt')
    res[name] = T.standards(d / 'xml', rel); shutil.rmtree(d)
res['published'] = T.standards(xml_root, rel)
shutil.rmtree(work)
units = []
for k, t, el, w, sid, lang in T.iter_glosses(xml_root, rel):
    if t.get('kindOf') == 'standard': continue
    is_unit = el is not w or not w.findall('M')
    if not is_unit: continue
    form = next((f.text for f in el.findall('FORM') if f.get('kindOf') in (None, 'original') and f.text), '') or ''
    u = dict(key=list(k), lang=lang, form=form, core=T.form_core(form), sid=sid, wid=w.get('id'),
             level='W' if el is w else 'M', original=T.gtext(t))
    for name in res:
        u[name] = res[name].get(k)
    units.append(u)
a.out.mkdir(parents=True, exist_ok=True)
with gzip.open(a.out / f'{a.corpus}.json.gz', 'wt', encoding='utf-8') as h: json.dump(units, h, ensure_ascii=False)
print(a.corpus, 'units', len(units), 'changed (published != original)', sum(1 for u in units if u['published'] != u['original']))
