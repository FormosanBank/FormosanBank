"""dialect_page: the Dialects page and the checks on docs/site/dialect_sources.yaml."""

import copy
from pathlib import Path

import pytest

import dialect_page
import site_stats

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def stats():
    return site_stats.load_stats(ROOT / "statistics")


@pytest.fixture(scope="module")
def data():
    return dialect_page.load_sources(ROOT)


def test_data_file_agrees_with_registry_and_published_corpora(data, stats):
    """Every registered dialect has an entry, and every corpus published with a
    dialect label (or ``unknown``) in a multi-dialect language has a record."""
    assert dialect_page.check(data, ROOT, stats) == []


def _dialect(data, language, name):
    entry = next(e for e in data["languages"] if e["language"] == language)
    return next(d for d in entry["dialects"] if d["name"] == name)


def test_check_reports_a_published_corpus_with_no_record(data, stats):
    broken = copy.deepcopy(data)
    dialect = _dialect(broken, "Amis", "Coastal")
    dialect["sources"] = [s for s in dialect["sources"] if s["corpus"] != "Amis-Pa-Verbs"]
    assert "Amis / Coastal: Amis-Pa-Verbs is published with this label but has no record" in (
        dialect_page.check(broken, ROOT, stats)
    )


def test_check_reports_a_cited_village_that_is_not_listed(data, stats):
    broken = copy.deepcopy(data)
    _dialect(broken, "Amis", "Coastal")["sources"][0]["villages"] = ["Nowhere"]
    problems = dialect_page.check(broken, ROOT, stats)
    assert any("cites village 'Nowhere'" in problem for problem in problems)


def test_check_reports_an_unregistered_dialect_and_a_missing_one(data, stats):
    broken = copy.deepcopy(data)
    _dialect(broken, "Amis", "Malan")["name"] = "Malann"
    problems = dialect_page.check(broken, ROOT, stats)
    assert "Amis / Malann: not registered in dialects.csv" in problems
    assert "Amis / Malan: registered in dialects.csv but has no entry" in problems


def test_page_shows_names_villages_and_decisions(stats):
    page = dialect_page.render_page(ROOT, stats)
    assert page.count("\n# Dialects\n") == 1
    assert "### Amis: Coastal (海岸)" in page
    # A synonym, attributed to the corpus whose source uses it, with a link to that corpus's page.
    # one row per name, its origins joined: a registered other name that a source also uses
    assert ("| Ciwkangan | the alternative-names column formerly in dialects.csv (this file replaces it); "
            "used by the source of [NTU Corpus of Formosan Languages](../the-bank-architecture/corpora/NTUFormosanCorpus.md) |") in page
    # A village with its other spellings and the corpora citing it under each spelling.
    row = next(line for line in page.splitlines() if line.startswith("| Vaɫulu |"))
    assert "Valoro, 馬兒" in row
    assert "(as Valoro)" in row and "(as Vaɫulu)" not in row
    assert '### Paiwan: not assigned to a dialect' in page


def test_page_flags_a_published_label_that_has_no_record(stats, tmp_path, monkeypatch):
    """A corpus merged with a dialect label before anyone records why still
    appears on the page, marked as undocumented."""
    extra = stats + [dict(stats[0], corpus="New-Corpus", language_name="Amis", dialect="Malan")]
    page = dialect_page.render_page(ROOT, extra)
    assert f"| New-Corpus | — | {dialect_page.NO_RECORD} |" in page


def test_a_record_ahead_of_the_statistics_is_a_note_not_a_problem(data, stats):
    """The statistics are regenerated only after a merge, so a pull request that
    relabels a corpus and records why must pass before they catch up."""
    ahead = copy.deepcopy(data)
    _dialect(ahead, "Amis", "Malan")["sources"].append(
        {"corpus": "Amis-Pa-Verbs", "basis": "Relabelled in this pull request."})
    assert dialect_page.check(ahead, ROOT, stats) == []
    assert ("Amis / Malan: Amis-Pa-Verbs has a record, but the published statistics "
            "do not show this label for it") in dialect_page.not_yet_published(ahead, stats)


def test_page_marks_a_record_ahead_of_the_statistics(stats):
    """Take every Paiwan row out of the statistics: each Paiwan record is then
    marked as not yet published, and no record of another language is."""
    without = [row for row in stats if row["language_name"] != "Paiwan"]
    page = dialect_page.render_page(ROOT, without)
    paiwan = page[page.index("\n## Paiwan\n"):page.index("\n## Rukai\n")]
    assert dialect_page.PENDING in paiwan
    assert dialect_page.PENDING not in page[page.index("\n## Rukai\n"):]
