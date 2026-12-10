from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET
from copy import deepcopy
from pathlib import Path

from fix_ferrell import classify_marks, load_glottal_overrides
from normalize_sentence_standards import (
    DEFAULT_DECISIONS,
    strip_source_annotation,
    apply_decision,
    current_punctuation,
    load_decisions,
    load_optional_variants,
    normalize,
    optional_original_forms,
)
from scripts.apply_translation_brackets import remove_bracket
from scripts.paiwan_source import normalized_letters, parse_docx


ROOT = Path(__file__).resolve().parents[1]
XML_ROOT = Path(os.environ.get("PAIWAN_XML_ROOT", ROOT / "XML")).resolve()
REPORTS_ROOT = Path(os.environ.get("PAIWAN_REPORTS_ROOT", ROOT / "reports")).resolve()
SOURCE_ROOT = Path(os.environ.get("PAIWAN_SOURCE_ROOT", ROOT)).resolve()
COPYRIGHT = "CC BY-NC 4.0"
MARKERS = "-=<>~()"
LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def direct(element: ET.Element, tag: str, kind: str) -> str:
    values = element.findall(f"{tag}[@kindOf='{kind}']")
    if len(values) != 1 or values[0].text is None:
        raise AssertionError(f"missing direct {kind} {tag} in {element.get('id')}")
    return values[0].text


def read_tsv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def xml_hashes(root: Path) -> dict[str, str]:
    return {
        str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*.xml"))
    }


class CorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.load_village_tables()
        cls.paths = sorted(XML_ROOT.rglob("*.xml"))
        cls.roots = {path.name: ET.parse(path).getroot() for path in cls.paths}
        cls.sentences = {
            (filename, sentence.get("id", "")): sentence
            for filename, root in cls.roots.items()
            for sentence in root.findall("S")
        }
        cls.decisions = load_decisions(DEFAULT_DECISIONS)
        cls.decisions_by_id = {row["sentence_id"]: row for row in cls.decisions}
        cls.optional = load_optional_variants()

    def test_inventory_and_global_ids(self) -> None:
        self.assertEqual(len(self.paths), 100)
        counts = {"TEXT": 0, "S": 0, "W": 0, "M": 0}
        identifiers: list[str] = []
        for root in self.roots.values():
            for element in root.iter():
                if element.tag in counts:
                    counts[element.tag] += 1
                if element.get("id"):
                    identifiers.append(element.get("id", ""))
        self.assertEqual(counts, {"TEXT": 100, "S": 2921, "W": 24556, "M": 36938})
        self.assertEqual(len(identifiers), 64515)
        self.assertEqual(len(set(identifiers)), len(identifiers))

    def test_root_metadata_and_rights_are_complete(self) -> None:
        xml_lang = "{http://www.w3.org/XML/1998/namespace}lang"
        for root in self.roots.values():
            self.assertEqual(root.get(xml_lang), "pwn")
            self.assertEqual(root.get("copyright"), COPYRIGHT)
            for attribute in ("id", "citation", "BibTeX_citation", "source", "dialect"):
                self.assertTrue(root.get(attribute), (root.get("id"), attribute))

    def test_every_exact_surface_decision_is_applied(self) -> None:
        self.assertEqual(len(self.decisions), 16)
        for row in self.decisions:
            sentence = self.sentences[(row["file"], row["sentence_id"])]
            expected_original = row["original_form"]
            optional = self.optional.get(row["sentence_id"])
            if optional is not None:
                expected_original, _omitted = optional_original_forms(row, optional)
            actual_original = direct(sentence, "FORM", "original")
            allowed_originals = {
                expected_original,
                current_punctuation(expected_original),
            }
            # apply_manual_corrections.py has since removed the source's "(?)"
            # annotation from the original FORM (recording it in notes), so the
            # reviewed source form may still carry it.
            allowed_originals |= {
                strip_source_annotation(value) for value in set(allowed_originals)
            }
            self.assertIn(actual_original, allowed_originals)
            corrected_standard = row["corrected_standard_form"]
            if current_punctuation(
                expected_original
            ) != expected_original and actual_original == current_punctuation(
                expected_original
            ):
                corrected_standard = current_punctuation(corrected_standard)
            self.assertEqual(direct(sentence, "FORM", "standard"), corrected_standard)
            standard_phon = direct(sentence, "PHON", "standard")
            self.assertFalse(any(marker in standard_phon for marker in MARKERS))
        self.assertFalse(
            any(
                root.findall(".//FORM[@kindOf='alternate']")
                for root in self.roots.values()
            )
        )

    def test_source_hyphens_stay_in_the_original_tier_only(self) -> None:
        # Ferrell 1.6 gives three interlinear levels. The plain-text first
        # line, which becomes the S FORM, legitimately carries hyphens, and
        # the original tier keeps every one of them. A hyphen is a
        # segmentation marker, not a letter of the standard orthography, so
        # the standard tier carries none -- the blanket pipeline strips them
        # and standard_surface_decisions.tsv no longer puts them back.
        with_hyphen_original = [
            sentence.get("id")
            for sentence in self.sentences.values()
            if "-" in direct(sentence, "FORM", "original")
        ]
        with_hyphen_standard = [
            sentence.get("id")
            for sentence in self.sentences.values()
            if "-" in direct(sentence, "FORM", "standard")
        ]
        self.assertEqual(len(with_hyphen_original), 153)
        self.assertEqual(with_hyphen_standard, [])

        originals = [
            direct(sentence, "FORM", "original") for sentence in self.sentences.values()
        ]
        self.assertTrue(any("Yisu-sama" in value for value in originals))
        self.assertTrue(any("pakazua-u" in value for value in originals))

        # Parenthesised uncertainty is resolved out of the standard tier.
        for sentence in self.sentences.values():
            standard = direct(sentence, "FORM", "standard")
            self.assertNotIn("(", standard)
            self.assertNotIn(")", standard)

    def test_optional_tokens_are_complete_sentence_variants(self) -> None:
        self.assertEqual(len(self.optional), 5)
        for sentence_id, optional in self.optional.items():
            row = self.decisions_by_id[sentence_id]
            primary = self.sentences[(row["file"], sentence_id)]
            omitted_id = optional["omitted_sentence_id"]
            omitted = self.sentences[(row["file"], omitted_id)]
            included_original, omitted_original = optional_original_forms(row, optional)
            primary_original = direct(primary, "FORM", "original")
            punctuation_cleaned = current_punctuation(
                included_original
            ) != included_original and primary_original == current_punctuation(
                included_original
            )
            self.assertIn(
                primary_original,
                {included_original, current_punctuation(included_original)},
            )
            expected_omitted = (
                current_punctuation(omitted_original)
                if punctuation_cleaned
                else omitted_original
            )
            expected_alternate = (
                current_punctuation(row["alternate_standard_form"])
                if punctuation_cleaned
                else row["alternate_standard_form"]
            )
            self.assertEqual(direct(omitted, "FORM", "original"), expected_omitted)
            self.assertEqual(direct(omitted, "FORM", "standard"), expected_alternate)
            primary_translation = primary.find("TRANSL")
            omitted_translation = omitted.find("TRANSL")
            self.assertIsNotNone(primary_translation)
            self.assertIsNotNone(omitted_translation)
            # The variant's English is the full sentence's. Their notes match
            # too, except a note the full sentence carries on the optional
            # word, which the variant -- lacking that word -- carries on its
            # English instead (011S75: "we", possibly "I", on aken).
            self.assertEqual(primary_translation.text, omitted_translation.text)
            self.assertEqual(
                {key: value for key, value in primary_translation.attrib.items() if key != "notes"},
                {key: value for key, value in omitted_translation.attrib.items() if key != "notes"},
            )
            primary_notes = (primary_translation.get("notes") or "").split("; ")
            omitted_notes = (omitted_translation.get("notes") or "").split("; ")
            word_notes = {
                part
                for word in primary.findall("W")
                for form in word.findall("FORM")
                for part in (form.get("notes") or "").split("; ")
            }
            extra = [part for part in omitted_notes if part not in primary_notes]
            self.assertEqual([part for part in primary_notes if part not in omitted_notes], [])
            for part in extra:
                self.assertIn(part, word_notes, omitted_id)
            for element in omitted.iter():
                if element.tag in {"S", "W", "M"}:
                    self.assertTrue(element.get("id", "").startswith(omitted_id))

    def test_direct_text_and_analysis_tiers_remain_distinct(self) -> None:
        sentence = self.sentences[("PaiwanCh2_001.xml", "001S9")]
        word = sentence.findall("W")[1]
        self.assertEqual(direct(sentence, "FORM", "original").split()[1], "pakazua-u")
        self.assertEqual(direct(word, "FORM", "original"), "pa-maka-zua-u")
        self.assertEqual(
            [direct(morpheme, "FORM", "standard") for morpheme in word.findall("M")],
            ["pa", "maka", "zua", "u"],
        )

    def test_uppercase_ferrell_retroflex_preserves_case(self) -> None:
        sentence = self.sentences[("PaiwanCh2_033.xml", "033S11")]
        self.assertIn("Draqadraqa", direct(sentence, "FORM", "standard"))
        word = sentence.findall("W")[-1]
        self.assertEqual(direct(word, "FORM", "standard"), "Draqadraqa")
        self.assertEqual(
            direct(word.findall("M")[0], "FORM", "standard"), "Draqadraqa"
        )

    def test_added_and_recovered_source_material(self) -> None:
        self.assertIn(("PaiwanCh2_091.xml", "091S0"), self.sentences)
        for row in read_tsv(ROOT / "data" / "recovered_final_words.tsv"):
            filename = f"PaiwanCh2_{row['sentence_id'][:3]}.xml"
            sentence = self.sentences[(filename, row["sentence_id"])]
            word = sentence.findall("W")[-1]
            self.assertEqual(word.get("id"), row["word_id"])
            self.assertTrue(direct(word, "FORM", "original"))
            self.assertEqual(
                normalized_letters(direct(sentence, "FORM", "original").split()[-1]),
                normalized_letters(row["word"]),
            )

    def test_reviewed_translation_repairs(self) -> None:
        for row in read_tsv(ROOT / "data" / "translation_note_extractions.tsv"):
            sentence = next(
                value
                for (filename, sentence_id), value in self.sentences.items()
                if sentence_id == row["sentence_id"]
            )
            translation = sentence.find("TRANSL")
            self.assertIsNotNone(translation)
            self.assertFalse(
                (translation.text or "").endswith(row["source_translation_suffix"])
            )
            self.assertIn(row["note_attribute"], translation.get("notes", ""))

        correction = read_tsv(
            ROOT / "data" / "translation_punctuation_corrections.tsv"
        )[0]
        sentence = self.sentences[("PaiwanCh2_057.xml", correction["sentence_id"])]
        # The repaired English is where the reviewed bracket rows start
        # (apply_translation_brackets.py): applied in order, they give the
        # published English.
        with (ROOT / "data" / "translation_brackets.tsv").open(encoding="utf-8", newline="") as handle:
            bracket_rows = [
                row
                for row in csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")
                if row["sentence"] == correction["sentence_id"]
            ]
        self.assertEqual(len(bracket_rows), 2)
        english = correction["corrected_translation"]
        for row in bracket_rows:
            english = remove_bracket(english, row["bracket"]).strip()
        self.assertEqual(sentence.findtext("TRANSL"), english)
        self.assertEqual(
            correction["corrected_translation"].count("("),
            correction["corrected_translation"].count(")"),
        )

    def test_missing_source_gloss_is_left_unglossed_not_invented(self) -> None:
        sentence = self.sentences[("PaiwanCh2_078.xml", "078S4")]
        word = next(
            item for item in sentence.findall("W") if item.get("id") == "078S4W19"
        )
        final_morpheme = word.findall("M")[-1]

        # The source has four form units but only three gloss units. The final
        # -i is published with no TRANSL at all: an absent gloss is the honest
        # record of an absent source gloss, where a "?" would be a gloss this
        # project invented. The W TRANSL carries the source gloss verbatim and
        # its notes attribute is what says the gap is deliberate.
        self.assertEqual(final_morpheme.get("id"), "078S4W19M0c")
        self.assertEqual(final_morpheme.findall("TRANSL"), [])
        self.assertEqual(
            final_morpheme.find("FORM[@kindOf='original']").text, "i"
        )

        word_translation = word.find("TRANSL")
        self.assertEqual(word_translation.text, "do<qal>-plant")
        self.assertEqual(word_translation.get("kindOf"), "original")
        self.assertEqual(
            word_translation.get("notes"),
            "No source gloss was supplied for final -i.",
        )
        # The source's gloss; the standard tier adds a derived second one.
        self.assertEqual(
            len([t for t in word.findall("TRANSL") if t.get("kindOf") != "standard"]), 1
        )

        # No "?" of our own in this word. "?" is a real gloss in this source
        # -- it writes one for morphemes it cannot identify, 337 times -- so
        # an invented "?" here would have been indistinguishable from them.
        self.assertNotIn("?", word_translation.text)
        for morpheme in word.findall("M"):
            for translation in morpheme.findall("TRANSL"):
                self.assertNotIn("?", translation.text or "")

        # It is the only unglossed morpheme in the corpus.
        unglossed = [
            element.get("id", "")
            for root in self.roots.values()
            for element in root.iter()
            if element.tag == "M" and not element.findall("TRANSL")
        ]
        self.assertEqual(unglossed, ["078S4W19M0c"])

    def test_question_marks_are_not_read_as_the_glottal_letter(self) -> None:
        """In Ferrell's orthography ``?`` is the glottal letter and the question mark.

        A ``?`` directly before a letter is the letter (``sa?a``, ``?aming``), as
        is the one reviewed exception in data/question_mark_glottals.tsv; every
        other ``?`` is a question mark, which stays ``?`` in the standard FORM
        and is silent in both PHON tiers. An apostrophe (only the two loanword
        ones remain) is the standard orthography's glottal letter.
        """
        overrides = load_glottal_overrides()
        checked = 0
        for name, root in self.roots.items():
            extra = self.village_glottal_letters(name)
            for element in root.iter():
                if element.tag not in {"S", "W", "M"}:
                    continue
                originals = element.findall("FORM[@kindOf='original']")
                if len(originals) != 1 or not originals[0].text:
                    continue
                original = originals[0].text
                positions = overrides.get(element.get("id"), set()) if element.tag == "S" else set()
                marks = classify_marks(original, positions)
                glottal = marks.count("glottal")
                question = marks.count("question")
                apostrophe = marks.count("apostrophe")
                village = sum(original.lower().count(letter) for letter in extra)
                label = element.get("id")
                standard = direct(element, "FORM", "standard")
                self.assertEqual(standard.count("?"), question, label)
                self.assertEqual(standard.count("'"), glottal + apostrophe, label)
                self.assertEqual(
                    direct(element, "PHON", "original").count("ʔ"), glottal + village, label
                )
                self.assertEqual(
                    direct(element, "PHON", "standard").count("ʔ"), glottal + apostrophe, label
                )
                checked += bool(glottal or question or apostrophe)
        self.assertGreater(checked, 200)
        self.assertEqual(
            classify_marks(direct(self.sentences[("PaiwanCh2_037.xml", "037S14")], "FORM", "original"),
                           overrides["037S14"]),
            ["glottal", "question", "question"],
        )

    def village_glottal_letters(self, filename: str) -> list[str]:
        """Letters this text's village table pronounces with a glottal stop (besides ?)."""
        table = self.village_tables.get(filename)
        if table is None:
            return []
        return [letter for letter, value in table.items() if "ʔ" in value and letter != "?"]

    @classmethod
    def load_village_tables(cls) -> None:
        bank = ROOT.parents[2]
        cls.village_tables = {}
        cls.village_names = {}
        for row in read_tsv(ROOT / "data" / "village_orthographies.tsv"):
            path = bank / "Orthographies" / row["orthography"] / "Paiwan.tsv"
            with path.open(encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle, delimiter="\t")
                column = [name for name in reader.fieldnames if name != "letter"][0]
                table = {line["letter"]: line[column] for line in reader}
            first, last = (int(part) for part in row["texts"].split("-"))
            for number in range(first, last + 1):
                cls.village_tables[f"PaiwanCh2_{number:03d}.xml"] = table
                cls.village_names[f"PaiwanCh2_{number:03d}.xml"] = row["village"]

    def test_village_pronunciation_tables(self) -> None:
        """41 texts take their original PHON from their village's table; the rest do not."""
        self.assertEqual(len(self.village_tables), 41)
        reference = {"q": "q", "k": "k", "l": "ɭ", "r": "r", "ḍ": "ɖ"}
        for name, root in self.roots.items():
            table = self.village_tables.get(name)
            phon = " ".join(
                element.text or ""
                for element in root.iter("PHON")
                if element.get("kindOf") == "original"
            )
            standard_phon = " ".join(
                element.text or ""
                for element in root.iter("PHON")
                if element.get("kindOf") == "standard"
            )
            # The standard tier never carries a village value.
            self.assertNotIn("[", standard_phon, name)
            self.assertNotIn("ʁ", standard_phon, name)
            if table is None:
                self.assertNotIn("[", phon, name)
                self.assertNotIn("ʁ", phon, name)
                continue
            changed = {letter: table[letter] for letter in reference if table[letter] != reference[letter]}
            self.assertTrue(changed, name)
            letters = " ".join(
                (element.text or "").lower()
                for element in root.iter("FORM")
                if element.get("kindOf") == "original"
            )
            for letter, value in changed.items():
                if letter not in letters:
                    continue
                if value == "ʔ":
                    # q in B1/B2 villages, k in B4 villages: the letter's own
                    # sound never appears.
                    self.assertNotIn(letter, phon, f"{name} {letter}")
                else:
                    self.assertIn(value, phon, f"{name} {letter}")
        self.assertIn("[ɣ|ɭ]", " ".join(
            element.text or "" for element in self.roots["PaiwanCh2_035.xml"].iter("PHON")
            if element.get("kindOf") == "original"))

    def test_single_quotation_marks_are_double(self) -> None:
        """The book's apostrophe is never the glottal letter (its glottal letter is ?).

        Every single quotation mark became a double one; only the two loanword
        apostrophes, written between two letters, remain.
        """
        kept = []
        for root in self.roots.values():
            for form in root.iter("FORM"):
                # The standard tier writes the glottal letter as ', so only the
                # original tier is checked.
                if form.get("kindOf") != "original":
                    continue
                text = form.text or ""
                for index, char in enumerate(text):
                    if char in "'‘’":
                        self.assertTrue(
                            0 < index < len(text) - 1
                            and text[index - 1].isalpha()
                            and text[index + 1].isalpha(),
                            f"{text!r}",
                        )
                        kept.append(text[max(0, index - 4): index + 4])
        # 086S5 (sentence, word and morpheme: tau'iyu) and 097S3 (kisia'an).
        self.assertEqual(len(kept), 4)
        self.assertEqual(sum("u'iy" in context for context in kept), 3)
        self.assertEqual(sum("a'an" in context for context in kept), 1)

    def test_translation_uncertainty_notes(self) -> None:
        """Every bracketed (?) of a translation is recorded on a word or its sentence."""
        rows = []
        with (ROOT / "data" / "translation_uncertainty.tsv").open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\"))
        self.assertEqual(len(rows), 90)
        word_rows = [row for row in rows if row["word"]]
        self.assertEqual(len(word_rows), 27)
        words = {word.get("id"): word for root in self.roots.values() for word in root.iter("W")}
        for row in word_rows:
            for word_id in row["word"].split(","):
                form = words[word_id].find("FORM[@kindOf='original']")
                self.assertIn(row["note"], form.get("notes") or "", word_id)
        for row in rows:
            # A bare (?) gives "uncertain"; each query with words in it, (?X)
            # or (X?), was reviewed one by one and its note spells it out.
            if row["query"] == "(?)":
                self.assertTrue(row["note"].startswith("uncertain"), row["sentence"])
            else:
                self.assertTrue(
                    row["note"].startswith("The author indicated uncertainty about "),
                    row["sentence"],
                )
        self.assertEqual(sum(row["query"] != "(?)" for row in rows), 14)
        for row in rows:
            if row["word"]:
                continue
            sentence = next(
                value for key, value in self.sentences.items() if key[1] == row["sentence"]
            )
            english = [
                element
                for element in sentence.findall("TRANSL")
                if element.get(LANG) == "eng" and element.get("ver") is None
            ]
            self.assertEqual(len(english), 1, row["sentence"])
            # A quoted English phrase can itself contain "; " (027S1), so the
            # note is looked for as a substring rather than as a split piece.
            self.assertIn(row["note"], english[0].get("notes") or "", row["sentence"])
            # Notes about the English sit on the English, not on the Paiwan line.
            self.assertNotIn(
                row["note"],
                sentence.find("FORM[@kindOf='original']").get("notes") or "",
                row["sentence"],
            )

    def test_translation_brackets(self) -> None:
        """Each reviewed bracket left the English as an alternative TRANSL or a note."""
        with (ROOT / "data" / "translation_brackets.tsv").open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\"))
        self.assertEqual(len(rows), 52)
        self.assertEqual(
            {action: sum(row["action"] == action for row in rows) for action in ("alt", "note", "strip")},
            {"alt": 13, "note": 25, "strip": 14},
        )
        sentences = {key[1]: value for key, value in self.sentences.items()}
        words = {word.get("id"): word for root in self.roots.values() for word in root.iter("W")}
        by_sentence: dict[str, list[dict[str, str]]] = {}
        for row in rows:
            by_sentence.setdefault(row["sentence"], []).append(row)
        for sentence_id, sentence_rows in by_sentence.items():
            sentence = sentences[sentence_id]
            english = [element for element in sentence.findall("TRANSL") if element.get(LANG) == "eng"]
            main = [element for element in english if element.get("ver") is None]
            alternatives = [element.text for element in english if element.get("ver") == "alt"]
            self.assertEqual(len(main), 1, sentence_id)
            # Rows apply in order; the last one's english_after is the result.
            self.assertEqual(main[0].text, sentence_rows[-1]["english_after"], sentence_id)
            self.assertEqual(
                alternatives,
                [row["alternative"] for row in sentence_rows if row["action"] == "alt"],
                sentence_id,
            )
            for row in sentence_rows:
                self.assertNotIn(row["bracket"], main[0].text, sentence_id)
                if row["action"] != "note":
                    continue
                if row["word"]:
                    for word_id in row["word"].split(","):
                        form = words[word_id].find("FORM[@kindOf='original']")
                        self.assertIn(row["note"], form.get("notes") or "", word_id)
                else:
                    self.assertIn(row["note"], main[0].get("notes") or "", sentence_id)
        # No other sentence gained an alternative translation.
        with_alternative = {
            key[1]
            for key, sentence in self.sentences.items()
            if any(element.get("ver") == "alt" for element in sentence.findall("TRANSL"))
        }
        self.assertEqual(with_alternative, {row["sentence"] for row in rows if row["action"] == "alt"})

    def test_paiwan_line_uncertainty_notes(self) -> None:
        """The 11 words the book prints with (?) on its Paiwan line are noted uncertain."""
        with (ROOT / "data" / "source_uncertain_words.tsv").open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle, delimiter="\t"))
        self.assertEqual(len(rows), 11)
        words = {word.get("id"): word for root in self.roots.values() for word in root.iter("W")}
        for row in rows:
            form = words[row["word"]].find("FORM[@kindOf='original']")
            self.assertEqual(form.text, row["word_form"], row["word"])
            self.assertIn("uncertain", (form.get("notes") or "").split("; "), row["word"])
            sentence = next(
                value for key, value in self.sentences.items() if key[1] == row["sentence"]
            )
            notes = sentence.find("FORM[@kindOf='original']").get("notes") or ""
            self.assertIn(f"prints {row['printed']}", notes, row["sentence"])

    def test_source_files_and_parser_inventory_are_pinned(self) -> None:
        expected = {}
        for line in (
            (ROOT / "data" / "source_checksums.sha256")
            .read_text(encoding="utf-8")
            .splitlines()
        ):
            digest, path = line.split(maxsplit=1)
            expected[path] = digest
        for relative, digest in expected.items():
            actual = hashlib.sha256((SOURCE_ROOT / relative).read_bytes()).hexdigest()
            self.assertEqual(actual, digest)

        stories = parse_docx(SOURCE_ROOT / "Paiwan Ch2 Preprocessed.docx")
        self.assertEqual(len(stories), 100)
        self.assertEqual(sum(len(story.sentences) for story in stories), 2916)

    def test_rebuild_reports_pin_inventory_and_id_reconciliation(self) -> None:
        summary = json.loads(
            (REPORTS_ROOT / "rebuild" / "rebuild_summary.json").read_text(
                encoding="utf-8"
            )
        )
        expected = {
            "stories": 100,
            "source_sentences": 2916,
            "optional_variant_sentences": 5,
            "sentences": 2921,
            "words": 24556,
            "morphemes": 36938,
            "published_ids_preserved": 64198,
            "rebuilt_ids": 64515,
            "unglossed_morphemes": 1,
            "recovered_final_words": 9,
        }
        for key, value in expected.items():
            self.assertEqual(summary[key], value, key)
        self.assertEqual(
            len(read_tsv(REPORTS_ROOT / "rebuild" / "gap_inference.tsv")), 228
        )
        self.assertEqual(
            len(read_tsv(REPORTS_ROOT / "rebuild" / "id_reconciliation.tsv")),
            109,
        )

    def test_source_drift_is_rejected(self) -> None:
        row = next(row for row in self.decisions if row["sentence_id"] == "089S4")
        sentence = deepcopy(self.sentences[(row["file"], row["sentence_id"])])
        sentence.find("FORM[@kindOf='original']").text = "changed source"
        with self.assertRaisesRegex(ValueError, "original FORM differs"):
            apply_decision(sentence, row)

    def test_normalization_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir) / "XML"
            shutil.copytree(XML_ROOT, temp_root)
            first = normalize(temp_root, DEFAULT_DECISIONS)
            first_hashes = xml_hashes(temp_root)
            second = normalize(temp_root, DEFAULT_DECISIONS)
            self.assertEqual(first, (16, 0, 0, 0))
            self.assertEqual(second, (16, 0, 0, 0))
            self.assertEqual(xml_hashes(temp_root), first_hashes)


if __name__ == "__main__":
    unittest.main()
