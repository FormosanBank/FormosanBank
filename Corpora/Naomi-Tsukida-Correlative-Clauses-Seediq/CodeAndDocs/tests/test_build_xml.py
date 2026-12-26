from __future__ import annotations

import csv
import os
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pytest


CODE = Path(__file__).resolve().parents[1]
ROOT = CODE.parent
sys.path.insert(0, str(CODE))

import build_xml  # noqa: E402


REVIEWER_FLAGGED_IDS = {
    "tsukida2014_seediq_S005",
    "tsukida2014_seediq_S006",
    "tsukida2014_seediq_S008",
    "tsukida2014_seediq_S009",
    "tsukida2014_seediq_S011",
    "tsukida2014_seediq_S018",
    "tsukida2014_seediq_S019",
    "tsukida2014_seediq_S020",
    "tsukida2014_seediq_S021",
    "tsukida2014_seediq_S024",
    "tsukida2014_seediq_S026",
    "tsukida2014_seediq_S029",
}


def corpus_model():
    rows = build_xml.read_tsv()
    build_xml.validate_rows(rows)
    records = build_xml.included_records(rows)
    tree = build_xml.build_tree(records)
    return rows, records, tree


def test_development_output_path_is_canonical_xml():
    assert build_xml.XML_PATH == (
        ROOT / "XML/Seediq/tsukida_2014_correlative_clauses_in_seediq.xml"
    )
    assert not (ROOT / "Final_XML").exists()


def test_source_inventory_is_complete():
    rows, records, _ = corpus_model()
    assert len(rows) == len({row["id"] for row in rows}) == 39
    assert Counter(row["included"] for row in rows) == {"yes": 26, "no": 13}
    assert len(records) == 28
    assert set(range(74, 84)) == {int(row["pdf_page"].split("-")[0]) for row in rows}
    assert {page for page, _, _, _ in build_xml.PAGE_ROWS} == set(range(74, 85))


def test_comparison_examples_11_and_20_are_separate_source_units():
    rows, _, _ = corpus_model()
    by_id = {row["id"]: row for row in rows}
    assert by_id["excluded_003a"]["example_label"] == "11a"
    assert by_id["excluded_003b"]["example_label"] == "11b"
    assert by_id["excluded_003a"]["original"].endswith("nyuntulu-rlu].")
    assert "pantu-rnu]" in by_id["excluded_003b"]["original"]
    assert by_id["excluded_005a"]["example_label"] == "20a"
    assert by_id["excluded_005b"]["example_label"] == "20b"


def test_every_included_sentence_has_source_aligned_words():
    _, records, tree = corpus_model()
    no_words = {
        sentence.get("id")
        for sentence in tree.getroot().findall("S")
        if not sentence.findall("W")
    }
    assert no_words == set()
    assert len(tree.getroot().findall(".//W")) == 201
    assert len(tree.getroot().findall(".//M")) == 268
    # Sentences with no split word keep one M per word (maintainer: "Give them
    # single Ms, like the five corpora").
    assert all(w.findall("M") for w in tree.getroot().iter("W"))
    s002 = tree.getroot().find("S[@id='tsukida2014_seediq_S002']")
    assert [w.findtext("M/FORM") for w in s002.findall("W")] == ["deha", "huliŋ", "kumu", "gaga"]
    for record in records:
        words, note = build_xml.word_alignment(record)
        assert len(words) == len(record["gloss"].split())
        assert "source word/gloss alignment retained" in note
    by_id = {
        sentence.get("id"): sentence for sentence in tree.getroot().findall("S")
    }
    assert all(by_id[sentence_id].findall("W") for sentence_id in REVIEWER_FLAGGED_IDS)


