"""What the entry XML must be true of, in the shape of test_entries.py.

test_entries.py asserts things about the parse. These assert the same things
survive the pipeline - build -> clean_xml -> standardize -> add_phonology - and
add the ones that only exist once there is XML: tier pairing, id shape, and
that nothing the schema forbids reached the file.
"""

import collections
import re
import sys
import unittest
from pathlib import Path

from lxml import etree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # the builders, so this file also runs on its own
XML_DIR = Path(__file__).resolve().parents[1] / "XML" / "Thao"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
THAO_ONLY_LETTERS = re.compile(r"[vxVX]")


def load():
    trees = {}
    for path in sorted(XML_DIR.glob("*.xml")):
        trees[path.name] = etree.parse(str(path)).getroot()
    return trees



def w_tokens(text: str) -> list[str]:
    """The W FORMs a sentence FORM yields (build_xml.add_word_tier): whitespace
    tokens with a letter or digit, split at a comma between letters, then
    build_xml.w_form (no commas or edge punctuation in a W FORM)."""
    from build_xml import w_form
    tokens = [t for t in text.split() if re.search(r"\w", t)]
    pieces = [w_form(p) for t in tokens for p in re.split(r"(?<=\w),(?=\w)", t)]
    return [p for p in pieces if re.search(r"\w", p)]

