from __future__ import annotations

import sys
import hashlib
import json
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "CodeAndDocs/scripts"))

import align_units  # noqa: E402
import source_components  # noqa: E402


class ReviewedComponentsTest(unittest.TestCase):
    article = {"article_id": "test", "issue_id": "test", "page_start": 1, "page_end": 2}

    def block(self, number: int, text: str, script: str = "mixed") -> dict:
        return {"block_id": f"test_{number}", "issue_id": "test", "page_number": 1,
                "block_order": number, "clean_text": text, "script_class": script,
                "likely_section_type": "article_body"}

    def test_figure_and_guide_numbers_stay_outside_the_language_text(self) -> None:
        blocks = {block["block_id"]: block for block in map(json.loads, (ROOT / "CodeAndDocs/Source/blocks.jsonl").read_text().splitlines())}
        cases = [("Kita1_p030_b002", "comikayay", "圖中編號 8。"),
                 ("Kita1_p030_b005", "palinsiway", "圖中編號 12。"),
                 ("Kita1_p030_b017", "miseti’ay", "圖中編號 11。"),
                 ("Kita2_p004_b027", "pqbaq mung ru hngya’an ke", "學習指南項目 1。")]
        for block_id, form, note in cases:
            with self.subTest(block=block_id):
                components = source_components.reviewed_components(blocks[block_id])
                source = next(part for part in components if part["reviewed_role"] == "form")
                self.assertEqual(source["clean_text"], form)
                self.assertEqual(source["source_notes"], note)

    def test_historical_song_recovers_score_lyrics_and_word_glosses(self) -> None:
        blocks = [json.loads(line) for line in (ROOT / "CodeAndDocs/Source/blocks.jsonl").read_text().splitlines()]
        blocks = [b for b in blocks if b["issue_id"] == "Kita3" and b["page_number"] in (14, 16)]
        article = {"article_id": "kita_03_003", "issue_id": "Kita3", "page_start": 14, "page_end": 19}
        units = align_units.align_article_generic(article, blocks)
        lyrics = [u for u in units if u["words"]]
        self.assertEqual([u["formosan_unit_clean"] for u in lyrics], [
            "Colisi likuvengane nai takame palingulu",
            "Colisi na okasalivu nato apotatalinao",
            "Colisi taomasa nega apingooroco",
            "’ai lo tobili ’ai lo mialini okaozo taka lihoi iae inai izemeli",
        ])
        self.assertEqual([len(u["words"]) for u in lyrics], [5, 5, 4, 12])
        self.assertEqual(lyrics[1]["chinese_unit_clean"], "萬歲！讓我細數一下我的戰績")
        self.assertEqual(lyrics[2]["chinese_unit_clean"], "萬歲！當我成為勇者時只想獵殺敵人")
        self.assertEqual(lyrics[3]["words"][2], {"form": "tobili", "translation": "哭 我"})
        self.assertTrue(all("morphemes" not in w for u in lyrics for w in u["words"]))

    def test_disaster_exercises_keep_printed_order_blanks_and_answer_key(self) -> None:
        blocks = [json.loads(line) for line in (ROOT / "CodeAndDocs/Source/blocks.jsonl").read_text().splitlines()]
        blocks = [b for b in blocks if b["issue_id"] == "Kita1" and b["page_number"] in (24, 25)]
        article = {"article_id": "kita_01_004", "issue_id": "Kita1", "page_start": 24, "page_end": 25}
        units = align_units.align_article(article, blocks)
        self.assertEqual(len(units), 32)
        self.assertEqual([u["formosan_unit_clean"] for u in units[:3]],
                         ["Sasinga’an tu surit a kingko", "mapalemed", "kaviyaraw"])
        self.assertEqual([u["formosan_unit_clean"] for u in units[12:15]],
                         ["kalihalawan", "Kalihalawan saan ku nikataelivan nu valiyus inacila!", "pinaruan"])
        # Blank 1 is filled from the printed key (card r8-blank-form, "A: fill the
        # blank in the original FORM"); blank 2 stays empty (card r8-nanshi-blank2,
        # "Leave this blank unfilled"), maintainer 2026-12-14.
        self.assertEqual(units[-4]["formosan_unit_clean"],
                         "Kiya kaviyaraw sa saw a milisimet tu lalusidan ci Kacaw?")
        self.assertEqual(units[-4]["source_notes"], "填空題 1。答案取自頁底解答。")
        self.assertEqual(units[-3]["formosan_unit_clean"],
                         "Mautang tu a __________ tu hikuki, manay, keduh satu cira a milisimet tu lalusidan.")
        self.assertEqual([u["formosan_unit_clean"] for u in units[-2:]], ["kaviyaraw", "keduh"])
        self.assertEqual([u["source_notes"] for u in units[-2:]], ["Ans: 1.", "Ans: 2."])
        derivative = next(u for u in units if u["formosan_unit_clean"] == "kakeduhan")
        self.assertEqual(derivative["source_notes"], "衍伸詞；用於當下時態。")

    def test_sdg_introduction_precedes_its_floating_diagrams(self) -> None:
        blocks = [json.loads(line) for line in (ROOT / "CodeAndDocs/Source/blocks.jsonl").read_text().splitlines()]
        blocks = [b for b in blocks if b["issue_id"] == "Kita1" and b["page_number"] == 11]
        article = {"article_id": "kita_01_003", "issue_id": "Kita1", "page_start": 11, "page_end": 11}
        units = align_units.align_article_generic(article, blocks)
        # 10 sentences, then the printed language heading and translator role
        # (maintainer, 2026-12-12: "Language is language").
        self.assertEqual(len(units), 12)
        self.assertEqual([(u["formosan_unit_clean"], u["chinese_unit_clean"]) for u in units[-2:]],
                         [("O sowal no Siwkolan", "秀姑巒阿美語"), ("O mihongyakay", "譯者")])
        self.assertEqual(units[0]["chinese_unit_clean"], "SDGs 是什麼？")
        self.assertTrue(units[1]["formosan_unit_clean"].startswith("Mafana’ kiso"))
        self.assertEqual(units[4]["chinese_unit_clean"], "怎麼保護環境")

    def test_itinerary_keeps_both_columns_and_the_complete_first_activity(self) -> None:
        blocks = [json.loads(line) for line in (ROOT / "CodeAndDocs/Source/blocks.jsonl").read_text().splitlines()]
        blocks = [b for b in blocks if b["issue_id"] == "toxsvxsvxtx02" and b["page_number"] == 28]
        article = {"article_id": "tsvt_02_005", "issue_id": "toxsvxsvxtx02", "page_start": 28, "page_end": 28}
        units = align_units.align_article(article, blocks)
        self.assertEqual(len(units), 13)
        self.assertEqual((units[-1]["formosan_unit_clean"], units[-1]["chinese_unit_clean"]), ("Thau a lalawa", "邵語"))
        self.assertEqual([u["chinese_unit_clean"] for u in units[4:12:2]],
                         ["10:00-12:00", "12:00-13:30", "14:00-15:30", "16:00-18:00"])
        self.assertEqual(units[5]["formosan_unit_clean"], "munruza isa wazaqan kilhnaqualh, mriqaz Thau a Lalu")
        self.assertTrue(any("wazaqan5" in block["clean_text"] for block in blocks))
        self.assertEqual(units[5]["chinese_unit_clean"], "乘船遊湖，觀賞邵族祖靈聖地拉魯")
        self.assertTrue(units[0]["formosan_unit_clean"].startswith("pasain Thau"))

    def decision(self, block: dict, parts: list[dict]) -> dict:
        return {"block_id": block["block_id"], "source_sha256": hashlib.sha256(block["clean_text"].encode()).hexdigest(), "parts": parts}

    def test_short_translations_and_separate_examples_keep_their_boundaries(self) -> None:
        block = self.block(1, "keduh 突然 kakeduhan 緊急時刻")
        decision = self.decision(block, [
            {"role": "form", "text": "keduh"}, {"role": "translation", "text": "突然", "notes": "詞根。"},
            {"role": "form", "text": "kakeduhan"}, {"role": "translation", "text": "緊急時刻"},
        ])
        with patch.object(source_components, "component_rows", return_value={block["block_id"]: decision}):
            units = align_units.align_article_generic(self.article, [block])
        self.assertEqual([(u["formosan_unit_clean"], u["chinese_unit_clean"]) for u in units], [("keduh", "突然"), ("kakeduhan", "緊急時刻")])
        self.assertEqual(units[0]["source_notes"], "詞根。")
        self.assertNotEqual(units[0]["form_component_ids"], units[1]["form_component_ids"])

    def test_code_switch_continues_the_surrounding_source_paragraph(self) -> None:
        blocks = [self.block(1, "parudang", "formosan_latin"), self.block(2, "’ami na 利昇科技 lra mu, parudang"), self.block(3, "公司協力。", "chinese_han")]
        decision = self.decision(blocks[1], [{"role": "form", "text": blocks[1]["clean_text"]}])
        with patch.object(source_components, "component_rows", return_value={blocks[1]["block_id"]: decision}):
            units = align_units.align_article_generic(self.article, blocks)
        self.assertEqual(len(units), 1)
        self.assertIn("利昇科技", units[0]["formosan_unit_clean"])
        self.assertTrue(units[0]["formosan_unit_clean"].startswith("parudang ’ami"))

    def test_year_continuation_is_not_cut_out_of_a_translation(self) -> None:
        blocks = [
            self.block(1, 'o da peylimwang rana no centa a pacinanawan so ciriciring no yancomin a “pacyahahapan do ciriciring no yancomin”, nimapo no ka 2023 awan ya.', 'formosan_latin'),
            self.block(2, '由原住民族語言政大學習中心推動的', 'chinese_han'),
            self.block(3, '「原住民族語言交流桌活動」，自 2023', 'chinese_han'),
            self.block(4, '年起在政大展開，透過由原住民族學生擔任桌長。', 'chinese_han'),
        ]
        units = align_units.align_article_generic(self.article, blocks)
        self.assertEqual(len(units), 1)
        self.assertEqual(units[0]['chinese_unit_clean'], ' '.join(b['clean_text'] for b in blocks[1:]))

    def test_printed_repetition_is_not_removed_by_text_equality(self) -> None:
        blocks = [self.block(n, "matinhina 玩") for n in (1, 2)]
        parts = [{"role": "form", "text": "matinhina"}, {"role": "translation", "text": "玩"}]
        decisions = {b["block_id"]: self.decision(b, parts) for b in blocks}
        with patch.object(source_components, "component_rows", return_value=decisions):
            units = align_units.align_article_generic(self.article, blocks)
        self.assertEqual(len(align_units.dedupe_article_units(self.article, units)), 2)

    def test_source_change_invalidates_a_reviewed_split(self) -> None:
        block = self.block(1, "matinhina 玩")
        decision = self.decision(block, [{"role": "form", "text": "matinhina"}])
        with patch.object(source_components, "component_rows", return_value={block["block_id"]: decision}):
            with self.assertRaisesRegex(ValueError, "source block changed"):
                source_components.reviewed_components(dict(block, clean_text="different 玩"))

    def test_only_recorded_mirror_positions_collapse(self) -> None:
        blocks = [self.block(n, "matinhina 玩") for n in (1, 2, 3)]
        mirror = {"test_2": {"canonical": "test_1", "sha256": hashlib.sha256(blocks[0]["clean_text"].encode()).hexdigest()}}
        with patch.object(source_components, "mirror_rows", return_value=mirror):
            kept = source_components.distinct_source_blocks(blocks)
        self.assertEqual([b["block_id"] for b in kept], ["test_1", "test_3"])

    def test_reviewed_layout_preserves_alternate_translation_and_stops_at_its_boundary(self) -> None:
        blocks = [self.block(1, "song verse"), self.block(2, "自由翻譯", "chinese_han"),
                  self.block(3, "作者資訊，不是翻譯。", "chinese_han")]
        blocks[1]["page_number"] = 2
        group = {"group_id": "song", "article_id": "test", "block_ids": ["test_1", "test_2"],
                 "block_sha256": {b["block_id"]: hashlib.sha256(b["clean_text"].encode()).hexdigest() for b in blocks[:2]},
                 "entries": [{"entry_id": "verse", "form": "song verse", "translation": "自由翻譯",
                              "translation_alternates": [{"language": "zh", "text": "字面譯文"}]}]}
        with patch.object(source_components, "layout_groups", return_value=(group,)):
            units = align_units.align_article_generic(self.article, blocks)
        self.assertEqual(len(units), 1)
        self.assertEqual(units[0]["chinese_unit_clean"], "自由翻譯")
        self.assertEqual(units[0]["translation_alternates"][0]["text"], "字面譯文")
        self.assertEqual(units[0]["page_number_end"], 2)
        self.assertEqual(units[0]["form_component_ids"], ["song:verse:form"])


