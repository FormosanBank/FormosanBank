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


def run(records, readings=(), judgments=()):
    extra = [rec("L00001-01", "zzz", ["甲乙丙"]), rec("L00002-01", "pazzz", ["甲乙己"], "direct", "zzzroot")]
    tables = {"near_root_links.tsv": [{"root": "zzzroot", "entry_id": "unmarked-L00001-01", "entry_form": "zzz"}],
              "root_readings.tsv": list(readings), "glottal_judgments.tsv": list(judgments)}
    old = D.table
    D.table = lambda name: tables.get(name, [])
    try:
        out, report = D.apply(records + extra)
    finally:
        D.table = old
    return {r.sid: r for r in out}, report


def reading(sid, form, root_sid, root_form, verdict):
    return {"id": f"unmarked-{sid}", "form": form, "root_entry_id": f"unmarked-{root_sid}", "root_entry_form": root_form, "reading": verdict}


def judgment(sid, form, entry_sid, entry_form, verdict):
    return {"id": f"unmarked-{sid}", "form": form, "entry_id": f"unmarked-{entry_sid}", "entry_form": entry_form, "reading": verdict}


def test_step01_head_words_stay_separate_and_a_lone_head_word_has_no_root_attributes():
    out, _ = run([rec("L00110-01", "aikor", ["胞衣；胎盤"]), rec("L00111-01", "aikor", ["胞衣；胎盤"]),
                  rec("L00120-01", "tapag", ["原因，起源"], numbered=True), rec("L00121-01", "tapag", ["原因，起源"], numbered=True)])
    assert {"unmarked-L00110-01", "unmarked-L00111-01", "unmarked-L00120-01", "unmarked-L00121-01"} <= set(out)
    assert out["unmarked-L00110-01"].roots == []


def test_step02_derived_form_spelled_like_no_entry_is_an_entry_naming_its_root():
    out, _ = run([rec("L00010-01", "'aca", ["價錢；價格"]), rec("L00011-01", "mi'aca", ["買；價錢"], "direct", "’aca"),
                  rec("L00030-02", "mi'acaan", ["買的價錢"], "sub", "'aca")])
    assert out["unmarked-L00011-01"].roots == ["'aca"] and out["unmarked-L00011-01"].root_ids == ["unmarked-L00010-01"]
    assert out["unmarked-L00030-02"].roots == ["'aca"]
    assert out["unmarked-L00010-01"].roots == ["'aca"] and out["unmarked-L00010-01"].root_ids == ["unmarked-L00010-01"]


def test_step03_derived_form_merges_into_the_same_spelled_entry_and_gives_it_the_root():
    out, _ = run([rec("L00200-01", "ma'orad", ["下雨"]), rec("L00201-01", "ma'orad", ["下雨；雨天"], "direct", "'orad")])
    assert "unmarked-L00201-01" not in out
    home = out["unmarked-L00200-01"]
    assert home.roots == ["'orad"] and [z for z, _ in home.zho] == ["下雨", "下雨；雨天"]


def test_step03_two_nested_roots_give_the_shorter_and_unrelated_roots_give_both():
    out, _ = run([rec("L00090-01", "salo'afag", ["人類的神靈，靈魂"], "direct", "'afag"), rec("L00091-01", "salo'afag", ["人的神靈；靈魂"], "direct", "lo'afag"),
                  rec("L00100-01", "micias", ["瀑布的聲音"], "direct", "cias"), rec("L00101-01", "micias", ["瀑布的聲音"], "direct", "ciyas")])
    assert "unmarked-L00091-01" not in out and out["unmarked-L00090-01"].roots == ["'afag"]
    assert out["unmarked-L00100-01"].roots == ["cias", "ciyas"] and len(out["unmarked-L00100-01"].root_ids) == 2


