"""The dictionary-format step: how a source root is read and matched to an entry."""
import csv

import dictionary_format as df


def test_source_roots_drop_a_final_number_and_split_lists():
    assert df.source_roots("utuz2") == ["utuz"]
    assert df.source_roots("kan, inom") == ["kan", "inom"]
    assert df.source_roots("ʼafo") == ["'afo"]
    assert df.source_roots("") == []


def test_a_bracketed_root_is_two_roots():
    assert df.source_roots("sbu(sbuq)") == ["sbu", "sbuq"]


def test_capitals_and_segmentation_marks_are_ignored_when_matching():
    assert df.match_key("Tiwa", "Amis") == df.match_key("tiwa", "Amis")
    assert df.match_key("-an", "Bunun") == df.match_key("an", "Bunun")
    assert df.match_key("<in>", "Thao") == "in"


def test_phonemic_capitals_are_never_folded():
    assert df.match_key("taoS", "Saisiyat") != df.match_key("taos", "Saisiyat")
    assert df.match_key("Raya", "Kavalan") != df.match_key("raya", "Kavalan")
    assert df.match_key("Baki", "Saisiyat") == df.match_key("baki", "Saisiyat")


def test_glottal_letters_are_never_folded_when_matching_a_root():
    assert df.match_key("'afo", "Amis") != df.match_key("afo", "Amis")
    assert df.match_key("'afo^", "Amis") != df.match_key("'afo", "Amis")
    assert not hasattr(df, "glottal_key")


def test_two_focus_labels_keep_the_source_order():
    assert df.focus_label({"focus": ["使役", "受事"]}) == "使役.受事"
    assert df.focus_label({"focus": []}) == ""


def test_every_table_row_names_an_id_and_the_text_it_expects():
    for name, columns in (("affix_removals.tsv", ("id", "form", "basis")),
                          ("glottal_merges.tsv", ("ids", "forms")),
                          ("same_spelled_merges.tsv", ("ids", "form")),
                          ("affixes_kept_as_roots.tsv", ("id", "form", "named_as_root", "ruling")),
                          ("glottal_root_links.tsv", ("root", "entry_id", "entry_form", "entry_translation", "ruling")),
                          ("root_overrides.tsv", ("form", "root")),
                          ("root_removals.tsv", ("language", "form", "root", "ruling")),
                          ("glottal_root_only_links.tsv", ("language", "root", "kept_root", "ruling"))):
        with (df.TABLES / name).open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle, delimiter="\t"))
        assert rows, name
        assert all(row[c].strip() for row in rows for c in columns), name


def test_an_entry_split_by_focus_label_keeps_every_definition():
    import xml.etree.ElementTree as ET
    job = df.Language.__new__(df.Language)
    job.language, job.report, job.counts = "Atayal", [], __import__("collections").Counter()
    job.root = ET.fromstring(
        '<TEXT><S id="Atayal_dx"><FORM kindOf="original">ssuling</FORM>'
        '<TRANSL _focus="工具">a</TRANSL><TRANSL ver="alt" _focus="受惠">b</TRANSL>'
        '<TRANSL ver="alt" _focus="">c</TRANSL></S></TEXT>')
    job.voice()
    got = [(s.get("id"), s.find("FORM").get("voice"), [(t.text, t.get("ver")) for t in s.findall("TRANSL")])
           for s in job.root.findall("S")]
    assert got == [("Atayal_dx", "工具", [("a", None)]), ("Atayal_dx-f2", "受惠", [("b", None)]),
                   ("Atayal_dx-f3", None, [("c", None)])]


def test_a_space_before_an_edge_hyphen_is_dropped_as_on_a_form():
    assert df.source_roots("pepe -") == ["pepe-"]
    assert df.source_roots("- an") == ["-an"]


