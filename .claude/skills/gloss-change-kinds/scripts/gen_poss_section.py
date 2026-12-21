"""Count the glosses whose genitive / possessive label the standard tier changed, by the step that changed it.

Maintainer, 2026-12-21: "We should recompile those numbers and add a new section to report numbers for changes to
GEN/POSS, whatever their mechanism."

Reads the variants build_variants.py wrote (<out>/variants/<Corpus>.json.gz: per unit gloss, the original, the tool's
output with the conversion table only, with all rules, and the published standard gloss), the per-gloss fix table of
NTUFormosanCorpus and the per-item registries (Glossing/ItemRegistry/<Corpus>.tsv). Writes <out>/gen-poss-section.md
and <out>/gen_poss_changes.tsv (one row per changed gloss). With --page, puts the section into that page, replacing an
earlier copy or, the first time, after the "How much standardization changed the glosses" section.

A gloss is counted when the set of the two codes GEN and POSS in it differs between two successive stages:

  conversion table  ->  rules file            (context rules, whole-gloss rules)
  rules file        ->  published             (corrections applied after the tool: fix table, item registry)

GEN -> POSS: GEN is gone and POSS is new. POSS -> GEN likewise. "POSS added" / "GEN added": the code is new and the
other one was not there (a possessive word such as "my", "of", 我的, or a bare person, given a code). Unit, as in the
main count: one M gloss, or the W gloss of a word with no M, in one gloss language. A corpus whose standard glosses do
not come from the shared tool (the Yedda blog, Blust's texts) is listed apart, by what its own table wrote.

Like the main section, the result is a dated snapshot: rerun to refresh.
"""
import argparse
import collections
import csv
import gzip
import json
import pathlib
import re
import subprocess
import sys

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--fb', type=pathlib.Path, required=True, help='FormosanBank checkout the run used')
ap.add_argument('--out', type=pathlib.Path, required=True, help='the run\'s output folder (holds variants/)')
ap.add_argument('--date', required=True, help='date of the count, YYYY-MM-DD')
ap.add_argument('--page', type=pathlib.Path, default=None, help='glossing.md to update in place')
a = ap.parse_args()
FB = a.fb.resolve()
csv.field_size_limit(sys.maxsize)

SECTION_HEADING = '## Genitive and possessive: how many glosses changed label'
MAIN_HEADING = '## How much standardization changed the glosses'
OWN_TABLE = {'YeddaPalemeqBlog': 'the corpus\'s own table (`standard_glosses.tsv`)',
             'Blust-Thao-Dictionary': 'the corpus\'s own table (`text_possessive_glosses.tsv`)'}
KIND_WORDS = {
    'free-translation': 'item registry: the free translation shows a possessor, not an argument of a verb',
    'typo': 'item registry: a slip in one gloss',
    'nu-possessive': 'item registry: Sakizaya *nu* + *maku* / *misu* / *mita*',
    'possessor-only-form': 'item registry: a possessor-only form a rule cannot reach',
    'fused-kin-term': 'item registry: a fused kin word',
    'clusivity-order': 'item registry: order of INCL / EXCL',
}
ATOM = re.compile(r'[^A-Za-z0-9]+')


def state(text):
    atoms = set(ATOM.split(text or ''))
    return frozenset(c for c in ('GEN', 'POSS') if c in atoms)


def transition(before, after):
    b, f = state(before), state(after)
    if b == f:
        return None
    lost, new = b - f, f - b
    if lost == {'GEN'} and new == {'POSS'}:
        return 'GEN → POSS'
    if lost == {'POSS'} and new == {'GEN'}:
        return 'POSS → GEN'
    if new == {'POSS'} and not lost:
        return 'POSS added'
    if new == {'GEN'} and not lost:
        return 'GEN added'
    if lost and not new:
        return ' and '.join(sorted(lost)) + ' removed'
    return 'other'


langs = {r['ISO639-3']: r['Language'].strip() for r in csv.DictReader(open(FB / 'languages.csv', encoding='utf-8'))}
pages = {r['corpus']: r for r in csv.DictReader(open(FB / 'docs/site/corpus_pages.csv', encoding='utf-8'))}


