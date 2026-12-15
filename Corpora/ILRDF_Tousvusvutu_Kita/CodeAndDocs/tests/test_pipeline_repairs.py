from __future__ import annotations

import sys
import copy
import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "CodeAndDocs/scripts"))

import align_units  # noqa: E402
import build_formosanbank_xml  # noqa: E402
import extract_page_text  # noqa: E402
import audit_source_block_coverage  # noqa: E402
import source_components  # noqa: E402
import source_ids  # noqa: E402
import build_audio_manifest  # noqa: E402


class SourceCorrectionTest(unittest.TestCase):
    def test_rejects_reversal_of_a_reviewed_correction(self) -> None:
        source = {block["block_id"]: block for block in map(json.loads, (ROOT / "CodeAndDocs/Source/blocks.jsonl").read_text().splitlines())}
        source_components.validate_corrections(source)
        rows = copy.deepcopy(source_components.component_rows())
        corrected = next(row for row in rows.values() if row.get("preserved_correction"))
        form = next(part for part in corrected["parts"] if part["role"] == "form")
        form["text"] = "reversed correction"
        with patch.object(source_components, "component_rows", return_value=rows):
            with self.assertRaisesRegex(ValueError, "reviewed correction changed"):
                source_components.validate_corrections(source)


class StableSourceIdTest(unittest.TestCase):
    def test_order_changes_do_not_rename_sources_and_content_changes_fail(self) -> None:
        units = [dict(article_id="article", form_component_ids=[f"block{index}"], source_segment=0,
                      formosan_unit_clean=text, unit_id=f"unit{index}") for index, text in enumerate(("first", "second"))]
        with tempfile.TemporaryDirectory() as directory:
            metadata = Path(directory)
            (metadata / "text_ids.csv").write_text("article_id,text_id\narticle,TEXT1\n")
            with (metadata / "source_ids.csv").open("w", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=["article_id", "form_component_ids", "source_segment", "form_sha256", "sentence_id"])
                writer.writeheader()
                for index, unit in enumerate(units):
                    writer.writerow(dict(article_id="article", form_component_ids=unit["form_component_ids"][0], source_segment=0,
                                         form_sha256=hashlib.sha256(unit["formosan_unit_clean"].encode()).hexdigest(), sentence_id=f"TEXT1_U{index + 1:03}"))
            self.assertEqual(source_ids.load_ids(units, metadata), source_ids.load_ids(list(reversed(units)), metadata))
            with self.assertRaisesRegex(ValueError, "not consumed"):
                source_ids.load_ids(units[:1], metadata)
            units[0]["formosan_unit_clean"] = "changed"
            with self.assertRaisesRegex(ValueError, "source changed"):
                source_ids.load_ids(units, metadata)


class FileSentenceIdTest(unittest.TestCase):
    def test_ids_follow_file_name_and_document_order(self) -> None:
        units = [
            dict(unit_id="c", unit_order=3, form_component_ids=["b3"], variant_of=""),
            dict(unit_id="a", unit_order=1, form_component_ids=["b1"], variant_of=""),
            dict(unit_id="a2", unit_order=2, form_component_ids=["b1x"], variant_of="b1"),
            dict(unit_id="a3", unit_order=4, form_component_ids=["b1y"], variant_of="b1"),
        ]
        ids = build_formosanbank_xml.file_sentence_ids("ILRDF_X_01_001_rukai_dona", units)
        self.assertEqual(ids, {
            "a": "ILRDF_X_01_001_rukai_dona_U001",
            "c": "ILRDF_X_01_001_rukai_dona_U002",
            "a2": "ILRDF_X_01_001_rukai_dona_U001-opt",
            "a3": "ILRDF_X_01_001_rukai_dona_U001-opt3",
        })

    def test_reading_without_base_in_file_fails(self) -> None:
        units = [dict(unit_id="a2", unit_order=1, form_component_ids=["b1x"], variant_of="elsewhere")]
        with self.assertRaisesRegex(ValueError, "no base in its file"):
            build_formosanbank_xml.file_sentence_ids("F", units)


