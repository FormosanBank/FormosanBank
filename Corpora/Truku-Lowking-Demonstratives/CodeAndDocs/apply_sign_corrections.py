#!/usr/bin/env python3
"""Write the reduplication boundary of the listed words with a hyphen.

    python CodeAndDocs/apply_sign_corrections.py      # right after apply_review.py

Input (committed): CodeAndDocs/gloss_sign_corrections.tsv, one row per changed text:
element_id (a W id), tier (`word` = the W's original FORM, `gloss` = the W's
original gloss in `language`), printed (the text the W holds when this step
starts), published (the text it gets), basis (the maintainer's ruling, quoted).

The step runs on the original tiers, after apply_review.py and before the shared
tools, so the standard FORM and the standard gloss are made from the corrected
text by standardize.py and apply_gloss_standard.py. It changes nothing but `~`
to `-`; the S FORM and the M tier, which carry no `~`, are not touched.

It stops, writing nothing, when a row's W is missing, when the W does not hold
`printed` exactly once in that tier, when `published` is not `printed` with every
`~` written `-`, or when the W's sentence FORM or one of its M carries a `~`.
"""
from __future__ import annotations

import argparse
import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import apply_review  # noqa: E402  (inner: text with <UNCLEAR/> written out; serialize: the build's writer)

TABLE = HERE / "gloss_sign_corrections.tsv"
COLUMNS = ["element_id", "tier", "language", "printed", "published", "basis"]


class SignCorrectionError(Exception):
    pass


def read_rows(table: Path) -> list[dict[str, str]]:
    with table.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if reader.fieldnames != COLUMNS:
            raise SignCorrectionError(f"{table.name}: columns are {reader.fieldnames}, expected {COLUMNS}")
        return list(reader)


def targets(word: ET.Element, row: dict[str, str]) -> list[ET.Element]:
    """The W's own elements of the row's tier: the original FORMs, or the
    original glosses in the row's language."""
    if row["tier"] == "word":
        return [form for form in word.findall("FORM") if form.get("kindOf") == "original"]
    if row["tier"] == "gloss":
        return [
            gloss for gloss in word.findall("TRANSL")
            if gloss.get(apply_review.XML_LANG) == row["language"] and gloss.get("kindOf") != "standard"
        ]
    raise SignCorrectionError(f"{row['element_id']}: tier {row['tier']!r} is neither 'word' nor 'gloss'")


def apply_rows(root: ET.Element, rows: list[dict[str, str]]) -> dict[str, int]:
    sentence_of = {word.get("id"): sentence for sentence in root.iter("S") for word in sentence.findall("W")}
    words = {word.get("id"): word for word in root.iter("W")}
    counts = {"word": 0, "gloss": 0}
    seen: set[tuple[str, str, str]] = set()
    for row in rows:
        where = f"{row['element_id']} ({row['tier']})"
        key = (row["element_id"], row["tier"], row["language"])
        if key in seen:
            raise SignCorrectionError(f"{where}: listed twice")
        seen.add(key)
        if not row["basis"].strip():
            raise SignCorrectionError(f"{where}: no basis")
        if "~" not in row["printed"] or row["published"] != row["printed"].replace("~", "-"):
            raise SignCorrectionError(f"{where}: published is not printed with every ~ written -")
        word = words.get(row["element_id"])
        if word is None:
            raise SignCorrectionError(f"{where}: no W with this id")
        holding = [item for item in targets(word, row) if len(item) == 0 and (item.text or "") == row["printed"]]
        if len(holding) != 1:
            found = [apply_review.inner(item) for item in targets(word, row)]
            raise SignCorrectionError(f"{where}: expected {row['printed']!r} once, the W holds {found}")
        for morpheme in word.findall("M"):
            for item in list(morpheme.findall("FORM")) + list(morpheme.findall("TRANSL")):
                if "~" in apply_review.inner(item):
                    raise SignCorrectionError(f"{where}: morpheme {morpheme.get('id')} carries a ~, which this step does not handle")
        for form in sentence_of[row["element_id"]].findall("FORM"):
            if "~" in apply_review.inner(form):
                raise SignCorrectionError(f"{where}: the sentence FORM carries a ~, which this step does not handle")
        holding[0].text = row["published"]
        counts[row["tier"]] += 1
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--xml", type=Path, default=apply_review.XML_PATH)
    parser.add_argument("--table", type=Path, default=TABLE)
    args = parser.parse_args()
    tree = ET.parse(args.xml)
    root = tree.getroot()
    try:
        rows = read_rows(args.table)
        counts = apply_rows(root, rows)
    except SignCorrectionError as error:
        raise SystemExit(f"apply_sign_corrections: {error}")
    apply_review.serialize(root, args.xml)
    print(
        f"apply_sign_corrections: {len(rows)} rows applied: ~ written - in {counts['word']} word FORMs "
        f"and {counts['gloss']} word glosses ({len({row['element_id'] for row in rows})} W)"
    )


if __name__ == "__main__":
    main()