def language(code):
    return code if code in ('Seediq', 'Truku') else langs.get(code, code)   # trv is already resolved by dialect


def corpus_link(c):
    p = pages.get(c)
    return f'[{p["nav_label"]}](../the-bank-architecture/corpora/{p["slug"]}.md)' if p else c


after_tool = {}   # (corpus, file, element, gloss language) -> mechanism
fixes = FB / 'Corpora/NTUFormosanCorpus/CodeAndDocs/gloss_fixes.tsv'
if fixes.exists():
    for r in csv.DictReader(open(fixes, encoding='utf-8', newline=''), delimiter='\t'):
        after_tool[('NTUFormosanCorpus', r['file'], r['element'], r['language'])] = 'per-gloss fix table (`gloss_fixes.tsv`)'
for reg in sorted((FB / 'Glossing/ItemRegistry').glob('*.tsv')):
    for r in csv.DictReader(open(reg, encoding='utf-8', newline=''), delimiter='\t'):
        after_tool[(reg.stem, r['file'], r['element'], r['language'])] = KIND_WORDS.get(r['kind'], 'item registry: ' + r['kind'])

rows = []        # corpus, language, gloss language, element, change, mechanism, original, before, after
own = collections.Counter()
units = collections.Counter()
for path in sorted((a.out / 'variants').glob('*.json.gz')):
    corpus = path.name[:-len('.json.gz')]
    with gzip.open(path, 'rt', encoding='utf-8') as handle:
        for u in json.load(handle):
            if u.get('published') is None:
                continue
            rel, element, glang, _ver = u['key']
            units[corpus] += 1
            if corpus in OWN_TABLE and (corpus != 'Blust-Thao-Dictionary' or '_text_' in rel):
                continue      # counted from the XML below: their morphemes carry a standard gloss and no source gloss
            mech = u['mech'] if u.get('mech') is not None else u['original']
            full = u['full'] if u.get('full') is not None else mech
            for before, after, step in ((mech, full, 2), (full, u['published'], 3)):
                change = transition(before, after)
                if change is None:
                    continue
                if step == 2:
                    mechanism = 'rules file (context or whole-gloss rule)'
                else:
                    mechanism = (after_tool.get((corpus, rel, element, glang))
                                 or after_tool.get((corpus, rel.split('/')[-1], element, glang))
                                 or 'after the tool, source not identified')
                rows.append([corpus, language(u['lang']), glang, rel, element, change, mechanism, u['original'], before, after])

import xml.etree.ElementTree as ET  # noqa: E402
XL = '{http://www.w3.org/XML/1998/namespace}lang'
for corpus in OWN_TABLE:
    for path in sorted((FB / 'Corpora' / corpus / 'XML').glob('**/*.xml')):
        if corpus == 'Blust-Thao-Dictionary' and '_text_' not in path.name:
            continue
        root = ET.parse(path).getroot()
        code, dialect = root.get(XL) or '', root.get('dialect') or ''
        lang = ('Truku' if dialect == 'Truku' else 'Seediq') if code == 'trv' else language(code)
        for w in root.iter('W'):
            for el in (w.findall('M') or [w]):
                for t in el.findall('TRANSL'):
                    if t.get('kindOf') == 'standard':
                        for c in sorted(state(''.join(t.itertext()))):
                            own[(corpus, lang, c)] += 1

with open(a.out / 'gen_poss_changes.tsv', 'w', encoding='utf-8', newline='') as handle:
    w = csv.writer(handle, delimiter='\t', lineterminator='\n')
    w.writerow(['corpus', 'language', 'gloss_language', 'file', 'element', 'change', 'mechanism', 'original', 'before', 'after'])
    w.writerows(rows)

commit = subprocess.run(['git', '-C', str(FB), 'log', '-1', '--format=%h'], capture_output=True, text=True).stdout.strip()
months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
long_date = f'{int(a.date[8:10])} {months[int(a.date[5:7]) - 1]} {a.date[:4]}'
CHANGES = ['GEN → POSS', 'POSS → GEN', 'POSS added', 'GEN added']
other = sorted({r[5] for r in rows} - set(CHANGES))
cols = CHANGES + other
by_mech = collections.Counter((r[6], r[5]) for r in rows)
by_lang = collections.Counter((r[1], r[5]) for r in rows)
by_corpus = collections.Counter((r[0], r[5]) for r in rows)
tot = collections.Counter(r[5] for r in rows)