def test_step04_glottal_stop_match_needs_the_same_meaning_or_a_judgment():
    recs = lambda: [rec("L00310-01", "fala'", ["肩膀；肩"]), rec("L00311-01", "fala", ["肩膀；肩"], "direct", "fal"),
                    rec("L00320-01", "mata", ["眼睛"]), rec("L00321-01", "ma'ta", ["不成熟的"], "direct", "'ta")]
    with pytest.raises(ValueError, match="glottal_judgments.tsv"):
        run(recs())
    out, _ = run(recs(), judgments=[judgment("L00321-01", "ma'ta", "L00320-01", "mata", "different")])
    assert "unmarked-L00311-01" not in out and "fala" in out["unmarked-L00310-01"].alt_forms
    assert "unmarked-L00321-01" in out                                   # steps 5 and 8: set aside, then an entry


def test_step05_and_08_derived_form_with_another_meaning_is_set_aside_and_becomes_an_entry():
    out, _ = run([rec("L00400-01", "tako", ["湖"]), rec("L00401-01", "tako", ["偷"], "direct", "ko")])
    assert {"unmarked-L00400-01", "unmarked-L00401-01"} <= set(out)
    assert out["unmarked-L00401-01"].roots == ["ko"]


def test_step06_equivalent_takes_the_line_root_only_when_it_is_in_its_spelling():
    out, _ = run([rec("L00020-01", "mi'araw", ["拿；抓住"], "direct", "'araw"), rec("L00020-02", "miala", ["拿；抓住"], "equiv", "'araw", "mi'araw"),
                  rec("L00021-01", "pa'araw", ["出示"], "direct", "'araw"), rec("L00021-02", "sapa'araw", ["出示"], "equiv", "'araw", "pa'araw")])
    assert out["unmarked-L00020-02"].roots == []
    assert out["unmarked-L00021-02"].roots == ["'araw"]


def test_step06_equivalent_merges_into_the_same_spelled_entry_with_roughly_the_same_definition():
    out, _ = run([rec("L00060-01", "sapay", ["雪橇；滑條車"]), rec("L00060-02", "slic", ["雪橇；滑條車"], "equiv", head="sapay"),
                  rec("L00070-01", "slic", ["滑條車；雪橇"])])
    assert "unmarked-L00060-02" not in out
    assert "= slic" in out["unmarked-L00060-01"].form_notes
    assert [z for z, _ in out["unmarked-L00070-01"].zho] == ["滑條車；雪橇", "雪橇；滑條車"]


def test_step06_identical_one_character_definitions_count_as_roughly_the_same():
    # 2026-12-12: "Yes, identical one-character definitions should merge." (final punctuation aside)
    out, _ = run([rec("L00060-01", "pacona", ["槳"]), rec("L00060-02", "sa'iwas", ["槳。"], "equiv", head="pacona"),
                  rec("L00070-01", "sa'iwas", ["槳"])])
    assert "unmarked-L00060-02" not in out
    # one shared character that is not the whole definition still does not merge
    out, _ = run([rec("L00060-01", "pacona", ["槳"]), rec("L00060-02", "sa'iwas", ["槳"], "equiv", head="pacona"),
                  rec("L00070-01", "sa'iwas", ["船槳"])])
    assert "unmarked-L00060-02" in out


def test_step06_one_identical_sense_is_enough_even_when_the_rest_fails_the_test():
    # 2026-12-12: "yes" (talolog 嚴重的；深；深的 / 深)
    out, _ = run([rec("L00060-01", "tama", ["深"]), rec("L00060-02", "talolog", ["深"], "equiv", head="tama"),
                  rec("L00070-01", "talolog", ["嚴重的", "深", "深的"])])
    assert "unmarked-L00060-02" not in out


def test_step06_equivalent_with_a_root_merges_into_the_entry_of_the_same_spelling_and_root():
    out, _ = run([rec("L00500-01", "pa'araw", ["出示"], "direct", "'araw"), rec("L00501-02", "pa'araw", ["給看"], "equiv", "'araw", "x")])
    assert "unmarked-L00501-02" not in out and [z for z, _ in out["unmarked-L00500-01"].zho] == ["出示", "給看"]


