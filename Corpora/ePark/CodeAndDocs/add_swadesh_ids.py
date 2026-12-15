#!/usr/bin/env python3
"""swadesh_id (POL-069) on the learning vocabulary: every entry S gets epark-vocabulary:<LL-NN>, the site's item code
for the entry (vocabulary.tsv column "code", the LL-NN of the entry's klokah audio URL), so the same item carries the
same value in all 42 dialects. Runs last, after step 16b, when every S has its final id.

The maintainer's words: card r11-par (2026-12-13) chose "Approve as proposed"; 2026-12-15 chat: "OK, let's use
`swadesh_id`. Go ahead and build it." and "The swadesh_id is a claim that the creator of some resource explicitly marked
two or more items as being cross-language/dialect equivalents."; card r10-apply (2026-12-15) chose "B. A script in
each corpus's CodeAndDocs". The vocabulary's item codes are the site's own: the same code is the same slot of the
word list in every dialect. S made from an entry's remark (vocabulary.tsv origin "remark") get none: a remark is not
the item. Every value must be a row of QC/validation/swadesh_registry.tsv (set epark-vocabulary); an unregistered
code, or an S with no row in vocabulary.tsv, stops the build. Other ePark subcorpora get no swadesh_id here (not ruled
for this re-port).

    python add_swadesh_ids.py --xml-dir Final_XML --table vocabulary.tsv --formosanbank <FormosanBank checkout>
"""
import argparse
import os, collections, csv, sys
from pathlib import Path
from lxml import etree

SECTION = 'xue_xi_ci_biao_learning_vocabulary'


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--xml-dir', required=True)
    ap.add_argument('--table', required=True)
    ap.add_argument('--formosanbank', required=True, help='the FormosanBank checkout; its QC/validation/swadesh_registry.tsv is read')
    a = ap.parse_args()
    code = {(r['file'], r['id']): r['code'] for r in csv.DictReader(open(a.table, encoding='utf-8'), delimiter='\t')
            if r['action'] != 'remove'}
    reg = {r['swadesh_id'] for r in csv.DictReader(open(os.path.join(a.formosanbank, 'QC', 'validation', 'swadesh_registry.tsv'), encoding='utf-8'), delimiter='\t')}
    c, errors = collections.Counter(), []
    base = Path(a.xml_dir) / SECTION
    for path in sorted(base.glob('*/*.xml')):
        if path.name.endswith('_untranscribed.xml'):
            continue
        rel = path.relative_to(base).as_posix()
        tree = etree.parse(str(path))
        for s in tree.getroot().iter('S'):
            k = (rel, s.get('id'))
            if k not in code:
                errors.append(f'{rel} S {s.get("id")}: no row in {a.table}'); continue
            if not code[k]:
                c['no item code (remark S and 6 others)'] += 1; continue
            v = f'epark-vocabulary:{code[k]}'
            if v not in reg:
                errors.append(f'{rel} S {s.get("id")}: {v} not in the registry'); continue
            s.set('swadesh_id', v); c['swadesh_id set'] += 1
        tree.write(str(path), encoding='UTF-8', xml_declaration=True)
    if errors:
        print('\n'.join(errors[:30])); sys.exit(f'add_swadesh_ids: {len(errors)} problems')
    for k, v in sorted(c.items()):
        print(f'  {v:6}  {k}')


if __name__ == '__main__':
    main()
