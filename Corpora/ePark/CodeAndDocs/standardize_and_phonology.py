"""Standard FORM tier and PHON tiers for every ePark file, each file through exactly one standardize.py mode.

Which conversion table each file takes (README "8. Standardize XML, Part 2"), with the maintainer's later rulings:

- Amis in the picture-book, nine-level and contextual subcorpora: Amis_113lib_113 (README; the contextual line in
  the README names no table, and main's standard tier there shows the 113lib u -> o changes);
- nine-level Atayal, Rukai and (not Nanwang) Puyuma: --copy with the 2024 (Ortho113) sound values, like every
  other file of those dialects (maintainer, 2026-12-14, card r8-nine: chose "Use the 2024 values for all of them").
  The README had sent them through their _94_113 tables with Ortho94 sound values, which gave Yilan Zeaol Atayal no
  original PHON at all, dropped Eastern Rukai's glottal stop and read Wanshan Rukai g as unknown;
- every Nanwang Puyuma file: Puyuma_94_113, whose Nanwang column writes lr -> ll (maintainer, 2026-12-13:
  "Bank-wide: add the Nanwang row to Puyuma_94_113.tsv ... and rebuild ILRDF_Dicts, Presidential_Apologies and
  ePark"; 2026-12-13 card r14-o-nw: "Convert these three too");
- five Amis files the detector reads as Ortho94: Amis_94_113 (maintainer, 2026-12-14, card r15-o-amis: "Apply
  Amis_94_113 to the five ePark files only, in this re-port (154 sentences)");
- Seediq Delu Valley and Tegudaya: --copy (the Seediq 94->113 table is empty) with the 2005 (Ortho94) sound values;
  Duda stays Ortho113 (maintainer, 2026-12-16, card r14-o-seediq: chose "B. Ortho94 for Delu Valley and Tegudaya;
  Duda stays Ortho113 (ey in every subcorpus)");
- the 25 Bunun files written the 2005 way (both sentence-pattern subcorpora, and the daily-conversation vocabulary
  files): Bunun_94_113 (no letter rules) with the hyphen-glottal reference bunun_glottal_reference.tsv, and the
  2005 (Ortho94) sound values (maintainer, 2026-12-16, card r15-bunun-hyphen: chose "B. Standard tier only: hyphen
  -> ' ...", note "Where the same dialect's reference writes ' at least thrice as often as -; everything else
  unchanged. Beyond that, treat as Ortho94."; card r16-hyphen-solid: chose "B. Stricter: also count the solid
  spelling", so a hyphen becomes ' only where ' is at least 3 times the hyphen and solid spellings together). The reference was made with
  `python QC/utilities/hyphen_glottal.py --language bnn --corpora_path Corpora --out
  Corpora/ePark/CodeAndDocs/bunun_glottal_reference.tsv` on this branch (66 Bunun files that write ' and rarely
  '-'; the 25 are not among them); it is committed, not rebuilt by the build;
- every Tsou file: Tsou_113_113, x -> ʉ (maintainer, 2026-12-14, card r16-tsou3: "the Tsou builds whose source is
  Ortho113 (ePark, ...) pass it; FTX restored in ePark");
- everything else: --copy.

PHON: original PHON from the file's source orthography (Ortho94 where a _94_113 table is used, Ortho113Liberal
for 113lib Amis, Ortho113 otherwise); standard PHON is always Ortho113 (add_phonology.py's own rule).

Between the two passes, two tables edit the standard FORM (which is otherwise never edited by hand); each row must
match exactly once:
- standard_restores.tsv puts back words the conversion tables wrongly respell;
- glottal_pairs.tsv gives a nine-level sentence and its word row the same spelling where they differ only by a
  glottal stop and the language's dictionaries give only one of the two (maintainer, 2026-12-13, card r9-a: "If
  there is a dictionary for that language and if it provides only one spelling of the word, use that spelling in
  both the S and W. Make these replacements on Standard (not original) using some tsv mechanism"; card r10-a2:
  "Change the 10 true glottal-stop pairs through a table in ePark's CodeAndDocs (no shared change)").

    python standardize_and_phonology.py --xml-dir Final_XML --formosanbank <root> \
        --restores standard_restores.tsv glottal_pairs.tsv
"""
import argparse, csv, os, subprocess, sys, collections
from pathlib import Path

