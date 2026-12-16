"""swadesh_id (POL-069).

V174 (HARD, validate_xml): every S/W swadesh_id is in the registry.
V175 (HARD, validate_swadesh): the registry lists each id once, as <set>:<key>,
     with its set in swadesh_sets.tsv and a label.
V176 (SOFT, validate_swadesh): items sharing an id have, in at least one
     language, a translation at least 80% like that language's most common one
     (shared units over the shorter side; English without to/a/an/the/be/of and
     parentheses).
"""
import csv
from pathlib import Path

from QC.validation._swadesh import REGISTRY, REGISTRY_COLUMNS, SETS, SETS_COLUMNS, read_tsv
from QC.validation.rules.swadesh import Item, language, overlap, units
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


def test_V174_silent_on_several_registered_ids(tmp_path):
    rules = _validate_xml(tmp_path, 'swadesh_id="epark-vocabulary:01-01,epark-vocabulary:01-02"')
    assert "V174" not in rules and "V000" not in rules


def test_V174_fires_when_one_of_several_ids_is_unregistered(tmp_path):
    _validate_xml(tmp_path, 'swadesh_id="epark-vocabulary:01-01, epark-vocabulary:99-99"')
    rows = [r for r in _findings(tmp_path / "findings.csv") if r["rule_id"] == "V174"]
    assert len(rows) == 1 and "epark-vocabulary:99-99" in rows[0]["message"]
    assert "'epark-vocabulary:01-01'" not in rows[0]["message"]


def test_split_ids():
    from QC.validation._swadesh import split_ids
    assert split_ids(None) == [] and split_ids("") == []
    assert split_ids("a:1") == ["a:1"]
    assert split_ids("a:1, b:2,") == ["a:1", "b:2"]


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
    # Shorter side as denominator (r10-v176 "B").
    assert overlap(units("拇指", "zho"), units("大拇指", "zho")) == 1.0
    assert overlap(units("(用手)挖掘", "zho"), units("用手挖掘", "zho")) == 1.0
    assert overlap(units("很少", "zho"), units("一些", "zho")) == 0.0
    assert overlap(units("Thumb", "eng"), units("thumb", "eng")) == 1.0
    assert overlap(units("green vegetable", "eng"), units("vegetable", "eng")) == 1.0
    assert overlap([], ["a"]) is None


def test_english_drops_stopwords_and_parentheses():
    # r10-v176 note: "But drop to/a/an/the/be/of and parentheses from English."
    assert units("to be the son of a chief", "eng") == ["son", "chief"]
    assert units("barn (outdoor)", "eng") == ["barn"]
    # Only English drops them.
    assert units("de (x) a", "nld") == ["de", "x", "a"]


def test_units_by_script():
    # r10-v176-lang: every language, compared with itself; characters for CJK script, words otherwise.
    assert units("いぬ", "jpn") == ["い", "ぬ"]
    assert units("De Hond", "nld") == ["de", "hond"]
    assert language("cmn") == language("zh") == "zho" and language("en") == "eng"


def _item(n, zho=(), eng=(), **other):
    tr = [(lang, tuple(t)) for lang, t in (("zho", zho), ("eng", eng), *other.items()) if t]
    return Item("demo:1", Path(f"f{n}.xml"), f"S[@id='{n}']", tuple(sorted(tr)))


def test_V176_compares_other_languages_within_themselves():
    items = [_item(1, nld=["de hond"]), _item(2, nld=["de hond"]), _item(3, nld=["een kat"])]
    out = v176_swadesh_translations_agree(items)
    assert [f.location for f in out] == ["S[@id='3']"]
    # Dutch is never compared with English.
    assert v176_swadesh_translations_agree(
        [_item(1, eng=["dog"]), _item(2, eng=["dog"]), _item(3, nld=["hond"])]) == []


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


def test_validate_swadesh_reads_each_of_several_ids(tmp_path):
    # f0 is the same item as f1 under one meaning (01-01) and as f2 under another (01-02): each id is
    # checked on its own, so neither group mixes the two meanings
    xml_dir = tmp_path / "dev" / "XML"
    rows_ = [("epark-vocabulary:01-01,epark-vocabulary:01-02", "一 ‖ 二"), ("epark-vocabulary:01-01", "一"),
             ("epark-vocabulary:01-02", "二")]
    for n, (ids, zho) in enumerate(rows_):
        tr = "".join(f'<TRANSL xml:lang="zho"{" ver=" + chr(34) + "alt" + chr(34) if k else ""}>{z}</TRANSL>'
                     for k, z in enumerate(zho.split(" ‖ ")))
        _write(xml_dir, f"f{n}.xml", f'<S id="s1" swadesh_id="{ids}"><FORM kindOf="original">x</FORM>{tr}</S>')
    csv_path = tmp_path / "findings.csv"
    run_qc_script("QC/validation/validate_swadesh.py",
                  ["--corpora", str(tmp_path / "none"), "--path", str(xml_dir), "--csv", str(csv_path)])
    assert _findings(csv_path) == []


def test_V176_an_item_with_several_ids_offers_every_translation():
    import dataclasses
    two = dataclasses.replace(_item(1, ["一", "二"]), swadesh_id="x:2", several=True)
    others = [dataclasses.replace(_item(n, ["二"]), swadesh_id="x:2") for n in (2, 3)]
    assert v176_swadesh_translations_agree([two] + others) == []
    # counted from its first translation only (one id), 一 would be the most common of x:2 on a tie
    one = dataclasses.replace(_item(1, ["一", "二"]), swadesh_id="x:2")
    assert v176_swadesh_translations_agree([one, others[0]]) != []