class TestEntryXML(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trees = load()
        assert cls.trees, f"no XML under {XML_DIR}"
        cls.entries = {n: r for n, r in cls.trees.items() if "_entries_" in n}
        cls.examples = {n: r for n, r in cls.trees.items() if "_examples_" in n}
        cls.texts = {n: r for n, r in cls.trees.items() if "_text_" in n}
        cls.all_s = [s for r in cls.trees.values() for s in r.findall("S")]
        # The published tree has three families of file. The five interlinear
        # texts come from the other pipeline and carry their own id and locator
        # shape, so the assertions about entry ids and entry locators are over
        # the dictionary's own sentences (maintainer, 2026-09-11).
        cls.dictionary_s = [
            s
            for name, r in cls.trees.items()
            if "_text_" not in name
            for s in r.findall("S")
        ]

    # -- the file is legal at all ---------------------------------------
    def test_both_families_are_present(self):
        # One file each (maintainer, 2026-12-01: "Nobody is ever going to work
        # with just a subset, so there's no value in breaking them up").
        self.assertEqual(list(self.entries), ["blust_2003_thao_entries_0280_1068.xml"])
        self.assertEqual(list(self.examples), ["blust_2003_thao_examples_0280_1068.xml"])

    def test_no_control_characters(self):
        for name, root in self.trees.items():
            for element in root.iter():
                for value in [element.text] + list(element.attrib.values()):
                    if value and CONTROL.search(value):
                        self.fail(f"{name}: {element.tag} {value[:40]!r}")

    def test_every_text_carries_the_required_metadata(self):
        for name, root in self.trees.items():
            for attribute in ("id", "citation", "BibTeX_citation", "copyright",
                              "source", "glottocode", "dialect"):
                self.assertTrue(root.get(attribute), f"{name} has no @{attribute}")
            self.assertEqual(root.get(XML_LANG), "ssf", name)
            self.assertEqual(root.get("copyright"), "CC BY-NC 4.0", name)

    # -- ids (POL-037) ---------------------------------------------------
    def test_the_five_interlinear_texts_are_published(self):
        """They come from build_xml.py; without them the corpus loses
        Blust's only running prose - 167 sentences and 2,554 interlinear
        word forms."""
        self.assertEqual(len(self.texts), 5, sorted(self.texts))
        text_s = [s for r in self.texts.values() for s in r.findall('S')]
        self.assertEqual(len(text_s), 167)
        for sentence in text_s:
            self.assertRegex(sentence.get('id'), r'^blust-text-t\d{2}-s\d{3}')

    def test_an_id_names_the_page_the_sentence_is_printed_on(self):
        """Not the page its entry opens on.

        A long entry runs over several pages and every sense and example was
        inheriting the first: 2,436 examples and 1,820 senses carried a page
        they are not printed on. Checked against extract_source.py's own
        attribution, which is independent of this parser: 8,211 of 8,214
        examples matched by text now agree, and the three that do not are short
        sentences the book prints twice.

        The counter is therefore shared across the WHOLE build. An entry that
        opens on p.379 sits in the 0280-0379 file, but a sense of it printed on
        p.380 numbers against p.380 - and a per-file counter restarted there and
        collided with the next file's own p.380 ids.
        """
        for sentence in self.dictionary_s:
            page = int(re.search(r"p(\d{4})", sentence.get("id")).group(1))
            self.assertIn(f"printed p. {page};", sentence.get("source"))

    def test_sentence_ids_are_unique_and_shaped(self):
        seen = collections.Counter(s.get("id") for s in self.dictionary_s)
        duplicated = [i for i, n in seen.items() if n > 1]
        self.assertEqual(duplicated, [], duplicated[:5])
        # -qNN is a Thao question quoted inside an "answer to ..."
        # parenthetical, lifted out as a sentence of its own. -rNNN is the
        # record made for a root that has no entry of its own (POL-065).
        pattern = re.compile(r"^blust-(entry-p\d{4}-[sr]|ex-p\d{4}-e)\d{3}(-q\d{2})?$")
        bad = [i for i in seen if not pattern.match(i)]
        self.assertEqual(bad, [], bad[:5])

    def test_word_ids_extend_their_sentence_id(self):
        for sentence in self.dictionary_s:
            for word in sentence.findall("W"):
                self.assertTrue(
                    word.get("id").startswith(sentence.get("id") + "-w"),
                    word.get("id"),
                )
                for morpheme in word.findall("M"):
                    self.assertTrue(
                        morpheme.get("id").startswith(word.get("id") + "-m"),
                        morpheme.get("id"),
                    )

    # -- tiers -----------------------------------------------------------
    def test_every_sentence_has_both_form_tiers(self):
        for sentence in self.dictionary_s:
            kinds = [f.get("kindOf") for f in sentence.findall("FORM")]
            self.assertIn("original", kinds, sentence.get("id"))
            self.assertIn("standard", kinds, sentence.get("id"))

    def test_no_form_is_empty(self):
        for sentence in self.dictionary_s:
            for form in sentence.iter("FORM"):
                self.assertTrue(
                    (form.text or "").strip(),
                    f"{sentence.get('id')} has an empty FORM",
                )

    def test_phonology_pairs_with_every_form(self):
        # POL-003: PHON is machine-owned and follows FORM one for one.
        for sentence in self.dictionary_s:
            for parent in [sentence] + sentence.findall(".//W") + sentence.findall(".//M"):
                # A ver FORM takes no PHON of its own: PHON has no @ver, so a
                # tier has one and it belongs to the base (POL-028).
                forms = [
                    f.get("kindOf") for f in parent.findall("FORM")
                    if not f.get("ver")
                ]
                phons = [p.get("kindOf") for p in parent.findall("PHON")]
                self.assertEqual(sorted(forms), sorted(phons), sentence.get("id"))

    def test_translations_are_english(self):
        for sentence in self.dictionary_s:
            for translation in sentence.findall("TRANSL"):
                self.assertEqual(translation.get(XML_LANG), "eng", sentence.get("id"))
                self.assertTrue((translation.text or "").strip(), sentence.get("id"))

    # -- the content is what it claims to be (test_entries.py's concerns) --
    NOTATION = re.compile(r"[()/~\[\]]")

    def test_every_sentence_has_one_W_per_word(self):
        """No FORM carries lexicographic notation, so no sentence is skipped.

        309 did, and each shape now has a reading: a bracket inside a word
        becomes a ver="alt" FORM, a bracket standing as its own token becomes
        two readings, a slash becomes one reading each. The last five were the
        maintainer's calls of 2026-09-11 - two citation slashes ruled
        typographical, three records whose readings they gave outright.

        Notation in a W FORM is V121 HARD, so this is the property that keeps
        it out, and V148 (a file with some sentences unsegmented) is gone with
        it.
        """
        for sentence in self.dictionary_s:
            form = sentence.find('FORM[@kindOf="original"]')
            self.assertFalse(
                self.NOTATION.search(form.text), f"{sentence.get('id')}: {form.text!r}"
            )
            # A token with no letter or digit is punctuation (Blust's em dash,
            # written with spaces), not a word.
            self.assertEqual(
                len(sentence.findall("W")),
                len(w_tokens(form.text)),
                sentence.get("id"),
            )

    def test_blust_labels_are_word_glosses_on_the_labelled_form(self):
        """Each glossed word carries Blust's label as printed (notes) and its
        dot-joined form (text), and only words that are the labelled form."""
        import build_entry_xml as B
        glossed = 0
        for sentence in self.dictionary_s:
            for word in sentence.findall("W"):
                gloss = word.find('TRANSL[@kindOf="original"]')
                if gloss is None:
                    continue
                glossed += 1
                self.assertEqual(gloss.text, B.label_gloss(gloss.get("notes")),
                                 word.get("id"))
                self.assertIsNotNone(word.find('TRANSL[@kindOf="standard"]'),
                                     word.get("id"))
        self.assertGreater(glossed, 5000)

    def test_the_p376_examples_carry_their_own_pf(self):
        """Blust prints [PF] after each of the six f-in-ariw examples."""
        found = []
        for sentence in self.dictionary_s:
            if not sentence.get("id", "").startswith("blust-ex-p0376-e00"):
                continue
            for word in sentence.findall("W"):
                gloss = word.find('TRANSL[@kindOf="original"]')
                form = word.find('FORM[@kindOf="original"]').text
                if gloss is not None and form.replace("-", "") == "finariw":
                    found.append((gloss.text, gloss.get("notes")))
        self.assertEqual(found, [("PF", "[PF]")] * 6)

    def test_the_morpheme_tier_is_all_or_nothing(self):
        # POL-023 reads the M tier per sentence.
        for sentence in self.dictionary_s:
            words = sentence.findall("W")
            if not words:
                continue
            with_m = [w for w in words if w.findall("M")]
            self.assertIn(len(with_m), (0, len(words)), sentence.get("id"))

    def test_no_structural_marker_leaked_into_a_value(self):
        leak = re.compile(r"\bnotes?\s*:", re.IGNORECASE)
        for sentence in self.dictionary_s:
            for element in list(sentence.iter("FORM")) + list(sentence.iter("TRANSL")):
                self.assertFalse(
                    leak.search(element.text or ""),
                    f"{sentence.get('id')}: {element.text[:50]!r}",
                )

    def test_headwords_do_not_use_letters_thao_lacks(self):
        # `e` and `o` are Thao (names and loanwords); v and x are not.
        offenders = [
            (s.get("id"), s.find('FORM[@kindOf="original"]').text)
            for name, root in self.entries.items() for s in root.findall("S")
            if THAO_ONLY_LETTERS.search(s.find('FORM[@kindOf="original"]').text or "")
        ]
        self.assertEqual(offenders, [], offenders[:5])

    def test_no_new_example_is_a_single_word(self):
        """An example is never one word - a one-word FORM is a truncation.

        There were 49, all truncations: the sentence ran across a printed line
        and only its tail reached the FORM. Reading a Thao run that OPENS an
        indented line as a continuation rather than a new example retired 35 of
        them and took E10 (example with no bold word) from 38 to 0.

        The 14 that remain are real one-word sentences - `cakaw!` "You are
        greedy!", `minu?` "What is it?", `kalhus!` "Go to sleep!" - so the count
        is held, not driven to zero.
        """
        singles = [
            s.get("id") for root in self.examples.values() for s in root.findall("S")
            if len(s.find('FORM[@kindOf="original"]').text.split()) <= 1
        ]
        # 8 now. Six of the fourteen were the same single word published
        # twice: three closed when the dedup began keying the gloss on its
        # words rather than its typesetting (the last was p.415
        # `shan-na-ikahi`, `Wait awhile!` against `wait awhile`), and three
        # more on the maintainer's verdicts in same-form-rulings.json, which
        # folded p.345 `pashi-caycuy`, p.793 `pish-qilha-z` and p.1057
        # `pashi-yakin` into the entries they illustrate.
        self.assertEqual(len(singles), 8, singles[:9])

    def test_every_example_has_a_translation(self):
        # p0835-e006 - `ani yaku ma-min-riqaz atu`, the first defect the
        # maintainer ever reported - is fixed: the book set its English in the
        # definition face, and an indented body line arriving while an example
        # is open and untranslated is now read as that translation.
        #
        # The last one standing was p.887 `tata wa shaba `100\'; tusha wa
        # shaba` / `200`, where Blust sets the first gloss in the Thao face and
        # wraps the second onto its own line. The maintainer read it as two
        # examples, 100 and 200, and curated-readings.json carries that.
        missing = [
            s.get("id") for root in self.examples.values() for s in root.findall("S")
            if not s.findall("TRANSL")
        ]
        self.assertEqual(missing, [])

    def test_a_quoted_question_becomes_its_own_sentence(self):
        """Blust answers a question inside a parenthetical and sets it in Thao:

            I just sowed the rice (answer to Shi-ntua ihu? Where did you go?)

        That is a Thao sentence with a translation sitting inside a note, so it
        is lifted out rather than left as prose. Four in the book; the Thao is
        recognised by its font at parse time, not guessed from the string.

        Three of the four publish. p.303 quotes a question the same page also
        prints as a running example, and the two glosses differ only in a
        capital - `did you take my money?` against `Did you take my money?` -
        so the dedup keeps one. The lift still has to happen for the parse to
        be right; what is asserted here is the outcome, and the survivor is
        blust-ex-p0303-e018.
        """
        quoted = {
            s.get("id"): (
                s.find('FORM[@kindOf="original"]').text,
                s.find("TRANSL").text,
            )
            for root in self.examples.values()
            for s in root.findall("S")
            if re.search(r"-q\d{2}$", s.get("id"))
        }
        self.assertEqual(
            quoted,
            {
                "blust-ex-p0383-e006-q01": (
                    "Shi-ntua ihu?", "Where did you go?"),
                "blust-ex-p0629-e001-q01": (
                    "la-piza m-ihu a azazak", "How many children do you have?"),
                "blust-ex-p0876-e009-q01": (
                    "shi-ntua ihu?", "Where were you?"),
            },
        )
        for identifier in quoted:
            host = identifier.rsplit("-q", 1)[0]
            self.assertIn(host, {s.get("id") for r in self.examples.values()
                                 for s in r.findall("S")})

    def test_every_tier_is_in_the_language_it_claims(self):
        """The cleanliness test, run the same way over both builds.

        Both trees now score zero. The last one standing was printed p.832,
        which fails to leave the sub-entry face so that an English definition is
        set as though it were a Thao form - `masa-rima masay rima use the hand
        for some purpose`. The maintainer ruled it two spellings of one word
        with the alternation slash dropped, and curated-readings.json carries
        that: one S, one English, and `masay rima` as a ver="alt" FORM.
        """
        from language_check import check
        from validate_entries import load_lexicons

        english, thao = load_lexicons()
        counts, hits = check(XML_DIR, english, thao)
        self.assertEqual(
            [(rule, identifier) for rule, identifier, _ in hits], []
        )

    def test_the_provenance_locator_names_the_entry(self):
        for sentence in self.dictionary_s:
            self.assertRegex(sentence.get("source"), r"^printed p\. \d+; entry ")


if __name__ == "__main__":
    unittest.main()


class TestCuratedReadings(unittest.TestCase):
    """A curated reading is a maintainer's ruling the rules cannot derive.

    Two things have to stay true of that list, and neither is obvious from
    reading it: nothing on it is doing nothing, and nothing that came off it
    has been quietly lost. The maintainer's instruction, 2026-09-11:

        If a new rule makes a curated reading unnecessary (because it now
        resolves on its own), then we should stop having it. That makes the
        list shorter, which is good for anyone trying to figure out what
        happens during processing. BUT we should keep the now-superfluous
        decisions around as a kind of regression test.
    """

    @staticmethod
    def _english_by_printed():
        import json
        records = json.loads(
            (HERE / "entry-records.json").read_text(encoding="utf-8"))["entries"]
        english = {}
        for entry in records:
            for sense in entry["senses"]:
                if sense["form"]:
                    english.setdefault(sense["form"], sense["definition"] or "")
                for example in sense["examples"]:
                    english.setdefault(example["thao"], example["english"] or "")
        return english

    def test_no_curated_reading_is_superfluous(self):
        """Every entry in curated-readings.json must change the outcome.

        One that does not is a ruling the rules have caught up with; it belongs
        in settled-readings.json, where it goes on being checked without
        lengthening the list a reader has to hold in their head.
        """
        import build_entry_xml

        english = self._english_by_printed()
        curated = dict(build_entry_xml.CURATED_READINGS)
        idle = []
        for key in curated:
            with_it = build_entry_xml.readings(key, english.get(key, ""))
            build_entry_xml.CURATED_READINGS.pop(key)
            try:
                without = build_entry_xml.readings(key, english.get(key, ""))
            finally:
                build_entry_xml.CURATED_READINGS[key] = curated[key]
            if with_it == without:
                idle.append(key)
        self.assertEqual(
            idle, [],
            "the rules now derive these on their own - move them to "
            "settled-readings.json with a `retired` note: " + repr(idle))

    def test_settled_readings_still_hold(self):
        """A retired curation must still be what the rules produce.

        If one stops matching, the rule that replaced it has regressed: either
        fix the rule or put the curation back.
        """
        import json

        import build_entry_xml

        english = self._english_by_printed()
        settled = json.loads(
            (HERE / "settled-readings.json").read_text(encoding="utf-8"))
        checked = 0
        for key, record in settled.items():
            if key.startswith("_"):
                continue
            self.assertNotIn(
                key, build_entry_xml.CURATED_READINGS,
                f"{key!r} is in both curated-readings.json and "
                "settled-readings.json; it belongs in one")
            expected = [r["thao"] for r in record["readings"]]
            actual = [r[0] for r in
                      build_entry_xml.readings(key, english.get(key, ""))]
            self.assertEqual(
                actual, expected,
                f"the rules no longer reproduce the retired ruling on {key!r}")
            checked += 1
        self.assertGreater(checked, 0)


class TestDictionaryFormat(unittest.TestCase):
    """POL-065 / POL-066: the word list, its roots, the phrases, and voice."""

    @classmethod
    def setUpClass(cls):
        cls.trees = load()
        cls.entries = {n: r for n, r in cls.trees.items() if "_entries_" in n}
        cls.entry_s = [s for r in cls.entries.values() for s in r.findall("S")]
        cls.by_id = {
            s.get("id"): s for r in cls.trees.values() for s in r.findall("S")
        }

    @staticmethod
    def base(sentence, kind):
        return next(
            f for f in sentence.findall("FORM")
            if f.get("kindOf") == kind and f.get("ver") is None
        )

    def test_only_the_entries_files_are_dictionary_files(self):
        for name, root in self.trees.items():
            with self.subTest(file=name):
                self.assertEqual(
                    root.get("dictionary"), "yes" if "_entries_" in name else None
                )

    ROOT_ATTRIBUTES = ("original_root", "standard_root", "root_id")

    def test_the_three_root_attributes_come_together(self):
        partial = [
            s.get("id") for s in self.entry_s
            if len({bool(s.get(a)) for a in self.ROOT_ATTRIBUTES}) > 1
        ]
        self.assertEqual(partial, [])

    def test_an_entry_is_its_own_root_only_when_it_is_the_root_of_others(self):
        """Maintainer, 2026-12-11: "An entry the source gives no root to but
        which is the root of other entires is its own root." An entry the book
        files under no root, and which no other entry names, has no root."""
        named = {
            target for s in self.entry_s if s.get("root_id")
            for target in s.get("root_id").split(",") if target != s.get("id")
        }
        own = {s.get("id") for s in self.entry_s if s.get("root_id") == s.get("id")}
        without = {s.get("id") for s in self.entry_s if s.get("root_id") is None}
        self.assertEqual(own - named, set())
        self.assertEqual(without & named, set())
        self.assertEqual(len(own), 1354)
        self.assertEqual(len(without), 776)
        # Abish (p. 280) heads its own entry and has no derived form
        self.assertIn("blust-entry-p0280-s003", without)

    def test_no_root_attribute_outside_the_entries_files(self):
        stray = [
            s.get("id")
            for name, root in self.trees.items() if "_entries_" not in name
            for s in root.findall("S")
            if s.get("original_root") is not None or s.get("standard_root") is not None
        ]
        self.assertEqual(stray, [])

    def test_set_phrases_are_entries_of_the_word_list(self):
        """An entry of more than one word is in the word list
        (maintainer, 2026-12-10: "set phrases are allowed as headwords in
        dictionaries"); there is no separate phrases file."""
        self.assertNotIn("blust_2003_thao_entry_phrases.xml", self.trees)
        phrases = [s for s in self.entry_s if len(self.base(s, "original").text.split()) > 1]
        self.assertGreater(len(phrases), 300)
        for s in phrases:
            self.assertIsNone(self.base(s, "original").get("voice"), s.get("id"))
            self.assertNotRegex(s.get("source"), r"; root ")

    def test_the_headwords_of_several_words_are_whole(self):
        """Eleven headwords the book prints as several words (source-corrections.json)."""
        forms = {self.base(s, "original").text: s for s in self.entry_s}
        for form, opens in {
            "masizaq a bukay": "sunflower", "qulun qulun": "kind of red tree frog",
            "sharun takic": "the Formosan leopard cat", "tunruquz a kawi": "generic for woodpeckers",
            "tishmamraw a kuskus": "horse-hoof clover", "risurisu sinsin": "the sound made",
            "hiuq rishuan": "exclamation used to express",
        }.items():
            with self.subTest(form=form):
                self.assertTrue(forms[form].find("TRANSL").text.startswith(opens))
                # filed under no other root: its own root, or (the root of nothing) no root
                self.assertIn(forms[form].get("root_id"), (None, forms[form].get("id")))
        self.assertNotIn("masizaq", forms)
        self.assertNotIn("hiuq", forms)

    def test_the_dont_senses_are_published_and_no_published_id_moved(self):
        """Senses glossed "(don't) ..." are entries (maintainer, 2026-12-10)."""
        dont = [s for s in self.entry_s if any((x.text or "").startswith("(don't)") for x in s.findall("TRANSL"))]
        self.assertEqual(len(dont), 399)
        # ag-ka-kakalay -> kakalay:2 (p. 283), "(don't) shiver"
        self.assertIn("ag-ka-kakalay", {self.base(s, "original").text for s in dont})
        # ids that were published before the senses were restored
        for i, form in {"blust-entry-p0282-s009": "p-acay-in", "blust-entry-p0280-s003": "Abish"}.items():
            self.assertEqual(self.base(self.by_id[i], "original").text, form)

    def test_references_are_in_the_notes_not_the_translation(self):
        forms = {self.base(s, "original").text: s for s in self.entry_s}
        self.assertIsNone(forms["pat"].find("TRANSL"))
        self.assertIn("see shpat", self.base(forms["pat"], "original").get("notes"))
        self.assertEqual(forms["shi-maniun"].find("TRANSL").text, "came to visit you")
        self.assertEqual(forms["rusaw a puqu"].find("TRANSL").text, "fish bone")
        self.assertIn("= /qut/", self.base(forms["rusaw a puqu"], "original").get("notes"))

    def test_a_name_printed_as_a_subsense_is_not_filed_under_that_entry(self):
        s = self.by_id["blust-entry-p0448-s002"]
        self.assertEqual(self.base(s, "original").text, "Kansuaz")
        for attribute in self.ROOT_ATTRIBUTES:      # not a form of kandash; the root of nothing
            self.assertIsNone(s.get(attribute))
        self.assertEqual(s.find("TRANSL").text, "Kansuaz")
        self.assertEqual(s.find("TRANSL").get("notes"), "male name (brother of Kilash)")

    def test_one_record_for_the_two_entries_pita_gives_both_uses(self):
        pitas = [s for s in self.entry_s if self.base(s, "original").text == "Pita"]
        self.assertEqual([s.get("id") for s in pitas], ["blust-entry-p0725-s016"])
        self.assertEqual(
            pitas[0].find("TRANSL").get("notes"),
            "male name (son of Qaitan); a dog name (for male or female dogs)",
        )

    def test_the_stray_bracket_is_out_of_a_definition(self):
        self.assertEqual(
            self.by_id["blust-entry-p0350-s008"].find("TRANSL").text,
            "be counted; be learned; be read; be studied",
        )

    def test_english_corrections(self):
        text = " ".join(
            (x.text or "") for r in self.trees.values() for x in r.iter("TRANSL")
        )
        for wrong in ("longnecked", "socalled", "tugof", "oneby", "annow", "attentioan", "\x7f"):
            self.assertNotIn(wrong, text)
        for right in ("long-necked", "tug-of-war", "one-by-one", "(Günther)", "woodboring"):
            self.assertIn(right, text)

    def test_no_voice_on_the_examples(self):
        for name, root in self.trees.items():
            if "_entries_" not in name:
                self.assertEqual([f for f in root.iter("FORM") if f.get("voice")], [], name)

    def test_a_root_is_spelt_as_its_own_record_is(self):
        """Where the root is itself a published entry, original_root is that
        entry's original FORM and standard_root its standard FORM."""
        standard_of = collections.defaultdict(set)
        for s in self.entry_s:
            standard_of[self.base(s, "original").text].add(self.base(s, "standard").text)
        wrong = [
            (s.get("id"), s.get("original_root"), s.get("standard_root"))
            for s in self.entry_s
            if s.get("original_root") in standard_of
            and s.get("standard_root") not in standard_of[s.get("original_root")]
        ]
        self.assertEqual(wrong, [])
        self.assertGreater(
            sum(1 for s in self.entry_s if s.get("original_root") in standard_of), 4000
        )

    def test_no_notation_in_a_root(self):
        odd = sorted({
            s.get("original_root") for s in self.entry_s
            if s.get("original_root") and re.search(r"[^\w'\- ,]|\d", s.get("original_root"))
        })
        # A space is a root that is a set phrase (`masizaq a bukay`); a comma
        # separates two roots (`kan,qca`). No bracket, slash or digit.
        self.assertEqual(odd, [])

    def test_known_roots(self):
        """Read off the printed pages: index entry -> the root it points to."""
        want = {
            # ag-ka-kakalay -> kakalay:2 (p. 283)
            "ag-ka-kakalay": "kakalay",
            # a-iup -> iup:2 (p. 287)
            "a-iup": "iup",
            # an-m-aca-acay, sense 2 of the bound root |acay| (p. 280)
            "an-m-aca-acay": "acay",
            # ak-saqazi-n -> saqazi:2 (p. 287)
            "ak-saqazi-n": "saqazi",
            # maqnap -> paqnap:2 (p. 585)
            "maqnap": "paqnap",
            # a word that heads its own entry and has no derived form has no root
            "Abish": None,
            "lahu-lahu": None,
        }
        found = collections.defaultdict(set)
        for s in self.entry_s:
            found[self.base(s, "original").text].add(s.get("original_root"))
        for form, root in want.items():
            with self.subTest(form=form):
                self.assertEqual(found.get(form, set()), {root})

    def test_every_entry_has_a_root_id_that_is_its_roots_own_record(self):
        """POL-065: root_id is the id of an S in the word list whose FORM is
        the root, and that record is its own root."""
        entries = {s.get("id"): s for s in self.entry_s}
        for s in self.entry_s:
            if s.get("root_id") is None:
                continue
            with self.subTest(sentence=s.get("id")):
                ids = s.get("root_id").split(",")
                self.assertEqual(len(ids), len(s.get("original_root").split(",")))
                for i, original, standard in zip(
                        ids, s.get("original_root").split(","), s.get("standard_root").split(",")):
                    target = entries.get(i)
                    self.assertIsNotNone(target, i)
                    self.assertEqual(self.base(target, "original").text, original)
                    self.assertEqual(self.base(target, "standard").text, standard)
                    self.assertEqual(target.get("root_id"), target.get("id"))

    def test_the_one_entry_with_two_roots(self):
        """`kan qca-k` is listed under kan 2 and under qca 2 (POL-065: comma lists)."""
        several = [s for s in self.entry_s if "," in (s.get("original_root") or "")]
        self.assertEqual([self.base(s, "original").text for s in several], ["kan qca-k"])
        self.assertEqual(several[0].get("original_root"), "kan,qca")

    def test_no_entry_has_a_homograph_as_its_root(self):
        """V171: an entry spelt like its root is never filed under another
        record with the same spelling ('ina' mother; 'ina' + name, aunt). The
        second sense is the root of nothing, so it has no root."""
        entries = {s.get("id"): s for s in self.entry_s}
        for s in self.entry_s:
            if s.get("root_id") is None or "," in s.get("root_id"):
                continue
            target = entries[s.get("root_id")]
            if target is not s:
                with self.subTest(sentence=s.get("id")):
                    self.assertNotEqual(
                        self.base(target, "original").text, self.base(s, "original").text)
        ina = [s for s in self.entry_s if self.base(s, "original").text == "ina"]
        self.assertEqual(len(ina), 2)
        self.assertEqual([s.get("root_id") for s in ina], [ina[0].get("id"), None])

    def test_only_a_made_root_record_lacks_a_translation(self):
        """A root with no entry of its own gets an S with a FORM and no TRANSL
        (id ...-rNNN). The only other entries without a translation are the
        seven headwords printed without a definition (magkaci, pakinwail,
        pintamar, qinqin, sahay, shpiz, shushqut) and pat, whose whole
        definition is a reference to shpat and sits in the FORM's notes."""
        without = {s.get("id") for s in self.entry_s if s.find("TRANSL") is None}
        made = {s.get("id") for s in self.entry_s if re.search(r"-r\d{3}$", s.get("id"))}
        self.assertEqual(
            {self.base(self.by_id[i], "original").text for i in without - made},
            {"magkaci", "pakinwail", "pintamar", "pat", "qinqin", "saháy",
             "shpiz", "shushqut"},
        )
        self.assertEqual(made - without, set())
        for s in self.entry_s:
            if s.get("id") in made:
                self.assertEqual(s.get("root_id"), s.get("id"))
                self.assertEqual(self.base(s, "original").text, s.get("original_root"))

    def test_numbered_homograph_roots_have_separate_records(self):
        """ara 1 and ara 2 are one spelling and two roots: forms filed under
        them carry different root_ids. utu 1 and utu 2 are both bound roots
        with no definition, and still get a record each."""
        ids = collections.defaultdict(set)
        for s in self.entry_s:
            ids[s.get("original_root")].add(s.get("root_id"))
        self.assertGreaterEqual(len(ids["ara"]), 2)
        self.assertEqual(len(ids["utu"]), 2)
        self.assertEqual(len(ids["acay"]), 1)

    def test_voice_is_on_one_word_and_pairs_across_tiers(self):
        """POL-066 / V166: the word's own FORM; AF/PF/LF beside AV/PV/LV."""
        pair = {"AF": "AV", "PF": "PV", "LF": "LV"}
        seen = collections.Counter()
        for root in self.trees.values():
            for form in root.iter("FORM"):
                voice = form.get("voice")
                if voice is None or form.get("kindOf") != "original":
                    continue
                parent = form.getparent()
                self.assertEqual(parent.tag, "W", parent.get("id"))
                codes = re.split(r"[./]", voice)
                self.assertTrue(set(codes) <= set(pair), parent.get("id"))
                expected = re.sub(r"[A-Z]+", lambda m: pair[m.group(0)], voice)
                standard = next(
                    f for f in parent.findall("FORM")
                    if f.get("kindOf") == "standard" and f.get("ver") is None
                )
                self.assertEqual(standard.get("voice"), expected, parent.get("id"))
                seen[voice] += 1
        self.assertEqual(set(seen), set(pair) | {"AF/PF", "AF.LF"})
        self.assertEqual((seen["AF/PF"], seen["AF.LF"]), (2, 2))

    def test_a_label_with_several_focuses_gives_the_cluster(self):
        """maintainer, 2026-12-10: "Standardize and then write the whole voice cluster."."""
        forms = {self.base(s, "original").text: s.find("W") for s in self.entry_s}
        for form, (original, standard) in {
            "b-in-iqsir": ("AF/PF", "AV/PV"), "f-in-ariw": ("AF/PF", "AV/PV"),
            "k-m-atqtu-ak": ("AF.LF", "AV.LV"), "k-m-a-na-tusi-an": ("AF.LF", "AV.LV"),
            "malhinuna": ("AF", "AV"), "mataqaz": ("AF", "AV"), "ku-ruru-an": ("LF", "LV"),
            "ma-dishka": (None, None), "p-in-atash-an-an": (None, None),
        }.items():
            with self.subTest(form=form):
                self.assertEqual(self.base(forms[form], "original").get("voice"), original)
                self.assertEqual(self.base(forms[form], "standard").get("voice"), standard)

    def test_an_entry_voice_is_the_focus_of_its_label(self):
        from build_entry_xml import label_voice
        for s in self.entry_s:
            word = s.find("W")
            voice = self.base(word, "original").get("voice") if word is not None else None
            label = re.search(
                r"Grammatical label: (\[.*?\])", self.base(s, "original").get("notes") or ""
            )
            if len(self.base(s, "original").text.split()) > 1:
                continue                      # a label on a phrase is not one word's voice
            if self.base(s, "original").text == "fanuz":
                self.assertEqual(voice, "AF")  # named inside the definition (source-corrections.json)
                continue
            with self.subTest(sentence=s.get("id")):
                self.assertEqual(voice, label_voice(label.group(1)) if label else None)

    def test_bound_roots_are_tagged(self):
        """bound="yes" on the record of a root Blust prints between bars or before a colon, and nowhere else."""
        tagged = [s for s in self.entry_s if s.get("bound") is not None]
        self.assertEqual(len(tagged), 563)
        for s in tagged:
            with self.subTest(sentence=s.get("id")):
                self.assertEqual(s.get("bound"), "yes")
                self.assertRegex(s.get("id"), r"-r\d{3}$")
                self.assertEqual(s.get("root_id"), s.get("id"))
                self.assertIn("bound root marked with", s.get("source"))
                self.assertIsNone(s.find("TRANSL"))
        untagged_records = [s.get("id") for s in self.entry_s
                            if re.search(r"-r\d{3}$", s.get("id")) and s.get("bound") is None]
        self.assertEqual(untagged_records, ["blust-entry-p0954-r001", "blust-entry-p1015-r002"])

    def test_no_entry_is_an_affix(self):
        """POL-065: "Affixes do not get entries." Blust's dictionary lists
        none; this keeps it so."""
        affixes = [
            s.get("id") for s in self.entry_s
            if re.search(r"^-|-$|^<.*>$", self.base(s, "original").text)
        ]
        self.assertEqual(affixes, [])

    def test_label_voice(self):
        from build_entry_xml import label_voice
        cases = {
            "[AF]": "AF", "[PF1s/c]": "PF", "[C/PF]": "PF", "[LF1s]": "LF",
            "[AFcAF]": "AF", "[IT]": None, "[F]": None, "[AF; F]": "AF", "[LF; I]": "LF",
            "[AFc; PFc]": "AF/PF", "[AF/LF]": "AF.LF", "[AF/LF1s]": "AF.LF",
            "[AF?]": None, "[LF2c]": None,
            None: None,
        }
        for label, voice in cases.items():
            with self.subTest(label=label):
                self.assertEqual(label_voice(label), voice)

    def test_a_definition_keeps_its_parentheses(self):
        """POL-024, dictionaries: aliwa-k (p. 288) prints its usage in brackets."""
        aliwak = [s for s in self.entry_s if self.base(s, "original").text == "aliwa-k"]
        self.assertEqual(len(aliwak), 1)
        self.assertIn("(said in begging for something)", aliwak[0].find("TRANSL").text)


class TestRootIndex(unittest.TestCase):
    """The root of a sense, straight from the parse (no XML needed)."""

    @classmethod
    def setUpClass(cls):
        import json
        from build_entry_xml import DATA_PATH, RootIndex
        cls.entries = json.loads(DATA_PATH.read_text(encoding="utf-8"))["entries"]
        cls.index = RootIndex(cls.entries)
        cls.roots = {}
        for entry in cls.entries:
            for sense in entry["senses"]:
                key = (entry["headword"], entry["printed_page"],
                       sense.get("form") or entry["headword"])
                cls.roots.setdefault(key, cls.index.root_of(entry, sense))

    def test_an_index_entry_takes_the_root_its_cross_reference_names(self):
        self.assertEqual(self.roots[("ag–ka–kakalay", 283, "ag–ka–kakalay")], ("kakalay", None))

    def test_a_homograph_number_in_a_cross_reference_is_read(self):
        # `ara1:2` and `utu 1:2`: the subscript is set tight or with a space
        self.assertEqual(self.roots[("ara–i", 304, "ara–i")], ("ara", 1))
        self.assertEqual(self.roots[("a–utu–n", 308, "a–utu–n")], ("utu", 1))

    def test_a_sense_of_a_root_entry_is_filed_under_its_headword(self):
        self.assertEqual(self.roots[("acay", 280, "k–acay")], ("acay", None))

    def test_the_cross_references_that_need_a_reader_are_the_known_eight(self):
        self.assertEqual(
            sorted((p["printed_page"], p["cross_reference"]) for p in self.index.problems),
            [(479, "kalhus:5"), (553, "lhbakbak:3"), (555, "cupish:5"), (567, "ĩhĩh:3"),
             (585, "paqnap:2"), (589, "rima:7"), (703, "dutkhun:4"), (743, "aruzay:3")],
        )

    def test_root_text(self):
        from build_entry_xml import root_text
        self.assertEqual(root_text("bizu(h)"), "bizu")
        self.assertEqual(root_text("lahu–lahu"), "lahu-lahu")
        self.assertEqual(root_text("ra'in"), "ra'in")
