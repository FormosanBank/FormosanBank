"""Tests for QC/utilities/hyphen_glottal.py and standardize.py --hyphen-glottal-reference.

The rule (maintainer, 2026-12-16, ePark card r15-bunun-hyphen): "Where the same dialect's reference writes ' at
least thrice as often as -; everything else unchanged."
"""
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from QC.utilities import hyphen_glottal as hg  # noqa: E402

STANDARDIZE = ROOT / "QC" / "utilities" / "standardize.py"
TOOL = ROOT / "QC" / "utilities" / "hyphen_glottal.py"
BUNUN_94 = ROOT / "Orthographies" / "ConversionTables" / "Bunun_94_113.tsv"


@pytest.mark.parametrize("word,counts,expected", [
    ("binanau-az", {"binanau'az": 3}, "binanau'az"),            # ' only
    ("binanau-az", {"binanau'az": 3, "binanau-az": 1}, "binanau'az"),  # exactly three times as often
    ("binanau-az", {"binanau'az": 2, "binanau-az": 1}, "binanau-az"),  # less than three times
    ("sa-ia", {"saia": 703}, "sa-ia"),                          # never written with ': unchanged
    ("sa-ia", {}, "sa-ia"),                                     # not in the reference: unchanged
    ("Manau-az", {"manau'az": 5}, "Manau'az"),                  # case-insensitive lookup, own case kept
    ("a-a'num", {"a'a'num": 1}, "a'a'num"),                     # existing ' is part of the word
    ("tas-an-ima", {"tas'an'ima": 1}, "tas'an'ima"),            # every hyphen at once
    ("tas-an-ima", {"tas'an-ima": 4}, "tas-an-ima"),            # partial readings are not looked up
    ("2020-07", {"2020'07": 9}, "2020-07"),                     # digits: not letter-hyphen-letter
])
def test_convert_word(word, counts, expected):
    assert hg.convert_word(word, counts) == expected


def test_count_solid_counts_the_solid_spelling_against_apostrophe():
    counts = {"ma'a": 1, "maa": 50}
    assert hg.convert_word("ma-a", counts) == "ma'a"                       # as ruled: ' vs - only
    assert hg.convert_word("ma-a", counts, count_solid=True) == "ma-a"     # switch: ' vs - and solid
    assert hg.convert_word("uva-az", {"uva'az": 31, "uvaaz": 10}, count_solid=True) == "uva'az"


def test_convert_text_keeps_punctuation_and_edge_hyphens():
    counts = {"uva'az": 4, "ma'un": 1}
    text, n = hg.convert_text("Asa ma-un ca uva-az, -ka mangka?", counts)
    assert text == "Asa ma'un ca uva'az, -ka mangka?"
    assert n == 2


def test_apply_to_element_uses_dialect_and_spares_original_and_m():
    s = ET.fromstring(
        "<S><FORM kindOf='original'>uva-az</FORM><FORM kindOf='standard'>uva-az</FORM>"
        "<W><FORM kindOf='standard'>uva-az</FORM><M><FORM kindOf='standard'>uva-</FORM></M></W></S>")
    ref = {"Kaqun": {"uva'az": 4}, "Junqun": {}}
    assert hg.apply_to_element(s, ref, "Junqun") == 0
    assert hg.apply_to_element(s, ref, "Kaqun") == 1
    assert s.find("FORM[@kindOf='original']").text == "uva-az"
    assert s.find("FORM[@kindOf='standard']").text == "uva'az"
    w = s.find("W")
    assert hg.apply_to_element(w, ref, "Kaqun") == 1
    assert w.find("FORM[@kindOf='standard']").text == "uva'az"
    m = w.find("M")
    assert hg.apply_to_element(m, ref, "Kaqun") == 0
    assert m.find("FORM[@kindOf='standard']").text == "uva-"


def _xml(path, dialect, sentences):
    body = "".join(f"<S id='{i}'><FORM kindOf='original'>{t}</FORM></S>" for i, t in enumerate(sentences))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"<?xml version='1.0' encoding='UTF-8'?>\n<TEXT id='x' xml:lang='bnn' dialect='{dialect}'>"
                    f"{body}</TEXT>\n", encoding="utf-8")


def test_build_reference_keeps_only_apostrophe_texts(tmp_path):
    _xml(tmp_path / "A" / "XML" / "a.xml", "Kaqun", ["uva'az ma'un", "uva'az tan'a"])     # ' text: used
    _xml(tmp_path / "B" / "XML" / "b.xml", "Kaqun", ["uva-az ma-un", "uva-az"])           # hyphen text: left out
    _xml(tmp_path / "C" / "CodeAndDocs" / "c.xml", "Kaqun", ["uva'az"])                   # CodeAndDocs: skipped
    counts, files = hg.build_reference(str(tmp_path), "bnn")
    assert counts[("Kaqun", "uva'az")] == 2
    assert ("Kaqun", "uva-az") not in counts
    assert sorted(Path(f[0]).name for f in files if f[4]) == ["a.xml"]
    out = tmp_path / "ref.tsv"
    hg.write_reference(counts, out)
    assert hg.load_reference(out)["Kaqun"]["tan'a"] == 1


def _standardize(*args):
    return subprocess.run([sys.executable, str(STANDARDIZE), *args], capture_output=True, text=True)


def test_standardize_flag_end_to_end(tmp_path):
    corpus = tmp_path / "corpora"
    target = corpus / "X" / "XML" / "Bunun" / "Kaqun_Bunun.xml"
    _xml(target, "Kaqun", ["Haiza cu tac-a nauba binanau-az?", "sa-ia"])
    ref = tmp_path / "ref.tsv"
    ref.write_text("dialect\tword\tcount\nKaqun\tbinanau'az\t6\nKaqun\ttac'a\t1\nKaqun\ttac-a\t1\n", encoding="utf-8")
    r = _standardize("--corpora_path", str(corpus), "--tsv_path", str(BUNUN_94),
                     "--hyphen-glottal-reference", str(ref))
    assert r.returncode == 0, r.stderr
    assert "hyphen -> ' (hyphen-glottal reference): 1 words" in r.stdout
    root = ET.parse(target).getroot()
    std = [f.text for f in root.iter("FORM") if f.get("kindOf") == "standard"]
    orig = [f.text for f in root.iter("FORM") if f.get("kindOf") == "original"]
    assert std == ["Haiza cu tac-a nauba binanau'az?", "sa-ia"]
    assert orig == ["Haiza cu tac-a nauba binanau-az?", "sa-ia"]


def test_standardize_flag_needs_a_table(tmp_path):
    ref = tmp_path / "ref.tsv"
    ref.write_text("dialect\tword\tcount\n", encoding="utf-8")
    (tmp_path / "c").mkdir()
    r = _standardize("--corpora_path", str(tmp_path / "c"), "--copy", "--hyphen-glottal-reference", str(ref))
    assert r.returncode != 0
    assert "needs --tsv_path" in r.stderr


def test_cli_help():
    r = subprocess.run([sys.executable, str(TOOL), "--help"], capture_output=True, text=True)
    assert r.returncode == 0 and "--language" in r.stdout
