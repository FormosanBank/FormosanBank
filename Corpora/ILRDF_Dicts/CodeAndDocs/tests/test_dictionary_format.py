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


def test_glottal_letters_only_fold_in_the_last_resort_key():
    assert df.match_key("'afo", "Amis") != df.match_key("afo", "Amis")
    assert df.glottal_key("'afo^", "Amis") == df.glottal_key("afo", "Amis")


def test_two_focus_labels_keep_the_source_order():
    assert df.focus_label({"focus": ["使役", "受事"]}) == "使役.受事"
    assert df.focus_label({"focus": []}) == ""


def test_every_table_row_names_an_id_and_the_text_it_expects():
    for name, columns in (("affix_removals.tsv", ("id", "form", "basis")),
                          ("glottal_merges.tsv", ("ids", "forms")),
                          ("same_spelled_merges.tsv", ("ids", "form")),
                          ("root_overrides.tsv", ("form", "root"))):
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