def test_step07_root_maps_by_overlap_or_by_a_reading_and_is_refused_otherwise():
    recs = lambda: [rec("L00600-01", "tako", ["湖"]), rec("L00601-01", "mitako", ["偷"], "direct", "tako")]
    with pytest.raises(ValueError, match="root_readings.tsv"):
        run(recs())
    out, _ = run(recs(), readings=[reading("L00601-01", "mitako", "L00600-01", "tako", "refused")])
    assert out["unmarked-L00601-01"].root_ids == ["unmarked-L00601-r01"]        # step 13: a record spelled like the head word
    assert out["unmarked-L00600-01"].roots == []
    out, _ = run(recs(), readings=[reading("L00601-01", "mitako", "L00600-01", "tako", "plausible")])
    assert out["unmarked-L00601-01"].root_ids == ["unmarked-L00600-01"] and out["unmarked-L00600-01"].roots == ["tako"]


def test_step07_of_two_same_spelled_entries_the_closer_definition_is_the_root_and_a_number_decides():
    out, _ = run([rec("L00410-01", "piya'", ["蛤，蚶"]), rec("L00411-01", "piya'", ["張開"]), rec("L00412-01", "mipiya'", ["張開雙腳"], "direct", "piya'")])
    assert out["unmarked-L00412-01"].root_ids == ["unmarked-L00411-01"]
    a, b = rec("L00420-01", "cafay", ["同伴"], numbered=True), rec("L00421-01", "cafay", ["關心"], numbered=True)
    a.form_notes, b.form_notes = ["sense 1"], ["sense 2"]
    d = rec("L00422-01", "micafay", ["懸掛在肩上"], "direct", "cafay", numbered=True)
    d.form_notes = ["root: cafay", "sense 2"]
    out, _ = run([a, b, d])
    assert out["unmarked-L00422-01"].root_ids == ["unmarked-L00421-01"]


def test_step07_capitals_count():
    out, _ = run([rec("L00050-01", "Tiwa", ["樹神"]), rec("L00051-01", "patiwa", ["請樹神"], "direct", "tiwa")])
    assert out["unmarked-L00051-01"].root_ids == ["unmarked-L00051-r01"]


def test_step09_and_11_equivalent_with_another_meaning_becomes_an_entry_of_its_own():
    out, _ = run([rec("L00080-02", "sato", ["米的測量"], "equiv", head="tpeg"), rec("L00081-01", "sato", ["後果從句或比較級"])])
    assert {"unmarked-L00080-02", "unmarked-L00081-01"} <= set(out)


def test_step11_two_set_aside_equivalents_of_one_word_become_one_entry():
    out, _ = run([rec("L00700-02", "hoka'", ["鬆開；放鬆"], "equiv", head="x"), rec("L00701-02", "hoka'", ["放鬆；鬆開"], "equiv", head="y")])
    assert sum(1 for r in out.values() if r.form == "hoka'") == 1


def test_step13_one_root_record_per_spelling_and_file():
    out, _ = run([rec("L00040-01", "miaanag", ["藏，隱藏"], "direct", "aanag", label="F"), rec("L00041-01", "paaanag", ["使藏"], "direct", "aanag", label="F")])
    made = out["F-L00040-r01"]
    assert (made.form, made.zho, made.roots, made.root_ids) == ("aanag", [], ["aanag"], ["F-L00040-r01"])
    assert out["F-L00040-01"].root_ids == out["F-L00041-01"].root_ids == ["F-L00040-r01"]