class ReviewCorrectionTest(unittest.TestCase):
    def units(self):
        return [dict(unit_id="a", formosan_unit_clean="kari Truku 26", chinese_unit_clean="太 魯 閣 語 26"),
                dict(unit_id="b", formosan_unit_clean="kari Truku", chinese_unit_clean="")]

    def row(self, tier, find, replace):
        return dict(card="t", tier=tier, find=find, replace=replace, maintainer_words="w")

    def test_a_fix_applies_once_and_chinese_matches_as_written_to_the_xml(self) -> None:
        units = self.units()
        build_formosanbank_xml.apply_review_corrections("F", units, [self.row("form", "Truku 26", "Truku"), self.row("zho", "語 26", "語")])
        self.assertEqual(units[0]["formosan_unit_clean"], "kari Truku")
        self.assertEqual(units[0]["chinese_unit_clean"], "太魯閣語")
        self.assertEqual(units[1]["formosan_unit_clean"], "kari Truku")

    def test_a_fix_that_matches_twice_or_never_stops_the_build(self) -> None:
        for find in ("kari Truku", "nowhere"):
            with self.assertRaisesRegex(ValueError, "exactly once"):
                build_formosanbank_xml.apply_review_corrections("F", self.units(), [self.row("form", find, "x")])


class LabelSentenceTest(unittest.TestCase):
    def units(self):
        return [dict(unit_id=u, unit_order=n, formosan_unit_clean=u, page_number_start="5", variant_of="") for n, u in enumerate(["title", "body"], 1)]

    def test_label_goes_before_its_sentence_or_at_the_end(self) -> None:
        article = dict(article_id="art", issue_id="i")
        units = self.units()
        rows = [dict(form="kari Truku", zho="太魯閣語", before="body", maintainer_words="w")]
        build_formosanbank_xml.insert_label_sentences("F", article, units, rows)
        self.assertEqual([u["formosan_unit_clean"] for u in units], ["title", "kari Truku", "body"])
        self.assertEqual([u["unit_order"] for u in units], [1, 2, 3])
        units = self.units()
        build_formosanbank_xml.insert_label_sentences("F", article, units, [dict(rows[0], before="")])
        self.assertEqual(units[-1]["formosan_unit_clean"], "kari Truku")

    def test_a_missing_position_or_a_label_already_present_stops_the_build(self) -> None:
        article = dict(article_id="art", issue_id="i")
        with self.assertRaisesRegex(ValueError, "exactly once"):
            build_formosanbank_xml.insert_label_sentences("F", article, self.units(), [dict(form="L", zho="語", before="gone", maintainer_words="w")])
        with self.assertRaisesRegex(ValueError, "already present"):
            build_formosanbank_xml.insert_label_sentences("F", article, self.units(), [dict(form="body", zho="語", before="", maintainer_words="w")])


class PictureSentenceTest(unittest.TestCase):
    def units(self):
        return [dict(unit_id=u, unit_order=n, formosan_unit_clean=f, chinese_unit_clean=z, page_number_start="5", variant_of="")
                for n, (u, f, z) in enumerate([("a", "Sinepe:", "會議議程"), ("b", "body", "")], 1)]

    def test_picture_lines_keep_their_order_and_page_and_may_repeat_a_formosan_text(self) -> None:
        article = dict(article_id="art", issue_id="i")
        units = self.units()
        rows = [dict(form="Sinepe:", zho="議程", before="body", page="30"), dict(form="two", zho="二", before="body", page="30")]
        build_formosanbank_xml.insert_ruled_sentences("F", article, units, rows, "picture")
        self.assertEqual([u["formosan_unit_clean"] for u in units], ["Sinepe:", "Sinepe:", "two", "body"])
        self.assertEqual([u["page_number_start"] for u in units], ["5", "30", "30", "5"])
        self.assertEqual(units[1]["unit_type"], "picture_text")

    def test_a_picture_line_already_present_as_a_pair_stops_the_build(self) -> None:
        article = dict(article_id="art", issue_id="i")
        with self.assertRaisesRegex(ValueError, "already present"):
            build_formosanbank_xml.insert_ruled_sentences("F", article, self.units(), [dict(form="Sinepe:", zho="會議議程", before="body", page="30")], "picture")


