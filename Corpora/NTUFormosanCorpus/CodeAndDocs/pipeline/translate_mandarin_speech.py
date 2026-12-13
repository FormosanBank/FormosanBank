#!/usr/bin/env python3
"""Give each record of Mandarin speech its own text as its Chinese translation.

pipeline_stories.py puts Mandarin speech that a sentence's Chinese translation does
not cover into a record of its own, with no translation (the source gives it none) and
the note "Mandarin speech (code-switch), split from the sentence it was transcribed
in: ...". Mandarin is its own Chinese translation, as a word written in Han characters
is its own Chinese gloss, so this step adds <TRANSL xml:lang="zho"> holding exactly the
original FORM's content (an <UNCLEAR/> marker included) to each such record that has
no translation. The maintainer chose this on 2026-12-13, from the option "add a
Mandarin translation that is the record's own text, as for code-switched words".

The translation is inserted as text after the record's last child, so nothing else in
the file changes. Idempotent: a record that already has a translation is left alone.

    python translate_mandarin_speech.py --xml_dir <work dir>
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

NOTE = "Mandarin speech (code-switch), split from the sentence it was transcribed in"
S_BLOCK = re.compile(r"(?m)^(?P<indent>[ \t]*)<S id=\"[^\"]*\"[^>]*>\n.*?^(?P=indent)</S>\n", re.S)
FORM_ORIGINAL = re.compile(r"<FORM kindOf=\"original\"(?![^>]*\bver=)[^>]*>(?P<content>.*?)</FORM>", re.S)
LAST_CHILD_INDENT = re.compile(r"\n(?P<indent>[ \t]+)[^\n]*\n[ \t]*</S>\n\Z")


def translate(block: str) -> str | None:
    if NOTE not in block or "<TRANSL" in block:
        return None
    form = FORM_ORIGINAL.search(block)
    if form is None or not form.group("content").strip():
        return None
    indent = LAST_CHILD_INDENT.search(block).group("indent")
    close = block.rindex("</S>")
    line_start = block.rindex("\n", 0, close) + 1
    return (block[:line_start] + f'{indent}<TRANSL xml:lang="zho">{form.group("content")}</TRANSL>\n'
            + block[line_start:])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--xml_dir", type=Path, required=True)
    args = parser.parse_args()
    total = 0
    for path in sorted(args.xml_dir.rglob("*.xml")):
        text = path.read_text(encoding="utf-8")
        if NOTE not in text:
            continue
        added = 0

        def replace(m: re.Match) -> str:
            nonlocal added
            new = translate(m.group(0))
            if new is None:
                return m.group(0)
            added += 1
            return new

        out = S_BLOCK.sub(replace, text)
        if added:
            path.write_text(out, encoding="utf-8")
            print(f"{path.name}: {added} Mandarin-speech records given their own text as zho translation")
        total += added
    print(f"Mandarin-speech records translated: {total}")


if __name__ == "__main__":
    main()