def test_reviewed_infixes_have_reconstructable_morphemes():
    _, _, tree = corpus_model()
    root = tree.getroot()
    word = root.find("S[@id='tsukida2014_seediq_S006']/W[@id='tsukida2014_seediq_S006W3']")
    assert word is not None
    assert [form.text for form in word.findall("M/FORM[@kindOf='original']")] == [
        "b-arig",
        "-en-",
        "=na",
    ]
    # the build writes only the source gloss; the standard gloss comes from the shared gloss tool
    assert [translation.text for translation in word.findall("TRANSL")] == ["CV.PRF-buy=3SG.GEN"]
    assert [item.get("kindOf") for item in word.findall("TRANSL")] == [None]
    assert all(gloss.get("ver") is None for gloss in word.findall("TRANSL"))
    assert word.findtext("FORM[@kindOf='original']") == "b<en>arig=na"  # POL-014
    double_infix = root.find(
        "S[@id='tsukida2014_seediq_S020']/W[@id='tsukida2014_seediq_S020W1']"
    )
    assert double_infix is not None
    assert double_infix.findtext("FORM[@kindOf='original']") == "S<em><en>teruŋ=ku"
    assert [form.text for form in double_infix.findall("M/FORM[@kindOf='original']")] == [
        "S-teruŋ",
        "-em-",
        "-en-",
        "=ku",
    ]


def test_gloss_sign_corrections_bracket_the_infix_label_in_the_word_gloss():
    corrections = build_xml.read_gloss_sign_corrections()
    assert len(corrections) == 9
    assert corrections["tsukida2014_seediq_S009W2"] == ("AV-talk", "<AV>talk")
    assert corrections["tsukida2014_seediq_S020W1"] == ("AV-PRF-meet=1SG.NOM", "<AV><PRF>meet=1SG.NOM")
    _, _, tree = corpus_model()
    for word_id, (_, published) in corrections.items():
        word = tree.getroot().find(f".//W[@id='{word_id}']")
        assert [t.text for t in word.findall("TRANSL")] == [published]
    word = tree.getroot().find(".//W[@id='tsukida2014_seediq_S009W2']")
    assert [m.findtext("TRANSL") for m in word.findall("M")] == ["talk", "AV"]


def test_gloss_sign_correction_stops_when_the_printed_gloss_differs_or_the_word_is_missing(monkeypatch):
    records = build_xml.included_records(build_xml.read_tsv())
    monkeypatch.setattr(build_xml, "read_gloss_sign_corrections",
                        lambda: {"tsukida2014_seediq_S009W2": ("AV-speak", "<AV>speak")})
    with pytest.raises(ValueError, match="expected the gloss 'AV-speak', found 'AV-talk'"):
        build_xml.build_tree(records)
    monkeypatch.setattr(build_xml, "read_gloss_sign_corrections",
                        lambda: {"tsukida2014_seediq_S009W99": ("AV-talk", "<AV>talk")})
    with pytest.raises(ValueError, match="not in the corpus"):
        build_xml.build_tree(build_xml.included_records(build_xml.read_tsv()))


def test_build_writes_no_standard_gloss():
    # Standard glosses, including the infix brackets (LGR Rule 9) of the 11 infixed words, are written by
    # QC/glossing/apply_gloss_standard.py (INFIX-GLOSS-BRACKETS in the corpus's rules file), not by the build
    # (maintainer 2026-11-17: "All this should go into our pending PR").
    _, _, tree = corpus_model()
    root = tree.getroot()
    assert root.findall(".//TRANSL[@kindOf='standard']") == []
    assert root.findall(".//TRANSL[@kindOf='original']") == []


def test_published_infix_glosses_come_out_bracketed():
    published = ET.parse(
        Path(__file__).resolve().parents[2] / "XML" / "Seediq" / "tsukida_2014_correlative_clauses_in_seediq.xml"
    ).getroot()
    def standard(word_id):
        word = published.find(f".//W[@id='{word_id}']")
        return word.findtext("TRANSL[@kindOf='standard']")
    assert standard("tsukida2014_seediq_S006W3") == "<CV.PRF>buy=3SG.GEN"
    assert standard("tsukida2014_seediq_S020W1") == "<AV><PRF>meet=1SG.NOM"
    assert standard("tsukida2014_seediq_S009W2") == "<AV>talk"


def test_analytical_wrappers_are_removed_only_at_word_edges():
    assert build_xml.lexical_word("(ka") == "ka"
    assert build_xml.lexical_word("hiya).") == "hiya"
    assert build_xml.lexical_word("[p-en-huqil") == "p-en-huqil"
    assert build_xml.lexical_word("se'diq].") == "se'diq"
    # The four m-en-X words have no infix morpheme and stay as printed.
    assert build_xml.infix_brackets("m-en-egay", ["m", "en", "egay"]) == "m-en-egay"


