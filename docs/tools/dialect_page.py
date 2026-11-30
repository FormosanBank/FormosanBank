#!/usr/bin/env python3
"""The "Standardization > Dialects" page, built from docs/site/dialect_sources.yaml.

``docs/site/dialect_sources.yaml`` is the single source of truth for dialect
synonyms, the villages tied to each dialect, and how each corpus came to carry
its dialect label. This module

* renders it as the site page (``render_page``; called by ``prepare_site``);
* checks it (``check``) against ``dialects.csv`` (registered names), the
  ``Corpora/`` folders, and the published statistics (which corpus carries
  which label), so the file cannot silently fall behind the corpora.

    python docs/tools/dialect_page.py --check      # exit 1 on any finding
    python docs/tools/dialect_page.py --print      # the page's Markdown
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path, PurePosixPath

import yaml

TOOLS = Path(__file__).resolve().parent
REPO_ROOT = TOOLS.parents[1]
sys.path.insert(0, str(TOOLS))

SOURCE = PurePosixPath("docs/site/dialect_sources.yaml")
PAGE = PurePosixPath("standardization/dialects.md")
CORPORA_PAGE_DIR = PurePosixPath("the-bank-architecture/corpora")
REPO_URL = "https://github.com/FormosanBank/FormosanBank"
UNKNOWN = {"", "unknown"}
NO_RECORD = "*No record yet of how this label was decided.*"
PENDING = "*This label is not in the published statistics yet: it takes effect when the corpus change is merged.*"


# --------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------

def load_sources(repository_root: Path) -> dict:
    with open(repository_root / SOURCE, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def load_registry(repository_root: Path) -> dict[str, dict[str, dict]]:
    """dialects.csv as {language: {official name: row}} (rows with a dialect only)."""
    registry: dict[str, dict[str, dict]] = defaultdict(dict)
    with open(repository_root / "dialects.csv", newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["Official"].strip():
                registry[row["Language"].strip()][row["Official"].strip()] = row
    return registry


def published_labels(stats: list[dict]) -> dict[tuple[str, str], set[str]]:
    """{(language name, dialect label): corpora} from the per-corpus statistics.

    ``stats`` is ``site_stats.load_stats`` output. An empty or ``unknown``
    dialect is returned as ``unknown``.
    """
    out: dict[tuple[str, str], set[str]] = defaultdict(set)
    for row in stats:
        dialect = row["dialect"] if row["dialect"].lower() not in UNKNOWN else "unknown"
        out[(row["language_name"], dialect)].add(row["corpus"])
    return out


def corpus_links(repository_root: Path) -> dict[str, tuple[str, str]]:
    """{corpus folder: (label, link relative to the Dialects page)}."""
    up = "../" * (len(PAGE.parts) - 1)
    with open(repository_root / "docs/site/corpus_pages.csv", newline="", encoding="utf-8") as handle:
        return {
            row["corpus"]: (row["nav_label"], f"{up}{CORPORA_PAGE_DIR}/{row['slug']}.md")
            for row in csv.DictReader(handle)
        }


# --------------------------------------------------------------------------
# Checking
# --------------------------------------------------------------------------

def _village_names(dialect: dict) -> set[str]:
    names: set[str] = set()
    for village in dialect.get("villages") or []:
        names.add(village["name"])
        names.update(village.get("spellings") or [])
    return names


def _all_names(dialect: dict) -> set[str]:
    """Every synonym recorded for a dialect, lower-cased, without ({X}) tags."""
    names = {item["name"] for item in dialect.get("other_names") or []}
    for source in dialect.get("sources") or []:
        names.update(source.get("names") or [])
    return {name.split(" (")[0].strip().casefold() for name in names}


def check(data: dict, repository_root: Path, stats: list[dict]) -> list[str]:
    """Every problem with the data file, one line each (empty when clean)."""
    problems: list[str] = []
    registry = load_registry(repository_root)
    published = published_labels(stats)
    multi = {language for language, dialects in registry.items() if len(dialects) >= 2}

    listed = [entry["language"] for entry in data["languages"]]
    for language in sorted(multi - set(listed)):
        problems.append(f"{language}: has two or more dialects in dialects.csv but no entry")
    for entry in data["languages"]:
        language = entry["language"]
        if language not in registry:
            problems.append(f"{language}: not a language with dialects in dialects.csv")
            continue
        names = [dialect["name"] for dialect in entry["dialects"]]
        for name in sorted(set(registry[language]) - set(names)):
            problems.append(f"{language} / {name}: registered in dialects.csv but has no entry")
        for dialect in entry["dialects"]:
            name = dialect["name"]
            where = f"{language} / {name}"
            if name not in registry[language]:
                problems.append(f"{where}: not registered in dialects.csv")
                continue
            for village in dialect.get("villages") or []:
                if not village.get("basis"):
                    problems.append(f"{where}: village {village['name']!r} has no basis")
            villages = _village_names(dialect)
            recorded = set()
            for source in dialect.get("sources") or []:
                corpus = source["corpus"]
                recorded.add(corpus)
                if not (repository_root / "Corpora" / corpus).is_dir():
                    problems.append(f"{where}: no folder Corpora/{corpus}")
                if not source.get("basis"):
                    problems.append(f"{where}: {corpus} has no basis")
                for village in source.get("villages") or []:
                    if village not in villages:
                        problems.append(
                            f"{where}: {corpus} cites village {village!r}, which is not "
                            "listed (as a name or spelling) under this dialect"
                        )
            carrying = published.get((language, name), set())
            for corpus in sorted(carrying - recorded):
                problems.append(f"{where}: {corpus} is published with this label but has no record")
            # Until the alternative-names column leaves dialects.csv, nothing in it may be missing here.
            known = _all_names(dialect)
            for alias in (registry[language][name].get("OtherNames") or "").split("/"):
                if alias.strip() and alias.strip().casefold() not in known:
                    problems.append(f"{where}: dialects.csv lists the other name {alias.strip()!r}, missing here")
        unassigned = {item["corpus"] for item in entry.get("unassigned") or []}
        carrying = published.get((language, "unknown"), set())
        for corpus in sorted(carrying - unassigned):
            problems.append(f"{language}: {corpus} is published with dialect unknown but has no record")
    return problems


def not_yet_published(data: dict, stats: list[dict]) -> list[str]:
    """Records for a label the published statistics do not show for that corpus.

    Not a problem: the statistics are regenerated only after a merge, so a pull
    request that relabels a corpus and records why in the same change is in this
    state until then. The page marks these records (PENDING). A line that stays
    here after the statistics have caught up is a stale record.
    """
    published = published_labels(stats)
    notes: list[str] = []
    for entry in data["languages"]:
        language = entry["language"]
        for dialect in entry["dialects"]:
            carrying = published.get((language, dialect["name"]), set())
            for source in dialect.get("sources") or []:
                if source["corpus"] not in carrying:
                    notes.append(f"{language} / {dialect['name']}: {source['corpus']} has a record, "
                                 "but the published statistics do not show this label for it")
        carrying = published.get((language, "unknown"), set())
        for item in entry.get("unassigned") or []:
            if item["corpus"] not in carrying:
                notes.append(f"{language}: {item['corpus']} is recorded as unassigned, "
                             "but the published statistics do not show dialect unknown for it")
    return notes


# --------------------------------------------------------------------------
# Rendering
# --------------------------------------------------------------------------

def _cell(text) -> str:
    return " ".join(str(text or "").split()).replace("|", "\\|")


def _table(header: list[str], rows: list[list[str]]) -> list[str]:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(_cell(value) for value in row) + " |" for row in rows]
    return out + [""]


def _corpus(corpus: str, links: dict[str, tuple[str, str]]) -> str:
    if corpus in links:
        label, url = links[corpus]
        return f"[{label}]({url})"
    return corpus


def _decision(record: dict, carrying: set[str]) -> str:
    text = record.get("basis") or NO_RECORD
    if record.get("evidence"):
        text += f" *Documented in:* {record['evidence']}."
    if record["corpus"] not in carrying:
        text += " " + PENDING
    return text


def _render_dialect(language: str, dialect: dict, row: dict, carrying: set[str], links) -> list[str]:
    name = dialect["name"]
    title = f"### {language}: {name}"
    if (row.get("Chinese") or "").strip():
        title += f" ({row['Chinese'].strip()})"
    out = [title, ""]
    code = (row.get("glottocode") or "").strip()
    out += [f"Name in FormosanBank: `{name}`." + (f" Glottocode: `{code}`." if code else ""), ""]

    sources = dialect.get("sources") or []
    synonyms: dict[str, list[str]] = {}
    for item in dialect.get("other_names") or []:
        synonyms.setdefault(item["name"], []).append(item.get("from") or "")
    for source in sources:
        for used in source.get("names") or []:
            synonyms.setdefault(used, []).append(f"used by the source of {_corpus(source['corpus'], links)}")
    if synonyms:
        out += ["**Other names**", ""]
        out += _table(["Name", "Where the name comes from"],
                      [[used, "; ".join(filter(None, origins))] for used, origins in synonyms.items()])

    villages = dialect.get("villages") or []
    if villages:
        rows = []
        for village in villages:
            mine = {village["name"], *(village.get("spellings") or [])}
            cited = []
            for source in sources:
                hits = [v for v in source.get("villages") or [] if v in mine]
                if hits:
                    spelled = "" if hits == [village["name"]] else f" (as {', '.join(hits)})"
                    cited.append(_corpus(source["corpus"], links) + spelled)
            rows.append([
                village["name"],
                ", ".join(village.get("spellings") or []) or "—",
                village.get("location") or "—",
                village.get("basis"),
                "; ".join(cited) or "—",
            ])
        out += ["**Villages**", ""]
        out += _table(["Village", "Other attested spellings", "Where", "Why it is tied to this dialect",
                       "Corpora that cite it"], rows)

    rows = [[_corpus(s["corpus"], links), s.get("scope") or "all of it", _decision(s, carrying)] for s in sources]
    recorded = {s["corpus"] for s in sources}
    rows += [[_corpus(c, links), "—", NO_RECORD] for c in sorted(carrying - recorded)]
    if rows:
        out += ["**Corpora labelled with this dialect, and how we decided**", ""]
        out += _table(["Corpus", "Which part", "How we decided"], rows)
    else:
        out += ["No corpus in FormosanBank is labelled with this dialect yet.", ""]
    return out


def render_page(repository_root: Path, stats: list[dict]) -> str:
    data = load_sources(repository_root)
    registry = load_registry(repository_root)
    published = published_labels(stats)
    links = corpus_links(repository_root)
    out = [
        "---", "icon: map-location-dot", "---", "",
        "# Dialects", "",
        '!!! info "Generated page"',
        f"    This page is built from [`{SOURCE}`]({REPO_URL}/blob/main/{SOURCE}) "
        "every time the site is published. Edit that file, not this page.", "",
        data["intro"].strip(), "",
        data["how_to_read"].strip(), "",
    ]
    for entry in data["languages"]:
        language = entry["language"]
        out += [f"## {language}", ""]
        if entry.get("notes"):
            out += [entry["notes"].strip(), ""]
        for dialect in entry["dialects"]:
            row = registry.get(language, {}).get(dialect["name"], {})
            out += _render_dialect(language, dialect, row,
                                   published.get((language, dialect["name"]), set()), links)
        unassigned = entry.get("unassigned") or []
        unknown = published.get((language, "unknown"), set())
        missing = unknown - {u["corpus"] for u in unassigned}
        if unassigned or missing:
            out += [f"### {language}: not assigned to a dialect", "",
                    'These are published with `dialect="unknown"`.', ""]
            rows = [[_corpus(u["corpus"], links), u.get("scope") or "all of it",
                     ", ".join(u.get("places") or []) or "—", _decision(u, unknown)] for u in unassigned]
            rows += [[_corpus(c, links), "—", "—", NO_RECORD] for c in sorted(missing)]
            out += _table(["Corpus", "Which part", "Places the source names", "Why no dialect was assigned"], rows)
    return "\n".join(out).rstrip() + "\n"


def main() -> None:
    import site_stats

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="list problems; exit 1 if any")
    parser.add_argument("--print", action="store_true", help="print the page's Markdown")
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    args = parser.parse_args()
    stats = site_stats.load_stats(args.root / "statistics")
    if args.print:
        print(render_page(args.root, stats), end="")
    if args.check or not args.print:
        data = load_sources(args.root)
        problems = check(data, args.root, stats)
        for problem in problems:
            print(problem)
        print(f"{len(problems)} problem(s) in {SOURCE}")
        notes = not_yet_published(data, stats)
        if notes:
            print(f"{len(notes)} record(s) ahead of the published statistics (not a problem "
                  "while the corpus change is unmerged; a stale record if it stays):")
            for note in notes:
                print("  " + note)
        raise SystemExit(1 if problems else 0)


if __name__ == "__main__":
    main()