def table(first, keys, counter, label=lambda k: k):
    out = [f'| {first} | ' + ' | '.join(cols) + ' | Total |', '| --- | ' + ' | '.join('---:' for _ in cols) + ' | ---: |']
    for k in keys:
        cells = [counter[(k, c)] for c in cols]
        out.append(f'| {label(k)} | ' + ' | '.join(f'{n:,}' for n in cells) + f' | {sum(cells):,} |')
    out.append('| **All** | ' + ' | '.join(f'**{tot[c]:,}**' for c in cols) + f' | **{len(rows):,}** |')
    return out


def order(counter):
    keys = {k for k, _ in counter}
    return sorted(keys, key=lambda k: -sum(counter[(k, c)] for c in cols))


L = [SECTION_HEADING, '',
     '{% hint style="info" %}',
     f'**A snapshot, counted on {long_date}**, from the FormosanBank data at commit `{commit}`. Not updated '
     'automatically.',
     '{% endhint %}', '',
     'In many Formosan languages one form marks both the possessor of a noun and the actor of a non-actor-voice '
     'verb, and sources label it genitive in both uses. The standard tier writes `POSS` where a form is a '
     'possessor by the grammar of the language, by the source\'s own wording (*my*, 我的), or by the sentence\'s '
     'free translation, and keeps `GEN` otherwise. This section counts the glosses whose `GEN` / `POSS` label '
     'the standard tier changed after the conversion table had translated the source\'s label, whatever made '
     'the change. A gloss is one morpheme (or a word that is not split into morphemes) in one gloss language.', '',
     f'Altogether **{len(rows):,}** glosses: **{tot["GEN → POSS"]:,}** went from `GEN` to `POSS` and '
     f'**{tot["POSS → GEN"]:,}** from `POSS` to `GEN`; **{tot["POSS added"]:,}** gained `POSS` and '
     f'**{tot["GEN added"]:,}** gained `GEN` where the source had a word or a bare person.', '',
     '### By what made the change', '']
L += table('Made by', order(by_mech), by_mech)
L += ['', '### By language', '']
L += table('Language', order(by_lang), by_lang)
L += ['', '### By corpus', '']
L += table('Corpus', order(by_corpus), by_corpus, corpus_link)
if own:
    L += ['', '### Corpora with their own table', '',
          'These glosses are prose in the source and get a standard gloss only for genitive and possessive words, '
          'from a table kept with the corpus, so there is no earlier label to compare with.', '',
          '| Corpus | Language | `POSS` written | `GEN` written |', '| --- | --- | ---: | ---: |']
    for c, lg in sorted({(c, lg) for c, lg, _ in own}):
        L.append(f'| {corpus_link(c)} | {lg} | {own[(c, lg, "POSS")]:,} | {own[(c, lg, "GEN")]:,} |')
L += ['', 'The free-translation rows were judged sentence by sentence by a reader: is the genitive-marked word the '
      'possessor that the free translation names, and is it not an argument of a verb in that translation. Only '
      'verdicts the reader marked as confident were applied. The original tier keeps every source label.', '']
md = '\n'.join(L)
(a.out / 'gen-poss-section.md').write_text(md, encoding='utf-8')
print(f'wrote {a.out / "gen-poss-section.md"}: {len(rows):,} changed glosses', dict(tot))

if a.page:
    page = a.page.read_text(encoding='utf-8')
    i = page.find(SECTION_HEADING + '\n')
    if i >= 0:
        j = page.find('\n## ', i + len(SECTION_HEADING))
        page = page[:i] + md + ('\n' + page[j + 1:] if j >= 0 else '')
    else:
        m = page.find(MAIN_HEADING + '\n')
        j = page.find('\n## ', m + len(MAIN_HEADING)) if m >= 0 else page.find('\n## Related')
        if j < 0:
            sys.exit('page has neither the main section nor "## Related"; place the section by hand')
        page = page[:j + 1] + md + '\n' + page[j + 1:]
    a.page.write_text(page, encoding='utf-8')
    print('updated', a.page)
