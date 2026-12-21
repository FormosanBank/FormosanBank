"""The standard gloss of the genitive and possessive words (maintainer, 2026-12-21).

CodeAndDocs/standard_glosses.tsv lists, per word form and gloss wording, the standard gloss;
scripts/add_standard_glosses.py writes it on the word and, where the word has one M that is the same
morpheme, on that M. These tests check that the step writes exactly what the table says and nothing
else: no word outside the table gets a standard gloss, and no standard gloss differs from its row.
"""

from __future__ import annotations

import csv
import sys
import unittest
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
XML = ROOT.parent / "XML/Paiwan/Paiwan_Yedda_Blog.xml"
DICTIONARY = ROOT.parent / "XML/Paiwan/Paiwan_Yedda_Blog_Dictionary.xml"
TABLE = ROOT / "standard_glosses.tsv"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

sys.path.insert(0, str(ROOT / "scripts"))
import add_standard_glosses as step  # noqa: E402


def standards(el):
    return ["".join(t.itertext()) for t in el.findall("TRANSL") if t.get("kindOf") == "standard"]


def word(form, gloss, morphemes=(), wid="W1"):
    w = ET.Element("W", {"id": wid})
    ET.SubElement(w, "FORM", {"kindOf": "original"}).text = form
    if gloss is not None:
        ET.SubElement(w, "TRANSL", {XML_LANG: "eng", "kindOf": "original"}).text = gloss
    for i, m in enumerate(morphemes, 1):
        el = ET.SubElement(w, "M", {"id": f"{wid}M{i}"})
        ET.SubElement(el, "FORM", {"kindOf": "original"}).text = m
    return w


def run(words, rows):
    root = ET.Element("TEXT")
    s = ET.SubElement(root, "S")
    for w in words:
        s.append(w)
    table = {(r[0], r[1]): dict(zip(step.COLUMNS, r + ("basis",))) for r in rows}
    plan, unmatched, problems, uncovered = step.apply(root, table)
    for w, gloss, ms, standard in plan:
        if gloss is not None:
            step.add_standard(w, gloss, standard)
        for m in ms:
            step.add_standard(m, None, standard)
    return root, unmatched, problems, uncovered


class StepTests(unittest.TestCase):
    ROW = ("ku", "my, 1st person singular GEN", "ku", "1SG.GEN")

    def test_word_and_its_single_morpheme_get_the_gloss(self):
        root, unmatched, problems, _ = run([word("ku", self.ROW[1], ["ku"])], [self.ROW])
        w = root.find(".//W")
        self.assertEqual((standards(w), standards(w.find("M")), unmatched, problems), (["1SG.GEN"], ["1SG.GEN"], [], []))

    def test_word_in_an_unparsed_sentence_gets_no_morpheme(self):
        root, *_ = run([word("ku", self.ROW[1])], [self.ROW])
        w = root.find(".//W")
        self.assertEqual(standards(w), ["1SG.GEN"])
        self.assertIsNone(w.find("M"))

    def test_same_form_with_another_wording_is_untouched(self):
        root, unmatched, problems, uncovered = run(
            [word("ku", self.ROW[1], ["ku"], "W1"), word("ku", "my, genitive personal pronoun", ["ku"], "W2"),
             word("ku", "I", ["ku"], "W3")], [self.ROW])
        w1, w2, w3 = root.iter("W")
        self.assertEqual(standards(w1), ["1SG.GEN"])
        self.assertEqual(standards(w2) + standards(w2.find("M")) + standards(w3) + standards(w3.find("M")), [])
        # the unlisted wording that names a case is reported; the one that does not is not
        self.assertEqual([u[0] for u in uncovered], ["W2"])

    def test_same_wording_on_another_form_is_untouched(self):
        root, *_ = run([word("su", self.ROW[1], ["su"])], [self.ROW])
        self.assertEqual(standards(root.find(".//W")), [])

    def test_prefix_on_a_longer_word_goes_on_the_morpheme_only(self):
        row = ("tja-kai", "our language. tja 'our, 1st person plural GEN prolitic'; kai 'language'.", "tja", "1PL.GEN")
        root, unmatched, problems, _ = run([word("tja-kai", row[1], ["tja", "kai"])], [row])
        w = root.find(".//W")
        tja, kai = w.findall("M")
        self.assertEqual((standards(w), standards(tja), standards(kai), problems), ([], ["1PL.GEN"], [], []))

    def test_free_pronoun_split_in_two_gets_a_word_gloss_only(self):
        row = ("ni-madju", "his or her, 3rd person singular GEN", "ni-madju", "3SG.GEN")
        root, *_ = run([word("ni-madju", row[1], ["ni", "madju"])], [row])
        w = root.find(".//W")
        self.assertEqual(standards(w), ["3SG.GEN"])
        self.assertEqual([standards(m) for m in w.findall("M")], [[], []])

    def test_row_that_matches_nothing_is_reported(self):
        _, unmatched, _, _ = run([word("ku", "I", ["ku"])], [self.ROW])
        self.assertEqual(unmatched, [("ku", self.ROW[1])])

    def test_row_with_nowhere_to_write_is_a_problem(self):
        row = ("tja-kai", "our language", "tja", "1PL.GEN")
        _, _, problems, _ = run([word("tja-kai", "our language")], [row])
        self.assertEqual(len(problems), 1)


class PublishedFileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TABLE.open(encoding="utf-8", newline="") as handle:
            cls.rows = {(r["form"], r["gloss"]): r for r in csv.DictReader(handle, delimiter="\t")}
        cls.root = ET.parse(XML).getroot()
        # the per-item registry runs after the table: a genitive the free translation shows to be a possessor
        registry = Path(__file__).resolve().parents[4] / "Glossing" / "ItemRegistry" / "YeddaPalemeqBlog.tsv"
        with registry.open(encoding="utf-8", newline="") as handle:
            cls.reglossed = {r["element"]: (r["find"], r["replace"]) for r in csv.DictReader(handle, delimiter="\t")}

    def test_every_standard_gloss_is_its_rows_and_no_other_exists(self):
        written = Counter()
        for w in self.root.iter("W"):
            gloss = step.original_gloss(w)
            text = "".join(gloss.itertext()) if gloss is not None else None
            row = self.rows.get((step.original_form(w).lower(), text))
            for el in [w] + w.findall("M"):
                for standard in standards(el):
                    self.assertIsNotNone(row, f"{el.get('id')}: standard gloss {standard!r} with no table row")
                    expected = row["standard"]
                    if el.get("id") in self.reglossed:
                        expected = expected.replace(*self.reglossed[el.get("id")])
                    self.assertEqual(standard, expected, el.get("id"))
                    self.assertEqual(step.letters(step.original_form(el)), step.letters(row["morpheme"]), el.get("id"))
                    written[el.tag] += 1
            if row is not None:
                self.assertTrue(standards(w) or any(standards(m) for m in w.findall("M")), w.get("id"))
        self.assertEqual(dict(written), {"W": 302, "M": 261})

    def test_every_row_is_used(self):
        seen = set()
        for w in self.root.iter("W"):
            gloss = step.original_gloss(w)
            if gloss is not None:
                seen.add((step.original_form(w).lower(), "".join(gloss.itertext())))
        self.assertEqual([k for k in self.rows if k not in seen], [])
        self.assertEqual(len(self.rows), 151)

    def test_rows_follow_the_ruling(self):
        """possessive -> POSS, GEN / genitive -> GEN, nima -> who.POSS, "of, belonging to, GEN" -> POSS; never both
        words in one gloss."""
        for (form, gloss), row in self.rows.items():
            poss = "possessiv" in gloss.lower()
            self.assertFalse(poss and step.NAMES_CASE.sub("", gloss.lower().replace("possessiv", "")) != gloss.lower().replace("possessiv", ""),
                             f"{form}: gloss names both words")
            if step.letters(form) == "nima":
                self.assertEqual(row["standard"], "who.POSS")
            elif "belonging to, GEN" in gloss:      # card ydd-check-r7: "of, belonging to, GEN -> POSS"
                self.assertEqual(row["standard"], "POSS")
            else:
                self.assertTrue(row["standard"].endswith("POSS" if poss else "GEN"), (form, gloss, row["standard"]))

    def test_dictionary_file_has_no_standard_gloss(self):
        root = ET.parse(DICTIONARY).getroot()
        self.assertEqual([t for t in root.iter("TRANSL") if t.get("kindOf") == "standard"], [])


if __name__ == "__main__":
    unittest.main()
