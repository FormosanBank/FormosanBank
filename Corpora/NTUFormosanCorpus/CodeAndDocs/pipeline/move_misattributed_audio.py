#!/usr/bin/env python3
"""Take recordings NTU attaches to the wrong record off that record; keep them as untranscribed audio.

misattributed_audio.tsv lists each case: the file (relative to XML/), the S id, the
recording's url and the reason. NTU's source gives each of these recordings to two
different words; the other word keeps it. For each row this step removes the S's AUDIO
with that url and, unless the file already has one, adds an AUDIO with the same
attributes directly under TEXT, which is how FormosanBank marks untranscribed audio
(maintainer, 2026-12-13: "Drop the 2 likely-wrong clips from those items; move to
untranscribed audio for NTU." and "Also add under TEXT").

The edits are made as text, so the rest of the file keeps its bytes. Idempotent: a row
whose AUDIO is already gone and whose TEXT-level AUDIO is present changes nothing. A row
that matches neither stops the step.

    python move_misattributed_audio.py --xml_dir ../../XML
"""
from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

TABLE = Path(__file__).with_name("misattributed_audio.tsv")
TEXT_OPEN = re.compile(r"<TEXT\b[^>]*>\n")


def s_block(text: str, s_id: str) -> re.Match | None:
    return re.search(r'(?m)^(?P<indent>[ \t]*)<S id="%s"[^>]*>\n.*?^(?P=indent)</S>\n' % re.escape(s_id), text, re.S)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--xml_dir", type=Path, required=True)
    parser.add_argument("--table", type=Path, default=TABLE)
    args = parser.parse_args()
    rows = [r for r in csv.DictReader(
        (line for line in args.table.open(encoding="utf-8") if not line.startswith("#")), delimiter="\t")]
    moved = listed = 0
    for row in rows:
        path = args.xml_dir / row["file"]
        text = path.read_text(encoding="utf-8")
        block = s_block(text, row["s_id"])
        if block is None:
            raise SystemExit(f"{row['file']}: no S {row['s_id']}")
        line = re.search(r'(?m)^[ \t]*<AUDIO [^>]*url="%s"[^>]*/>\n' % re.escape(row["url"]), block.group(0))
        if line:
            text = text[:block.start()] + block.group(0).replace(line.group(0), "", 1) + text[block.end():]
            moved += 1
        audio = line.group(0).strip() if line else None
        opening = TEXT_OPEN.search(text)
        head_end = text.find("<S ", opening.end())
        if f'url="{row["url"]}"' not in text[opening.end():head_end]:
            if audio is None:
                raise SystemExit(f"{row['file']}: {row['s_id']} has no AUDIO {row['url']} and TEXT does not list it")
            first_s = text.rfind("\n", 0, head_end) + 1      # start of the first <S> line
            indent = text[first_s:head_end]
            text = text[:first_s] + f"{indent}{audio}\n" + text[first_s:]
            listed += 1
        path.write_text(text, encoding="utf-8")
        print(f"{row['file']} {row['s_id']}: {row['url'].rsplit('/', 1)[-1]}")
    print(f"recordings taken off a record: {moved}; added under TEXT as untranscribed: {listed}")


if __name__ == "__main__":
    main()
