"""swadesh_id (POL-069).

V174 (HARD, validate_xml): every S/W swadesh_id is in the registry.
V175 (HARD, validate_swadesh): the registry lists each id once, as <set>:<key>,
     with its set in swadesh_sets.tsv and a label.
V176 (SOFT, validate_swadesh): items sharing an id have a Mandarin or English
     translation at least 80% like the most common one.
"""
import csv
from pathlib import Path

from QC.validation._swadesh import REGISTRY, REGISTRY_COLUMNS, SETS, SETS_COLUMNS, read_tsv
from QC.validation.rules.swadesh import Item, overlap, mandarin_units, english_units
from QC.validation.rules.swadesh import v175_swadesh_registry_valid, v176_swadesh_translations_agree
from tests._helpers import run_qc_script

HEADER = ('<TEXT id="t1" citation="c" BibTeX_citation="b" copyright="CC BY 4.0" '
          'xml:lang="ami" dialect="Coastal">')


def _write(xml_dir: Path, name: str, body: str) -> None:
    xml_dir.mkdir(parents=True, exist_ok=True)
    (xml_dir / name).write_text(HEADER.replace('id="t1"', f'id="{name}"') + body + "</TEXT>",
                                encoding="utf-8")


def _findings(csv_path: Path) -> list[dict]:
    with open(csv_path, newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def _validate_xml(tmp_path: Path, s_attr: str, w_attr: str = "") -> set[str]:
    xml_dir = tmp_path / "XML"
    _write(xml_dir, "t.xml",
           f'<S id="s1" {s_attr}><FORM kindOf="original">cecay</FORM>'
           f'<FORM kindOf="standard">cecay</FORM><TRANSL xml:lang="zho">一</TRANSL>'
           f'<W id="w1" {w_attr}><FORM kindOf="original">cecay</FORM></W></S>')
    csv_path = tmp_path / "findings.csv"
    run_qc_script("QC/validation/validate_xml.py",
                  ["by_path", "--path", str(xml_dir), "--csv", str(csv_path), "--no-exit-on-hard"])
    return {row["rule_id"] for row in _findings(csv_path)}


def test_V174_silent_on_a_registered_id(tmp_path):
    rules = _validate_xml(tmp_path, 'swadesh_id="epark-vocabulary:01-01"',
                          'swadesh_id="epark-vocabulary:01-01"')
    assert "V174" not in rules and "V000" not in rules


def test_V174_silent_without_the_attribute(tmp_path):
    assert "V174" not in _validate_xml(tmp_path, "")


def test_V174_fires_on_an_unregistered_id_on_S(tmp_path):
    assert "V174" in _validate_xml(tmp_path, 'swadesh_id="epark-vocabulary:99-99"')


def test_V174_fires_on_an_unregistered_id_on_W(tmp_path):
    assert "V174" in _validate_xml(tmp_path, "", 'swadesh_id="no-such-set:1"')


def test_the_real_registry_is_valid():
    rows = read_tsv(REGISTRY, REGISTRY_COLUMNS)
    assert rows, "registry is empty"
    assert v175_swadesh_registry_valid(rows, read_tsv(SETS, SETS_COLUMNS)) == []


def _registry(*rows):
    return [{"swadesh_id": i, "set": s, "label": l, "_line": str(n)}
            for n, (i, s, l) in enumerate(rows, start=2)]


SETS_ROWS = [{"set": "demo", "corpora": "X", "key_source": "k", "description": "d", "_line": "2"}]


def test_V175_silent_on_a_good_registry():
    assert v175_swadesh_registry_valid(_registry(("demo:1", "demo", "one"), ("demo:2", "demo", "two")),
                                       SETS_ROWS) == []


def test_V175_fires_on_a_repeated_id():
    out = v175_swadesh_registry_valid(_registry(("demo:1", "demo", "one"), ("demo:1", "demo", "uno")),
                                      SETS_ROWS)
    assert [f.rule_id for f in out] == ["V175"] and "listed again" in out[0].message


def test_V175_fires_on_a_bad_form_a_set_mismatch_an_unknown_set_and_no_label():
    out = v175_swadesh_registry_valid(_registry(("demo1", "demo", "x"), ("other:1", "demo", "x"),
                                                ("other:2", "other", "x"), ("demo:3", "demo", "")),
                                      SETS_ROWS)
    assert len(out) == 4 and {f.rule_id for f in out} == {"V175"}


def test_overlap_examples():
    assert overlap(mandarin_units("拇指"), mandarin_units("大拇指")) == 2 / 3
    assert overlap(mandarin_units("(用手)挖掘"), mandarin_units("用手挖掘")) == 1.0
    assert overlap(english_units("Thumb"), english_units("thumb")) == 1.0
    assert overlap(english_units("green vegetable"), english_units("vegetable")) == 0.5
    assert overlap([], ["a"]) is None


def _item(n, zho=(), eng=()):
    return Item("demo:1", Path(f"f{n}.xml"), f"S[@id='{n}']", tuple(zho), tuple(eng))


def test_V176_silent_when_one_language_agrees():
    items = [_item(1, ["拇指"], ["thumb"]), _item(2, ["拇指"], ["thumb"]), _item(3, ["大拇指"], ["thumb"])]
    assert v176_swadesh_translations_agree(items) == []


def test_V176_fires_when_neither_language_agrees():
    items = [_item(1, ["一些"], ["some"]), _item(2, ["一些"], ["some"]), _item(3, ["很少"], ["very few"])]
    out = v176_swadesh_translations_agree(items)
    assert [(f.rule_id, f.location) for f in out] == [("V176", "S[@id='3']")]


def test_V176_skips_items_without_translations_and_lone_ids():
    assert v176_swadesh_translations_agree([_item(1), _item(2, ["一"])]) == []
    assert v176_swadesh_translations_agree([_item(1, ["一"])]) == []


def test_validate_swadesh_runs_on_extra_files(tmp_path):
    xml_dir = tmp_path / "dev" / "XML"
    for n, (zho, eng) in enumerate([("一", "one"), ("一", "one"), ("很少", "very few")]):
        _write(xml_dir, f"f{n}.xml",
               f'<S id="s1" swadesh_id="epark-vocabulary:01-01"><FORM kindOf="original">x</FORM>'
               f'<TRANSL xml:lang="zho">{zho}</TRANSL><TRANSL xml:lang="eng">{eng}</TRANSL></S>')
    csv_path = tmp_path / "findings.csv"
    run_qc_script("QC/validation/validate_swadesh.py",
                  ["--corpora", str(tmp_path / "none"), "--path", str(xml_dir), "--csv", str(csv_path)])
    rows = _findings(csv_path)
    assert [(r["rule_id"], Path(r["file"]).name) for r in rows] == [("V176", "f2.xml")]