AMIS_94_FILES = {
    'ju_xing_pian_guo_zhong_sentence_patterns_junior_high/Amis/Hengchun_Amis.xml',
    'xue_xi_ci_biao_learning_vocabulary/Amis/Hengchun_Amis.xml',
    'xue_xi_ci_biao_learning_vocabulary/Amis/Xiuguluan_Amis.xml',
    'zu_yu_duan_wen_indigenous_language_essays/Amis/Hengchun_Amis.xml',
    'zu_yu_duan_wen_indigenous_language_essays/Amis/Coastal_Amis.xml',
}
AMIS_113LIB_SUBCORPORA = {'hui_ben_ping_tai_picture_book_platform', 'jiu_jie_jiao_cai_nine_level_materials',
                          'qing_jing_zu_yu_contextual_indigenous_language'}


def plan_for(rel):
    """(standardize arguments, add_phonology orthography) for one file, path relative to the XML dir."""
    parts = rel.split('/')                         # <subcorpus>/<Language>/[East_Toda/]<file>
    sub, lang, fname = parts[0], parts[1], parts[-1]
    if lang == 'Tsou':
        return ('table', 'Tsou_113_113.tsv'), 'Ortho113'
    if lang == 'Puyuma' and fname.startswith('Nanwang_'):
        return ('table', 'Puyuma_94_113.tsv'), 'Ortho94'
    # A word list split off a lesson file (step 10d) takes its lesson file's table: the junior-high Hengchun word list
    # went through Amis_94_113 with its lesson file before the split was moved ahead of this step.
    if lang == 'Amis' and (rel in AMIS_94_FILES or rel.replace('_vocabulary.xml', '.xml') in AMIS_94_FILES):
        return ('table', 'Amis_94_113.tsv'), 'Ortho94'
    if lang == 'Amis' and sub in AMIS_113LIB_SUBCORPORA:
        return ('table', 'Amis_113lib_113.tsv'), 'Ortho113Liberal'
    if lang == 'Bunun' and (sub.startswith('ju_xing_pian_') or
                            (sub == 'sheng_huo_hui_hua_pian_daily_conversation' and fname.endswith('_vocabulary.xml'))):
        return ('table-hyphen', 'Bunun_94_113.tsv'), 'Ortho94'
    if lang == 'Seediq' and fname.split('_')[0] in ('DeluValley', 'Tegudaya'):
        return ('copy', None), 'Ortho94'
    return ('copy', None), 'Ortho113'