class MetadataFilteringTest(unittest.TestCase):
    def test_proficiency_mentioned_in_a_paragraph_is_not_a_badge(self) -> None:
        self.assertFalse(align_units.chinese_is_heading_or_metadata('高級族語認證通過後，他繼續學習。'))
        self.assertTrue(align_units.chinese_is_heading_or_metadata('高級族語'))

    def test_recognizes_source_side_photo_credits(self) -> None:
        for text in (
            "照片提供／林朱佩老師",
            "照片來源／原住民族委員會",
            "圖片提供／摩登星球影業有限公司",
            "攝影／王弼正",
        ):
            with self.subTest(text=text):
                self.assertTrue(align_units.chinese_is_heading_or_metadata(text))


class KitaThreeGamesFilteringTest(unittest.TestCase):
    def test_excludes_multilingual_medal_table_from_paiwan_article(self) -> None:
        article = {
            "article_id": "kita_03_008",
            "issue_id": "Kita3",
            "page_start": 50,
            "page_end": 55,
        }
        with (ROOT / "CodeAndDocs/Source/blocks.jsonl").open() as handle:
            blocks = [block for block in map(json.loads, handle)
                      if block['issue_id'] == 'Kita3' and 50 <= block['page_number'] <= 55]
        units = align_units.align_article(article, blocks)
        forms = [unit['formosan_unit_clean'] for unit in units]
        self.assertNotIn('aza kingbay', forms)
        self.assertIn('izua matja tapuluq a kunian a namangetjez', forms)
        date = next(unit for unit in units if unit['chinese_unit_clean'].startswith('舉辦時間：'))
        self.assertEqual(date['formosan_unit_clean'], 'pinitua 2025 年 12 月 10 號 a patje 12 號')


class MagazineLayoutRegressionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with (ROOT / "CodeAndDocs/Source/blocks.jsonl").open() as handle:
            cls.blocks = {block["block_id"]: block for block in map(json.loads, handle)}
        cls.layouts = {group["group_id"]: group for group in source_components.layout_groups()}

    def aligned(self, group_id: str) -> list[dict]:
        group = self.layouts[group_id]
        blocks = sorted((self.blocks[bid] for bid in group["block_ids"]),
                        key=lambda block: (block["page_number"], block["block_order"]))
        article = {"article_id": group["article_id"], "issue_id": blocks[0]["issue_id"],
                   "page_start": blocks[0]["page_number"], "page_end": blocks[-1]["page_number"]}
        with patch.object(source_components, "layout_groups", return_value=(group,)):
            return align_units.align_article_generic(article, blocks)

    def test_rukai_song_title_and_editorial_notice_do_not_shift_translations(self) -> None:
        lyrics = self.aligned("Kita3_p015_modern-song-title-and-verses")
        self.assertEqual(len(lyrics), 4)
        self.assertEqual(lyrics[0]["formosan_unit_clean"], "tolrisi")
        self.assertEqual(lyrics[0]["chinese_unit_clean"], "活該")
        self.assertEqual(lyrics[3]["chinese_unit_clean"], "活該 我的個性就想要啃噬")
        commentary = self.aligned("Kita3_p015_song-commentary-paragraph")
        self.assertEqual(len(commentary), 1)
        self.assertIn("lo patolita ’ina omale cengele", commentary[0]["formosan_unit_clean"])
        self.assertTrue(commentary[0]["chinese_unit_clean"].endswith("當時萬山人的霸氣。"))
        notice = source_components.reviewed_components(self.blocks["Kita3_p015_b022"])
        self.assertEqual([part["reviewed_role"] for part in notice], ["metadata"])

    def test_rukai_internal_superscript_keeps_the_printed_word_adjacency(self) -> None:
        block = self.blocks["Kita3_p017_b017"]
        self.assertIn("olriho’o10kaimite", block["clean_text"])
        parts = source_components.reviewed_components(block)
        self.assertEqual(parts[0]["clean_text"], "olriho’okaimite ka taapa’idhedhedhemaeta,")

    def test_thao_poem_translation_ends_before_the_publication_notice(self) -> None:
        blocks = [b for bid, b in self.blocks.items() if bid.startswith("Kita3_p023_")]
        article = {"article_id": "kita_03_004", "issue_id": "Kita3", "page_start": 23, "page_end": 23}
        units = align_units.align_article_generic(article, blocks)
        stanza = next(u for u in units if u["formosan_unit_clean"].startswith("ya miqaqdup"))
        self.assertEqual(stanza["chinese_unit_clean"], "閉眼再回首， 來生願相逢在部落。")
        self.assertFalse(any("著作權法" in u["chinese_unit_clean"] for u in units))

    def test_interview_translation_continues_across_the_page_turn(self) -> None:
        units = self.aligned("toxsvxsvxtx03_p014_interview-source-types")
        written = next(unit for unit in units if unit["formosan_unit_clean"].startswith("o vatvatek do vakong"))
        self.assertTrue(written["chinese_unit_clean"].startswith("書面語料則來自"))
        self.assertTrue(written["chinese_unit_clean"].endswith("據統計的效益。"))
        self.assertEqual((written["page_number_start"], written["page_number_end"]), (14, 15))
        oral = next(unit for unit in units if unit["formosan_unit_clean"].startswith("tovisan:"))
        self.assertTrue(oral["formosan_unit_clean"].startswith("tovisan: o ya macizakes do ya"))
        self.assertTrue(oral["chinese_unit_clean"].endswith("逐字稿並進行華語翻譯。"))

    def test_usage_heading_is_separate_from_explanation_and_alternative_answer(self) -> None:
        units = self.aligned("toxsvxsvxtx03_p069_negation-usage-and-profile")
        heading = next(unit for unit in units if unit["formosan_unit_clean"] == "’okik")
        self.assertEqual(heading["chinese_unit_clean"], "")
        explanation = next(unit for unit in units if "SikoSa’ ray" in unit["formosan_unit_clean"])
        self.assertTrue(explanation["chinese_unit_clean"].startswith("通常使用在狀態的陳述"))
        answers = [unit for unit in units if unit["chinese_unit_clean"] == "我剛吃飽，我不餓。"]
        self.assertEqual(len(answers), 2)
        self.assertNotEqual(answers[0]["form_component_ids"], answers[1]["form_component_ids"])
        self.assertEqual(answers[1]["variant_of"], answers[0]["form_component_ids"][0])
        self.assertTrue(answers[1]["formosan_unit_clean"].startswith("ya:o baba:aw Sanbaba:ok"))

    def test_two_interview_columns_keep_questions_and_response_continuations(self) -> None:
        units = self.aligned("toxsvxsvxtx03_p024_website-interview-columns")
        usage = next(unit for unit in units if unit["formosan_unit_clean"].startswith("Macingav: Solopaku"))
        self.assertEqual(usage["chinese_unit_clean"], "問 : 族語 E 樂園成立至今，使用情形如何？")
        experience = next(unit for unit in units if unit["formosan_unit_clean"].startswith("Macingav: Ihan"))
        self.assertTrue(experience["formosan_unit_clean"].endswith("sinkukuza?"))
        self.assertIn("印象 深刻", experience["chinese_unit_clean"])
        continuation = next(unit for unit in units if "Maqa minhamu mapatas" in unit["formosan_unit_clean"])
        self.assertTrue(continuation["chinese_unit_clean"].endswith("共同努力一起推動族語的場域。"))
        self.assertNotIn("問 :", continuation["chinese_unit_clean"])
        plans = self.aligned("toxsvxsvxtx03_p025_website-planning-columns")
        learners = next(unit for unit in plans if unit["formosan_unit_clean"].startswith("Opa maqa"))
        self.assertTrue(learners["formosan_unit_clean"].endswith("mopa ta miliskin kukuza."))
        self.assertTrue(learners["chinese_unit_clean"].startswith("由於網站使用者相當多元"))

    def test_marriage_prose_translation_and_colored_morpheme_glosses(self) -> None:
        units = self.aligned("toxsvxsvxtx02_p037_marriage-paragraph-continuation")
        self.assertEqual(len(units), 1)
        self.assertIn("相愛相顧", units[0]["chinese_unit_clean"])
        self.assertTrue(units[0]["chinese_unit_clean"].endswith("人生才變得更有意義！"))
        self.assertNotIn("哥林多", units[0]["chinese_unit_clean"])
        analysis = self.aligned("toxsvxsvxtx02_p037_marriage-word-analysis")[0]
        self.assertEqual(analysis["chinese_unit_clean"], "夫妻")
        self.assertEqual(analysis["words"][0]["morphemes"], [
            {"form": "ms", "translation": "盼望、轉變"},
            {"form": "dungus", "translation": "意義、意思、目標"},
        ])

    def test_meeting_template_preserves_printed_blanks_and_readings(self) -> None:
        units = self.aligned("toxsvxsvxtx01_p031_meeting-template")
        self.assertEqual([u["formosan_unit_clean"].count("________") for u in units], [1, 1, 4, 2, 0])
        self.assertEqual([u["chinese_unit_clean"].count("________") for u in units], [1, 1, 4, 2, 0])
        self.assertEqual(units[1]["variant_of"], units[0]["form_component_ids"][0])
        blocks = [self.blocks[f"toxsvxsvxtx01_p032_b{n:03}"] for n in [5, 6, 16, 18]]
        article = {"article_id": "tsvt_01_007", "issue_id": "toxsvxsvxtx01", "page_start": 32, "page_end": 32}
        following = align_units.align_article_generic(article, blocks)
        self.assertEqual(len(following), 3)
        self.assertTrue(all(u["formosan_unit_clean"].count("________") == 1 for u in following))
        self.assertTrue(all(u["chinese_unit_clean"].count("________") == 1 for u in following))

    def test_roster_retains_bilingual_introduction_and_roles(self) -> None:
        units = self.aligned("toxsvxsvxtx01_p010_roster-roles")
        self.assertEqual([u["chinese_unit_clean"] for u in units], ["原語會第一屆名單如下:", "董事:", "監察人:"])
        header = self.blocks["toxsvxsvxtx01_p031_b015"]
        self.assertEqual(source_components.reviewed_components(header), [])

    def test_board_rosters_keep_bilingual_roles_at_both_occurrences(self) -> None:
        first = self.aligned("toxsvxsvxtx04_p014_board-roster-labels")
        second = self.aligned("toxsvxsvxtx04_p015_board-roster-labels")
        self.assertEqual([u["chinese_unit_clean"] for u in first],
                         ["原語會第一屆董監事名單", "第一屆", "董事", "監察人"])
        self.assertEqual([u["chinese_unit_clean"] for u in second[:4]],
                         ["原語會第二屆董監事名單", "第二屆", "董事", "監察人"])
        self.assertNotEqual(first[2]["form_component_ids"], second[2]["form_component_ids"])
        self.assertTrue(second[-1]["formosan_unit_clean"].endswith("2024 qamisan 9 buan."))
        self.assertEqual(second[-1]["chinese_unit_clean"], "第二屆董監事名單更新時間：2024 年 9 月")

    def test_staff_labels_belong_to_the_separate_tsou_section(self) -> None:
        groups = ["toxsvxsvxtx03_p010_staff-page-labels", "toxsvxsvxtx03_p011_staff-departments"]
        units = [unit for name in groups for unit in self.aligned(name)]
        self.assertTrue(all(unit["article_id"] == "tsvt_03_019" for unit in units))
        self.assertEqual(len(units), 6)
        self.assertIn(("’oyona yahioa", "工作站"), [(u["formosan_unit_clean"], u["chinese_unit_clean"]) for u in units])
        self.assertTrue(units[-1]["formosan_unit_clean"].endswith("buacou"))
        self.assertEqual([u["chinese_unit_clean"] for u in units[-3:]], ["研究發展組", "教育推廣組", "認證測驗組"])

    def test_revitalization_headings_do_not_take_body_translations(self) -> None:
        units = self.aligned("toxsvxsvxtx01_p053_revitalization-subheadings")
        self.assertEqual(len(units), 2)
        self.assertEqual([u["chinese_unit_clean"] for u in units],
                         ["Kowanyama 族語復興， 與傳統文化及智慧串接", "讓學生們在他們的語言文化中， 感受到強大而自豪地身份認同"])
        blocks = [self.blocks[f"toxsvxsvxtx01_p053_b{n:03}"] for n in [8, 9, 10]]
        article = {"article_id": "tsvt_01_013", "issue_id": "toxsvxsvxtx01", "page_start": 53, "page_end": 53}
        paragraphs = align_units.align_article_generic(article, blocks)
        self.assertEqual(len(paragraphs), 3)
        self.assertTrue(all(u["chinese_unit_clean"] for u in paragraphs))
        self.assertTrue(all(u["source_segment"] in [1, 2, 3] for u in paragraphs))

    def test_animation_title_and_profile_are_separate_pairs(self) -> None:
        units = self.aligned("toxsvxsvxtx02_p084_animation-title-and-profile")
        self.assertEqual(len(units), 4)
        self.assertEqual((units[3]["formosan_unit_clean"], units[3]["chinese_unit_clean"]), ("MalasTakbanuaz", "巒群布農語"))
        self.assertEqual(units[1]["formosan_unit_clean"], "Ispakisniap")
        self.assertEqual(units[1]["chinese_unit_clean"], "小檔案")
        self.assertNotIn("qaningu1", units[0]["formosan_unit_clean"])
        self.assertIn("故宮", units[2]["formosan_unit_clean"])
        self.assertNotEqual(units[0]["chinese_unit_clean"], units[2]["chinese_unit_clean"])

    def test_ai_process_title_precedes_numbered_panels(self) -> None:
        units = self.aligned("toxsvxsvxtx04_p085_ai-process-introduction")
        self.assertEqual(len(units), 6)
        self.assertEqual(units[0]["chinese_unit_clean"], "族語 AI 翻譯計畫")
        self.assertIn("2022-2026", units[1]["formosan_unit_clean"])
        self.assertEqual(units[2]["chinese_unit_clean"], "需求討論")
        self.assertEqual(units[3]["formosan_unit_clean"], "huygian tu saipilan tu pakingkiwan")
        self.assertEqual(units[3]["source_notes"], "流程 2。")
        self.assertTrue(units[4]["formosan_unit_clean"].startswith("temingaR"))
        self.assertTrue(units[5]["formosan_unit_clean"].startswith("semangi"))

    def test_chart_labels_recover_digits_without_merging_adjacent_words(self) -> None:
        units = self.aligned("toxsvxsvxtx03_p034_website-statistics")
        daily = next(unit for unit in units if unit["chinese_unit_clean"] == "幾乎每天")
        self.assertEqual(daily["formosan_unit_clean"], "Tasdiqanin")
        weekly = next(unit for unit in units if unit["formosan_unit_clean"].startswith("Tastu’islongqu’an"))
        self.assertEqual(weekly["chinese_unit_clean"], "每週 1～3次")
        self.assertIn("asip", [unit["formosan_unit_clean"] for unit in units])
        self.assertIn("sadu bazbaz", [unit["formosan_unit_clean"] for unit in units])

    def test_visible_source_word_and_code_switched_names_survive_alignment(self) -> None:
        units = self.aligned("toxsvxsvxtx03_p093_puyuma-media-introduction")
        introduction = next(unit for unit in units if unit["formosan_unit_clean"].startswith("cuwalray"))
        # The page prints mitatulus (e-book pp. 93 and 97); a July override to
        # suwan was wrong. Maintainer, 2026-12-13 (card r10-puyuma-word):
        # "Delete the two hand overrides (as printed)".
        self.assertIn("kana mitatulus i", introduction["formosan_unit_clean"])
        self.assertNotIn("mitatulus1", introduction["formosan_unit_clean"])
        self.assertNotIn("suwan", introduction["formosan_unit_clean"])
        self.assertIn("阿 光", introduction["formosan_unit_clean"])
        self.assertTrue(introduction["chinese_unit_clean"].endswith("臺灣文化。"))
        vocabulary = self.aligned("toxsvxsvxtx03_p097_vocabulary")
        dog = next(unit for unit in vocabulary if unit["formosan_unit_clean"] == "mitatulus")
        self.assertEqual(dog["chinese_unit_clean"], "狗仔、跟蹤")

    def test_chart_counts_keep_shared_numerals_and_repeated_source_rows(self) -> None:
        units = self.aligned("toxsvxsvxtx04_p035_examination-higher-level-charts")
        repeated = [unit for unit in units if unit["formosan_unit_clean"] == "368 ku umase"]
        self.assertEqual(len(repeated), 2)
        self.assertEqual([unit["chinese_unit_clean"] for unit in repeated], ["368 人", "368 人"])
        self.assertNotEqual(repeated[0]["form_component_ids"], repeated[1]["form_component_ids"])
        self.assertIn("2021", repeated[0]["source_notes"])
        self.assertIn("2022", repeated[1]["source_notes"])
        restored = next(unit for unit in units if unit["formosan_unit_clean"] == "184 ku umase")
        self.assertEqual(restored["chinese_unit_clean"], "184 人")
        self.assertIn("2024年第1次", [unit["chinese_unit_clean"] for unit in units])


if __name__ == "__main__":
    unittest.main()
