"""QC/dictionary_history.py and corpus_counts.dictionary_headwords:
dictionary headwords and unique spellings, per commit, from git."""

import csv
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "QC"))
import corpus_counts  # noqa: E402
import dictionary_history  # noqa: E402


def _entry(i: int, original: str, standard: str | None, defined: bool) -> str:
    forms = f'<FORM kindOf="original">{original}</FORM>'
    if standard is not None:
        forms += f'<FORM kindOf="standard">{standard}</FORM>'
    transl = '<TRANSL xml:lang="eng">def</TRANSL>' if defined else ""
    return f'<S id="s{i}">{forms}{transl}</S>'


def _xml(lang: str, dialect: str | None, entries: list[tuple[str, str | None, bool]], dictionary: bool = True) -> str:
    """entries: (original, standard or None, has a definition)."""
    attrs = f' xml:lang="{lang}"' + (f' dialect="{dialect}"' if dialect else "")
    attrs += ' dictionary="yes"' if dictionary else ""
    body = "".join(_entry(i, o, s, d) for i, (o, s, d) in enumerate(entries))
    return f'<TEXT id="t"{attrs}>{body}</TEXT>'


# ---------- the counting rule ----------

def test_headwords_are_defined_entries_spelled_on_the_standard_tier():
    root = ET.fromstring(_xml("ami", "Coastal", [
        ("Kilang", "kilang", True),      # standard spelling counts, not the original
        ("kilang", "kilang", True),      # same spelling again: a headword, not a new spelling
        ("rakat", "rakat", False),       # no definition (a root record): not a headword
        ("tamdaw", None, True),          # no standard tier: the original spelling
    ]))
    spellings = corpus_counts.dictionary_headwords(root)
    assert spellings == ["kilang", "kilang", "tamdaw"]
    assert len(set(spellings)) == 2


def test_a_file_without_dictionary_yes_has_no_headwords():
    root = ET.fromstring(_xml("ami", None, [("a", "a", True)], dictionary=False))
    assert corpus_counts.dictionary_headwords(root) is None


def test_a_spelling_variant_form_is_not_the_spelling():
    root = ET.fromstring(
        '<TEXT id="t" xml:lang="ami" dictionary="yes"><S id="s0">'
        '<FORM kindOf="original">kilang</FORM><FORM kindOf="original" ver="alt">kilan</FORM>'
        '<FORM kindOf="standard">kilang</FORM><FORM kindOf="standard" ver="alt">kilan</FORM>'
        '<TRANSL xml:lang="eng">tree</TRANSL></S></TEXT>'
    )
    assert corpus_counts.dictionary_headwords(root) == ["kilang"]


def test_a_translation_on_a_word_does_not_make_a_headword():
    # Only a TRANSL directly under S is a definition.
    root = ET.fromstring(
        '<TEXT id="t" xml:lang="ami" dictionary="yes"><S id="s0"><FORM kindOf="standard">a</FORM>'
        '<W id="w"><FORM kindOf="standard">a</FORM><TRANSL xml:lang="eng">x</TRANSL></W></S></TEXT>'
    )
    assert corpus_counts.dictionary_headwords(root) == []


# ---------- the history ----------

def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
        cwd=repo, check=True, capture_output=True, text=True,
    ).stdout.strip()


def _write(repo: Path, rel: str, text: str) -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    # commit 1: a sentence corpus only -> no dictionary rows
    _write(repo, "Corpora/S/XML/s.xml", _xml("ami", "Coastal", [("a b", "a b", True)], dictionary=False))
    _git(repo, "add", "-A"); _git(repo, "commit", "-q", "-m", "c1")
    # commit 2: two Amis dictionaries (Coastal, Xiuguluan) sharing "kilang"; one Thao dictionary;
    # a snapshot under CodeAndDocs is ignored
    _write(repo, "Corpora/D1/XML/coastal.xml", _xml("ami", "Coastal", [
        ("kilang", "kilang", True), ("rakat", "rakat", True), ("root", "root", False)]))
    _write(repo, "Corpora/D2/XML/xiuguluan.xml", _xml("ami", "Xiuguluan", [
        ("kilang", "kilang", True), ("fafahiyan", "fafahiyan", True)]))
    _write(repo, "Corpora/D3/XML/thao.xml", _xml("ssf", None, [("acay", "athay", True)]))
    _write(repo, "Corpora/D1/CodeAndDocs/snap/XML/coastal.xml", _xml("ami", "Coastal", [("zzz", "zzz", True)]))
    _git(repo, "add", "-A"); _git(repo, "commit", "-q", "-m", "c2")
    # commit 3: the Thao dictionary is deleted
    (repo / "Corpora/D3/XML/thao.xml").unlink()
    _git(repo, "add", "-A"); _git(repo, "commit", "-q", "-m", "c3")
    return repo


