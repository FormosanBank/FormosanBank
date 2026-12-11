"""The dictionary-format step: record fixes, one-word records, merges, roots."""
from __future__ import annotations

import csv
import importlib
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "CodeAndDocs"))
step = importlib.import_module("dictionary_format")

HEAD = '<TEXT id="{id}" xml:lang="ami" citation="x" BibTeX_citation="x" copyright="x">{body}</TEXT>'
TABLE_HEADS = {
    "record_fixes.tsv": ["id", "action", "expects", "value", "note", "basis"],
    "one_word_records.tsv": ["id", "action", "form", "translation", "headword_id", "basis"],
    "glottal_merges.tsv": ["keep_id", "keep_form", "merged_id", "merged_form", "basis"],
    "stem_links.tsv": ["stem", "headword_id", "headword_form", "headword_translations", "basis"],
}


def entry(sid, form, senses=(), stem=None):
    note = f' notes="Stem: {stem}"' if stem else ""
    body = "".join(f'<TRANSL xml:lang="zho"{" ver=" + chr(34) + "alt" + chr(34) if i else ""}>{t}</TRANSL>' for i, t in enumerate(senses))
    return f'<S id="{sid}"><FORM kindOf="original"{note}>{form}</FORM>{body}</S>'


def run(tmp_path, monkeypatch, headwords, examples="", **tables):
    tdir = tmp_path / "dictionary_format"
    tdir.mkdir()
    for name, head in TABLE_HEADS.items():
        with (tdir / name).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
            writer.writerow(head)
            writer.writerows(tables.get(name.split(".")[0], []))
    monkeypatch.setattr(step, "TABLES", tdir)
    hpath, epath = tmp_path / "h.xml", tmp_path / "e.xml"
    hpath.write_text(HEAD.format(id="h", body=headwords), encoding="utf-8")
    epath.write_text(HEAD.format(id="e", body=examples), encoding="utf-8")
    build = step.Build(hpath, epath)
    build.record_fixes(); build.one_word_records(); build.glottal_merges(); build.roots()
    build.finish(tmp_path / "report.csv")
    h = {s.get("id"): s for s in ET.parse(hpath).getroot().iter("S")}
    e = {s.get("id"): s for s in ET.parse(epath).getroot().iter("S")}
    return h, e, ET.parse(hpath).getroot()


def roots(s):
    return s.get("original_root"), s.get("root_id")


def test_stem_becomes_the_root_and_only_a_named_headword_is_its_own_root(tmp_path, monkeypatch):
    h, _e, text = run(tmp_path, monkeypatch,
                      entry("H1", "aca", ["價錢。"]) + entry("H2", "miaca", ["買。"], stem="aca") + entry("H3", "lotok", ["山。"]))
    assert text.get("dictionary") == "yes"
    assert roots(h["H2"]) == ("aca", "H1")
    assert h["H2"].find("FORM").get("notes") is None          # the stem leaves the note
    assert roots(h["H1"]) == ("aca", "H1")                    # the root of another entry
    assert roots(h["H3"]) == (None, None)                     # the root of nothing


def test_a_stem_with_no_entry_gets_one_record_with_no_translation(tmp_path, monkeypatch):
    h, _e, _t = run(tmp_path, monkeypatch, entry("H1", "mikowa", ["做。"], stem="kowa") + entry("H2", "pakowa", ["使做。"], stem="kowa"))
    rid = step.root_record_id("kowa")
    assert roots(h["H1"]) == roots(h["H2"]) == ("kowa", rid)
    assert h[rid].find("FORM").text == "kowa" and h[rid].find("TRANSL") is None
    assert roots(h[rid]) == ("kowa", rid)


def test_capitals_count_and_a_glottal_difference_links_only_through_the_table(tmp_path, monkeypatch):
    heads = (entry("H1", "Cawi'", ["部落名稱。"]) + entry("H2", "cawi'en", ["分手吧。"], stem="cawi'")
             + entry("H3", "asip", ["念誦。"]) + entry("H4", "sapi'asip", ["朗讀的用具。"], stem="'asip")
             + entry("H5", "'eca", ["不。"]) + entry("H6", "saka^eca", ["之所以不會。"], stem="^eca"))
    h, _e, _t = run(tmp_path, monkeypatch, heads, stem_links=[["'asip", "H3", "asip", "念誦。", "test"]])
    assert roots(h["H2"]) == ("cawi'", step.root_record_id("cawi'"))       # not the place name Cawi'
    assert roots(h["H1"]) == (None, None)
    assert roots(h["H4"]) == ("'asip", "H3")                               # an approved link
    assert roots(h["H6"]) == ("^eca", step.root_record_id("^eca"))         # not linked: its own record


