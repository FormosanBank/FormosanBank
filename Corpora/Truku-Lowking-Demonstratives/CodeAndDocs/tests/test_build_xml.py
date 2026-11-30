from __future__ import annotations

import copy
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "CodeAndDocs"))

import build_xml  # noqa: E402
import linguistic_extract  # noqa: E402
import source_inventory  # noqa: E402


@unittest.skipUnless(
    build_xml.SOURCE_PDF.exists() and linguistic_extract.SOURCE_TEXT.exists(),
    "private dissertation evidence is not present",
)
class LowkingExtractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        text = build_xml.run_pdftotext()
        cls.records, cls.rejected = build_xml.parse_pages(text)

    def test_complete_appendix_counts(self) -> None:
        # every printed appendix line, repeats and Mandarin-only turns included;
        # only the four "m…" lines are left out
        self.assertEqual(len(self.records), 270)
        self.assertEqual(len(self.rejected), 4)
        self.assertFalse(
            any("duplicate_form" in record.flags for record in self.rejected)
        )

    def test_all_records_have_stable_source_line_locators(self) -> None:
        self.assertTrue(all(record.pdf_lines for record in self.records))
        self.assertTrue(all(record.pdf_lines for record in self.rejected))

    def test_narrative_uncertainty_is_preserved_without_false_split(self) -> None:
        record = next(
            record
            for record in self.records
            if record.pdf_lines == "290.22"
            and build_xml.display_form(record.form).startswith("Mkla")
        )
        self.assertEqual(
            build_xml.display_form(record.form),
            "Mkla [UNCLEAR] wada qduriq da.",
        )

    def test_uncertain_candidate_is_preserved(self) -> None:
        record = next(
            record
            for record in self.records
            if record.pdf_lines == "293.6" and record.speaker == "A1"
        )
        self.assertEqual(
            build_xml.display_form(record.form),
            "angal kingal ka henuk ey, qarit dega[UNCERTAIN], powsa brah bi hini.",
        )

    def test_fully_unclear_turns_are_retained(self) -> None:
        game_1 = next(
            record
            for record in self.records
            if record.pdf_lines == "294.23" and record.speaker == "B1"
        )
        game_13 = next(
            record
            for record in self.records
            if record.pdf_lines == "296.31" and record.speaker == "B8"
        )
        self.assertEqual(build_xml.display_form(game_1.form), "[UNCLEAR]")
        self.assertEqual(build_xml.display_form(game_13.form), "[UNCLEAR]")

    def test_slash_reading_keeps_uncertainty_on_correct_variants(self) -> None:
        record = next(
            record
            for record in self.records
            if record.pdf_lines == "295.4" and record.speaker == "A1"
        )
        self.assertEqual(
            build_xml.display_form(record.form),
            "ay[UNCERTAIN] niqan kinal ka tereya bilaq ga",
        )
        self.assertEqual(
            [build_xml.display_form(value) for value in record.alternates],
            ["ay[UNCERTAIN] niqan kinal ka tereya bilaq hega[UNCERTAIN]"],
        )

    def test_repeated_dialogue_turns_survive_source_extraction(self) -> None:
        repeated_iq = [
            record
            for record in self.records
            if record.source_id.startswith("game_design")
            and build_xml.display_form(record.form) == "iq."
        ]
        self.assertGreaterEqual(len(repeated_iq), 8)
        self.assertEqual(len({record.pdf_lines for record in repeated_iq}), len(repeated_iq))

    def test_texts_and_dialogues_are_not_folded(self) -> None:
        lines = build_xml.number_appendix(copy.deepcopy(self.records))
        ids = [record.record_id for record in lines]
        self.assertEqual(len(ids), 270)
        self.assertEqual(sum(re.fullmatch(r"appendix_s\d{4}", value) is not None for value in ids), 233)
        self.assertEqual(sum("repeated_line" in record.flags for record in lines), 25)
        # the tracked ledger holds the same lines with the same ids
        ledger = build_xml.load_appendix_report(build_xml.REPORT_PATH)
        self.assertEqual(ids, [record.record_id for record in ledger])

    def test_last_source_turn_is_retained(self) -> None:
        record = next(
            record
            for record in self.records
            if record.pdf_lines == "298.9" and record.speaker == "A5"
        )
        self.assertEqual(record.form, "kiya da ha.")

    def test_complete_main_text_extraction(self) -> None:
        records, missing = linguistic_extract.extract_main_records(
            linguistic_extract.load_source_text()
        )
        self.assertEqual(missing, [])
        self.assertEqual(len(records), 411)
        self.assertEqual(
            sum(
                any(item.language == "zho" for item in record.translations)
                for record in records
            ),
            363,
        )
        self.assertEqual(
            sum(
                any(item.language == "eng" for item in record.translations)
                for record in records
            ),
            9,
        )
        # 3,720 since the parser reads gloss lines continued after a footnote and
        # one-character glosses (port audit cards D1-D3)
        self.assertEqual(sum(len(record.words) for record in records), 3720)
        self.assertEqual(
            sum(
                len(word.morphemes)
                for record in records
                for word in record.words
            ),
            3394,  # port audit D1-D3: glosses continued after a footnote, one-character glosses
        )

    def test_main_text_duplicates_are_traceably_consolidated(self) -> None:
        records, _ = linguistic_extract.extract_main_records(
            linguistic_extract.load_source_text()
        )
        retained, occurrences = build_xml.consolidate_main_records(records)
        # 411 extracted - 21 folded repeats; dialogue turns are never folded
        # (main_consolidated_occurrences.csv lists exactly the 21).
        self.assertEqual(len(retained), 390)
        self.assertEqual(len(occurrences), 21)
        self.assertTrue(
            all(
                any(record.stable_id == canonical_id for record in retained)
                for canonical_id, _ in occurrences
            )
        )

    def test_known_main_text_records_preserve_tiers(self) -> None:
        records, _ = linguistic_extract.extract_main_records(
            linguistic_extract.load_source_text()
        )
        by_id = {record.stable_id: record for record in records}
        self.assertEqual(
            by_id["table1_1_niyi"].translations[0].text,
            "This dog.",
        )
        self.assertEqual(
            by_id["table1_1_kehaya"].form,
            "kehaya ka kenpera’an na.",
        )
        self.assertEqual(by_id["ex008_b"].form, "lukus mu")
        self.assertTrue(by_id["ex068_r1"].form.startswith("Rmngaw "))
        self.assertEqual(
            by_id["ex005_a"].segmented,
            "m-imah qsiya ka tama",
        )
        self.assertEqual(
            by_id["ex021_turn03"].translations[0].text,
            "還活著嗎？那位奶奶？",
        )
        self.assertEqual(by_id["ex021_turn03"].speaker, "A")
        self.assertEqual(len(by_id["ex064_r1"].words), 47)
        self.assertTrue(
            by_id["ex049_r1"].form.startswith(
                "Yaasa bilaq balay ka pngrah"
            )
        )
        self.assertEqual(
            by_id["ex049_r1"].translations[0].text,
            "由於星球很小，又轉得很快，所以那裡的一天只有一分鐘這麼長。"
            "點燈人就辛苦地不斷點燈、熄燈。",
        )
        self.assertEqual(
            by_id["ex017_turn01"].form,
            "Gaga su hmuya?",
        )
        self.assertEqual(
            by_id["ex017_turn01"].alternate_forms,
            ["Ga su hmuya?"],
        )
        self.assertEqual(
            by_id["ex048_r4"].words[-1].gloss,
            "<主事焦點>如何",
        )
        self.assertEqual(by_id["ex116_turn02"].words[0].gloss, "BC")
        self.assertNotRegex(by_id["ex070_r1"].gloss, r"(?<!\S)\d{1,3}(?!\S)")
        self.assertNotIn("ex072_r3", by_id)
        self.assertNotIn("ex086_r2", by_id)
        for form in ("dga", "kido", "kida", "kika", "hido", "hida"):
            self.assertIn(f"table3_11_{form}", by_id)
        self.assertIn("ex063_r1", by_id)
        self.assertIn("ex092_a", by_id)
        self.assertIn("ex092_b_turn02", by_id)
        self.assertIn("ex178_a", by_id)
        self.assertEqual(by_id["ex116_turn01"].source_kind, "numbered_dialogue")
        self.assertEqual(by_id["ex174_r1"].pdf_page, 243)

    def test_source_only_surfaces_use_exact_reviewed_decisions(self) -> None:
        records, _ = linguistic_extract.extract_main_records(
            linguistic_extract.load_source_text()
        )
        by_id = {record.stable_id: record for record in records}
        decisions = linguistic_extract.ORIGINAL_SENTENCE_DECISION_ROWS
        self.assertEqual(len(decisions), 21)
        for record_id, decision in decisions.items():
            record = by_id[record_id]
            self.assertEqual(record.form, decision["surface"])
            self.assertEqual(
                record.alternate_forms,
                decision["alternate_surfaces"],
            )
            self.assertEqual(decision["review_status"], "source_checked")
            self.assertNotRegex(record.form, r"[-=<>]")

        with self.assertRaisesRegex(ValueError, "expected_source mismatch"):
            linguistic_extract.reviewed_surface(
                "ex008_b",
                38,
                "lukus-mu",
            )
        self.assertFalse(
            hasattr(linguistic_extract, "reconstruct_surface_from_analysis")
        )

    def test_generated_xml_has_complete_corpus_shape(self) -> None:
        xml_path = (
            ROOT
            / "XML/Truku/lowking_2019_truku_demonstratives.xml"
        )
        root = ET.parse(xml_path).getroot()
        sentences = root.findall("S")
        # Reviewed build: ledgers + the student's review + the maintainer's
        # adjudication (CodeAndDocs/apply_review.py), then the standard gloss tier.
        self.assertEqual(len(sentences), 773)  # appendix_s0154 left out (port audit card D5)
        self.assertEqual(
            sum(item.attrib["id"].startswith("appendix_") for item in sentences),
            309,  # appendix_s0154 left out (D5)
        )
        self.assertEqual(len(root.findall(".//W")), 3831)  # + D1, D2 word tiers
        self.assertEqual(len(root.findall(".//M")), 4384)
        self.assertEqual(root.findall("S/TRANSL[@kindOf]"), [])
        self.assertEqual(
            {
                value.attrib.get("kindOf")
                for value in root.findall(".//W/TRANSL") + root.findall(".//M/TRANSL")
            },
            {"original", "standard"},
        )
        by_id = {sentence.attrib["id"]: sentence for sentence in sentences}
        self.assertEqual(
            by_id["ex005_a"].find("TRANSL").text,
            "爸爸（在）喝水。",
        )
        self.assertIn("pdf_page_36", by_id["ex005_a"].attrib["source"])
        self.assertIsNotNone(
            by_id["appendix_s0009"].find("FORM/UNCLEAR")
        )
        self.assertEqual(
            by_id["ex005_a"].find("W/FORM[@kindOf='original']").text,
            "m-imah",
        )
        self.assertEqual(
            by_id["ex068_r1"].find("W/FORM[@kindOf='original']").text,
            "r<m>ngaw",
        )
        word_notes = {value.attrib["notes"] for value in root.findall(".//W/FORM[@notes]")}
        self.assertLessEqual(
            {
                "uncertain",
                "loanword (English)",
                "loanword (Japanese)",
                "loanword (Mandarin)",
                "loanword (Saisiyat)",
                "possibly a Japanese loanword (book: 日語?)",
            },
            word_notes,
        )
        self.assertEqual(len(word_notes), 12)  # + the round-11 notes and the round-13 "da" note (CodeAndDocs/review/review_adjudication.tsv)
        kehenu_translations = by_id["table1_1_kehenu"].findall("TRANSL")
        self.assertEqual(
            [value.text for value in kehenu_translations],
            [
                "How much is his bigness?",
                "How much is his tallness?",
                "How big is he?",
                "How tall is he?",
            ],
        )
        self.assertEqual(
            [value.attrib.get("ver") for value in kehenu_translations],
            [None, "alt", "alt", "alt"],
        )
        for sentence in sentences:
            for form in sentence.findall("FORM"):
                if sentence.attrib["id"] == "ex068_r1" and form.attrib["kindOf"] == "original":
                    # The book prints R<m>ngaw in the sentence line; the student
                    # kept it (card tp-misprint: original as printed).
                    continue
                self.assertNotRegex(
                    "".join(form.itertext()),
                    r"[-=<>*/()]",
                    (sentence.attrib["id"], form.attrib["kindOf"]),
                )
                self.assertNotRegex(
                    form.attrib.get("notes", ""),
                    r"Source segmentation:|Source word notation:|"
                    r"Additional source occurrence:|unaligned source",
                )

        source_pages = [
            int(
                re.match(
                    r"\d+",
                    sentence.attrib["source"].split("pdf_page_", 1)[1],
                ).group()
            )
            for sentence in sentences
        ]
        self.assertEqual(source_pages, sorted(source_pages))

    def test_mixed_content_serialization_preserves_position(self) -> None:
        element = ET.Element("FORM", {"kindOf": "original"})
        build_xml.set_mixed_content(
            element,
            f"before {build_xml.UNCLEAR_MARKER} middle "
            f"{build_xml.UNCLEAR_MARKER} after",
        )
        self.assertEqual(element.text, "before ")
        self.assertEqual(len(element.findall("UNCLEAR")), 2)
        self.assertEqual(element.findall("UNCLEAR")[0].tail, " middle ")
        self.assertEqual(element.findall("UNCLEAR")[1].tail, " after")

    def test_page_inventory_covers_the_complete_pdf(self) -> None:
        poppler_text, mupdf_text = source_inventory.extract_text_layers()
        inventory = source_inventory.build_inventory(poppler_text, mupdf_text)
        self.assertEqual(len(inventory), 298)
        self.assertEqual(
            [item.pdf_page for item in inventory],
            list(range(1, 299)),
        )
        self.assertEqual(inventory[19].printed_page, "1")
        self.assertEqual(inventory[289].printed_page, "271")

    def test_page_inventory_marks_known_missing_main_text_data(self) -> None:
        poppler_text, mupdf_text = source_inventory.extract_text_layers()
        inventory = source_inventory.build_inventory(poppler_text, mupdf_text)
        by_page = {item.pdf_page: item for item in inventory}
        for page in (23, 24, 36, 73, 150, 180, 220, 228, 266):
            self.assertTrue(by_page[page].truku_data_present, page)
        self.assertFalse(by_page[280].truku_data_present)
        self.assertEqual(
            sum(item.manually_reviewed for item in inventory if item.truku_data_present),
            205,
        )
        self.assertEqual(sum(item.produced_xml_records for item in inventory), 163)


if __name__ == "__main__":
    unittest.main()


class ForbiddenWordTests(unittest.TestCase):
    """POL-017: (*X) means X is forbidden; it must never become a word."""

    def test_only_starred_alternatives_give_nothing(self) -> None:
        self.assertEqual(build_xml.canonical_word_forms("(*ka)"), ("", []))

    def test_unstarred_alternative_is_kept(self) -> None:
        self.assertEqual(build_xml.canonical_word_forms("ka/*ki"), ("ka", []))