def test_original_forms_and_translations_are_preserved():
    _, _, tree = corpus_model()
    root = tree.getroot()
    by_id = {sentence.get("id"): sentence for sentence in root.findall("S")}
    # Clause brackets are not published (S018-S021, S029; 19a/19b translations).
    assert by_id["tsukida2014_seediq_S018"].find("FORM").text == (
        "Wada qeduriq ka se'diq p-en-huqil rebiq-an."
    )
    assert not any("[" in (s.findtext("FORM") or "") + "".join(t.text or "" for t in s.findall("TRANSL"))
                   for s in by_id.values())
    assert [
        item.text for item in by_id["tsukida2014_seediq_S016"].findall("TRANSL")
    ] == [
        "When the child is likely to stumble, he supports the child.",
        "He supported the child who was likely to stumble.",
    ]
    assert [
        item.text for item in by_id["tsukida2014_seediq_S020"].findall("TRANSL")
    ] == ["I met the man who gave Rubiq a book."]
    # POL-025: slash alternatives become one TRANSL per reading, the second ver="alt".
    assert [
        (item.get("ver"), item.text) for item in by_id["tsukida2014_seediq_S009"].findall("TRANSL")
    ] == [(None, "Yudaw who is speaking to a guest is from America."),
          ("alt", "Yudaw who is speaking to the guest is from America.")]
    assert [item.text for item in by_id["tsukida2014_seediq_S005"].findall("TRANSL")] == [
        "As for that child, she is good.", "As for that child, he is good."]
    assert not any("/" in (t.text or "") for s in by_id.values() for t in s.findall("TRANSL"))


def test_optional_constituents_are_expanded_with_aligned_glosses():
    _, _, tree = corpus_model()
    by_id = {
        sentence.get("id"): sentence for sentence in tree.getroot().findall("S")
    }
    assert by_id["tsukida2014_seediq_S005"].find("FORM").text == (
        "Laqi gaga 'u, malu."
    )
    assert by_id["tsukida2014_seediq_S005-opt"].find("FORM").text == (
        "Laqi gaga 'u, malu ka hiya."
    )
    assert len(by_id["tsukida2014_seediq_S005"].findall("W")) == 4
    assert len(by_id["tsukida2014_seediq_S005-opt"].findall("W")) == 6
    assert len(by_id["tsukida2014_seediq_S008"].findall("W")) == 9
    assert len(by_id["tsukida2014_seediq_S008-opt"].findall("W")) == 12
    assert not any(
        marker in (sentence.find("FORM").text or "")
        for sentence in by_id.values()
        for marker in ("(", ")")
    )


def test_starred_and_duplicate_source_units_stay_excluded():
    rows, records, _ = corpus_model()
    output_ids = {record["id"] for record in records}
    excluded = {row["id"]: row for row in rows if row["included"] == "no"}
    starred = {
        row_id for row_id, row in excluded.items() if row["original"].startswith("*")
    }
    assert starred == {
        "tsukida2014_seediq_S010",
        "tsukida2014_seediq_S012",
        "tsukida2014_seediq_S014",
        "tsukida2014_seediq_S030",
        "tsukida2014_seediq_S031",
    }
    assert output_ids.isdisjoint(excluded)
    assert excluded["excluded_006"]["original"].startswith("Kumuᵢ")
    source_interpretation = next(
        row for row in rows if row["id"] == "tsukida2014_seediq_S009"
    )
    assert source_interpretation["translation_alt"].startswith("*")
    assert source_interpretation["translation_alt_in_xml"] == "no"


def test_build_outputs_are_deterministic(tmp_path):
    rows, records, tree = corpus_model()
    other = build_xml.build_tree(build_xml.included_records(rows))
    assert ET.tostring(tree.getroot()) == ET.tostring(other.getroot())
    output = tmp_path / "corpus.xml"
    build_xml.write_xml(tree, output)
    assert output.is_file()
    assert not hasattr(build_xml, "DRAFT_XML")


