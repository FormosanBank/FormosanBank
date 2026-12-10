#!/usr/bin/env python3
"""Record the uncertainty markers of the translations and the Paiwan line.

The English translations mark an uncertain rendering with a bracketed question
mark: ``(?)`` after the word, or the doubt inside the brackets
(``(loincloth?)``, ``(?I)``, ``(? OA)``). Each one is listed in
``data/translation_uncertainty.tsv`` with the note it gives:

* a bare ``(?)`` gives ``uncertain``; where the queried English word matches
  the gloss of exactly one word of the sentence, the note goes on that word's
  original FORM, otherwise on the English TRANSL, quoting the English
  that was queried (``uncertain: “they hit one another (?)”``), or reading
  ``uncertain: the whole sentence`` when the mark follows a complete sentence;
* a query with words in it, ``(?X)`` or ``(X?)``, offers X as an alternative
  rendering. Each of these 14 was reviewed one by one: the note spells out
  what was queried (``The author indicated uncertainty about the translation
  of “apron”; possibly “loincloth”``; for ``(? OA)``, ``… about Ogawa & Asai's
  translation of “ancestor”``) and sits on the Paiwan word(s) the English
  renders, or on the English TRANSL where no word does.

The book also prints ``(?)`` after 11 words of the Paiwan line itself
(``paqeteleng(?)``). apply_manual_corrections.py removes that mark from the
sentence and notes it there; ``data/source_uncertain_words.tsv`` names the word
each one follows, and that word's original FORM gets ``notes="uncertain"``.

A note is added to any notes the element already has (on the English TRANSL,
the book's own translation notes come first), separated by ``; ``. The
translation text itself is not changed here; apply_translation_brackets.py,
which runs next, removes the reviewed brackets. The build stops if a row no longer matches
its sentence: the bracketed query must be the sentence's ``query_number``-th
and read exactly as listed, and the word must exist with the listed form.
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
DATA = Path(__file__).resolve().parents[1] / "data"
DEFAULT_TABLE = DATA / "translation_uncertainty.tsv"
DEFAULT_SOURCE_WORDS = DATA / "source_uncertain_words.tsv"
SOURCE_NOTE = "uncertain"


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


def apply(
    corpora_path: Path, rows: list[dict[str, str]], source_words: list[dict[str, str]]
) -> Counter:
    by_sentence: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        by_sentence.setdefault(row["sentence"], []).append(row)
    source_by_word = {row["word"]: row for row in source_words}
    totals: Counter = Counter()
    seen: set[str] = set()
    seen_words: set[str] = set()
    for path in sorted(corpora_path.rglob("*.xml")):
        tree = ET.parse(path)
        root = tree.getroot()
        changed = False
        for word in root.iter("W"):
            row = source_by_word.get(word.get("id", ""))
            if row is None:
                continue
            form = word.find("FORM[@kindOf='original']")
            if form is None or form.text != row["word_form"]:
                raise SystemExit(
                    f"apply_uncertainty_notes: {row['word']} is not {row['word_form']!r}"
                )
            add_note(form, SOURCE_NOTE)
            seen_words.add(row["word"])
            totals["source_word_notes"] += 1
            changed = True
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
                    # One query can be about a word the Paiwan names twice
                    # (065S3): the ids are comma-separated.
                    forms = []
                    for word_id in row["word"].split(","):
                        word = sentence.find(f"W[@id='{word_id}']")
                        form = word.find("FORM[@kindOf='original']") if word is not None else None
                        if form is None:
                            raise SystemExit(f"apply_uncertainty_notes: no word {word_id}")
                        forms.append(form)
                    totals["word_notes"] += len(forms)
                else:
                    # A note about the English with no single Paiwan word goes
                    # on the English TRANSL, after the book's own notes.
                    forms = [
                        element
                        for element in sentence.findall("TRANSL")
                        if element.get(XML_LANG) == "eng" and element.get("ver") is None
                    ][:1]
                    if not forms:
                        raise SystemExit(f"apply_uncertainty_notes: {sentence_id}: no English TRANSL")
                    totals["sentence_notes"] += 1
                for form in forms:
                    add_note(form, row["note"])
                changed = True
        if changed:
            tree.write(path, encoding="utf-8", xml_declaration=True)
            totals["files_changed"] += 1
    missing = set(by_sentence) - seen
    if missing:
        raise SystemExit(f"apply_uncertainty_notes: sentences not found: {sorted(missing)}")
    missing_words = set(source_by_word) - seen_words
    if missing_words:
        raise SystemExit(f"apply_uncertainty_notes: words not found: {sorted(missing_words)}")
    totals["rows"] = len(rows)
    return totals


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpora-path", type=Path, default=Path("XML"))
    parser.add_argument("--table", type=Path, default=DEFAULT_TABLE)
    parser.add_argument("--source-words", type=Path, default=DEFAULT_SOURCE_WORDS)
    args = parser.parse_args()
    totals = apply(args.corpora_path.resolve(), load(args.table), load(args.source_words))
    for key in ("rows", "word_notes", "sentence_notes", "source_word_notes", "files_changed"):
        print(f"{key}={totals.get(key, 0)}")


if __name__ == "__main__":
    main()
