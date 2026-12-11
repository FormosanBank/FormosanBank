"""The dictionary-format step (dictionary_format.py), checked on the published XML/ and on small made-up records.

The parse of the source (one line, its forms, glosses and markers) is checked in test_amis_chinese_volume.py on the
tree as it is before this step.
"""
import csv
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from lxml import etree

CODE = Path(__file__).resolve().parents[1]
XML_DIR = CODE.parent / "XML"
DATA = CODE / "data"
sys.path.insert(0, str(CODE))
import dictionary_format as D  # noqa: E402


@dataclass
class Rec:
    label: str
    kind: str
    sid: str
    form: str
    form_notes: list
    zho: list
    fra: list = field(default_factory=list)
    alt_forms: list = field(default_factory=list)
    other: list = field(default_factory=list)
    origin: str = ""
    line_root: str = ""
    line_head: str = ""
    numbered: bool = False
    roots: list = field(default_factory=list)
    root_ids: list = field(default_factory=list)


def rec(sid, form, zho, origin="head", root="", head="", numbered=False, label="unmarked"):
    return Rec(label, "headwords", f"{label}-{sid}", form, [f"root: {root}"] if root else [], [(z, []) for z in zho],
               origin=origin, line_root=root, line_head=head or form, numbered=numbered)


@pytest.fixture()
def no_tables(monkeypatch):
    links = [{"root": "zzzroot", "entry_id": "unmarked-L00001-01", "entry_form": "zzz"}]
    monkeypatch.setattr(D, "table", lambda name: links if name == "near_root_links.tsv" else [])


def run(records):
    extra = [rec("L00001-01", "zzz", ["甲乙丙"]), rec("L00002-01", "pazzz", ["丁戊己"], "direct", "zzzroot")]
    out, report = D.apply(records + extra)
    return {r.sid: r for r in out}, report


def test_form_after_the_dash_takes_the_line_root(no_tables):
    out, _ = run([rec("L00010-01", "'aca", ["價錢；價格"]), rec("L00011-01", "mi'aca", ["買"], "direct", "’aca")])
    assert out["unmarked-L00011-01"].roots == ["'aca"]
    assert out["unmarked-L00011-01"].root_ids == ["unmarked-L00010-01"]
    assert out["unmarked-L00010-01"].roots == ["'aca"] and out["unmarked-L00010-01"].root_ids == ["unmarked-L00010-01"]


def test_equivalent_in_a_root_line_has_no_root(no_tables):
    out, _ = run([rec("L00020-01", "mi'araw", ["拿；抓住"], "direct", "'araw"), rec("L00020-02", "miala", ["拿；抓住"], "equiv", "'araw", "mi'araw")])
    assert out["unmarked-L00020-02"].roots == []


def test_elsewhere_in_the_line_needs_the_root_in_its_spelling(no_tables):
    out, _ = run([rec("L00030-01", "patapag", ["決定"], "direct", "tapag"), rec("L00030-02", "patapagan", ["訂婚"], "sub", "tapag"),
                  rec("L00030-03", "mafcak", ["裂乾"], "sub", "tapag")])
    assert out["unmarked-L00030-02"].roots == ["tapag"]
    assert out["unmarked-L00030-03"].roots == []


def test_root_with_no_entry_gets_a_record_without_translation(no_tables):
    out, _ = run([rec("L00040-01", "miaanag", ["藏，隱藏"], "direct", "aanag", label="F")])
    made = out["F-L00040-r01"]
    assert (made.form, made.zho, made.roots, made.root_ids) == ("aanag", [], ["aanag"], ["F-L00040-r01"])
    assert out["F-L00040-01"].root_ids == ["F-L00040-r01"]


def test_capitals_count(no_tables):
    out, _ = run([rec("L00050-01", "Tiwa", ["樹神"]), rec("L00051-01", "patiwa", ["請樹神"], "direct", "tiwa")])
    assert out["unmarked-L00051-01"].root_ids == ["unmarked-L00051-r01"]


def test_equivalent_is_not_repeated_when_the_word_has_the_same_definition_elsewhere(no_tables):
    out, _ = run([rec("L00060-01", "sapay", ["雪橇；滑條車"]), rec("L00060-02", "slic", ["雪橇；滑條車"], "equiv", head="sapay"),
                  rec("L00070-01", "slic", ["滑條車"])])
    assert "unmarked-L00060-02" not in out
    assert "= slic" in out["unmarked-L00060-01"].form_notes


