#!/usr/bin/env python3
"""One-off migration of the appendix ledgers to the unfolded layout (2026-11-29).

Before: `build_xml.py --from-source` folded the appendix (the game dialogues and
the two stories). A line repeating an earlier one went to
`consolidated_occurrences.csv`, a Mandarin-only turn went to
`rejected_lines.csv`, and the build put both back as lettered S
(`appendix_s0180a`, ...).

After: the parser does not fold texts or dialogues at all (maintainer
2026-11-29: "If by "folding" you mean excluding repeats, that applies to examle
sentences. It does not apply to texts or dialogues."; "well fix that"). Every
printed appendix line is a row of `extraction_report.csv`, in printed order,
with its S id in the `id` column. `rejected_lines.csv` keeps only the lines that
are not sentences (the four "m…", ruled "Leave out").
`consolidated_occurrences.csv` is removed.

`--from-source` needs the private PDF and pdftotext, so this script converts the
tracked ledgers instead. It rebuilds the old fold-then-restore result from the
old ledgers, then checks that the new parser's numbering
(`build_xml.number_appendix`) gives every line the same id and flags. If any
line differs, it refuses to write.

    python CodeAndDocs/migrate_appendix_ledgers.py          # check only
    python CodeAndDocs/migrate_appendix_ledgers.py --write
"""

from __future__ import annotations

import argparse
import copy
import csv
from pathlib import Path

import build_xml
from build_xml import CJK_RE, Record

CODE = build_xml.REPO_ROOT / "CodeAndDocs"
REPORT = CODE / "extraction_report.csv"
REJECTED = CODE / "rejected_lines.csv"
CONSOLIDATED = CODE / "consolidated_occurrences.csv"


def load_old_repeats(path: Path) -> list[Record]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    return [
        Record(
            seq=0,
            source_id=row["source_id"],
            pdf_page=row["pdf_page"],
            pdf_lines=row["pdf_lines"],
            dissertation_page=row["dissertation_page"],
            raw_line=build_xml.restore_report_markers(row["raw_line"]),
            form=build_xml.restore_report_markers(row["form"]),
            speaker=row["speaker"],
            flags=[],
            alternates=[
                build_xml.restore_report_markers(value)
                for value in build_xml.split_report_values(row["alternate_forms"])
            ],
        )
        for row in rows
    ]


def line_key(pdf_lines: str) -> tuple[int, int]:
    page, line = str(pdf_lines).split("|")[0].split("-")[0].split(".")
    return int(page), int(line)


def parser_flags(record: Record) -> list[str]:
    """The flags the parser gives the line (keep_form, plus slash_alternate)."""
    _, flags = build_xml.keep_form(record.form, record.source_id)
    return flags + (["slash_alternate"] if record.alternates else [])


def old_layout_unfolded(numbered: list[Record], repeats: list[Record],
                        rejected: list[Record]) -> list[Record]:
    """What the old build produced: the numbered lines, each followed by the
    repeats and Mandarin-only turns printed after it, lettered."""
    extras = [(r, True) for r in repeats] + [(r, False) for r in rejected if CJK_RE.search(r.form)]
    letters: dict[int, int] = {}
    placed: dict[int, list[Record]] = {}
    for extra, is_repeat in sorted(extras, key=lambda item: line_key(item[0].pdf_lines)):
        key = line_key(extra.pdf_lines)
        previous = max((r for r in numbered if line_key(r.pdf_lines) < key),
                       key=lambda r: line_key(r.pdf_lines))
        count = letters.get(previous.seq, 0)
        letters[previous.seq] = count + 1
        extra = copy.deepcopy(extra)
        extra.record_id = f"appendix_s{previous.seq:04d}{'abcdefgh'[count]}"
        extra.flags = parser_flags(extra)
        if is_repeat:
            extra.flags.append("repeated_line")
        placed.setdefault(previous.seq, []).append(extra)
    out: list[Record] = []
    for record in numbered:
        record = copy.deepcopy(record)
        record.record_id = f"appendix_s{record.seq:04d}"
        out.append(record)
        out.extend(placed.get(record.seq, []))
    for position, record in enumerate(out, start=1):
        record.seq = position
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if not CONSOLIDATED.exists():
        raise SystemExit("Already migrated: consolidated_occurrences.csv is gone.")
    numbered = build_xml.load_appendix_report(REPORT)
    repeats = load_old_repeats(CONSOLIDATED)
    rejected = build_xml.load_appendix_report(REJECTED)
    lines = old_layout_unfolded(numbered, repeats, rejected)

    # the new parser's numbering, on the same lines in printed order
    fresh = copy.deepcopy(lines)
    for record in fresh:
        record.record_id, record.seq = "", 0
        record.flags = [f for f in record.flags if f != "repeated_line"]
    build_xml.number_appendix(fresh)
    differences = [
        (a.pdf_lines, a.record_id, b.record_id, a.flags, b.flags)
        for a, b in zip(lines, fresh)
        if (a.record_id, a.seq, a.flags) != (b.record_id, b.seq, b.flags)
    ]
    printed_order = [line_key(r.pdf_lines) for r in lines] == sorted(line_key(r.pdf_lines) for r in lines)
    kept_out = [r for r in rejected if not CJK_RE.search(r.form)]
    for position, record in enumerate(kept_out, start=1):
        record.seq = position
    print(f"appendix lines: {len(lines)} ({len(numbered)} numbered, {len(repeats)} repeated, "
          f"{len(lines) - len(numbered) - len(repeats)} Mandarin-only); left out: {len(kept_out)}")
    print(f"in printed order: {printed_order}; lines where number_appendix differs: {len(differences)}")
    for item in differences:
        print("  DIFFERS", item)
    if differences or not printed_order:
        raise SystemExit("Refusing to migrate: the new numbering does not reproduce the old ids.")
    if args.write:
        build_xml.write_report(REPORT, lines)
        build_xml.write_report(REJECTED, kept_out)
        CONSOLIDATED.unlink()
        print(f"Wrote {REPORT.name} ({len(lines)} rows) and {REJECTED.name} ({len(kept_out)} rows); "
              f"removed {CONSOLIDATED.name}")


if __name__ == "__main__":
    main()
