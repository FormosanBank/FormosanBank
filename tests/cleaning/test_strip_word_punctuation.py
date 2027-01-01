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


XML2 = """<?xml version='1.0' encoding='UTF-8'?>
<TEXT xml:lang="trv"><S id="S1"><FORM kindOf="original">niyi… ka laqi."</FORM>
<W id="W1"><FORM kindOf="original">niyi……</FORM><TRANSL xml:lang="zho">這...個</TRANSL></W>
<W id="W2"><FORM kindOf="original">ka.</FORM><TRANSL xml:lang="eng">NOM.</TRANSL><TRANSL xml:lang="zho">...</TRANSL></W>
<W id="W3"><FORM kindOf="original">laqi.</FORM><TRANSL xml:lang="eng">child.</TRANSL><TRANSL xml:lang="zho">小孩<UNCLEAR/>.</TRANSL>
<M id="W3M1"><FORM kindOf="original">la.</FORM></M><M id="W3M2"><FORM kindOf="original">qi.</FORM><TRANSL xml:lang="eng">x.</TRANSL></M></W>
</S>
<S id="S2"><FORM kindOf="original">laqi</FORM><W id="W4"><FORM kindOf="original">laqi.</FORM></W></S>
</TEXT>
"""


def run2(tmp_path, *args):
    (tmp_path / "a.xml").write_text(XML2, encoding="utf-8")
    code = swp.main(["--corpora_path", str(tmp_path), *args])
    root = ET.parse(tmp_path / "a.xml").getroot()
    return code, {e.get("id"): [c.text for c in e if c.tag in ("FORM", "TRANSL")] for e in root.iter()
                  if e.tag in ("S", "W", "M")}


def test_ellipses_removed_from_forms_and_glosses(tmp_path):
    code, texts = run2(tmp_path, "--ellipses")
    assert code == 0
    assert texts["W1"] == ["niyi", "這個"]
    assert texts["W2"] == ["ka.", "NOM.", "..."]             # a gloss that is only an ellipsis is kept
    assert texts["S1"] == ['niyi… ka laqi."']                # the sentence keeps its own


def test_sentence_final_period_removed_from_the_last_word_only(tmp_path):
    code, texts = run2(tmp_path, "--sentence-final", ".")
    assert code == 0
    assert texts["W3"][:2] == ["laqi", "child"]              # last word of a sentence that ends with a period
    assert texts["W3"][2] == "小孩"                           # a gloss with a child element is not touched
    assert texts["W3M2"] == ["qi", "x"]                      # and the last word's last morpheme
    assert texts["W3M1"] == ["la."]
    assert texts["W2"] == ["ka.", "NOM.", "..."]             # not the last word; an ellipsis is not a final period
    assert texts["W4"] == ["laqi."]                          # the sentence does not end with a period


def test_an_option_must_be_named(tmp_path):
    (tmp_path / "a.xml").write_text(XML2, encoding="utf-8")
    assert swp.main(["--corpora_path", str(tmp_path)]) == 2
