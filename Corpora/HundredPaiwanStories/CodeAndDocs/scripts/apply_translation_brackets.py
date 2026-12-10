#!/usr/bin/env python3
"""Take reviewed brackets out of the English free translations.

The book's English translations carry brackets that are not translation:
second renderings ("He took his ball (or wheel)"), literal readings ("(lit.
his was very long)"), translator's remarks ("(Rough translation)") and marks
that a rendering comes from Ogawa & Asai 1935 ("(OA)"). Each one was reviewed
and is listed in ``data/translation_brackets.tsv`` with what to do:

``alt``    the bracket gives another reading of the sentence: it leaves the
           English and the full other reading is added as a second English
           TRANSL with ``ver="alt"`` (POL-025);
``note``   it leaves the English and the row's note is added to the original
           FORM of the listed word(s), or, with no word listed, to the English
           TRANSL's ``notes`` after the book's own notes;
``strip``  it leaves the English only: a query with words in it (``(?I)``,
           ``(loincloth?)``), whose note apply_uncertainty_notes.py writes and
           must therefore run first.

Rows apply in table order within a sentence, each one's ``english_after``
being the English after it (057S3: the inner query leaves first, then the
outer alternative).

Brackets that supply words the Paiwan leaves unsaid ("(on the platform)") are
not listed and stay in the English (POL-024).

Each row is witness-gated: the bracket must occur exactly once in the
sentence's English, and the English after its removal must equal the row's
``english_after``, or the build stops.
"""

from __future__ import annotations

import argparse
import csv
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
DEFAULT_TABLE = Path(__file__).resolve().parents[1] / "data" / "translation_brackets.tsv"
ACTIONS = {"alt", "note", "strip"}


def load(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(
            csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")
        )


def add_note(element: ET.Element, note: str) -> None:
    existing = element.get("notes", "")
    parts = [part for part in existing.split("; ") if part] if existing else []
    if note not in parts:
        parts.append(note)
    element.set("notes", "; ".join(parts))


def remove_bracket(text: str, bracket: str) -> str:
    """``text`` without ``bracket`` and the one space that set it off."""
    if text.count(bracket) != 1:
        raise ValueError(f"{bracket!r} occurs {text.count(bracket)} times")
    index = text.index(bracket)
    end = index + len(bracket)
    if index > 0 and text[index - 1] == " ":
        return text[: index - 1] + text[end:]
    if text[end : end + 1] == " ":
        return text[:index] + text[end + 1 :]
    return text[:index] + text[end:]


def apply(corpora_path: Path, rows: list[dict[str, str]]) -> Counter:
    by_sentence: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        if row["action"] not in ACTIONS:
            raise SystemExit(f"apply_translation_brackets: unknown action {row['action']!r}")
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
            english = [
                element
                for element in sentence.findall("TRANSL")
                if element.get(XML_LANG) == "eng" and element.get("ver") is None
            ]
            if len(english) != 1 or len(list(english[0])):
                raise SystemExit(
                    f"apply_translation_brackets: {sentence_id}: expected one plain English TRANSL"
                )
            transl = english[0]
            for row in by_sentence[sentence_id]:
                try:
                    after = remove_bracket(transl.text or "", row["bracket"]).strip()
                except ValueError as error:
                    raise SystemExit(f"apply_translation_brackets: {sentence_id}: {error}")
                if after != row["english_after"]:
                    raise SystemExit(
                        f"apply_translation_brackets: {sentence_id}: English after removing "
                        f"{row['bracket']!r} is {after!r}, not {row['english_after']!r}"
                    )
                transl.text = after
                totals["brackets_removed"] += 1
                if row["action"] == "alt":
                    alternative = ET.Element("TRANSL", {XML_LANG: "eng", "ver": "alt"})
                    alternative.text = row["alternative"]
                    alternative.tail = transl.tail
                    sentence.insert(list(sentence).index(transl) + 1, alternative)
                    totals["alternative_translations"] += 1
                elif row["action"] == "note":
                    if row["word"]:
                        for word_id in row["word"].split(","):
                            word = sentence.find(f"W[@id='{word_id}']")
                            form = word.find("FORM[@kindOf='original']") if word is not None else None
                            if form is None:
                                raise SystemExit(f"apply_translation_brackets: no word {word_id}")
                            add_note(form, row["note"])
                            totals["word_notes"] += 1
                    else:
                        add_note(transl, row["note"])
                        totals["translation_notes"] += 1
            changed = True
        if changed:
            tree.write(path, encoding="utf-8", xml_declaration=True)
            totals["files_changed"] += 1
    missing = set(by_sentence) - seen
    if missing:
        raise SystemExit(f"apply_translation_brackets: sentences not found: {sorted(missing)}")
    return totals


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpora-path", type=Path, default=Path("XML"))
    parser.add_argument("--table", type=Path, default=DEFAULT_TABLE)
    args = parser.parse_args()
    totals = apply(args.corpora_path.resolve(), load(args.table))
    for key in (
        "brackets_removed",
        "alternative_translations",
        "word_notes",
        "translation_notes",
        "files_changed",
    ):
        print(f"{key}={totals.get(key, 0)}")


if __name__ == "__main__":
    main()
