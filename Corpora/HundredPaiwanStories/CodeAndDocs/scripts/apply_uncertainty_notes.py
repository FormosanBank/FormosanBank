#!/usr/bin/env python3
"""Record the translator's uncertainty markers on the Paiwan FORMs.

The English translations mark an uncertain rendering with a bracketed question
mark: ``(?)`` after the word, or the doubt inside the brackets
(``(loincloth?)``, ``(?I)``, ``(? OA)``). Each one is listed in
``data/translation_uncertainty.tsv``:

* where the queried English word matches the gloss of exactly one word of the
  sentence, that word's original FORM gets ``notes="uncertain"``;
* otherwise the sentence's original FORM gets a note quoting the English that
  was queried (``uncertain: “they hit one another (?)”``), or ``uncertain: the
  whole sentence`` when the mark follows a complete sentence.

A note is added to any notes the FORM already has, separated by ``; ``. The
translation itself is not changed. The build stops if a row no longer matches
its sentence: the bracketed query must be the sentence's ``query_number``-th
and read exactly as listed, and the word must exist.
"""

from __future__ import annotations

import argparse
import csv
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
BRACKETED_QUERY = re.compile(r"\([^()]*\?[^()]*\)")
DEFAULT_TABLE = Path(__file__).resolve().parents[1] / "data" / "translation_uncertainty.tsv"


def load(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(
            csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")
        )


def add_note(form: ET.Element, note: str) -> None:
    existing = form.get("notes", "")
    parts = [part for part in existing.split("; ") if part] if existing else []
    if note not in parts:
        parts.append(note)
    form.set("notes", "; ".join(parts))


def apply(corpora_path: Path, rows: list[dict[str, str]]) -> Counter:
    by_sentence: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        by_sentence.setdefault(row["sentence"], []).append(row)
    totals: Counter = Counter()
    seen: set[str] = set()
    for path in sorted(corpora_path.rglob("*.xml")):
        tree = ET.parse(path)
        root = tree.getroot()
        changed = False
        for sentence in root.findall("S"):
            sentence_id = sentence.get("id", "")
            if sentence_id not in by_sentence:
                continue
            seen.add(sentence_id)
            english = " ".join(
                "".join(element.itertext())
                for element in sentence.findall("TRANSL")
                if element.get(XML_LANG) == "eng"
            )
            queries = [match.group(0) for match in BRACKETED_QUERY.finditer(english)]
            for row in by_sentence[sentence_id]:
                number = int(row["query_number"])
                if number > len(queries) or queries[number - 1] != row["query"]:
                    raise SystemExit(
                        f"apply_uncertainty_notes: {sentence_id}: query {number} is not "
                        f"{row['query']!r} in {english!r}"
                    )
                if row["word"]:
                    word = sentence.find(f"W[@id='{row['word']}']")
                    form = word.find("FORM[@kindOf='original']") if word is not None else None
                    if form is None:
                        raise SystemExit(f"apply_uncertainty_notes: no word {row['word']}")
                    totals["word_notes"] += 1
                else:
                    form = sentence.find("FORM[@kindOf='original']")
                    totals["sentence_notes"] += 1
                add_note(form, row["note"])
                changed = True
        if changed:
            tree.write(path, encoding="utf-8", xml_declaration=True)
            totals["files_changed"] += 1
    missing = set(by_sentence) - seen
    if missing:
        raise SystemExit(f"apply_uncertainty_notes: sentences not found: {sorted(missing)}")
    totals["rows"] = len(rows)
    return totals


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpora-path", type=Path, default=Path("XML"))
    parser.add_argument("--table", type=Path, default=DEFAULT_TABLE)
    args = parser.parse_args()
    totals = apply(args.corpora_path.resolve(), load(args.table))
    for key in ("rows", "word_notes", "sentence_notes", "files_changed"):
        print(f"{key}={totals.get(key, 0)}")


if __name__ == "__main__":
    main()
