"""swadesh_id (POL-069) on the ePark sentence sets: epark-senior-high, epark-junior-high, epark-contextual and
epark-essays. Runs after step 16c (add_swadesh_ids.py), when every S has its final id and file.

The maintainer's words: card r10-sets (2026-12-15) chose "Approve these names and keys" (the four set names above,
under the r16-par7 reading); card r16-swadesh-sent (2026-12-16) chose "B. Hold this re-port until the sentence sets
are built"; card r16-par7, note: "For actual Swadesh marking, the Chinese must be identical."; r14-par: "if the site
has a sentence key, use it"; r15-par5: "Give the three sentences the key whose Chinese they match (525531, 525532,
525533)".

swadesh_sentences.tsv (xml, s_id, swadesh_id) is written by claudeplans/2026-12-16-epark-swadesh-sent/build_sets.py:
sentence patterns by the source's class + order (ePark_3 XML); keyed essays by the site's picture key; contextual
lessons and the other essays by lesson order and identical Chinese. In every set an id goes only on sentences that match
their item's most common Chinese, in at least two dialects (round 19, 2026-12-16): identical (punctuation aside); the
same name spelled differently (r19-respelled: "Match"); the same once bracketed notes are removed (r19-noteadded:
"Match"; r19-different note: "213-1 is a good match, differs only in some annotation in brackets"); in word lists, one
gloss list a subset of the other (r19-different note: "one set of glosses is a perfect subset of the other, and should
be match"). Never: a swapped name, people, language or place (r18 note: "rewritten to swap out languages, tribes,
place-names, people's names, or other proper names, then they do not match"; r19-names-now: "apply"); 不/沒/別 in one
only, unless the standard PHON is identical (r19-12characters note); the personal-name items 2-11 of class 6 (r19-namelist). A sentence-pattern S "<id>-alt" (an item's
second alternative, split off by step 10b) takes the id of its base S (card r17-alt, 2026-12-16: chose "B. Give each
the id of its base S (when the base has one)"). Every row must find its S exactly
once, the S must have no swadesh_id yet, and every value must be a row of the FormosanBank registry.

    python add_swadesh_sentences.py --xml-dir Final_XML --table swadesh_sentences.tsv --formosanbank <checkout>
"""
import argparse, collections, csv, os, sys
from lxml import etree


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--xml-dir', required=True)
    ap.add_argument('--table', required=True)
    ap.add_argument('--formosanbank', required=True, help='the FormosanBank checkout; its QC/validation/swadesh_registry.tsv is read')
    a = ap.parse_args()
    reg = {r['swadesh_id'] for r in csv.DictReader(open(os.path.join(a.formosanbank, 'QC', 'validation', 'swadesh_registry.tsv'),
                                                         encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE)}
    rows = list(csv.DictReader(open(a.table, encoding='utf-8', newline=''), delimiter='\t', quoting=csv.QUOTE_NONE))
    by_file = collections.defaultdict(dict)
    for r in rows:
        if r['swadesh_id'] not in reg:
            sys.exit(f'{r["swadesh_id"]} is not in the registry')
        by_file[r['xml']][r['s_id']] = r['swadesh_id']
    n = collections.Counter()
    for rel, want in sorted(by_file.items()):
        path = os.path.join(a.xml_dir, rel)
        tree = etree.parse(path)
        got = collections.Counter()
        for s in tree.getroot().iter('S'):
            v = want.get(s.get('id'))
            if v is None:
                continue
            if s.get('swadesh_id'):
                sys.exit(f'{rel} S {s.get("id")}: has swadesh_id {s.get("swadesh_id")} already')
            s.set('swadesh_id', v)
            got[s.get('id')] += 1
            n[v.split(':')[0]] += 1
        missing = [k for k in want if got[k] != 1]
        if missing:
            sys.exit(f'{rel}: {len(missing)} table rows do not find their S exactly once, e.g. {missing[:3]}')
        tree.write(path, encoding='utf-8', xml_declaration=True)
    for k, v in sorted(n.items()):
        print(f'  {v:6}  {k}')


if __name__ == '__main__':
    main()