class TsouSectionNameTest(unittest.TestCase):
    """Card r6-tsou-names, 2026-12-14: "One Tsou text per issue, every occurrence"."""

    def test_one_tsou_text_per_issue_with_every_recorded_occurrence(self) -> None:
        config = build_formosanbank_xml.load_config(ROOT / "CodeAndDocs/scripts/config.yaml")
        texts = build_formosanbank_xml.tsou_section_name_texts(config, ROOT / "XML", "2026-05-14")
        self.assertEqual([(p.name, len(rows)) for p, _, rows in texts],
                         [("ILRDF_Tousvusvutu_01_000_tsou.xml", 44), ("ILRDF_Tousvusvutu_03_000_tsou.xml", 57), ("ILRDF_Tousvusvutu_04_000_tsou.xml", 35)])
        # Card acc-tsou-issue1 (2026-12-15): "Contents and headers (44 sentences)". Issue 1's running
        # headers print the Tsou name alone; their Chinese is the contents page's, named in zho_block_id.
        one = texts[0][2]
        self.assertEqual((one[0]["form"], one[0]["zho"], one[0]["zho_block_id"]),
                         ("’oyona psoyom’o no toʉsvʉsvʉtʉ", "toʉsvʉsvʉtʉ 廣播室", "toxsvxsvxtx01_p003_b027"))
        self.assertEqual(sum(r["printed_in"] == "contents page" for r in one), 7)
        texts = texts[1:]
        attrs = texts[0][1]
        self.assertEqual((attrs["{http://www.w3.org/XML/1998/namespace}lang"], attrs["dialect"]), ("tsu", "Tsou"))
        # Card r15-contents-pages (2026-12-14): the 7 names on issue 3's contents pages come first.
        self.assertEqual([(r["form"], r["zho"], r["page"], r["printed_in"]) for r in texts[0][2][:2]],
                         [("’oyona psoyom’o", "廣播室", "3", "contents page"), ("’oyona yahioa", "工作站", "3", "contents page")])
        self.assertEqual(sum(r["printed_in"] == "contents page" for r in texts[0][2]), 7)

    def test_a_changed_printed_line_stops_the_build(self) -> None:
        config = build_formosanbank_xml.load_config(ROOT / "CodeAndDocs/scripts/config.yaml")
        rows = build_formosanbank_xml.read_csv(build_formosanbank_xml.TSOU_SECTION_NAMES)
        with patch.object(build_formosanbank_xml, "read_csv", return_value=[dict(rows[0], block_sha256="0" * 64)]):
            with self.assertRaisesRegex(ValueError, "no longer matches"):
                build_formosanbank_xml.tsou_section_name_texts(config, ROOT / "XML", "2026-05-14")


class VocabularyBoxTest(unittest.TestCase):
    """Card r15-dict-inventory, 2026-12-14: "How about just the 12 runs that follow a vocabulary heading." """

    def test_twelve_boxes_of_ten_go_to_one_file_per_language_and_dialect(self) -> None:
        boxes = build_formosanbank_xml.load_vocabulary_boxes()
        self.assertEqual(len(boxes), 12)
        self.assertTrue(all(len(rows) == 10 for rows in boxes.values()))
        files = {row["dictionary"] for rows in boxes.values() for row in rows}
        self.assertEqual(len(files), 10)
        self.assertEqual(sorted(row["article_file"] for row in boxes["ILRDF_Kita_01_002_kavalan"] + boxes["ILRDF_Tousvusvutu_03_008_kavalan"])[::10],
                         ["ILRDF_Kita_01_002_kavalan", "ILRDF_Tousvusvutu_03_008_kavalan"])
        # Saisiyat: the box's printed order, not the order of the scraped text.
        self.assertEqual([r["form"] for r in boxes["ILRDF_Kita_02_002_saisiyat"][:3]], ["ta’ay", "roma:ol", "hito’"])

    def units(self):
        return [dict(unit_id=u, unit_order=n, formosan_unit_clean=f, chinese_unit_clean=z) for n, (u, f, z) in
                enumerate([("u1", "heading", "單字銀行"), ("u2", "pitasaw", "每年"), ("u3", "samulayan", "春天"), ("u4", "samulayan", "春天")], 1)]

    def test_entries_leave_the_article_by_unit_id_even_when_the_text_repeats(self) -> None:
        units = self.units()
        rows = [dict(unit_id="u3", form="samulayan", zho="春天"), dict(unit_id="u2", form="pitasaw", zho="每年")]
        taken = build_formosanbank_xml.take_vocabulary_entries("F", units, rows)
        self.assertEqual([u["unit_id"] for _, u in taken], ["u3", "u2"])
        self.assertEqual([(u["unit_id"], u["unit_order"]) for u in units], [("u1", 1), ("u4", 2)])

    def test_a_changed_entry_stops_the_build(self) -> None:
        with self.assertRaisesRegex(ValueError, "no longer reads as recorded"):
            build_formosanbank_xml.take_vocabulary_entries("F", self.units(), [dict(unit_id="u2", form="pitasaw", zho="每天")])
        with self.assertRaisesRegex(ValueError, "found 0 times"):
            build_formosanbank_xml.take_vocabulary_entries("F", self.units(), [dict(unit_id="u9", form="x", zho="y")])