def test_step13_one_root_record_per_dialect_in_the_unmarked_file_if_it_names_the_root():
    # F, T and unmarked are one dialect (Xiuguluan): one record, in the unmarked file although F names the root first
    out, _ = run([rec("L00040-01", "micfa", ["分開"], "direct", "cfa", label="F"),
                  rec("L00041-01", "pacfa", ["使分開"], "direct", "cfa", label="T"),
                  rec("L00042-01", "macfa", ["分開的"], "direct", "cfa", label="unmarked"),
                  rec("L00043-01", "sacfa", ["分開用的"], "direct", "cfa", label="N")])
    records = sorted(s for s, r in out.items() if r.form == "cfa")
    assert records == ["N-L00043-r01", "unmarked-L00042-r01"]
    assert {out[f"{x}"].root_ids[0] for x in ("F-L00040-01", "T-L00041-01", "unmarked-L00042-01")} == {"unmarked-L00042-r01"}
    assert out["N-L00043-01"].root_ids == ["N-L00043-r01"]        # another dialect keeps its own record


def test_step13_without_an_unmarked_entry_the_record_goes_to_the_first_file_in_source_order():
    out, _ = run([rec("L00041-01", "pafrah", ["使"], "direct", "frah", label="T"),
                  rec("L00040-01", "mifrah", ["做"], "direct", "frah", label="F")])
    assert sorted(s for s, r in out.items() if r.form == "frah") == ["F-L00040-r01"]
    assert out["T-L00041-01"].root_ids == ["F-L00040-r01"]


def test_step13_file_dialects_are_the_builds():
    import build_amis_chinese_xml as B
    assert D.FILE_DIALECT == B.FILE_DIALECT and set(D.FILE_ORDER) == set(B.LABELS)


def test_a_phrase_of_several_words_is_never_a_root():
    # 2026-12-12: "multiword phrases shouldn't be roots"
    out, report = run([rec("L00080-01", "ao ao", ["喂喂"]), rec("L00081-01", "paao ao", ["呼喚"], "direct", "ao ao")])
    assert out["unmarked-L00081-01"].root_ids == [] and out["unmarked-L00080-01"].root_ids == []
    assert not [s for s, r in out.items() if r.form == "ao ao" and s.split("-")[-1].startswith("r")]
    assert any(r["action"].startswith("the book names a phrase") for r in report)


def test_final_question_mark_goes_only_from_a_head_word_of_several_words():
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
    assert len(gone) == 102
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


def test_no_two_definition_less_records_of_one_spelling_in_one_dialect():
    # the F, T and unmarked records (one dialect, Xiuguluan) are in one file, so this also checks that file
    seen = {}
    for _, root, s in entries():
        if s.find("TRANSL") is None:
            key = (root.get("dialect"), s.find("FORM").text)
            assert key not in seen, (key, seen.get(key), s.get("id"))
            seen[key] = s.get("id")


def test_published_files_one_pair_per_dialect_and_subdialect_per_record():
    # maintainer, 2026-12-15: "A. Rebuild Poinsot one file per dialect"; {F} "A. 鳳林", {T} 富田,
    # "B. No subdialect on unmarked entries" (POL-067)
    names = sorted(str(p.relative_to(XML_DIR)) for p in XML_DIR.rglob("*.xml"))
    assert names == ["Amis/poinsot_chinese_Coastal_headwords.xml",
                     "Amis/poinsot_chinese_N_examples.xml", "Amis/poinsot_chinese_N_headwords.xml",
                     "Amis/poinsot_chinese_S_examples.xml", "Amis/poinsot_chinese_S_headwords.xml",
                     "Amis/poinsot_chinese_Xiuguluan_examples.xml", "Amis/poinsot_chinese_Xiuguluan_headwords.xml",
                     "Sakizaya/poinsot_chinese_Z_examples.xml", "Sakizaya/poinsot_chinese_Z_headwords.xml"]
    # an {F} S may also hold the identical {T} record (card p-dups, "A. One S, both marks"): 鳳林,富田
    want = {"F": {"鳳林", "鳳林,富田"}, "T": {"富田"}}
    labels = set()
    for path in sorted(XML_DIR.rglob("*.xml")):
        root = etree.parse(str(path)).getroot()
        for s in root.iter("S"):
            label = s.get("id").split("-", 1)[0]
            labels.add((path.name, label))
            values = {el.get("subdialect") for el in s if el.tag in ("FORM", "TRANSL")}
            assert len(values) == 1 and values <= want.get(label, {None}), (s.get("id"), values)
    assert {l for n, l in labels if n.startswith("poinsot_chinese_Xiuguluan_")} == {"F", "T", "unmarked"}
    assert not {l for n, l in labels if not n.startswith("poinsot_chinese_Xiuguluan_")} & {"F", "T", "unmarked"}


