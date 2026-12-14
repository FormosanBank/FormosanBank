#!/usr/bin/env python3
"""Move recordings that belong to no sentence out of a file of sentences, into a file of
their own: <name>_untranscribed.xml beside it.

An AUDIO directly under TEXT is read as a recording of the whole file, so it may not sit in
a file of transcribed sentences beside clips that are not (maintainer, 2026-12-14: "well
then they should be in different files. We previously had files that just contained
untranscribed audio. An <AUDIO> attached to the XML root is assumed to cover the whole
file. That's a thing to fix."). The layout follows the earlier untranscribed-only files
(WilangYutasVideos): the new TEXT copies the source file's TEXT attributes, its id gains
"_untranscribed", and it holds only AUDIO elements, in their order.

Runs after split_word_lists.py, on Final_XML. Idempotent: a file with no AUDIO directly
under TEXT, or with no S, is left alone.

    python untranscribed_companions.py --xml-dir Final_XML
"""
import argparse
import glob
import os
import sys

from lxml import etree

SUFFIX = '_untranscribed'


def clip_key(a):
    return (a.get('file'), a.get('url'), a.get('start'), a.get('end'))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--xml-dir', required=True)
    args = ap.parse_args()
    files = moved = dropped = 0
    for path in sorted(glob.glob(os.path.join(args.xml_dir, '**', '*.xml'), recursive=True)):
        if path.endswith(SUFFIX + '.xml'):
            continue
        tree = etree.parse(path)
        root = tree.getroot()
        clips = [a for a in root if a.tag == 'AUDIO']
        if not clips or root.find('S') is None:
            continue
        # A clip still attached to a sentence or word of this file belongs to that sentence
        # (e.g. a senior-high clip shared by two S, one of which was split): it is not moved,
        # and neither is a second copy of a clip already moved.
        attached = {clip_key(a) for a in root.iter('AUDIO') if a.getparent() is not root}
        keep, seen = [], set()
        for a in clips:
            root.remove(a)
            k = clip_key(a)
            if k in attached or k in seen:
                dropped += 1
                continue
            seen.add(k)
            keep.append(a)
        root.text = '\n    '
        if keep:
            out = path[:-4] + SUFFIX + '.xml'
            if os.path.exists(out):
                sys.exit(f'{out} exists already')
            text = etree.Element('TEXT', nsmap=root.nsmap)
            for k, v in root.attrib.items():
                text.set(k, v)
            text.set('id', root.get('id') + SUFFIX)
            text.text = '\n    '
            for a in keep:
                a.tail = '\n    '
                text.append(a)
            keep[-1].tail = '\n'
            etree.ElementTree(text).write(out, encoding='utf-8', xml_declaration=True)
            files += 1
            moved += len(keep)
        tree.write(path, encoding='utf-8', xml_declaration=True)
    print(f'{files:7d}  files with recordings that belong to no sentence -> *{SUFFIX}.xml')
    print(f'{moved:7d}  recordings moved')
    print(f'{dropped:7d}  not moved: the same clip is still on a sentence or word of the file, '
          'or was moved already')


if __name__ == '__main__':
    main()