class PrintOrderTest(unittest.TestCase):
    """Card r16-print-order, 2026-12-14: "Put all seven in print order, as listed"."""

    def units(self):
        return [dict(unit_id=u, unit_order=n, formosan_unit_clean=f, chinese_unit_clean=z) for n, (u, f, z) in
                enumerate([("u1", "a", "甲"), ("u2", "b", "乙"), ("u3", "c", "丙"), ("u4", "d", "丁")], 1)]

    def row(self, ids, texts):
        return dict(unit_ids=ids, texts_sha256=build_formosanbank_xml.sha256_text("\n".join(texts)))

    def test_the_recorded_stretches_are_loaded(self) -> None:
        # 7 from card r16-print-order; 5 quiz stretches approved one by one on the quiz review
        # page (2026-12-15, "Right as shown"); the other 9 shown there were left unanswered.
        rows = build_formosanbank_xml.load_print_order()
        self.assertEqual(sum(len(r) for r in rows.values()), 12)
        self.assertEqual(sum(r["card"].startswith("q-") for v in rows.values() for r in v), 5)
        self.assertEqual(rows["ILRDF_Kita_02_005_atayal_cquliq"][0]["unit_ids"].split(),
                         ["kita_02_005_u033", "kita_02_005_u038", "kita_02_005_u039", "kita_02_005_u036",
                          "kita_02_005_u037", "kita_02_005_u034", "kita_02_005_u035"])

    def test_listed_units_take_the_stretch_positions_in_the_listed_order(self) -> None:
        units = self.units()
        build_formosanbank_xml.apply_print_order("F", units, [self.row("u4 u2", ["d\t丁", "b\t乙"])])
        self.assertEqual([(u["unit_id"], u["unit_order"]) for u in units], [("u1", 1), ("u4", 2), ("u3", 3), ("u2", 4)])

    def test_a_changed_text_or_a_missing_unit_stops_the_build(self) -> None:
        with self.assertRaisesRegex(ValueError, "no longer reads as recorded"):
            build_formosanbank_xml.apply_print_order("F", self.units(), [self.row("u4 u2", ["d\t丁", "b\t乙乙"])])
        with self.assertRaisesRegex(ValueError, "found 0 times"):
            build_formosanbank_xml.apply_print_order("F", self.units(), [self.row("u9 u2", ["x\t", "b\t乙"])])