def restore(xml_dir, tables):
    """Apply standard-tier replacement tables: path, s_id, [w_id], from, to, ruling. An empty or missing w_id means
    the sentence's standard FORM, otherwise that word's. `from` must occur exactly once in that FORM, or else be
    absent with `to` there once: the row's change is already in the text (Southern Amis S 507 'saan', which the
    ePark site's text, step 8c, already has); such rows are counted, anything else stops the build."""
    from lxml import etree
    for table in tables:
        rows = list(csv.DictReader(open(table, encoding='utf-8', newline=''), delimiter='\t', quoting=csv.QUOTE_NONE))
        already = 0
        for r in rows:
            p = xml_dir / r['path']
            tree = etree.parse(str(p))
            hits = [s for s in tree.getroot().iter('S') if s.get('id') == r['s_id']]
            if len(hits) == 1 and r.get('w_id'):
                hits = [w for w in hits[0].findall('W') if w.get('id') == r['w_id']]
            f = hits[0].find("FORM[@kindOf='standard']") if len(hits) == 1 else None
            t = '' if f is None else (f.text or '')
            if f is not None and t.count(r['from']) == 0 and t.count(r['to']) == 1:
                already += 1
                continue
            if f is None or t.count(r['from']) != 1:
                sys.exit(f'{table}: standard-tier row does not apply once: {r}')
            f.text = f.text.replace(r['from'], r['to'])
            tree.write(str(p), encoding='utf-8', xml_declaration=True)
        print(f'{table}: {len(rows) - already} standard-tier rows applied; {already} already in the text')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--xml-dir', required=True, type=Path)
    ap.add_argument('--formosanbank', required=True, type=Path)
    ap.add_argument('--reports', required=True, type=Path, help='where standardize_warnings.csv files are moved')
    ap.add_argument('--python', default=sys.executable)
    ap.add_argument('--restores', type=Path, nargs='+', required=True,
                    help='standard-tier replacement tables, applied in order between the two passes')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    fb = a.formosanbank
    tables = fb / 'Orthographies' / 'ConversionTables'
    files = sorted(str(p.relative_to(a.xml_dir)) for p in a.xml_dir.rglob('*.xml'))
    missing = AMIS_94_FILES - set(files)
    if missing:
        sys.exit(f'Amis_94_113 files not in the build: {sorted(missing)}')
    # Group files of one language folder that share a plan into one call on the folder; otherwise call per file.
    groups = collections.defaultdict(list)
    for rel in files:
        groups[(os.path.dirname(rel), plan_for(rel))].append(rel)
    by_dir = collections.defaultdict(list)
    for (d, plan), rels in groups.items():
        by_dir[d].append((plan, rels))
    calls = []
    for d, plans in sorted(by_dir.items()):
        for (std, ortho), rels in plans:
            targets = [d] if len(plans) == 1 else rels
            calls += [(t, std, ortho) for t in targets]
    a.reports.mkdir(parents=True, exist_ok=True)
    tally = collections.Counter()

    def run(cmd):
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            sys.stdout.write(r.stdout[-3000:]); sys.stderr.write(r.stderr[-3000:])
            sys.exit(f'failed: {" ".join(cmd)}')

    for target, (mode, table), ortho in calls:
        tally[(mode, table, ortho)] += 1
        print(f'{target}: standardize {"--copy" if mode == "copy" else table}'
              f'{" + hyphen-glottal reference" if mode == "table-hyphen" else ""}; add_phonology {ortho}', flush=True)
    if a.dry_run:
        return
    for target, (mode, table), ortho in calls:
        path = a.xml_dir / target
        cmd = [a.python, str(fb / 'QC/utilities/standardize.py'), '--corpora_path', str(path)]
        if mode == 'copy':
            cmd += ['--copy']
        else:
            cmd += ['--tsv_path', str(tables / table)]
        if mode == 'table-hyphen':
            # card r16-hyphen-solid (2026-12-16): chose "B. Stricter: also count the solid spelling"
            cmd += ['--hyphen-glottal-reference', str(Path(__file__).resolve().parent / 'bunun_glottal_reference.tsv'),
                    '--hyphen-glottal-count-solid']
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            sys.stdout.write(r.stdout[-3000:]); sys.stderr.write(r.stderr[-3000:])
            sys.exit(f'failed: {" ".join(cmd)}')
        for line in r.stdout.splitlines():
            if line.startswith("hyphen -> '"):
                print('  ' + line.replace(str(a.xml_dir) + '/', ''), flush=True)
        # standardize.py writes its warnings next to --corpora_path; keep them out of the XML tree.
        for w in [path / 'standardize_warnings.csv', path.parent / 'standardize_warnings.csv']:
            if w.exists():
                w.rename(a.reports / (target.replace('/', '__') + '__standardize_warnings.csv'))
    restore(a.xml_dir, a.restores)
    for target, (mode, table), ortho in calls:
        run([a.python, str(fb / 'QC/utilities/add_phonology.py'), '--corpora_path', str(a.xml_dir / target),
             '--orthography', ortho])
    print('\ncalls by plan:')
    for (mode, table, ortho), n in sorted(tally.items(), key=str):
        print(f'  {n:4}  {"--copy" if mode == "copy" else table:22} PHON {ortho}')


if __name__ == '__main__':
    main()