def test_direct_checks_cover_difficult_cases():
    with (CODE / "intermediate" / "direct_source_checks.csv").open(
        newline="", encoding="utf-8"
    ) as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 33
    included_ids = {
        row["id"]
        for row in build_xml.read_tsv()
        if row["included"] == "yes"
    }
    assert included_ids <= {row["record_id"] for row in rows}
    assert {row["record_id"] for row in rows} >= {
        "excluded_003a",
        "excluded_003b",
        "tsukida2014_seediq_S025",
        "excluded_006",
        "tsukida2014_seediq_S031",
    }


def test_approved_source_infix_findings_have_exact_scope():
    from lxml import etree

    bank = Path(os.environ.get("FORMOSANBANK_ROOT", ROOT.parents[1]))
    sys.path.insert(0, str(bank))
    from QC.validation.rules.gloss_scrape import g001_marker_skeleton_parity

    findings = g001_marker_skeleton_parity(etree.parse(str(build_xml.XML_PATH)), build_xml.XML_PATH)
    # The nine words in gloss_sign_corrections.tsv have the infix's label in brackets and are no longer
    # found; the two CV.PRF words keep the printed hyphen.
    expected = [("006", 3), ("011", 6)]
    assert [(f.rule_id, f.location, f.count) for f in findings] == [
        ("G001", f"S=tsukida2014_seediq_S{n} W=tsukida2014_seediq_S{n}W{w}", 1)
        for n, w in expected
    ]


def test_original_phon_uses_the_shared_tsukida_profile():
    # Orthographies/Tsukida/Seediq.tsv: Ortho113 DeluValley letters plus ŋ and ' = ʔ.
    root = ET.parse(build_xml.XML_PATH).getroot()
    assert root.get("dialect") == "DeluValley"
    words = root.find("S[@id='tsukida2014_seediq_S002']").findall("W")
    assert words[3].findtext("FORM[@kindOf='original']") == "gaga"
    assert words[3].findtext("PHON[@kindOf='original']") == "gaga"
    assert words[1].findtext("FORM[@kindOf='original']") == "huliŋ"
    assert words[1].findtext("PHON[@kindOf='original']") == "ħuliŋ"


def test_clitics_are_separate_words_in_the_standard_sentence_only():
    root = ET.parse(build_xml.XML_PATH).getroot()
    s001 = root.find("S[@id='tsukida2014_seediq_S001']")
    assert s001.findtext("FORM[@kindOf='original']") == "Malu ka hiyi=su?"
    assert s001.findtext("FORM[@kindOf='standard']") == "Malu ka hiyi su?"
    assert s001.find("W[3]").findtext("FORM[@kindOf='standard']") == "hiyi=su"
    assert s001.find("W[3]").findtext("TRANSL") == "body=2SG.GEN"
    s027 = root.find("S[@id='tsukida2014_seediq_S027']")
    assert s027.findtext("FORM[@kindOf='standard']").startswith("Pekedusun ta na ka ita u,")


def test_reviewed_source_apostrophe_is_pronounced():
    # Madeline's August 7 review; Tsukida's Teruku inventory and source examples.
    root = ET.parse(build_xml.XML_PATH).getroot()
    expected = {
        "tsukida2014_seediq_S003W2": ("'u", "ʔu"),
        "tsukida2014_seediq_S018W4": ("se'diq", "səʔdiq"),
        "tsukida2014_seediq_S002W4": ("gaga", "gaga"),
    }
    words = {word.get("id"): word for word in root.iter("W")}
    for identity, (source, phon) in expected.items():
        assert words[identity].findtext("FORM[@kindOf='original']") == source
        assert words[identity].findtext("PHON[@kindOf='original']") == phon
    assert root.find("S[@id='tsukida2014_seediq_S018']/W[@id='tsukida2014_seediq_S018W2']/TRANSL").text == "AC.escape"


def test_text_correction_retains_all_source_ids():
    rows = build_xml.read_tsv()
    before = build_xml.build_tree(build_xml.included_records(rows)).getroot()
    row = next(r for r in rows if r["id"] == "tsukida2014_seediq_S002")
    row["original"] = "Deha huliŋ kumu gaga"
    after = build_xml.build_tree(build_xml.included_records(rows)).getroot()
    assert [e.get("id") for e in before.iter() if e.get("id")] == [
        e.get("id") for e in after.iter() if e.get("id")
    ]