def test_a_stem_spelled_like_two_headwords_gives_no_root_and_keeps_the_note(tmp_path, monkeypatch):
    heads = entry("H1", "'afo", ["灰。"]) + entry("H1-2", "'afo", ["抱。"]) + entry("H2", "'a'afoen", ["要抱的。"], stem="'afo")
    h, _e, _t = run(tmp_path, monkeypatch, heads)
    assert roots(h["H2"]) == (None, None)
    assert h["H2"].find("FORM").get("notes") == "Stem: 'afo"
    assert roots(h["H1"]) == roots(h["H1-2"]) == (None, None)


def test_a_merge_keeps_one_entry_with_both_spellings_and_no_repeated_translation(tmp_path, monkeypatch):
    heads = entry("H1", "kaeped", ["柔軟。", "溫柔。"]) + entry("H2", "ka'eped", ["溫柔。", "輕柔。"]) + entry("H3", "mika'eped", ["使柔軟。"], stem="ka'eped")
    h, _e, _t = run(tmp_path, monkeypatch, heads, glottal_merges=[["H1", "kaeped", "H2", "ka'eped", "test"]])
    assert "H2" not in h
    assert [f.text for f in h["H1"].findall("FORM")] == ["kaeped", "ka'eped"]
    assert h["H1"].findall("FORM")[1].get("ver") == "alt"
    assert [t.text for t in h["H1"].findall("TRANSL")] == ["柔軟。", "溫柔。", "輕柔。"]
    assert roots(h["H3"]) == ("ka'eped", "H1")                 # a stem naming the merged spelling finds the entry


def test_one_word_records_leave_the_sentence_file(tmp_path, monkeypatch):
    examples = (entry("S1", "nikapot", ["加入組織"]) + entry("S2", "tefi'", ["肩豆。"]) + entry("S3", "fawahan", ["門口。"])
                + entry("S4", "nikiw", ["不宜用於植物。"]) + entry("S5", "Maan ko demak?", ["怎麼了？"]))
    heads = entry("H1", "tefi'", ["扁豆。"]) + entry("H2", "fawahan", ["門，門戶。"])
    h, e, _t = run(tmp_path, monkeypatch, heads, examples, one_word_records=[
        ["S1", "new_entry", "nikapot", "加入組織", "", "t"], ["S2", "remove", "tefi'", "肩豆。", "H1", "t"],
        ["S3", "add_translation", "fawahan", "門口。", "H2", "t"], ["S4", "leave", "nikiw", "不宜用於植物。", "", "t"]])
    assert sorted(e) == ["S4", "S5"]
    assert h["S1"].find("FORM").text == "nikapot" and roots(h["S1"]) == (None, None)
    assert [t.text for t in h["H2"].findall("TRANSL")] == ["門，門戶。", "門口。"]
    assert [t.text for t in h["H1"].findall("TRANSL")] == ["扁豆。"]


def test_record_fixes_are_content_gated(tmp_path, monkeypatch):
    heads = entry("H1", "kona caay", ["就不會 (短語)。"]) + entry("H2", "ripon", ["日本。同Dipon。"]) + entry("H3", "in", ["（中加綴）。"])
    fixes = [["H1", "label_to_note", "就不會 (短語)。", "就不會。", "短語", "t"],
             ["H2", "reference_to_form_note", "日本。同Dipon。", "日本。", "同Dipon。", "t"],
             ["H3", "remove_affix", "in", "", "", "t"]]
    h, _e, _t = run(tmp_path, monkeypatch, heads, record_fixes=fixes)
    assert h["H1"].find("TRANSL").text == "就不會。" and h["H1"].find("TRANSL").get("notes") == "短語"
    assert h["H2"].find("TRANSL").text == "日本。" and h["H2"].find("FORM").get("notes") == "同Dipon。"
    assert "H3" not in h
    with pytest.raises(SystemExit):
        run(tmp_path / "again" if (tmp_path / "again").mkdir() is None else tmp_path, monkeypatch, heads,
            record_fixes=[["H1", "label_to_note", "something else", "x", "短語", "t"]])


def test_a_curly_quote_in_a_stem_is_the_glottal_letter_and_one_root_record_serves_both(tmp_path, monkeypatch):
    heads = entry("H1", "mi'ilo", ["吃。"], stem="\u2018ilo") + entry("H2", "pa'ilo", ["使吃。"], stem="'ilo")
    h, _e, _t = run(tmp_path, monkeypatch, heads)
    rid = step.root_record_id("'ilo")
    assert roots(h["H1"]) == roots(h["H2"]) == ("'ilo", rid)
    assert [i for i in h if i.startswith("HR")] == [rid]


def test_two_definition_less_records_spelled_alike_stop_the_build(tmp_path, monkeypatch):
    with pytest.raises(SystemExit):
        run(tmp_path, monkeypatch, entry("H1", "meacek") + entry("H2", "meacek"))
