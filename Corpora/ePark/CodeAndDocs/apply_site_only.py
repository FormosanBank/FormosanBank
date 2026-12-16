"""The 30 level 1-9 nine-level sentences the ePark website has and the source did not. Runs right after step 8e3
(apply_east_toda.py), before the cleaning of step 8d, so the new sentences go through every later step.

The maintainer's words (decision page "ePark Update List", card r16-site-only, 2026-12-16): chose "B. Add the 30,
with the site's word lists and recordings, in this re-port". Card r16-hf-format: chose "B. Upload them as the site
serves them".

site_only.tsv (written by claudeplans/2026-12-16-epark-site-only/gen_site_only.py from the 2026-12-12 fetch of
levels 1-9 and the 2026-12-15 recordings) has one row per sentence:
  xml        <Language>/<Dialect>_<Language>.xml under jiu_jie_jiao_cai_nine_level_materials/
  s_id       L<level>_C<lesson>_<position>, the site's own numbering
  position   after; anchor_s: the S it follows (the sentence before it in the site's level-lesson-position order;
             rows are in that order, so a missing lesson follows the previous lesson)
  original, zho   the site's sentence and its Chinese
  file, url, end  the sentence recording
  words      JSON [[form, Chinese, file, url, end], ...]: the site's words with letters, in order; W ids <s_id>-<k>

    python apply_site_only.py --xml-dir Final_XML --table site_only.tsv
"""
import argparse, csv, json, sys
from pathlib import Path
from lxml import etree

SUB = 'jiu_jie_jiao_cai_nine_level_materials'
XML_LANG = '{http://www.w3.org/XML/1998/namespace}lang'


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--xml-dir', required=True)
    ap.add_argument('--table', required=True)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.table, encoding='utf-8', newline=''), delimiter='\t', quoting=csv.QUOTE_NONE))
    by_file = {}
    for r in rows:
        by_file.setdefault(r['xml'], []).append(r)
    n_s = n_w = n_rec = 0
    for rel, rs in by_file.items():
        path = Path(a.xml_dir) / SUB / rel
        tree = etree.parse(str(path))
        root = tree.getroot()
        for r in rs:
            if r['position'] != 'after':
                sys.exit(f'{rel} {r["s_id"]}: unknown position {r["position"]!r}')
            if root.find(f"S[@id='{r['s_id']}']") is not None:
                sys.exit(f'{rel}: S {r["s_id"]} exists already')
            anchor = root.findall(f"S[@id='{r['anchor_s']}']")
            if len(anchor) != 1:
                sys.exit(f'{rel}: anchor S {r["anchor_s"]} found {len(anchor)} times')
            s = etree.Element('S', id=r['s_id'])
            etree.SubElement(s, 'FORM', kindOf='original').text = r['original']
            etree.SubElement(s, 'TRANSL', {XML_LANG: 'zho'}).text = r['zho']
            for k, (form, zho, wf, wu, we) in enumerate(json.loads(r['words']), 1):
                w = etree.SubElement(s, 'W', id=f'{r["s_id"]}-{k}')
                etree.SubElement(w, 'FORM', kindOf='original').text = form
                if zho:
                    etree.SubElement(w, 'TRANSL', {XML_LANG: 'zho'}).text = zho
                if wf:
                    etree.SubElement(w, 'AUDIO', file=wf, url=wu, start='0', end=we); n_rec += 1
                n_w += 1
            if r['file']:
                etree.SubElement(s, 'AUDIO', file=r['file'], url=r['url'], start='0', end=r['end']); n_rec += 1
            s.tail = anchor[0].tail
            anchor[0].addnext(s)
            n_s += 1
        tree.write(str(path), encoding='utf-8', xml_declaration=True)
    print(f'  {n_s} sentences, {n_w} words, {n_rec} recordings added in {len(by_file)} files')


if __name__ == '__main__':
    main()