def test_record_edit_rows_name_an_id_a_form_and_a_ruling():
    with (df.TABLES / "record_edits.tsv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    assert rows
    assert {row["file"] for row in rows} <= {"dictionary", "sentences"}
    assert all(row[c].strip() for row in rows for c in ("language", "id", "action", "form", "ruling"))
    seen = [(row["file"], row["id"], row["action"], row["expect"]) for row in rows]
    assert len(seen) == len(set(seen))


def test_the_first_translation_of_a_language_is_never_an_alternate():
    import xml.etree.ElementTree as ET
    s = ET.fromstring('<S><TRANSL xml:lang="zho" ver="alt">a</TRANSL><TRANSL xml:lang="zho" ver="alt">b</TRANSL>'
                      '<TRANSL xml:lang="eng" ver="alt">c</TRANSL></S>')
    df.Language.first_is_main(s)
    assert [t.get("ver") for t in s.findall("TRANSL")] == [None, "alt", None]


def test_a_note_is_added_once():
    import xml.etree.ElementTree as ET
    form = ET.fromstring('<FORM kindOf="original" notes="音譯">x</FORM>')
    df.Language.add_note(form, "音譯")
    df.Language.add_note(form, "借詞")
    assert form.get("notes") == "音譯 | 借詞"



def test_an_entry_is_its_own_root_only_when_another_entry_names_it():
    import collections
    import xml.etree.ElementTree as ET
    job = df.Language.__new__(df.Language)
    job.counts = collections.Counter()
    job.root = ET.fromstring(
        '<TEXT>'
        '<S id="a" original_root="kan" root_id="a"><FORM kindOf="original">kan</FORM><TRANSL>eat</TRANSL></S>'
        '<S id="b" original_root="kan" root_id="a"><FORM kindOf="original">makan</FORM><TRANSL>eats</TRANSL></S>'
        '<S id="c" original_root="lima" root_id="c"><FORM kindOf="original">lima</FORM><TRANSL>five</TRANSL></S>'
        '<S id="d" original_root="tu-" root_id="d"><FORM kindOf="original">tu-</FORM></S>'
        '</TEXT>')
    job.own_roots()
    got = {s.get("id"): (s.get("original_root"), s.get("root_id")) for s in job.root.findall("S")}
    assert got["a"] == ("kan", "a")          # named by b: its own root
    assert got["b"] == ("kan", "a")
    assert got["c"] == (None, None)          # the root of nothing: no root attributes
    assert got["d"] == ("tu-", "d")          # a record with no translation keeps its own root


def test_each_moved_recording_names_its_entry_the_text_it_expects_and_a_removed_sentence():
    with (df.TABLES / "recordings_moved_to_entries.tsv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    with (df.TABLES / "record_edits.tsv").open(encoding="utf-8", newline="") as handle:
        removed = {(r["language"], r["id"]) for r in csv.DictReader(handle, delimiter="\t")
                   if r["file"] == "sentences" and r["action"] == "remove_record"}
    assert len(rows) == 6
    assert all(row[c].strip() for row in rows for c in ("language", "entry_id", "entry_form", "entry_translation", "file", "url", "ruling"))
    assert all((row["language"], row["from_sentence_id"]) in removed for row in rows)
    assert len({row["file"] for row in rows}) == len(rows)


def test_a_multi_word_phrase_is_never_a_root():
    import collections
    import xml.etree.ElementTree as ET
    assert df.is_phrase("naqah sediq") and not df.is_phrase("qhya'") and not df.is_phrase(" kan ")
    job = df.Language.__new__(df.Language)
    job.counts = collections.Counter()
    job.root = ET.fromstring(
        '<TEXT>'
        '<S id="p" original_root="Ruru Tanah Ngucun" root_id="p"><FORM kindOf="original">Ruru Tanah Ngucun</FORM>'
        '<TRANSL>place</TRANSL></S>'
        '<S id="r" original_root="Ruru Tanah Ngucun" root_id="p"><FORM kindOf="original">rusuq</FORM><TRANSL>bottle</TRANSL></S>'
        '</TEXT>')
    # even when another entry names it, a multi-word entry is not its own root
    job.own_roots()
    assert job.root.find("S[@id='p']").get("root_id") is None
