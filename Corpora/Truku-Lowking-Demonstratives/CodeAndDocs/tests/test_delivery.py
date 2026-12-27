from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "CodeAndDocs"))

import apply_review  # noqa: E402
import build_xml  # noqa: E402
import verify_reviewed_delivery  # noqa: E402
import xml.etree.ElementTree as ET  # noqa: E402


class ReviewedDeliveryTests(unittest.TestCase):
    def test_reviewed_ledger_counts(self) -> None:
        appendix = build_xml.load_appendix_report(build_xml.REPORT_PATH)
        raw_main = build_xml.load_linguistic_report(
            build_xml.LINGUISTIC_REPORT_PATH,
            build_xml.INTERLINEAR_TIERS_PATH,
        )
        main, consolidated = build_xml.consolidate_main_records(raw_main)
        self.assertEqual((len(appendix), len(raw_main), len(main)), (270, 411, 390))
        # 21 repeated example sentences and re-quoted passages stay folded; the
        # 17 repeated dialogue turns are their own records (2026-11-29).
        self.assertEqual(len(consolidated), 21)
        built_appendix, built_main = build_xml.ledger_records()
        # + 16 examples the extractor does not reach (CodeAndDocs/added_examples.json)
        self.assertEqual(len(built_main), 406)
        # texts and dialogues are not folded: 233 numbered lines, 25 repeated
        # lines and 12 Mandarin-only turns (lettered ids), all in the ledger
        self.assertEqual(len(built_appendix), 270)
        self.assertEqual(sum("repeated_line" in record.flags for record in appendix), 25)
        self.assertEqual(len(build_xml.load_appendix_report(build_xml.REJECTED_PATH)), 4)
        self.assertEqual(sum(len(record.words) for record in raw_main), 3720)  # port audit D1-D3
        self.assertEqual(
            sum(
                len(word.morphemes)
                for record in raw_main
                for word in record.words
            ),
            3395,  # port audit D1-D3; +1: s<em>kuxul split in two (maintainer 2026-12-16, card 2)
        )

    def test_canonical_xml_matches_all_reviewed_immutable_tiers(self) -> None:
        self.assertEqual(verify_reviewed_delivery.verify()[3], [])

    def test_delivery_has_no_legacy_xml_tree(self) -> None:
        self.assertFalse((ROOT / "Final_XML").exists())

    def test_source_pdf_is_only_under_private(self) -> None:
        # The source PDF is kept in this repo, under Private/, "so that it won't go
        # into FormosanBank" (maintainer, 2026-11-29): no PDF anywhere else.
        result = subprocess.run(
            ["git", "-c", "core.quotepath=false", "ls-files", "*.pdf", "*.PDF"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        outside = [path for path in result.stdout.splitlines() if not path.startswith("Private/")]
        self.assertEqual(outside, [])


class ReviewApplicationTests(unittest.TestCase):
    """The student's review and the maintainer's rulings (apply_review.py)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.by_id = {
            sentence.attrib["id"]: sentence
            for sentence in ET.parse(verify_reviewed_delivery.XML_PATH).getroot().findall("S")
        }

    def original(self, sentence_id: str) -> str:
        return apply_review.inner(self.by_id[sentence_id].find("FORM[@kindOf='original']"))

    def test_stale_review_row_is_refused(self) -> None:
        root = ET.Element("TEXT")
        sentence = ET.SubElement(root, "S", {"id": "x1"})
        ET.SubElement(sentence, "FORM", {"kindOf": "original"}).text = "Nii o kana."
        states = {"x1": apply_review.read_state(sentence)}
        row = {"record": "x1", "field": "sentence", "was": "Nii kana.", "now": "Nii o kana!"}
        with self.assertRaises(apply_review.ReviewError):
            apply_review.apply_corrections(states, [row])

    def test_book_text_overrules_her_slips(self) -> None:
        # appendix_s0125 is now one S per sentence (_s1.._s3).
        self.assertEqual(self.original("appendix_s0125_s1"), "Narat 右邊.")
        words = [
            apply_review.inner(word.find("FORM[@kindOf='original']"))
            for word in self.by_id["ex147_turn01"].findall("W")
        ]
        # 65 W: hici-un and the clitic after it are one W (clitic_merges.tsv).
        self.assertEqual(len(words), 65)
        self.assertEqual(words[43], "hici-un =ta")
        self.assertEqual(words[60:63], ["wowkanpawcen", "aji", "kla"])

    def test_structural_rulings(self) -> None:
        for removed in ("table3_11_dga", "ex032_schema", "ex176_schema", "ex153_turn03", "appendix_s0125"):
            self.assertNotIn(removed, self.by_id)
        for added in ("appendix_s0180a", "table1_1_kiya_v2", "ex012_c_v2", "ex019_d_v4", "ex153_turn03_s2"):
            self.assertIn(added, self.by_id)
        self.assertEqual(self.original("appendix_s0180a"), "Iq, 好.")
        suhi = self.by_id["ex153_turn03_s2"].findall("W")[2]
        self.assertEqual(suhi.attrib["id"], "ex153_turn03_s2w003")
        self.assertIsNotNone(suhi.find("TRANSL[@kindOf='original']/UNCLEAR"))

    def test_uncertainty_and_loanword_notes(self) -> None:
        legi = self.by_id["appendix_s0150_s1"].findall("W")[1].find("FORM[@kindOf='original']")
        self.assertEqual((legi.text, legi.attrib.get("notes")), ("legi", "uncertain"))
        self.assertNotIn("(??)", self.original("appendix_s0150_s1"))
        bike = self.by_id["ex100_turn01_s1"].findall("W")[5].find("FORM[@kindOf='original']")
        self.assertEqual((bike.text, bike.attrib.get("notes")), ("jidensya,", "loanword (Japanese)"))

    def test_corrections_are_in_the_original_tier(self) -> None:
        # Maintainer 2026-11-29: corrections go in the original tier; the standard
        # tier is never hand-edited.
        self.assertEqual(self.original("ex014_b"), "Ga hmrapas hiya ka ngiyaw na.")
        form = self.by_id["ex138_turn01"].find("FORM[@kindOf='original']")
        self.assertIn("Truku seuxal.", apply_review.inner(form))
        self.assertIn("sexual", form.attrib.get("notes", ""))

    def test_gloss_parenthesis_survives_morpheme_split(self) -> None:
        glosses = [
            value.text
            for value in self.by_id["ex100_turn01_s1"].findall(".//M/TRANSL[@kindOf='original']")
        ]
        # M glosses carry no boundary hyphen (maintainer 2026-11-29, "Drop it from M glosses (as other corpora)")
        self.assertIn("背(東西)", glosses)
        self.assertNotIn("-背(東西", glosses)


if __name__ == "__main__":
    unittest.main()