class ExerciseFillTest(unittest.TestCase):
    """Card r17-bunun-blanks, 2026-12-14: "Fill them from the printed answers, as in Kita"."""

    def test_the_four_bunun_blanks_are_recorded(self) -> None:
        rows = build_formosanbank_xml.load_exercise_fills()
        self.assertEqual([r["answer"] for r in rows["ILRDF_Tousvusvutu_01_014_bunun_junqun"]], ["muskun", "Taskun", "kuskun", "kaskun"])

    def test_the_blank_is_filled_and_noted_and_a_changed_sentence_stops_the_build(self) -> None:
        units = [dict(formosan_unit_clean="( ) kata takna kulumah.", chinese_unit_clean="我們昨天一起回家。", source_notes="")]
        row = dict(match_form="( ) kata takna kulumah.", match_zho="我們昨天一起回家。", answer="Taskun", notes="填空題。答案取自頁底解答。")
        build_formosanbank_xml.apply_exercise_fills("F", units, [row])
        self.assertEqual((units[0]["formosan_unit_clean"], units[0]["source_notes"]), ("Taskun kata takna kulumah.", "填空題。答案取自頁底解答。"))
        with self.assertRaisesRegex(ValueError, "matches 0 sentences"):
            build_formosanbank_xml.apply_exercise_fills("F", units, [row])

    def test_seven_lost_blanks_are_recorded(self) -> None:
        # Card acc-quiz-blanks, 2026-12-15: "Fill every blank from its printed answer and fix the order (shown to me first)".
        rows = build_formosanbank_xml.load_exercise_fills()
        lost = [(r["file"][11:], r["answer"]) for v in rows.values() for r in v if r.get("filled_form")]
        self.assertEqual(lost, [("02_005_atayal_cquliq", "cngusan"), ("02_005_atayal_cquliq", "qutih csalan"),
                                ("02_002_saisiyat", "roma:ol"), ("02_002_saisiyat", "kakaykayzaehan"),
                                ("02_008_seediq_tgdaya", "mplawa"), ("02_008_seediq_tgdaya", "mtanah"),
                                ("02_008_seediq_tgdaya", "mgceyas")])

    def test_a_lost_blank_is_filled_only_where_the_answer_is_all_that_differs(self) -> None:
        def units():
            return [dict(formosan_unit_clean="Iya ngali ka bunuh rako!", chinese_unit_clean="不要拿走黃色的帽子！", source_notes="")]
        row = dict(match_form="Iya ngali ka bunuh rako!", match_zho="不要拿走黃色的帽子！", answer="mgceyas",
                   notes="填空題。答案取自頁底解答。", filled_form="Iya ngali ka bunuh rako mgceyas!")
        filled = units()
        build_formosanbank_xml.apply_exercise_fills("F", filled, [row])
        self.assertEqual((filled[0]["formosan_unit_clean"], filled[0]["source_notes"]),
                         ("Iya ngali ka bunuh rako mgceyas!", "填空題。答案取自頁底解答。"))
        with self.assertRaisesRegex(ValueError, "does not fit its sentence"):   # filled_form changes another word
            build_formosanbank_xml.apply_exercise_fills("F", units(), [dict(row, filled_form="Iya ngali ka bunuh raku mgceyas!")])


class VocabularyRootAndSenseTest(unittest.TestCase):
    """Cards r16-roots ("Record the coloured part as each entry's root") and
    r16-senses ("Split the Chinese at 、 into separate translations"), 2026-12-14."""

    def test_thirty_roots_from_three_boxes_eight_of_them_the_entry_itself(self) -> None:
        roots = build_formosanbank_xml.load_vocabulary_roots()
        self.assertEqual(len(roots), 30)
        self.assertEqual(sorted({row["dictionary"] for row in roots.values()}),
                         ["ILRDF_Vocabulary_paiwan_northern", "ILRDF_Vocabulary_rukai_wanshan", "ILRDF_Vocabulary_thao"])
        self.assertEqual(sum(row["original_root"] == row["form"] for row in roots.values()), 8)

    def test_chinese_glosses_split_at_the_enumeration_comma(self) -> None:
        unit = build_formosanbank_xml.split_chinese_senses(dict(chinese_unit_clean="順暢、穩定", translation_alternates=[]))
        self.assertEqual(unit["chinese_unit_clean"], "順暢")
        self.assertEqual(unit["translation_alternates"], [{"language": "zho", "text": "穩定"}])
        self.assertIs(build_formosanbank_xml.split_chinese_senses(same := dict(chinese_unit_clean="每年")), same)
        with self.assertRaisesRegex(ValueError, "empty gloss"):
            build_formosanbank_xml.split_chinese_senses(dict(chinese_unit_clean="順暢、"))


class EnglishTranslationTest(unittest.TestCase):
    def row(self, **changes):
        return dict(dict(form="kari Truku", zho="太魯閣語", eng="Truku", eng_notes=""), **changes)

    def test_english_is_added_with_its_note(self) -> None:
        unit = dict(formosan_unit_clean="kari Truku", chinese_unit_clean="太 魯 閣 語")
        build_formosanbank_xml.apply_english(unit, "F_U001", self.row(eng_notes="n"))
        sentence = build_formosanbank_xml.sentence_element(dict(unit, form_alternates=[], translation_alternates=[], words=[]), "F_U001")
        eng = [t for t in sentence.findall("TRANSL") if t.get("{http://www.w3.org/XML/1998/namespace}lang") == "eng"]
        self.assertEqual([(t.text, t.get("notes")) for t in eng], [("Truku", "n")])

    def test_a_changed_sentence_or_existing_english_stops_the_build(self) -> None:
        with self.assertRaisesRegex(ValueError, "no longer matches"):
            build_formosanbank_xml.apply_english(dict(formosan_unit_clean="kari Truku", chinese_unit_clean="太魯閣"), "F_U001", self.row())
        with self.assertRaisesRegex(ValueError, "already has English"):
            build_formosanbank_xml.apply_english(dict(formosan_unit_clean="kari Truku", chinese_unit_clean="太魯閣語", english_unit_clean_if_present="x"), "F_U001", self.row())


