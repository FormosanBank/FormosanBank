"""Apply corrections.tsv to the built XML: one row per change to one element of one sentence.

Columns (tab-separated, header row):
  path      file relative to the XML folder, as the build names it before split_word_lists.py
  s_id      the S id
  element   FORM:original | TRANSL:zho | TRANSL:eng | S, or W=<word id>/FORM:original or
            W=<word id>/TRANSL:zho for one word row of the sentence
  action    replace (old -> new, whole text of the element) | delete (the S; old = its original FORM)
  old       the text the build must have there now; a row whose old text is not found stops the build
  new       the replacement (empty for delete)
  ruling    the maintainer's ruling the row carries out (card id and words)

Every row must apply exactly once, so a source change that makes a row stale is caught, not skipped.
"""
import argparse, csv, sys, collections
from pathlib import Path
from lxml import etree

XL = '{http://www.w3.org/XML/1998/namespace}lang'


def find(s, element):
    if element.startswith('W='):
        wid, element = element[2:].split('/', 1)
        words = [w for w in s.findall('W') if w.get('id') == wid]
        if len(words) != 1:
            return []
        s = words[0]
    tag, kind = element.split(':')
    attr = 'kindOf' if tag == 'FORM' else XL
    hits = [x for x in s.findall(tag) if x.get(attr) == kind]
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--xml-dir', required=True, type=Path)
    ap.add_argument('--table', required=True, type=Path)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.table, encoding='utf-8', newline=''), delimiter='\t', quoting=csv.QUOTE_NONE))
    by_file = collections.defaultdict(list)
    for i, r in enumerate(rows, 2):
        by_file[r['path']].append((i, r))
    problems, done = [], collections.Counter()
    for path, rs in sorted(by_file.items()):
        p = a.xml_dir / path
        if not p.exists():
            problems += [f'line {i}: {path}: no such file' for i, _ in rs]
            continue
        tree = etree.parse(str(p))
        root = tree.getroot()
        index = {s.get('id'): s for s in root.iter('S')}
        for i, r in rs:
            s = index.get(r['s_id'])
            if s is None:
                problems.append(f'line {i}: {path} S {r["s_id"]}: no such S'); continue
            if r['action'] == 'delete':
                f = find(s, 'FORM:original')
                if len(f) != 1 or (f[0].text or '') != r['old']:
                    problems.append(f'line {i}: {path} S {r["s_id"]}: original FORM is {[x.text for x in f]!r}, '
                                    f'row expects {r["old"]!r}'); continue
                s.getparent().remove(s); done['delete S'] += 1
            elif r['action'] == 'replace':
                hits = find(s, r['element'])
                if len(hits) != 1 or (hits[0].text or '') != r['old']:
                    problems.append(f'line {i}: {path} S {r["s_id"]} {r["element"]}: is {[x.text for x in hits]!r}, '
                                    f'row expects {r["old"]!r}'); continue
                hits[0].text = r['new']; done['replace ' + r['element']] += 1
            else:
                problems.append(f'line {i}: unknown action {r["action"]!r}')
        tree.write(str(p), encoding='utf-8', xml_declaration=True)
    for k, v in sorted(done.items()):
        print(f'{v:6}  {k}')
    if problems:
        print(f'{len(problems)} rows did not apply:'); [print('  ' + x) for x in problems]
        sys.exit(1)


if __name__ == '__main__':
    main()
