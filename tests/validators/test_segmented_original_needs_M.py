"""V172: frequent segmentation in the original tier with no M tier (maintainer, 2026-12-12)."""
import csv
from pathlib import Path

from lxml import etree

from QC.validation.rules.hard import V172_MIN_SHARE, V172_MIN_WORDS, v172_segmented_original_needs_M_tier
from tests._helpers import run_qc_script

HEAD = ('<TEXT id="t1" citation="c" BibTeX_citation="b" copyright="CC BY 4.0" '
        'xml:lang="pwn" dialect="Central">')


def _file(sentences: list[str]) -> etree._ElementTree:
    body = "".join(sentences)
    return etree.ElementTree(etree.fromstring(HEAD + body + "</TEXT>"))


def _s(i: int, text: str, extra: str = "") -> str:
    return f'<S id="s{i}"><FORM kindOf="original">{text}</FORM>{extra}</S>'


def _sentences(marked: int, plain: int, marked_word: str = "ri-adam-an") -> list[str]:
    """Ten-word sentences: `marked` words carry a boundary, `plain` do not, spread over sentences."""
    words = [marked_word] * marked + ["vatu"] * plain
    return [_s(i, " ".join(words[i:i + 10])) for i in range(0, len(words), 10)]


def _fires(tree) -> bool:
    return bool(v172_segmented_original_needs_M_tier(tree, Path("t.xml"), None))


def test_thresholds_are_the_measured_ones():
    assert (V172_MIN_WORDS, V172_MIN_SHARE) == (100, 0.25)


def test_fires_at_a_quarter_of_the_words():
    assert _fires(_file(_sentences(25, 75)))


def test_silent_just_under_a_quarter():
    assert not _fires(_file(_sentences(24, 76)))


def test_silent_on_a_small_file_even_if_every_word_is_marked():
    assert not _fires(_file(_sentences(90, 0)))


def test_infixes_and_clitics_count_as_boundaries():
    assert _fires(_file(_sentences(30, 70, "s&lt;m&gt;an")))
    assert _fires(_file(_sentences(30, 70, "kita=namu")))


def test_a_hyphen_at_a_word_edge_or_a_spaced_dash_is_not_a_boundary():
    assert not _fires(_file(_sentences(60, 40, "ki-")))
    assert not _fires(_file([_s(i, " - ".join(["vatu"] * 10)) for i in range(20)]))


def test_sentences_that_have_an_M_tier_are_not_counted():
    m = ('<W id="w"><FORM kindOf="original">ri-adam-an</FORM>'
         '<M id="m1"><FORM kindOf="original">ri</FORM></M>'
         '<M id="m2"><FORM kindOf="original">adam</FORM></M>'
         '<M id="m3"><FORM kindOf="original">an</FORM></M></W>')
    sentences = [_s(i, " ".join(["ri-adam-an"] * 5 + ["vatu"] * 5), m) for i in range(20)]
    assert not _fires(_file(sentences))


def test_a_variant_FORM_is_not_counted():
    alt = '<FORM kindOf="original" ver="alt">ri-adam-an ri-adam-an ri-adam-an</FORM>'
    sentences = [_s(i, " ".join(["vatu"] * 10), alt) for i in range(20)]
    assert not _fires(_file(sentences))


def test_reported_by_validate_xml(tmp_path):
    xml_dir = tmp_path / "XML"
    xml_dir.mkdir()
    (xml_dir / "t.xml").write_text(HEAD + "".join(_sentences(40, 60)) + "</TEXT>", encoding="utf-8")
    csv_path = tmp_path / "findings.csv"
    run_qc_script("QC/validation/validate_xml.py",
                  ["by_path", "--path", str(xml_dir), "--csv", str(csv_path), "--no-exit-on-hard"])
    with open(csv_path, newline="", encoding="utf-8-sig") as handle:
        rows = [r for r in csv.DictReader(handle) if r["rule_id"] == "V172"]
    assert len(rows) == 1 and rows[0]["severity"] == "HARD"
    assert "40 of 100 words (40%)" in rows[0]["message"]