def test_ruled_record_fixes():
    by_id = {s.get("id"): s for _, _, s in entries()}
    form = lambda s: s.find("FORM").text
    alts = lambda s: [f.text for f in s.findall("FORM") if f.get("kindOf") == "original" and f.get("ver") == "alt"]
    # a word cut where letters printed in parentheses were removed: both readings, one entry
    assert (form(by_id["unmarked-L02656-01"]), alts(by_id["unmarked-L02656-01"])) == ("datdat", ["datadat"])
    # an untranslated example cut at its comma is one example record, not head words
    heads = {form(s) for s in by_id.values()}
    assert not heads & {"makirec kona wawa", "caay kalahad", "o maan ko tapag iso", "moraraw kako", "mawili to ko cidal"}
    # the four derived words are no longer alternate spellings of their roots
    assert alts(by_id["unmarked-L11592-02"]) == [] and alts(by_id["unmarked-L05996-01"]) == []
    # na is published with its own definition; samtek mitgil keeps only its own
    zho = lambda s: [t.text for t in s.findall("TRANSL")]
    assert zho(by_id["N-L10795-01"]) == ["慧心的，持重的人"]
    assert form(by_id["N-L10795-03"]) == "na" and len(zho(by_id["N-L10795-03"])) == 3


# ---- one S for a record printed under several marks (maintainer, 2026-12-15, card p-dups: "A. One S, both marks";
# "The first id is kept; the others are listed as joined in the build report.")

import build_amis_chinese_xml as B  # noqa: E402


def brec(label, sid, form, zho, kind="headwords", notes=("printed p.001 l.01",), roots=(), root_ids=(), origin="head"):
    return B.Record(label, kind, f"{label}-{sid}", form, list(notes), [(z, []) for z in zho], origin=origin,
                    roots=list(roots), root_ids=list(root_ids))


def test_join_keeps_the_first_id_in_the_order_f_t_unmarked_and_lists_both_marks():
    recs = [brec("T", "L04075-02", "fohkad", ["舞衣，節日盛衣"]), brec("F", "L04075-01", "fohkad", ["舞衣，節日盛衣"]),
            brec("unmarked", "L13736-e01", "marorih kona wawa", ["小孩"], "examples"),
            brec("T", "L13736-e01", "marorih kona wawa", ["小孩"], "examples"),
            brec("F", "L13736-e01", "marorih kona wawa", ["小孩"], "examples"),
            brec("unmarked", "L00500-e01", "o wawa", ["孩子"], "examples"), brec("T", "L00500-e01", "o wawa", ["孩子"], "examples")]
    out, rows = B.join_marked_copies(recs)
    by_id = {r.sid: r for r in out}
    assert sorted(by_id) == ["F-L04075-01", "F-L13736-e01", "T-L00500-e01"]
    assert [B.subdialect_of(by_id[i]) for i in sorted(by_id)] == ["鳳林,富田", "鳳林,富田", "富田"]
    assert {(r["id"], r["detail"]) for r in rows} == {("T-L04075-02", "F-L04075-01"), ("T-L13736-e01", "F-L13736-e01"),
                                                      ("unmarked-L13736-e01", "F-L13736-e01"), ("unmarked-L00500-e01", "T-L00500-e01")}
    xml = B.s_element(by_id["F-L04075-01"])
    assert [el.text for el in xml] == ["fohkad", "舞衣，節日盛衣"]