def _table(rows, commit):
    return {(r["language"], r["dialect"]): (int(r["headwords"]), int(r["unique_spellings"]))
            for r in rows if r["commit"] == commit}


def test_rebuild_rows_per_language_and_dialect_with_pooled_language_rows(repo):
    rows = dictionary_history.rebuild(repo)
    c1, c2, c3 = _git(repo, "log", "--reverse", "--format=%H").splitlines()
    assert _table(rows, c1) == {}  # no dictionary yet: no rows
    assert _table(rows, c2) == {
        ("Amis", "Coastal"): (2, 2),
        ("Amis", "Xiuguluan"): (2, 2),
        ("Amis", ""): (4, 3),          # "kilang" in both dialects counts once for the language
        ("Thao", "unknown"): (1, 1),
        ("Thao", ""): (1, 1),
    }
    assert _table(rows, c3) == {
        ("Amis", "Coastal"): (2, 2), ("Amis", "Xiuguluan"): (2, 2), ("Amis", ""): (4, 3),
    }


def test_write_and_load_round_trip(repo, tmp_path):
    rows = dictionary_history.rebuild(repo)
    out = tmp_path / "d.csv"
    dictionary_history.write_csv(rows, out)
    with open(out, newline="", encoding="utf-8") as handle:
        assert tuple(next(csv.reader(handle))) == dictionary_history.HISTORY_FIELDS
    assert dictionary_history.load_csv(out) == [{k: str(v) for k, v in r.items()} for r in rows]


def _key(rows):
    return [tuple(str(r[f]) for f in dictionary_history.HISTORY_FIELDS) for r in rows]


def test_extend_from_an_older_tip_equals_a_rebuild(repo, tmp_path):
    full = dictionary_history.rebuild(repo)
    c2 = _git(repo, "rev-parse", "HEAD~1")
    cache = tmp_path / "d.csv"
    dictionary_history.write_csv([r for r in full if r["commit"] == c2], cache)
    assert _key(dictionary_history.extend(repo, cache)) == _key(full)


def test_extend_appends_only_new_commits(repo, tmp_path):
    out = tmp_path / "d.csv"
    dictionary_history.write_csv(dictionary_history.rebuild(repo), out)
    before = dictionary_history.load_csv(out)
    _write(repo, "Corpora/D2/XML/xiuguluan.xml", _xml("ami", "Xiuguluan", [
        ("kilang", "kilang", True), ("fafahiyan", "fafahiyan", True), ("lotok", "lotok", True)]))
    _git(repo, "add", "-A"); _git(repo, "commit", "-q", "-m", "c4")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "no xml change")
    rows = dictionary_history.extend(repo, out)
    assert rows[: len(before)] == before
    c4 = _git(repo, "rev-parse", "HEAD~1")
    assert {r["commit"] for r in rows[len(before):]} == {c4}
    assert _table(rows, c4)[("Amis", "")] == (5, 4)


def test_extend_with_no_new_commits_is_a_no_op(repo, tmp_path):
    out = tmp_path / "d.csv"
    dictionary_history.write_csv(dictionary_history.rebuild(repo), out)
    assert dictionary_history.extend(repo, out) == dictionary_history.load_csv(out)


def test_extend_without_a_csv_rebuilds(repo, tmp_path):
    rows = dictionary_history.extend(repo, tmp_path / "missing.csv")
    assert _key(rows) == _key(dictionary_history.rebuild(repo))


def test_a_counting_rule_change_rebuilds(repo, tmp_path, capsys):
    full = dictionary_history.rebuild(repo)
    c2 = _git(repo, "rev-parse", "HEAD~1")
    cache = tmp_path / "d.csv"
    dictionary_history.write_csv([r for r in full if r["commit"] == c2], cache)
    _write(repo, "languages.csv", "code,name\nami,Amis\n")
    _git(repo, "add", "-A"); _git(repo, "commit", "-q", "-m", "rules")
    rows = dictionary_history.extend(repo, cache)
    assert "counting rules changed" in capsys.readouterr().err
    assert _key(rows) == _key(full)
