from __future__ import annotations

import csv
import hashlib
import re
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "CodeAndDocs"))

import audit_source_alignment
import build_xml


def read_csv(name: str) -> list[dict[str, str]]:
    with (ROOT / "CodeAndDocs" / name).open(
        newline="", encoding="utf-8-sig"
    ) as handle:
        return list(csv.DictReader(handle))


class GraviusPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.retained = read_csv("extraction_report.csv")
        cls.rejected = read_csv("rejected_lines.csv")

    def test_source_hashes_are_stable(self) -> None:
        expected = {
            "gravius_1662_formulier_des_christendoms_beginning_97.pdf": (
                "d288c7de90c415162e326f39f434a023d24895b8ad5fd10b26d125f4f1e2caa9"
            ),
            "gravius_card_patar_merged.pdf": (
                "a0826e6f90b1cbaf7c680a64464529fdceb94e4f2e62c70b292f02eca2c5937c"
            ),
        }
        available = {
            name: ROOT / "Private/source" / name
            for name in expected
            if (ROOT / "Private/source" / name).is_file()
        }
        self.assertIn(len(available), {0, len(expected)})
        for name, path in available.items():
            with self.subTest(name=name):
                observed = hashlib.sha256(path.read_bytes()).hexdigest()
                self.assertEqual(observed, expected[name])

    def test_all_source_ocr_rows_are_accounted_for(self) -> None:
        self.assertEqual(len(self.retained), 8231)
        self.assertEqual(len(self.rejected), 1075)
        duplicate_rows = [
            row
            for row in self.rejected
            if "duplicate_normalized_source_line" in row["flags"].split(";")
        ]
        self.assertEqual(len(duplicate_rows), 213)
        self.assertEqual(len(self.retained) + len(self.rejected), 9306)
        self.assertEqual(
            audit_source_alignment.rejected_row_failures(
                self.rejected, self.retained
            ),
            [],
        )

    def test_round5_record_set(self) -> None:
        """Maintainer rulings, 2026-12-14: the repeated scan page and the page
        furniture are left out, the restored printed lines are in, repeated
        lines are kept, and labels from continuation PDF page 69 on are one
        spread lower."""
        records, counts = build_xml.frozen_records()
        self.assertEqual(
            counts,
            {"applied": 8119, "furniture": 111, "repeated_page": 61, "restored": 616, "split": 3, "reordered": 7},
        )
        by_id = {record.s_id: record for record in records}
        self.assertEqual(len(by_id), len(records))
        self.assertNotIn("s6313", by_id)  # first record of the repeated scan page
        self.assertNotIn("s0024", by_id)  # running header
        self.assertEqual(by_id["s0032a"].text, "omi.")
        self.assertIn("restored", by_id["s0032a"].source)
        self.assertIn("ni sitanang-en", by_id["s3363"].text)
        # Folio labels (round 8): C069L is folio 111 verso, C067L folio 110 verso;
        # the repeated scan C068 between them takes no folio of its own.
        self.assertIn(":left:folio_111v:", by_id["s6375"].source)
        self.assertIn(":left:folio_110v:", by_id["s6259"].source)
        sources = {source.key: source for source in build_xml.SOURCES}
        checked_on_scans = [  # (scan page, folio number the book prints there)
            ("beginning", 12, "2r"), ("beginning", 30, "20r"), ("beginning", 54, "44r"),
            ("patar_continuation", 1, "45r"), ("patar_continuation", 40, "84r"),
            ("patar_continuation", 67, "111r"), ("patar_continuation", 69, "112r"),
            ("patar_continuation", 101, "144r"),
        ]
        for key, page, folio in checked_on_scans:
            self.assertEqual(sources[key].folio(page, "right"), folio)
        self.assertEqual(sources["beginning"].folio(12, "left"), "1v")
        self.assertEqual(sources["patar_continuation"].folio(1, "left"), "44v")
        self.assertFalse(any("printed_page_" in record.source for record in records))
        self.assertGreater(sum(record.text == "Hahei." for record in records), 1)
        order = [record.s_id for record in records]
        self.assertEqual(order[order.index("s0509") + 1], "s0509a")  # 'ki' before 'Tatouhko.'
        self.assertEqual(order[order.index("s0509a") + 1], "s0510")
        for first, second in (("s1352", "s1351"), ("s2447", "s2446"), ("s2750", "s2749"), ("s3780", "s3779"), ("s5410", "s5409"), ("s6836", "s6835"), ("s7783", "s7782")):
            self.assertEqual(order[order.index(first) + 1], second)
        # Round 6: a record that OCR glued across a skipped record is cut at its
        # first printed line break, and its later lines follow the skipped record.
        for glued, skipped, first, rest in (
            ("s2094", "s2093", "Kaoumang ka milligh-al-appa-", "Tou 'tbli-au mytta Loumoulough"),
            ("s3174", "s3173", "Oumhga-enhou ta mang ki Pa-", "Ta kabatoung-an ki ymmid ki"),
            ("s5919", "s5918", "Oumhga-en-hou kaua ka mah-",
             "mou-rbo tou kæuaghan ka myhka-qua myddarynnouh, dou äoussi ki na"),
        ):
            self.assertEqual(order[order.index(glued) + 1 : order.index(glued) + 3], [skipped, f"{skipped}a"])
            self.assertEqual(by_id[glued].text, first)
            self.assertEqual(by_id[f"{skipped}a"].text, rest)
            self.assertIn(f"split: the later printed line(s) of {glued}", by_id[f"{skipped}a"].source)

    def test_six_rendered_source_checks_are_frozen_in_reports(self) -> None:
        expected_forms = {
            ("beginning", "12", "left", "1"): "Patar ki Tua-mfing",
            ("beginning", "54", "right", "22"): "Tou kattouro ki wae'i",
            ("patar_continuation", "1", "left", "11"): "Kaoumang ta anna",
            ("patar_continuation", "52", "left", "9"): (
                "ki Paoul ki hala ki kareummaert"
            ),
            ("patar_continuation", "66", "right", "29"): (
                "Soofou ka te'igua tow Soulat ki"
            ),
            ("patar_continuation", "102", "left", "12"): (
                "yddlarynnoug-an, Amen"
            ),
        }
        observed = {
            (
                row["source_key"],
                row["pdf_page"],
                row["side"],
                row["line_index"],
            ): row["source_line"]
            for row in self.retained
        }
        for key, form in expected_forms.items():
            with self.subTest(source=key):
                self.assertEqual(observed[key], form)

    def test_brackets_and_slashes(self) -> None:
        root = ET.parse(
            ROOT / "XML/Siraya/gravius_1662_formulier_des_christendoms.xml"
        ).getroot()
        forms = [element.text or "" for element in root.findall("S/FORM[@kindOf='original']")]
        translations = [element.text or "" for element in root.iter("TRANSL")]
        # Brackets printed in the Siraya text are kept (maintainer, 2026-12-14:
        # "Keep them (update the repo's test)"); the shared cleaner writes [ ]
        # as ( ). Slashes, the Dutch comma, stay confined to the Dutch.
        self.assertFalse(any("/" in text for text in forms))
        # Seven cross-reference letters ("letter (a)") are printed in both
        # columns and kept in both (maintainer, 2026-12-15, review page round
        # 10: "B: Put the letter back in both columns in these 7 only").
        self.assertEqual(sum(text.count("(") for text in forms), 124)
        self.assertEqual(sum(text.count(")") for text in forms), 124)
        self.assertEqual(sum(text.count("/") for text in translations), 2342)
        self.assertEqual(sum(text.count("(") for text in translations), 125)
        self.assertEqual(sum(text.count(")") for text in translations), 125)
        # Spacing around punctuation in the Siraya is uniform (maintainer, 2026-12-15,
        # review page round 11: "A: Make the Siraya spacing uniform, as in the Dutch:
        # no space before , ; : ? ! . ) and one space after , ; : (104 S)").
        all_forms = [element.text or "" for element in root.findall("S/FORM")]
        self.assertFalse([text for text in all_forms if re.search(r"\s[,;:?!.)]", text)])
        self.assertFalse([text for text in all_forms if re.search(r"[,;:](?=[^\W\d_]|['(])", text)])
        # No OCR residue of footnote numbers (".12", "A3") in the Dutch as read.
        footnote_pattern = re.compile(r"(?<!\d)\.\d+|[A-Za-z]\d+")
        self.assertFalse(any(footnote_pattern.search(text) for text in translations))

    def test_blocks(self) -> None:
        """One S per block of the printed page, with the Dutch read from the page
        images (maintainer, 2026-12-14, review page round 7: "A: one record per
        block")."""
        root = ET.parse(
            ROOT / "XML/Siraya/gravius_1662_formulier_des_christendoms.xml"
        ).getroot()
        sentences = root.findall("S")
        self.assertEqual(len(sentences), 2953)
        dutch = {s.get("id"): s.find("TRANSL").text for s in sentences if s.find("TRANSL") is not None}
        self.assertEqual(len(dutch), 2952)
        self.assertNotIn("s6832", dutch)  # the Dutch prints only the Bible reference
        self.assertEqual(dutch["s0009"], "En weet ghy niet/ dat ghy uwes selfs niet en zijt?")
        self.assertEqual(dutch["s1970"], "Hoe is dan de Sone Godts mensche geworden?")
        # A word broken at the foot of a page is joined across the page break
        # (C042R ends 'op=', C043L goes on 'geweckt').
        self.assertIn("Christus uyt den dooden opgeweckt is", dutch["s4845"])
        # A catchword is not text: 'ge=' / catchword 'nade.' / next page 'nade.'.
        self.assertTrue(dutch["s3962"].endswith("maer nae genade."))
        # Folio 1 recto is restored (maintainer, 2026-12-15, review page round 9:
        # "A: Restore folio 1 (7 blocks, as shown)"); its last block runs on to
        # folio 1 verso, joining 'ver=' and 'heerlickt'.
        self.assertEqual(sentences[0].get("id"), "s0000a")
        self.assertIn(":folio_1r:", sentences[0].get("source"))
        self.assertEqual(dutch["s0000c"], "Welck is uwen eenigen Troost/ in leven ende sterven?")
        self.assertIn("soo verheerlickt van Godt", dutch["s0000g"])
        self.assertNotIn("s0002", dutch)  # now inside the s0000g block
        records, _ = build_xml.frozen_records()
        blocks, counts = build_xml.build_blocks(records)
        self.assertEqual(counts, {"blocks": 2953, "with_dutch": 2952, "dutch_without_siraya": 0})
        self.assertEqual([block.s_id for block in blocks], [s.get("id") for s in sentences])

    def test_source_only_tier_ownership(self) -> None:
        root = ET.parse(
            ROOT / "XML/Siraya/gravius_1662_formulier_des_christendoms.xml"
        ).getroot()
        # Standard tier = a copy of the original (maintainer, 2026-12-14: "Copy the
        # original into a standard tier") less the line-break hyphens of words the
        # book prints unbroken only without it (review page round 7: "B: drop it in
        # the standard tier where only the unhyphenated form is printed"); no PHON.
        changed = dropped = 0
        for sentence in root.findall("S"):
            originals = [form.text for form in sentence.findall("FORM[@kindOf='original']")]
            standards = [form.text for form in sentence.findall("FORM[@kindOf='standard']")]
            self.assertEqual(len(originals), 1, sentence.get("id"))
            self.assertEqual(len(standards), 1, sentence.get("id"))
            self.assertEqual(standards[0].replace("-", ""), originals[0].replace("-", ""), sentence.get("id"))
            changed += standards[0] != originals[0]
            dropped += originals[0].count("-") - standards[0].count("-")
        self.assertEqual((changed, dropped), (873, 1110))
        by_id = {s.get("id"): s.find("FORM[@kindOf='standard']").text for s in root.findall("S")}
        self.assertTrue(by_id["s0009"].endswith("â-moumi kamado-an?"))  # printed kama-/do-an
        self.assertIn("ni-kapatei-an", by_id["s0052"])  # also printed unbroken with both hyphens
        self.assertFalse(root.findall(".//PHON"))
        self.assertTrue(
            all(
                "kindOf" not in translation.attrib
                for sentence in root.findall("S")
                for translation in sentence.findall("TRANSL")
            )
        )


if __name__ == "__main__":
    unittest.main()