def test_equivalent_with_a_different_definition_is_kept_and_not_combined(no_tables):
    out, _ = run([rec("L00080-02", "sato", ["米的測量"], "equiv", head="tpeg"), rec("L00081-01", "sato", ["後果從句或比較級"])])
    assert {"unmarked-L00080-02", "unmarked-L00081-01"} <= set(out)


def test_word_printed_twice_is_one_entry_with_the_shorter_of_two_nested_roots(no_tables):
    out, _ = run([rec("L00090-01", "salo'afag", ["人類的神靈，靈魂"], "direct", "'afag"),
                  rec("L00091-01", "salo'afag", ["人的神靈；靈魂"], "direct", "lo'afag")])
    assert "unmarked-L00091-01" not in out
    assert out["unmarked-L00090-01"].roots == ["'afag"]


def test_word_printed_twice_under_unrelated_roots_keeps_both(no_tables):
    out, _ = run([rec("L00100-01", "micias", ["瀑布的聲音"], "direct", "cias"), rec("L00101-01", "micias", ["瀑布的聲音"], "direct", "ciyas")])
    assert out["unmarked-L00100-01"].roots == ["cias", "ciyas"]
    assert len(out["unmarked-L00100-01"].root_ids) == 2


def test_different_definitions_stay_separate_and_numbered_words_are_never_combined(no_tables):
    out, _ = run([rec("L00110-01", "tako", ["湖"]), rec("L00111-01", "tako", ["偷"]),
                  rec("L00120-01", "tapag", ["原因，起源"], numbered=True), rec("L00121-01", "tapag", ["原因，起源"], numbered=True)])
    assert {"unmarked-L00110-01", "unmarked-L00111-01", "unmarked-L00120-01", "unmarked-L00121-01"} <= set(out)


def test_final_question_mark_goes_only_from_a_head_word_of_several_words(no_tables):
    out, _ = run([rec("L00130-01", "ga'ay kiso？", ["你好嗎"]), rec("L00131-01", "hei！", ["是"])])
    assert out["unmarked-L00130-01"].form == "ga'ay kiso" and out["unmarked-L00131-01"].form == "hei！"


# ---- the published files

def entries():
    for path in sorted(XML_DIR.rglob("*_headwords.xml")):
        tree = etree.parse(str(path))
        for s in tree.iter("S"):
            yield path.name, tree.getroot(), s


def test_head_word_files_are_dictionaries_and_example_files_are_not():
    for path in sorted(XML_DIR.rglob("*.xml")):
        marked = etree.parse(str(path)).getroot().get("dictionary")
        assert marked == ("yes" if path.name.endswith("_headwords.xml") else None), path.name


def test_no_note_names_a_sense_number_or_a_root():
    bad = [s.get("id") for _, _, s in entries() if re.search(r"(?:^|; )(?:sense \d|root: )", s.find("FORM").get("notes") or "")]
    assert bad[:10] == []


def test_removed_affixes_are_not_entries():
    with (DATA / "affix_removals.tsv").open(encoding="utf-8", newline="") as handle:
        gone = {row["id"] for row in csv.DictReader(handle, delimiter="\t")}
    assert len(gone) == 103
    assert sorted(gone & {s.get("id") for _, _, s in entries()}) == []


def test_no_head_word_ends_in_a_hyphen():
    assert [s.get("id") for _, _, s in entries() if (s.find("FORM").text or "").endswith("-")] == []


def test_every_root_id_is_an_entry_and_root_lists_have_the_same_length():
    ids = {s.get("id") for _, _, s in entries()}
    for _, _, s in entries():
        if s.get("original_root") is None:
            assert s.get("root_id") is None and s.get("standard_root") is None
            continue
        roots, targets = s.get("original_root").split(","), s.get("root_id").split(",")
        assert len(roots) == len(targets) and set(targets) <= ids, s.get("id")


def test_known_entries():
    by_id = {s.get("id"): s for _, _, s in entries()}
    form = lambda i: by_id[i].find("FORM").text
    assert form("N-L00336-01") == "alda'"          # typed alad', corrected from the scan
    restored = [s for s in by_id.values() if (s.find("FORM").text or "") == "micoriya'"]
    assert len(restored) == 1 and restored[0].get("original_root") == "coriya'"
    akog = [s for s in by_id.values() if s.find("FORM").text == "akog" and s.get("id").startswith("S-")]
    assert len(akog) == 1
