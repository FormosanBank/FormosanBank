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
import re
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


def public_definition(definition: str) -> str:
    """The definition with internal decision provenance stripped.

    The TSVs record who decided what and when; the public page states only
    what the code means. Removes parentheticals and clauses that cite the
    maintainer or a ruling date, and the per-row restatement of the # marker
    convention (the page's marker section explains it once).
    """
    definition = re.sub(r"\s*\((?:maintainer|convention ruled|registry, ruled)\b[^)]*\)", "", definition)
    definition = re.sub(r";\s*(?:registry, )?ruled \d{4}-\d{2}-\d{2}[^)]*?(?=\))", "", definition)
    definition = re.sub(r"\s*—\s*# marks a not-understood \w+ glossed as itself", "", definition)
    return definition.strip()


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
    main_rows = [r for r in rows if not r[0].startswith("#")]
    marker_rows = [r for r in rows if r[0].startswith("#")]
    code_counts = Counter(code for code, _definition, _languages in main_rows)
    clashes = sorted(code for code, count in code_counts.items() if count > 1)
    all_languages = set(dictionaries)

    def table(selected_rows: list[tuple[str, str, list[str]]], header: str) -> list[str]:
        lines = [f"| {header} | Meaning | Languages |", "| --- | --- | --- |"]
        for code, definition, languages in selected_rows:
            shown = "all languages" if set(languages) == all_languages else ", ".join(languages)
            lines.append(f"| `{code}` | {public_definition(definition)} | {shown} |")
        return lines

    lines = [
        "---",
        "icon: book",
        "---",
        "",
        "# Gloss dictionary",
        "",
        "Every gloss code in use in FormosanBank's standard gloss tier, what it stands "
        "for, and which languages currently use it. These are the codes the "
        "per-corpus standardization lists map onto — a mix of "
        "[Leipzig Glossing Rules](https://www.eva.mpg.de/lingua/resources/glossing-rules.php) "
        "codes and project-registered ones; Leipzig codes no source needs are not "
        "listed, and source codes whose standardization is still undecided are not "
        "here either (they stay as-is in the standard tier until decided). The "
        "per-language source files are in "
        "[`Glossing/GlossDictionaries/`](https://github.com/FormosanBank/FormosanBank/tree/main/Glossing/GlossDictionaries); "
        "this page is generated from them at every site build, so it is always current.",
        "",
        f"**{len(main_rows)} code–meaning pairs across {len(dictionaries)} languages.**",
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
    lines += ["", *table(main_rows, "Gloss")]
    if marker_rows:
        lines += [
            "",
            "## Markers for not-yet-understood items",
            "",
            "A few source glosses could not yet be given an established meaning. The "
            "standard tier keeps each one as the source wrote it, prefixed with `#` so "
            "it cannot be mistaken for a standard code.",
            "",
            *table(marker_rows, "Marker"),
        ]
    lines += [
        "",
        "## Related",
        "",
        "- [Gloss standardization](glossing.md)",
        "- [Expanded double-duty glosses](double-duty-glosses.md)",
        "",
    ]
    return "\n".join(lines)


INTERNAL_TERMS = ("maintainer", "ruled", "ruling")


def assert_public(page: str) -> None:
    """Fail the build if internal decision provenance leaked onto the public page.

    public_definition() only knows the provenance phrasings the TSVs use today;
    a definition written with a new phrasing would otherwise go live silently.
    """
    leaked = [
        line
        for line in page.splitlines()
        if any(term in line.lower() for term in INTERNAL_TERMS)
    ]
    if leaked:
        raise ValueError(
            "Internal decision provenance leaked onto the public gloss dictionary page. "
            "Extend public_definition() in docs/tools/gloss_dictionary.py to strip it:\n  "
            + "\n  ".join(leaked)
        )


def write_gloss_dictionary(staging: Path) -> None:
    page = render_page(load_dictionaries())
    assert_public(page)
    target = staging / PAGE_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page, encoding="utf-8")
