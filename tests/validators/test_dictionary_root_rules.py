"""V165: root attributes only in dictionary="yes" files; standard_root needs original_root (POL-065).

Subprocess-invoked through validate_xml.py, the suite-wide convention.
"""
import csv
from pathlib import Path

from tests._helpers import run_qc_script

SCRIPT = "QC/validation/validate_xml.py"


def _rules(tmp_path: Path, text_attr: str, s_attr: str) -> set[str]:
    xml_dir = tmp_path / "XML"
    xml_dir.mkdir(parents=True, exist_ok=True)
    (xml_dir / "t.xml").write_text(
        f'<TEXT id="t1" citation="c" BibTeX_citation="b" copyright="CC BY 4.0" '
        f'xml:lang="pwn" dialect="Central" {text_attr}><S id="s1" {s_attr}>'
        f'<FORM kindOf="original">ta-qaɫá-n</FORM>'
        f'<FORM kindOf="standard">taqaljan</FORM></S></TEXT>',
        encoding="utf-8",
    )
    csv_path = tmp_path / "findings.csv"
    run_qc_script(SCRIPT, ["by_path", "--path", str(xml_dir),
                           "--csv", str(csv_path), "--no-exit-on-hard"])
    with open(csv_path, newline="", encoding="utf-8") as handle:
        return {row["rule_id"] for row in csv.DictReader(handle)}


def test_V165_silent_on_a_dictionary_entry_with_both_roots(tmp_path):
    rules = _rules(tmp_path, 'dictionary="yes"', 'original_root="qaɫa" standard_root="qalja"')
    assert "V165" not in rules and "V000" not in rules


def test_V165_silent_on_a_dictionary_entry_with_no_root(tmp_path):
    assert "V165" not in _rules(tmp_path, 'dictionary="yes"', "")


def test_V165_silent_on_an_ordinary_file(tmp_path):
    assert "V165" not in _rules(tmp_path, "", "")


def test_V165_fires_on_a_root_outside_a_dictionary_file(tmp_path):
    assert "V165" in _rules(tmp_path, "", 'original_root="qaɫa" standard_root="qalja"')


def test_V165_fires_on_standard_root_without_original_root(tmp_path):
    assert "V165" in _rules(tmp_path, 'dictionary="yes"', 'standard_root="qalja"')
