"""The headword file is in the dictionary format and the record decisions are applied (reads the built XML)."""
import csv
from pathlib import Path
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parents[1]
XML = BASE.parent / "XML" / "Amis"
LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def load(name):
    root = ET.parse(XML / name).getroot()
    return root, {s.get("id"): s for s in root.findall("S")}


HEAD_ROOT, HEAD = load("Amis_headwords.xml")
SENT_ROOT, SENT = load("Amis.xml")
ROWS = list(csv.DictReader((BASE / "dictionary_format.tsv").open(encoding="utf-8", newline=""), delimiter="\t"))


def transl(s, lang):
    return [t.text for t in s.findall("TRANSL") if t.get(LANG) == lang]


def test_only_the_headword_file_is_a_dictionary_and_no_entry_has_a_root():
    assert HEAD_ROOT.get("dictionary") == "yes" and SENT_ROOT.get("dictionary") is None
    for s in list(HEAD.values()) + list(SENT.values()):
        assert not {"original_root", "standard_root", "root_id", "bound"} & set(s.attrib)


def test_moved_records_keep_their_ids():
    assert "H0413" in SENT and "H0413" not in HEAD
    moved = [r["id"] for r in ROWS if r["action"] == "sentence_to_entry"]
    assert len(moved) == 17 and all(i in HEAD and i not in SENT for i in moved)
    for row in ROWS:
        if row["action"] in ("remove_sentence", "remove_affix", "remove_entry"):
            assert row["id"] not in HEAD and row["id"] not in SENT


def test_wrong_column_rows_are_put_right():
    assert transl(HEAD["H2828"], "eng") == ["to stoop and crawl through"]
    assert SENT["S3744"].findtext('FORM[@kindOf="original"]').startswith("Pamomok han nira")
    assert transl(SENT["S3744"], "eng") == ["He put his head between his knees."]
    assert len(transl(HEAD["H0120"], "eng")) == 2 and transl(HEAD["H0120"], "zho") == []
    assert transl(HEAD["H2497"], "eng") == ["my * mine * I"] and transl(HEAD["H2497"], "zho") == ["我的"]


def test_no_placeholder_is_left_in_a_translation():
    for s in HEAD.values():
        for t in s.findall("TRANSL"):
            text = t.text or ""
            assert "No English" not in text and "無中文解釋" not in text and text != "N/A"
    assert sum(1 for s in HEAD.values() if not s.findall("TRANSL")) == 20
    moved = [(r["id"], r["expects"]) for r in ROWS if r["action"] == "move_to_note"]
    assert len(moved) == 125
    for sid, text in moved:
        assert sid not in HEAD or text not in [t.text for t in HEAD[sid].findall("TRANSL")]


def test_references_are_in_the_form_notes_and_alternates_are_renumbered():
    notes = HEAD["H0583"].find('FORM[@kindOf="original"]').get("notes")
    assert transl(HEAD["H0583"], "eng") == ["they"] and "See Appendix 1 - Pronouns" in notes
    for row in ROWS:
        s = HEAD.get(row["id"])
        if s is None or row["action"] not in ("remove_translation", "move_to_note"):
            continue
        for lang in ("eng", "zho"):
            vers = [t.get("ver") for t in s.findall("TRANSL") if t.get(LANG) == lang]
            assert vers == [None] + ["alt"] * (len(vers) - 1) or vers == []


def test_stem_statements_are_notes_and_ko_has_no_entry():
    assert "H1995" not in HEAD and "H1995" not in SENT
    assert transl(HEAD["H1332"], "eng")[1] == "a verbal quotation mark"
    for sid, kept in (("H2203", []), ("H2245", []), ("H2251", []), ("H1893", ["to beg for a living"]), ("H3411", ["an apron"])):
        assert transl(HEAD[sid], "eng") == kept
    assert HEAD["H3411"].find('FORM[@kindOf="original"]').get("notes") == "See also: pa'ayaw, ta'ayawan | From 'ayaw | 從字根'ayaw 衍生而來"
    assert transl(SENT["S3744"], "eng") == ["He put his head between his knees."]