class SentenceEditTest(unittest.TestCase):
    def units(self):
        return [dict(unit_id=u, unit_order=n, formosan_unit_clean=f, chinese_unit_clean=z, page_number_start="5", page_number_end="5", variant_of="")
                for n, (u, f, z) in enumerate([("a", "body cap", "說明"), ("b", "text", "本文"), ("c", "x", "多")], 1)]

    def row(self, action, mf, mz, form="", zho=""):
        return dict(card="c", action=action, match_form=mf, match_zho=mz, form=form, zho=zho, maintainer_words="w")

    def test_two_sentences_can_trade_text_and_inserts_and_deletes_apply(self) -> None:
        units = self.units()
        rows = [self.row("set", "body cap", "說明", "body", "本文"), self.row("set", "text", "本文", "cap", "說明"),
                self.row("insert_after", "body cap", "說明", "new1", "一"), self.row("insert_after", "body cap", "說明", "new2", "二"),
                self.row("delete", "x", "多")]
        build_formosanbank_xml.apply_sentence_edits("F", dict(article_id="art", issue_id="i"), units, rows)
        self.assertEqual([(u["formosan_unit_clean"], u["chinese_unit_clean"]) for u in units],
                         [("body", "本文"), ("new1", "一"), ("new2", "二"), ("cap", "說明")])
        self.assertEqual([u["unit_order"] for u in units], [1, 2, 3, 4])

    def test_an_edit_that_does_not_match_exactly_one_sentence_stops_the_build(self) -> None:
        with self.assertRaisesRegex(ValueError, "matches 0 sentences"):
            build_formosanbank_xml.apply_sentence_edits("F", dict(article_id="art", issue_id="i"), self.units(), [self.row("set", "body", "說明", "b", "")])


    def test_insert_before_and_moves_put_sentences_in_print_order(self) -> None:
        units = self.units()
        rows = [self.row("insert_before", "body cap", "說明", "title", "題"),
                self.row("move_after", "body cap", "說明", "x", "多"), self.row("move_before", "x", "多", "text", "本文")]
        build_formosanbank_xml.apply_sentence_edits("F", dict(article_id="art", issue_id="i"), units, rows)
        self.assertEqual([u["formosan_unit_clean"] for u in units], ["title", "x", "text", "body cap"])
        self.assertEqual([u["unit_order"] for u in units], [1, 2, 3, 4])


class CommaSpaceTest(unittest.TestCase):
    def test_space_after_comma_except_between_digits(self) -> None:
        space = build_formosanbank_xml.space_after_commas
        self.assertEqual(space("pakayraan,adihay 3,400 a, b,“c"), "pakayraan, adihay 3,400 a, b, “c")

    def test_no_space_before_a_second_comma_or_a_closing_quotation_mark(self) -> None:
        space = build_formosanbank_xml.space_after_commas
        self.assertEqual(space("aniamin,, shmakshak siyakayay,” nik tama,”Slhayi"), "aniamin,, shmakshak siyakayay,” nik tama, ”Slhayi")


class FootnotePunctuationTest(unittest.TestCase):
    def test_punctuation_block_after_a_removed_footnote_number_is_joined(self) -> None:
        word = dict(block_id="b1", clean_text="Pakitosa ko malowiday", raw_text="Pakitosa ko malowiday5", reviewed_role="form")
        mark = dict(block_id="b2", clean_text=",", raw_text=",", script_class="unknown")
        page = dict(block_id="b3", clean_text=",", raw_text=",", script_class="unknown")
        out = align_units.attach_footnote_punctuation([word, mark])
        self.assertEqual([b["clean_text"] for b in out], ["Pakitosa ko malowiday,"])
        # a number the review kept (not a footnote) does not take the mark
        kept = dict(word, clean_text="kita 2025", raw_text="kita 2025")
        self.assertEqual(len(align_units.attach_footnote_punctuation([kept, page])), 2)


