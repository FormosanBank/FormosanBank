"""Remove the doubled slash in picture-book recording URLs: https://web.klokah.tw/text/sound//<text>/<id>.mp3.

22,150 AUDIO/@url values published before the 2026-12 re-port have it (the URL fix in Hunter's PR #164, taken
by the maintainer on 2026-12-11: "double slash removed"). Only the URL changes; the file name does not.
"""
import argparse, os
from lxml import etree

BAD, GOOD = 'https://web.klokah.tw/text/sound//', 'https://web.klokah.tw/text/sound/'

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--xml-dir', required=True)
    a = ap.parse_args()
    n = 0
    for dirpath, _, files in sorted(os.walk(a.xml_dir)):
        for f in sorted(files):
            if not f.endswith('.xml'):
                continue
            p = os.path.join(dirpath, f)
            tree = etree.parse(p)
            hit = 0
            for x in tree.getroot().iter('AUDIO'):
                u = x.get('url')
                if u and u.startswith(BAD):
                    x.set('url', GOOD + u[len(BAD):]); hit += 1
            if hit:
                tree.write(p, encoding='utf-8', xml_declaration=True); n += hit
    print(f'AUDIO/@url double slash removed: {n}')

if __name__ == '__main__':
    main()
