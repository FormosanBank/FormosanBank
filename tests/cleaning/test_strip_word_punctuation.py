"""QC/cleaning/strip_word_punctuation.py (maintainer, 2026-12-30: "Definitely get rid of the commas.")."""
import importlib.util
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("swp", REPO / "QC/cleaning/strip_word_punctuation.py")
swp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(swp)

XML = """<?xml version='1.0' encoding='UTF-8'?>
<TEXT xml:lang="trv"><S id="S1"><FORM kindOf="original">meepah, ka laqi.</FORM>
<W id="W1"><FORM kindOf="original">m-eepah,</FORM><FORM kindOf="original" ver="alt">m-qeepah,</FORM>
<M id="W1M1"><FORM kindOf="original">m</FORM></M><M id="W1M2"><FORM kindOf="original">eepah,</FORM></M></W>
<W id="W2"><FORM kindOf="original">k,a</FORM></W>
<W id="W3"><FORM kindOf="original">laqi.</FORM></W>
<W id="W4"><FORM kindOf="original">,</FORM></W>
</S></TEXT>
"""


def run(tmp_path, chars):
    (tmp_path / "a.xml").write_text(XML, encoding="utf-8")
    code = swp.main(["--corpora_path", str(tmp_path), "--chars", chars])
    root = ET.parse(tmp_path / "a.xml").getroot()
    return code, root, {e.get("id"): [f.text for f in e.findall("FORM")] for e in root.iter() if e.tag in ("W", "M")}


def test_trailing_comma_removed_from_words_and_morphemes_only(tmp_path):
    code, root, forms = run(tmp_path, ",")
    assert code == 0
    assert forms["W1"] == ["m-eepah", "m-qeepah"]          # the alternate FORM too
    assert forms["W1M2"] == ["eepah"]
    assert forms["W2"] == ["k,a"]                           # a comma inside the word stays
    assert forms["W3"] == ["laqi."]                         # a character not named stays
    assert forms["W4"] == [","]                             # a FORM that would be empty is kept
    assert root.find("S/FORM").text == "meepah, ka laqi."   # the sentence keeps its punctuation


def test_chars_must_be_punctuation(tmp_path):
    (tmp_path / "a.xml").write_text(XML, encoding="utf-8")
    assert swp.main(["--corpora_path", str(tmp_path), "--chars", "a"]) == 2
    assert swp.main(["--corpora_path", str(tmp_path), "--chars", ""]) == 2