def test_join_needs_everything_but_the_mark_to_be_the_same():
    recs = [brec("F", "L00001-01", "aaa", ["一"]), brec("T", "L00001-02", "aaa", ["二"]),          # translation differs
            brec("F", "L00002-01", "bbb", ["一"]), brec("T", "L00002-02", "bbb", ["一"], notes=("printed p.002 l.01",)),
            brec("F", "L00003-01", "ccc", ["一"], roots=["cc"], root_ids=["F-L00003-r01"]),
            brec("T", "L00003-02", "ccc", ["一"]),                                                   # one has a root
            brec("F", "L00004-01", "ddd", ["一"]), brec("F", "L00004-02", "ddd", ["一"]),          # one mark: not joined
            brec("F", "L00005-r01", "eee", []), brec("T", "L00005-r01", "eee", [], origin="root"),  # placeholders
            brec("N", "L00006-01", "fff", ["一"]), brec("Z", "L00006-01", "fff", ["一"])]           # other dialects
    recs[8].origin = "root"
    out, rows = B.join_marked_copies(recs)
    assert len(out) == len(recs) and not [r for r in rows if r["action"].startswith("joined")]
    # two identical records under one mark are left as they are, and named in the report
    assert [(r["action"], r["id"]) for r in rows] == [("not joined: identical records under one mark", "F-L00004-02")]


def test_join_points_every_root_id_at_the_kept_id():
    recs = [brec("F", "L06720-01", "karayan", ["天"]), brec("T", "L06720-02", "karayan", ["天"]),
            brec("T", "L06721-01", "mikarayan", ["上天"], roots=["karayan"], root_ids=["T-L06720-02"]),
            brec("unmarked", "L06722-01", "sakarayan", ["天的"], roots=["karayan", "x"], root_ids=["T-L06720-02", "unmarked-L00001-01"])]
    out, rows = B.join_marked_copies(recs)
    by_id = {r.sid: r for r in out}
    assert "T-L06720-02" not in by_id
    assert by_id["T-L06721-01"].root_ids == ["F-L06720-01"]
    assert by_id["unmarked-L06722-01"].root_ids == ["F-L06720-01", "unmarked-L00001-01"]


def test_published_xiuguluan_pair_has_no_two_s_identical_but_for_the_mark():
    def sig(s):
        children = tuple((el.tag, tuple(sorted((k, v) for k, v in el.attrib.items() if k != "subdialect")), el.text)
                         for el in s)
        return tuple(sorted((k, v) for k, v in s.attrib.items() if k != "id")), children
    for kind in ("headwords", "examples"):
        seen = {}
        for s in etree.parse(str(XML_DIR / "Amis" / f"poinsot_chinese_Xiuguluan_{kind}.xml")).iter("S"):
            key = sig(s)
            assert key not in seen or s.get("id").endswith("-r01"), (seen.get(key), s.get("id"))
            seen[key] = s.get("id")


def test_published_joined_records():
    heads = {s.get("id"): s for s in etree.parse(str(XML_DIR / "Amis" / "poinsot_chinese_Xiuguluan_headwords.xml")).iter("S")}
    examples = {s.get("id"): s for s in etree.parse(str(XML_DIR / "Amis" / "poinsot_chinese_Xiuguluan_examples.xml")).iter("S")}
    assert "T-L04075-02" not in heads
    assert {el.get("subdialect") for el in heads["F-L04075-01"] if el.tag in ("FORM", "TRANSL")} == {"鳳林,富田"}
    assert "T-L13736-e01" not in examples and "unmarked-L13736-e01" not in examples
    assert {el.get("subdialect") for el in examples["F-L13736-e01"] if el.tag in ("FORM", "TRANSL")} == {"鳳林,富田"}
    # a placeholder keeps the subdialect it has (card p-ph, "B. As built")
    assert {el.get("subdialect") for el in heads["F-L11040-r01"] if el.tag == "FORM"} == {"鳳林"}