class ChineseLineBreakTest(unittest.TestCase):
    def test_spaces_between_chinese_characters_are_removed_and_others_kept(self) -> None:
        join = build_formosanbank_xml.join_chinese
        self.assertEqual(join("還 有 特 別 的 提 醒，114 年 第 2 次"), "還有特別的提醒，114 年第 2 次")
        self.assertEqual(join("缺 考 （不分級別）"), "缺考（不分級別）")
        self.assertEqual(join("Panay 認為 Tathenay 歌謠隊"), "Panay 認為 Tathenay 歌謠隊")


class FileNameSlugTest(unittest.TestCase):
    def test_shared_dialect_name_does_not_cross_languages(self) -> None:
        from ilrdf_common import mapped_language_slug
        self.assertEqual(mapped_language_slug("", "Paiwan", "Southern"), "paiwan_southern")
        self.assertEqual(mapped_language_slug("", "Amis", "Southern"), "amis_nanshi")


class SourceTierExportTest(unittest.TestCase):
    def test_preserves_mixed_text_and_only_supplied_tiers(self) -> None:
        unit = dict(formosan_unit_clean="msdungus 詞", chinese_unit_clean="夫妻", english_unit_clean_if_present="spouses",
                    form_alternates=["msdungus 異體"], translation_alternates=[dict(language="zho", text="盼望目標")], source_notes="來源註記",
                    words=[dict(form="msdungus", morphemes=[dict(form="ms", translation="盼望、轉變"), dict(form="dungus")])])
        sentence = build_formosanbank_xml.sentence_element(unit, "T_U001")
        self.assertEqual([node.text for node in sentence.findall("FORM")], ["msdungus 詞", "msdungus 異體"])
        self.assertEqual(sentence.findall("FORM")[1].get("ver"), "alt")
        self.assertNotIn("notes", sentence.attrib)
        self.assertEqual(sentence.find("FORM").get("notes"), "來源註記")
        self.assertEqual([node.text for node in sentence.findall("TRANSL")], ["夫妻", "spouses", "盼望目標"])
        self.assertEqual(sentence.findall("TRANSL")[-1].get("ver"), "alt")
        self.assertTrue(all("kindOf" not in node.attrib for node in sentence.findall("TRANSL")))
        self.assertEqual([node.get("id") for node in sentence.findall("W/M")], ["T_U001W1M1", "T_U001W1M2"])
        self.assertIsNone(sentence.find("W/TRANSL"))
        self.assertIsNone(sentence.findall("W/M")[1].find("TRANSL"))


class ReviewedAudioTest(unittest.TestCase):
    def test_spread_pages_and_optional_readings_do_not_inherit_wrong_audio(self) -> None:
        audio = [dict(page_number_if_known="6", source_url="https://example.test/4.mp3", local_path="4.mp3"),
                 dict(page_number_if_known="7", source_url="https://example.test/5.mp3", local_path="5.mp3")]
        unit = dict(page_number_start=7, page_number_end=7)
        self.assertEqual(build_formosanbank_xml.audio_for_unit(audio, unit, [6]), audio[:1])
        self.assertEqual(build_formosanbank_xml.audio_for_unit(audio, unit, []), [])
        unit["variant_of"] = "base"
        self.assertEqual(build_formosanbank_xml.audio_for_unit(audio, unit, [6]), [])

    def test_duplicate_control_is_one_asset_but_competing_tracks_are_ambiguous(self) -> None:
        first = dict(page_number_if_known="36", source_url="https://example.test/34.mp3", local_path="34.mp3")
        unit = dict(page_number_start=36, page_number_end=36)
        self.assertEqual(build_formosanbank_xml.audio_for_unit([first, dict(first)], unit), [first])
        second = dict(first, source_url="https://example.test/34-2.mp3", local_path="34-2.mp3")
        self.assertEqual(build_formosanbank_xml.audio_for_unit([first, second], unit), [])

    def test_fragmented_audio_uses_packet_duration_when_header_duration_is_zero(self) -> None:
        from types import SimpleNamespace
        with patch("mutagen.File", return_value=SimpleNamespace(info=SimpleNamespace(length=0))):
            with patch.object(build_audio_manifest.subprocess, "run", return_value=SimpleNamespace(stdout='{"format":{"duration":"4.992"}}')):
                self.assertEqual(build_audio_manifest.audio_duration(Path("source.mp3")), 4.992)


