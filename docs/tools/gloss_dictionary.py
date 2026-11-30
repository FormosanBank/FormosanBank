"""The combined gloss dictionary page, generated at build time.

One table over every per-language dictionary in Glossing/GlossDictionaries/:
each registered code, what it stands for, and which languages use it. A code
whose definition differs between languages is surfaced as one row per meaning
(none exists today; the mechanism is here so a future clash cannot hide).
The TSVs are the single source of truth (tests/glossing/test_gloss_dictionaries.py
keeps them in step with the conversion tables), so this page is regenerated on
every site build and never committed.
"""

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

GLOSS_DICTIONARIES = Path(__file__).resolve().parents[2] / "Glossing" / "GlossDictionaries"
PAGE_PATH = "standardization/gloss-dictionary.md"
NON_LANGUAGE_FILES = {"corpus_languages"}


def load_dictionaries(root: Path = GLOSS_DICTIONARIES) -> dict[str, dict[str, str]]:
    """{language: {code: definition}} from every per-language TSV."""
    dictionaries: dict[str, dict[str, str]] = {}
    for path in sorted(root.glob("*.tsv")):
        if path.stem in NON_LANGUAGE_FILES:
            continue
        with path.open(encoding="utf-8") as handle:
            rows = [row for row in csv.DictReader(handle, delimiter="\t") if row.get("gloss")]
        dictionaries[path.stem] = {row["gloss"]: row["definition"] for row in rows}
    return dictionaries


def combined_rows(dictionaries: dict[str, dict[str, str]]) -> list[tuple[str, str, list[str]]]:
    """(code, definition, languages) rows, one per distinct (code, definition).

    A code used with the same meaning everywhere yields one row listing all its
    languages; a code with language-specific meanings yields one row per meaning.
    """
    by_code: dict[str, dict[str, list[str]]] = {}
    for language, codes in dictionaries.items():
        for code, definition in codes.items():
            by_code.setdefault(code, {}).setdefault(definition, []).append(language)
    rows: list[tuple[str, str, list[str]]] = []
    for code in sorted(by_code, key=str.casefold):
        for definition, languages in sorted(by_code[code].items()):
            rows.append((code, definition, sorted(languages)))
    return rows


def render_page(dictionaries: dict[str, dict[str, str]]) -> str:
    rows = combined_rows(dictionaries)
    code_counts = Counter(code for code, _definition, _languages in rows)
    clashes = sorted(code for code, count in code_counts.items() if count > 1)
    lines = [
        "---",
        "icon: book",
        "---",
        "",
        "# Gloss dictionary",
        "",
        "Every gloss code registered for at least one language, what it stands for, and "
        "which languages currently use it. A code is *registered* for a language when it "
        "appears in that language's ruled vocabulary in "
        "[`Glossing/GlossDictionaries/`](https://github.com/FormosanBank/FormosanBank/tree/main/Glossing/GlossDictionaries) "
        "— the codes the standard gloss tier maps onto, each backed by a maintainer "
        "ruling recorded in the per-corpus conversion documents. This page is generated "
        "from those files at every site build, so it is always current.",
        "",
        f"**{len(rows)} code–meaning pairs across {len(dictionaries)} languages.**",
    ]
    if clashes:
        lines += [
            "",
            "A code can mean different things in different languages; where that happens, "
            "each meaning has its own row: " + ", ".join(f"`{c}`" for c in clashes) + ".",
        ]
    else:
        lines += [
            "",
            "Every code currently means the same thing in every language that uses it.",
        ]
    lines += [
        "",
        "| Gloss | Meaning | Languages |",
        "| --- | --- | --- |",
    ]
    all_languages = set(dictionaries)
    for code, definition, languages in rows:
        shown = "all languages" if set(languages) == all_languages else ", ".join(languages)
        lines.append(f"| `{code}` | {definition} | {shown} |")
    lines += [
        "",
        "## Related",
        "",
        "- [Gloss standardization](glossing.md)",
        "- [Expanded double-duty glosses](double-duty-glosses.md)",
        "",
    ]
    return "\n".join(lines)


def write_gloss_dictionary(staging: Path) -> None:
    target = staging / PAGE_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_page(load_dictionaries()), encoding="utf-8")
