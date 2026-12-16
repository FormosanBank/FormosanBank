#!/usr/bin/env python3
"""Move recordings that belong to no sentence out of a file of sentences, into a file of
their own: <name>_untranscribed.xml beside it.

An AUDIO directly under TEXT is read as a recording of the whole file, so it may not sit in
a file of transcribed sentences beside clips that are not (maintainer, 2026-12-14: "well
then they should be in different files. We previously had files that just contained
untranscribed audio. An <AUDIO> attached to the XML root is assumed to cover the whole
file. That's a thing to fix."; card r5-companions: the ILRDF_Dicts and NTUFormosanCorpus
fixes go with the ePark re-port). The layout follows the earlier untranscribed-only files
(WilangYutasVideos): the new TEXT copies the source file's TEXT start tag with "_untranscribed"
added to its id, and holds only the AUDIO elements, in their order.

Every AUDIO this corpus's build leaves directly under TEXT is a leftover clip (a recording
taken off a sentence), never a recording of the whole text. A clip that is also still on a
sentence or word of the same file is dropped from TEXT rather than moved, unless
--keep-attached is given (NTUFormosanCorpus: maintainer, 2026-12-13, on its two clips that
NTU gives to two words: "Drop the 2 likely-wrong clips from those items; move to
untranscribed audio for NTU." and "Also add under TEXT").

The file is edited as text, so everything but the moved AUDIO lines keeps its bytes. The
last build step; a file with no AUDIO directly under TEXT, or with no S, is left alone.

    python untranscribed_companions.py --xml-dir <XML dir> [--keep-attached]
"""
import argparse
import glob
import os
import re
import sys

from lxml import etree

SUFFIX = '_untranscribed'
TEXT_OPEN = re.compile(r'<TEXT\b[^>]*>')
AUDIO_LINE = re.compile(r'[ \t]*<AUDIO\b[^>]*/>[ \t]*\n')


def clip_key(attrs):
    return (attrs.get('file'), attrs.get('url'), attrs.get('start'), attrs.get('end'))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--xml-dir', required=True)
    ap.add_argument('--keep-attached', action='store_true',
                    help='move a TEXT-level clip even if a sentence of the file also carries it')
    args = ap.parse_args()
    files = moved = dropped = 0
    for path in sorted(glob.glob(os.path.join(args.xml_dir, '**', '*.xml'), recursive=True)):
        if path.endswith(SUFFIX + '.xml'):
            continue
        root = etree.parse(path).getroot()
        clips = [a for a in root if a.tag == 'AUDIO']
        if not clips or root.find('S') is None:
            continue
        attached = {clip_key(a.attrib) for a in root.iter('AUDIO') if a.getparent() is not root}
        raw = open(path, encoding='utf-8').read()
        head_end = TEXT_OPEN.search(raw).end()
        first_s = raw.index('<S', head_end)
        region = raw[head_end:first_s]
        lines = list(AUDIO_LINE.finditer(region))
        if len(lines) != len(clips):
            sys.exit(f'{path}: {len(clips)} AUDIO under TEXT but {len(lines)} AUDIO lines before the first S')
        keep, seen = [], set()
        for m, a in zip(lines, clips):
            k = clip_key(a.attrib)
            if (k in attached and not args.keep_attached) or k in seen:
                dropped += 1
                continue
            seen.add(k)
            keep.append(m.group(0))
        new_region = AUDIO_LINE.sub('', region)
        out_raw = raw[:head_end] + new_region + raw[first_s:]
        if keep:
            out = path[:-4] + SUFFIX + '.xml'
            if os.path.exists(out):
                sys.exit(f'{out} exists already')
            decl = raw[:raw.index('<TEXT')]
            open_tag = TEXT_OPEN.search(raw).group(0)
            tid = root.get('id')
            new_tag = open_tag.replace(f'id="{tid}"', f'id="{tid}{SUFFIX}"', 1)
            if new_tag == open_tag:
                sys.exit(f'{path}: cannot find id="{tid}" in the TEXT start tag')
            nl = '\n' if raw.endswith('\n') else ''
            with open(out, 'w', encoding='utf-8') as fh:
                fh.write(decl + new_tag + '\n' + ''.join(keep) + '</TEXT>' + nl)
            files += 1
            moved += len(keep)
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(out_raw)
    print(f'{files:7d}  files with recordings that belong to no sentence -> *{SUFFIX}.xml')
    print(f'{moved:7d}  recordings moved')
    print(f'{dropped:7d}  not moved: the same clip is still on a sentence or word of the file, '
          'or was moved already')


if __name__ == '__main__':
    main()