class ReaderPageImageTest(unittest.TestCase):
    def test_static_page_image_ignores_navigation_buttons(self) -> None:
        html = '<img src="images/previous_big.png"><a href="../../index.html#p=16"><img src="../thumb/16.png"></a>'
        self.assertEqual(
            extract_page_text.image_url_from_basic(html, "https://example.test/book/files/basic-html/page16.html"),
            "https://example.test/book/files/thumb/16.png",
        )
        self.assertEqual(
            extract_page_text.image_url_from_basic('<img src="images/previous.png">', "https://example.test/page.html"),
            "",
        )

    def test_maps_fliphtml5_page_thumbnails_to_source_pages(self) -> None:
        text = (
            'var readerConfig = {"pages":['
            '{"L9f":5,"Jyi":"./files/thumb/page-five.webp"}'
            ']};'
        )

        self.assertEqual(
            extract_page_text.reader_page_image_urls(text, "https://example.test/book/"),
            {1: "https://example.test/book/files/thumb/page-five.webp"},
        )

    def test_maps_newer_fliphtml5_background_images_by_position(self) -> None:
        text = (
            'var readerConfig = {"pages":['
            '{"backgroundImage":"//cdn.example.test/page-one.webp"},'
            '{"thumbImg":"./files/thumb/page-two.webp"}'
            ']};'
        )

        self.assertEqual(
            extract_page_text.reader_page_image_urls(text, "https://example.test/book/"),
            {
                1: "https://cdn.example.test/page-one.webp",
                2: "https://example.test/book/files/thumb/page-two.webp",
            },
        )

    def test_prunes_page_sidecars_outside_authoritative_inventory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            text_dir = Path(tmp_dir)
            for page in (1, 2, 97):
                (text_dir / f"page_{page:03}.txt").write_text(str(page), encoding="utf-8")

            extract_page_text.prune_page_text_sidecars(text_dir, {1, 2})

            self.assertEqual(
                sorted(path.name for path in text_dir.glob("page_*.txt")),
                ["page_001.txt", "page_002.txt"],
            )

    def test_blank_reader_pages_do_not_disable_source_inventory(self) -> None:
        text = 'var readerConfig = {"pages":[{"Jyi":"one.webp"},{},{"Jyi":"three.webp"}]};'
        self.assertEqual(
            extract_page_text.reader_page_inventory(text),
            {1, 2, 3},
        )
        self.assertEqual(
            extract_page_text.reader_page_inventory("not a reader configuration"),
            set(),
        )

    def test_reader_order_does_not_reuse_stale_editor_page_numbers(self) -> None:
        text = 'var readerConfig = {"pages":[{"L9f":2,"Jyi":"a.webp"},{"L9f":2,"Jyi":"b.webp"}]};'
        self.assertEqual(
            extract_page_text.reader_page_image_urls(text, "https://example.test/"),
            {1: "https://example.test/a.webp", 2: "https://example.test/b.webp"},
        )


class KnownNonBodySourceTest(unittest.TestCase):
    def test_accepts_kita_three_multilingual_medal_labels_as_non_body(self) -> None:
        block = {
            "block_id": "Kita3_p050_b006",
            "clean_text": "aza kingbay",
        }

        self.assertTrue(align_units.block_is_known_non_body_artifact(block))


class MixedSourceCoverageTest(unittest.TestCase):
    def test_bilingual_example_is_not_silently_classified_as_chinese(self) -> None:
        block = {
            "block_id": "toxsvxsvxtx01_p007_b005",
            "issue_id": "toxsvxsvxtx01",
            "clean_text": "mo seolʉa no i’upu tomo peispak’i ’o pasuya. 巴舒亞正參加活動。",
            "script_class": "mixed",
        }
        article = {"article_id": "tsvt_01_001", "issue_id": "toxsvxsvxtx01"}
        result = audit_source_block_coverage.classify_block(
            block, article, {"issues": {"toxsvxsvxtx01": {"source_family": "tousvusvutu"}}},
            {"tousvusvutu"}, {}, {}, {}, {}, None, None,
        )
        self.assertEqual(result[:2], ("mixed_han_layout_or_label_not_split", "review"))


if __name__ == "__main__":
    unittest.main()
