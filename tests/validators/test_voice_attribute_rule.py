"""V166: FORM/@voice only on a word-level FORM; standard values AV, PV, LV, OV (POL-066)."""
import csv
from pathlib import Path

from tests._helpers import run_qc_script

SCRIPT = "QC/validation/validate_xml.py"


def _rules(tmp_path: Path, s_form_attr: str, w_original: str, w_standard: str) -> set[str]:
    xml_dir = tmp_path / "XML"
    xml_dir.mkdir(parents=True, exist_ok=True)
    (xml_dir / "t.xml").write_text(
        '<TEXT id="t1" citation="c" BibTeX_citation="b" copyright="CC BY 4.0" xml:lang="pwn" dialect="Central">'
        f'<S id="s1"><FORM kindOf="original" {s_form_attr}>q&lt;m&gt;aɫup</FORM>'
        '<FORM kindOf="standard">qmaljup</FORM>'
        f'<W id="s1w1"><FORM kindOf="original" {w_original}>q&lt;m&gt;aɫup</FORM>'
        f'<FORM kindOf="standard" {w_standard}>q&lt;m&gt;aljup</FORM>'
        '<TRANSL xml:lang="eng">hunt (A)</TRANSL></W></S></TEXT>',
        encoding="utf-8",
    )
    csv_path = tmp_path / "findings.csv"
    run_qc_script(SCRIPT, ["by_path", "--path", str(xml_dir),
                           "--csv", str(csv_path), "--no-exit-on-hard"])
    with open(csv_path, newline="", encoding="utf-8") as handle:
        return {row["rule_id"] for row in csv.DictReader(handle)}


def test_V166_silent_on_source_code_and_standard_voice(tmp_path):
    rules = _rules(tmp_path, "", 'voice="AF"', 'voice="AV"')
    assert "V166" not in rules and "V000" not in rules


def test_V166_silent_without_the_attribute(tmp_path):
    assert "V166" not in _rules(tmp_path, "", "", "")


def test_V166_silent_when_only_the_original_has_it(tmp_path):
    assert "V166" not in _rules(tmp_path, "", 'voice="BF"', "")


def test_V166_fires_on_a_source_code_in_the_standard_tier(tmp_path):
    assert "V166" in _rules(tmp_path, "", 'voice="AF"', 'voice="AF"')


def test_V166_fires_on_a_sentence_level_form_of_a_segmented_sentence(tmp_path):
    assert "V166" in _rules(tmp_path, 'voice="AF"', "", "")


def _entry_rules(tmp_path, form, extra=""):
    xml_dir = tmp_path / "XML"
    xml_dir.mkdir(parents=True, exist_ok=True)
    (xml_dir / "t.xml").write_text(
        '<TEXT id="t1" citation="c" BibTeX_citation="b" copyright="CC BY 4.0" xml:lang="pwn" '
        'dialect="Central" dictionary="yes">'
        f'<S id="s1"><FORM kindOf="original" voice="AF">{form}</FORM>'
        f'<FORM kindOf="standard" voice="AV">{form}</FORM>{extra}</S></TEXT>',
        encoding="utf-8",
    )
    csv_path = tmp_path / "findings.csv"
    run_qc_script(SCRIPT, ["by_path", "--path", str(xml_dir),
                           "--csv", str(csv_path), "--no-exit-on-hard"])
    with open(csv_path, newline="", encoding="utf-8") as handle:
        return {row["rule_id"] for row in csv.DictReader(handle)}


def test_V166_silent_on_a_single_word_entry_with_no_W(tmp_path):
    assert "V166" not in _entry_rules(tmp_path, "k&lt;m&gt;an")


def test_V166_fires_on_a_multi_word_sentence_form(tmp_path):
    assert "V166" in _entry_rules(tmp_path, "na k&lt;m&gt;an-aken")


def test_V166_fires_on_a_sentence_form_when_the_sentence_has_words(tmp_path):
    w = '<W id="s1w1"><FORM kindOf="original">kman</FORM></W>'
    assert "V166" in _entry_rules(tmp_path, "kman", w)


def test_V166_accepts_alternative_voices_joined_by_a_slash(tmp_path):
    # maintainer, 2026-12-10: "we'll have to have the validator accept slash
    # alternatives and ; alternatives"; the standard tier writes "or" as "/"
    assert "V166" not in _rules(tmp_path, "", 'voice="AF; PF"', 'voice="AV/PV"')


def test_V166_accepts_voices_that_all_apply_joined_by_a_period(tmp_path):
    assert "V166" not in _rules(tmp_path, "", 'voice="AF/LF"', 'voice="AV.LV"')


def test_V166_accepts_the_sources_own_label_beside_a_voice(tmp_path):
    """A label the conversion table does not map stays as the source has it (使役.受事 -> 使役.PV)."""
    assert "V166" not in _rules(tmp_path, "", 'voice="使役.受事"', 'voice="使役.PV"')
    assert "V166" not in _rules(tmp_path / "b", "", 'voice="主事.互相"', 'voice="AV.互相"')
    assert "V166" not in _rules(tmp_path / "c", "", 'voice="主事/使役.受事"', 'voice="AV/使役.PV"')


def test_V166_fires_on_a_label_the_original_does_not_have_there(tmp_path):
    assert "V166" in _rules(tmp_path, "", 'voice="使役.受事"', 'voice="CAUS.PV"')        # converted, not kept
    assert "V166" in _rules(tmp_path / "b", "", 'voice="受事.使役"', 'voice="使役.PV"')   # another place
    assert "V166" in _rules(tmp_path / "c", "", 'voice="AF.PF"', 'voice="AV.PVV"')         # typing slip
    assert "V166" in _rules(tmp_path / "d", "", "", 'voice="使役.PV"')                     # no original voice
    assert "V166" in _rules(tmp_path / "e", "", 'voice="使役.互相"', 'voice="使役.互相"')  # no voice at all
    assert "V166" in _rules(tmp_path / "f", "", 'voice="使役"', 'voice="使役"')            # a single label


def test_V166_fires_on_a_cluster_with_something_that_is_not_a_voice(tmp_path):
    assert "V166" in _rules(tmp_path, "", 'voice="AF; F"', 'voice="AV/FUT"')
    assert "V166" in _rules(tmp_path / "b", "", 'voice="AF; PF"', 'voice="AV; PV"')
    assert "V166" in _rules(tmp_path / "c", "", 'voice="AF"', 'voice="AV/"')
