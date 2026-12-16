"""swadesh_id (POL-069) on the ePark sentence sets: epark-senior-high, epark-junior-high, epark-contextual and
epark-essays. Runs after step 16c (add_swadesh_ids.py), when every S has its final id and file.

The maintainer's words: card r10-sets (2026-12-15) chose "Approve these names and keys" (the four set names above,
under the r16-par7 reading); card r16-swadesh-sent (2026-12-16) chose "B. Hold this re-port until the sentence sets
are built"; card r16-par7, note: "For actual Swadesh marking, the Chinese must be identical."; r14-par: "if the site
has a sentence key, use it"; r15-par5: "Give the three sentences the key whose Chinese they match (525531, 525532,
525533)".

swadesh_sentences.tsv (xml, s_id, swadesh_id) is written by claudeplans/2026-12-16-epark-swadesh-sent/build_sets.py:
sentence patterns by the source's class + order (ePark_3 XML), contextual lessons by lesson order (r16-par7). The essays
have no ids (r20-reworded note: "I'm just going to say "essays" is excluded from Swadesh. They just seem too
different."). Within an item, sets are formed one after another around the most common Chinese still unassigned; each
set of 2+ dialects gets an id, <key> for the largest, <key>b, <key>c ... for the next (r20-different note: "Each group
gets their own Swadesh id"). A sentence joins a set if its Chinese is identical to the set's (punctuation aside); the
same name, differing only in capitals, glottal stops or at most one
edit per three letters (r21-respelled note); the same apart from a bracketed note, unless both carry
notes that say different things (r19-noteadded); X = Y(如X) (r20-12characters note); in word lists, one shared gloss (r20-213-4
"overlap"), unless both carry bracketed notes on it that say different things
(neither contains the other nor is 60% alike, 如 aside: 洗(衣物類) / 洗(如洗澡)); or judged a restatement, swadesh_judged.tsv (my reading, with your r21-judged changes: 請, 大家好/同學好
and 這/那 differences are not restatements) (r20-reworded
note: "Can you just read these and decide whether they mean the same thing?"). Never: a different name, people,
language or place (r18 note), different numbers (r20-12characters note), 不/沒/別 in one only (r19-12characters note),
class 6 personal-name items 2-11 (r19-namelist). Conservative throughout (r20-different note: "misses are better than
false positives"). A sentence-pattern S "<id>-alt" takes its base S's id (r17-alt). Every row must find its S exactly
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
