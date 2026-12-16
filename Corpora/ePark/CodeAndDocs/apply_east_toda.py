#!/usr/bin/env python3
"""East Toda: the 437 level 1-9 nine-level sentences of the variety the ePark website lists as 東都達賽德克語
(dialect 45 of the twelve-level course), as their own file. Runs after step 8e2, before the cleaning of step 8d, so
the file goes through every later step like the other nine-level files.

The maintainer's words (decision page "ePark Update List"): card r13-s (2026-12-13) chose "Add it in this re-port
(dialect label asked separately)", note: "But label it as Duda/Toda. But put it in its own folder (we usually have
different dialects in different folders) and state in Notes & Caveats that there is this small number of Eastern Toda
sentences. That not being a recognized dialect, it's left in as Toda but could be analyzed. Also please confirm we
have no other subcorpora with East Toda."; card r14-s (2026-12-14) chose "This layout and sentence" for the layout
jiu_jie_jiao_cai_nine_level_materials/Seediq/East_Toda/Duda_Seediq.xml, TEXT xml:lang="trv" dialect="Duda", TEXT id
jiu_jie_jiao_cai_nine_level_materials_Duda_Seediq_East_Toda, the 437 sentences keeping the site's ids.

east_toda.tsv (s_id, original, zho, file, url, end, words) was made from the 2026-12-12 fetch of the course and the
recordings downloaded on 2026-12-15 (claudeplans/2026-12-16-epark-east-toda/gen_east_toda.py). s_id is the site's
level, lesson and order (L01_C01_01); a word row is <S id>-<k> for the k-th word with letters, in the site's order
(punctuation-only words left out, as in step 10b); words is JSON [[form, Chinese, file, url, end], ...]. Every
sentence and word has the site's recording (start 0, end its length). The other TEXT attributes are those of the
Duda Seediq nine-level file.

    python apply_east_toda.py --xml-dir Final_XML --table east_toda.tsv
"""
import argparse, csv, json, sys
from pathlib import Path
from lxml import etree

SUB = 'jiu_jie_jiao_cai_nine_level_materials'
TID = SUB + '_Duda_Seediq_East_Toda'
XML_LANG = '{http://www.w3.org/XML/1998/namespace}lang'


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--xml-dir', required=True)
    ap.add_argument('--table', required=True)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.table, encoding='utf-8', newline=''), delimiter='\t', quoting=csv.QUOTE_NONE))
    duda = etree.parse(str(Path(a.xml_dir) / SUB / 'Seediq' / 'Duda_Seediq.xml')).getroot()
    out = Path(a.xml_dir) / SUB / 'Seediq' / 'East_Toda' / 'Duda_Seediq.xml'
    if out.exists():
        sys.exit(f'{out} exists already')
    root = etree.Element('TEXT')
    for k, v in duda.attrib.items():
        root.set(k, v)
    root.set('id', TID)
    root.set('source', '九階教材 東都達賽德克語 (East Toda)')
    if root.get(XML_LANG) != 'trv' or root.get('dialect') != 'Duda':
        sys.exit(f'unexpected Duda TEXT attributes: {dict(root.attrib)}')
    ids, n_w = set(), 0
    for r in rows:
        if r['s_id'] in ids:
            sys.exit(f'duplicate S id {r["s_id"]}')
        ids.add(r['s_id'])
        s = etree.SubElement(root, 'S', id=r['s_id'])
        etree.SubElement(s, 'FORM', kindOf='original').text = r['original']
        etree.SubElement(s, 'TRANSL', {XML_LANG: 'zho'}).text = r['zho']
        for k, (form, zho, wf, wu, we) in enumerate(json.loads(r['words']), 1):
            w = etree.SubElement(s, 'W', id=f'{r["s_id"]}-{k}')
            etree.SubElement(w, 'FORM', kindOf='original').text = form
            if zho:
                etree.SubElement(w, 'TRANSL', {XML_LANG: 'zho'}).text = zho
            if wf:
                etree.SubElement(w, 'AUDIO', file=wf, url=wu, start='0', end=we)
            n_w += 1
        if r['file']:
            etree.SubElement(s, 'AUDIO', file=r['file'], url=r['url'], start='0', end=r['end'])
    out.parent.mkdir(parents=True)
    etree.ElementTree(root).write(str(out), encoding='UTF-8', xml_declaration=True, pretty_print=True)
    print(f'  {len(rows)} sentences, {n_w} words -> {out.relative_to(a.xml_dir)}')


if __name__ == '__main__':
    main()
