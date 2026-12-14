"""Tests for QC/corpus_counts.py — the single source of truth for
FormosanBank counting rules (tokenization, tier selection, language
resolution, per-file analysis records)."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "QC"))

import corpus_counts


class TestCountWords:
    def test_plain_words(self):
        assert corpus_counts.count_words("ina kaen wawa") == 3

    def test_digit_only_chunk_counts(self):
        # Joshua's rule 1: whitespace-separated digit-only chunks ARE words.
        assert corpus_counts.count_words("ina 123 wawa") == 3

    def test_punctuation_only_chunks_do_not_count(self):
        assert corpus_counts.count_words("ina wawa .") == 2
        assert corpus_counts.count_words("? ! — … \" '") == 0

    def test_mixed_alnum_and_punct_chunk_counts_once(self):
        assert corpus_counts.count_words("ma- kaen?") == 2

    def test_empty_and_none(self):
        assert corpus_counts.count_words("") == 0
        assert corpus_counts.count_words("   ") == 0
        assert corpus_counts.count_words(None) == 0

    def test_unicode_letters_count(self):
        # ʉ is a Unicode letter used in Formosan orthographies.
        assert corpus_counts.count_words("kʉnʉ ʉ") == 2


def _sentence(*forms):
    """Build an <S> with (kindOf, text) or (kindOf, ver, text) FORM children."""
    s = ET.Element("S")
    for spec in forms:
        kind, ver, text = spec if len(spec) == 3 else (spec[0], None, spec[1])
        f = ET.SubElement(s, "FORM", {"kindOf": kind})
        if ver is not None:
            f.set("ver", ver)
        f.text = text
    return s


class TestSelectSentenceForm:
    def test_prefers_standard(self):
        s = _sentence(("original", "orig text"), ("standard", "std text"))
        assert corpus_counts.select_sentence_form(s) == "std text"

    def test_falls_back_to_original_when_no_standard(self):
        s = _sentence(("original", "orig text"))
        assert corpus_counts.select_sentence_form(s) == "orig text"

    def test_falls_back_when_standard_is_empty(self):
        s = _sentence(("standard", "   "), ("original", "orig text"))
        assert corpus_counts.select_sentence_form(s) == "orig text"

    def test_none_when_no_usable_form(self):
        assert corpus_counts.select_sentence_form(_sentence()) is None
        assert corpus_counts.select_sentence_form(_sentence(("original", ""))) is None

    def test_words_after_inline_unclear_are_counted(self):
        s = ET.fromstring(
            '<S><FORM kindOf="standard">son na, Watan! gyahi tanux nyux<UNCLEAR/> Hayun uwah ma</FORM></S>'
        )
        text = corpus_counts.select_sentence_form(s)
        assert corpus_counts.count_words(text) == 9

    def test_form_opening_with_unclear_is_not_empty(self):
        s = ET.fromstring('<S><FORM kindOf="standard"><UNCLEAR/> Hayun uwah ma</FORM></S>')
        assert corpus_counts.count_words(corpus_counts.select_sentence_form(s)) == 3

    def test_ignores_w_level_forms(self):
        # S-tier only: a FORM nested under W must not be selected.
        s = ET.Element("S")
        w = ET.SubElement(s, "W")
        f = ET.SubElement(w, "FORM", {"kindOf": "standard"})
        f.text = "word-level"
        assert corpus_counts.select_sentence_form(s) is None

    # -- POL-028 variants -------------------------------------------------
    # Counting is CI-coupled (statistics/, the token-comparison gate), so a
    # variant must never be what gets counted.

    def test_counts_the_standard_base_not_a_preceding_standard_variant(self):
        s = _sentence(
            ("original", "orig text"),
            ("standard", "alt", "variant text"),
            ("standard", "std text"),
        )
        assert corpus_counts.select_sentence_form(s) == "std text"

    def test_counts_the_original_base_not_a_preceding_original_variant(self):
        s = _sentence(
            ("original", "alt", "variant text"),
            ("original", "orig text"),
        )
        assert corpus_counts.select_sentence_form(s) == "orig text"

    def test_a_standard_variant_does_not_outrank_the_original_base(self):
        """No standard *base* exists, so the original tier owns the count."""
        s = _sentence(
            ("standard", "alt", "variant text"),
            ("original", "orig text"),
        )
        assert corpus_counts.select_sentence_form(s) == "orig text"

    def test_variants_alone_are_not_countable(self):
        """Maintainer ruling 2026-09-10: strict. V149 HARD owns this shape."""
        s = _sentence(("original", "alt", "variant text"))
        assert corpus_counts.select_sentence_form(s) is None


class TestResolveLanguage:
    def test_plain_code(self):
        assert corpus_counts.resolve_language("ami", "Haian") == "Amis"

    def test_trv_truku_dialect_is_truku(self):
        assert corpus_counts.resolve_language("trv", "Truku") == "Truku"
        assert corpus_counts.resolve_language("trv", "truku") == "Truku"

    def test_trv_other_dialect_is_seediq(self):
        assert corpus_counts.resolve_language("trv", "Tgdaya") == "Seediq"
        assert corpus_counts.resolve_language("trv", "unknown") == "Seediq"
        assert corpus_counts.resolve_language("trv", "") == "Seediq"

    def test_case_and_whitespace_normalized(self):
        assert corpus_counts.resolve_language(" AMI ", "x") == "Amis"

    def test_unknown_or_missing_code_returns_none(self):
        assert corpus_counts.resolve_language("xx", "y") is None
        assert corpus_counts.resolve_language("", "y") is None
        assert corpus_counts.resolve_language(None, "y") is None


FIXTURE_XML = REPO_ROOT / "tests" / "fixtures" / "stats_corpus" / "MiniCorpus" / "XML"


class TestAnalyzeFile:
    def test_ami_haian_record(self):
        rec = corpus_counts.analyze_file(FIXTURE_XML / "ami_haian.xml")
        assert rec["language"] == "ami"
        assert rec["dialect"] == "Haian"
        assert rec["word_count"] == 5
        assert rec["sentences"] == 3
        assert rec["segmented_words"] == 3
        assert rec["glossed_words"] == 3
        assert rec["eng_transl_count"] == 5  # two eng TRANSLs in s2 count once
        assert rec["zho_transl_count"] == 3
        assert rec["jpn_transl_count"] == 0  # no jpn TRANSL in this fixture
        assert rec["nld_transl_count"] == 0  # nor nld
        assert rec["word_elements"] == 3
        assert rec["morpheme_elements"] == 1
        assert rec["translation_elements"] == 5
        assert rec["audio_elements"] == 0
        assert rec["file_count"] == 1
        # s3 has W-level FORMs but no S-level FORM: contributes 0, warned.
        assert any("no countable FORM" in w for w in rec["warnings"])

    def test_a_variant_only_sentence_counts_zero_and_warns(self):
        """Strict selection (maintainer ruling 2026-09-10) must still be
        visible: the sentence contributes nothing *and* says so, rather
        than silently counting a secondary reading."""
        root = ET.fromstring(
            '<TEXT xml:lang="ami" dialect="Haian">'
            '<S id="s1"><FORM kindOf="original" ver="alt">ina kaen wawa</FORM></S>'
            "</TEXT>"
        )
        rec = corpus_counts.analyze_root(root)
        assert rec["word_count"] == 0
        assert any("no countable FORM" in w for w in rec["warnings"])

    def test_truku_record_and_audio_counts(self):
        rec = corpus_counts.analyze_file(FIXTURE_XML / "trv_truku.xml")
        assert rec["word_count"] == 2
        assert rec["transcribed_audio_count"] == 1
        assert rec["untranscribed_audio_count"] == 1
        assert rec["audio_elements"] == 2
        assert corpus_counts.resolve_language(rec["language"], rec["dialect"]) == "Truku"

    def test_missing_dialect_warns(self):
        rec = corpus_counts.analyze_file(FIXTURE_XML / "ami_nodialect.xml")
        assert rec["word_count"] == 1
        assert rec["dialect"] == ""
        assert any("missing dialect" in w for w in rec["warnings"])

    def test_parse_error_raises(self):
        with pytest.raises(ET.ParseError):
            corpus_counts.analyze_file(FIXTURE_XML / "bad.xml")

    def test_missing_lang_warns(self):
        rec = corpus_counts.analyze_file(FIXTURE_XML.parent.parent / "nolang.xml")
        assert rec["language"] == ""
        assert rec["word_count"] == 1
        assert any("missing xml:lang" in w for w in rec["warnings"])


class TestCollectRecords:
    def test_walks_xml_dir_and_collects_errors(self):
        records, errors = corpus_counts.collect_records(FIXTURE_XML)
        assert len(records) == 4
        assert len(errors) == 1
        assert errors[0]["path"].endswith("bad.xml")
        assert sum(r["word_count"] for r in records) == 11  # 5 + 2 + 3 + 1


class TestJapaneseTranslationCount:
    """jpn TRANSL tiers count like eng and zho (2026-09-10).

    Before this, Sato-Pazeh-Songs — the bank's first Japanese material, 83
    sentences with 82 Japanese translations — reported 0 translated words,
    because only ENG_CODES and ZHO_CODES were counted.
    """

    XML = (
        '<TEXT id="T" citation="c" BibTeX_citation="b" copyright="CC BY-NC 4.0"'
        ' xml:lang="pzh" dialect="unknown">'
        '<S id="s1"><FORM kindOf="original">Aiyan nu aiyan</FORM>'
        '<TRANSL xml:lang="jpn">\u8981\u8ad6\u53e4\u4ee3</TRANSL></S>'
        '<S id="s2"><FORM kindOf="original">rubuh rubh a kauwas</FORM>'
        '<TRANSL xml:lang="ja">\u5730\u4e0b</TRANSL></S>'
        '<S id="s3"><FORM kindOf="original">mahah dudul luwai</FORM></S>'
        '</TEXT>'
    )

    def _record(self, tmp_path):
        path = tmp_path / "pzh.xml"
        path.write_text(self.XML, encoding="utf-8")
        return corpus_counts.analyze_file(path)

    def test_jpn_and_ja_both_count_the_sentence_word_count(self, tmp_path):
        rec = self._record(tmp_path)
        # s1 has 3 words, s2 has 4; s3 carries no TRANSL and contributes none.
        assert rec["jpn_transl_count"] == 7
        assert rec["word_count"] == 10

    def test_jpn_does_not_leak_into_the_other_columns(self, tmp_path):
        rec = self._record(tmp_path)
        assert rec["eng_transl_count"] == 0
        assert rec["zho_transl_count"] == 0

    def test_jpn_transl_count_is_a_declared_field(self):
        assert "jpn_transl_count" in corpus_counts.COUNT_FIELDS


class TestDutchTranslationCount:
    """nld TRANSL tiers count like eng, zho and jpn (2026-09-10).

    The same two-language assumption that hid Japanese had been hiding Dutch
    for far longer: Siraya_Gospels and UtrechtManuscriptWordList carry 3,130
    nld TRANSL elements between them and reported none of them.
    """

    XML = (
        '<TEXT id="T" citation="c" BibTeX_citation="b" copyright="CC BY-NC 4.0"'
        ' xml:lang="fos" dialect="Siraya">'
        '<S id="s1"><FORM kindOf="original">ka tu-ni-ey</FORM>'
        '<TRANSL xml:lang="nld">ende het geschiedde</TRANSL></S>'
        '<S id="s2"><FORM kindOf="original">ta ka-ligich-an</FORM>'
        '<TRANSL xml:lang="nl">de heiligheid</TRANSL>'
        '<TRANSL xml:lang="eng">the holiness</TRANSL></S>'
        '<S id="s3"><FORM kindOf="original">ta mattiukapaey</FORM></S>'
        '</TEXT>'
    )

    def _record(self, tmp_path):
        path = tmp_path / "fos.xml"
        path.write_text(self.XML, encoding="utf-8")
        return corpus_counts.analyze_file(path)

    def test_nld_and_nl_both_count_the_sentence_word_count(self, tmp_path):
        rec = self._record(tmp_path)
        # s1, s2 and s3 have 2 words each; s3 carries no TRANSL, so it counts
        # toward word_count but not toward the Dutch column.
        assert rec["nld_transl_count"] == 4
        assert rec["word_count"] == 6

    def test_a_sentence_translated_twice_counts_under_both(self, tmp_path):
        rec = self._record(tmp_path)
        # s2 has both nl and eng: the columns are independent, not exclusive.
        assert rec["eng_transl_count"] == 2
        assert rec["zho_transl_count"] == 0
        assert rec["jpn_transl_count"] == 0

    def test_nld_transl_count_is_a_declared_field(self):
        assert "nld_transl_count" in corpus_counts.COUNT_FIELDS


class TestWholeFileRecording:
    """POL-068: an AUDIO directly under TEXT is a recording of the whole file.
    It counts as transcribed only when the file's sentences have no recordings
    of their own and the file has fewer than 30 words (maintainer, 2026-12-14)."""

    @staticmethod
    def _root(n_words, sentence_audio=False, top_audio=True):
        words = " ".join(f"w{i}" for i in range(n_words))
        s_audio = '<AUDIO file="s1.wav"/>' if sentence_audio else ""
        top = '<AUDIO file="whole.wav"/>' if top_audio else ""
        return ET.fromstring(
            '<TEXT xmlns:xml="http://www.w3.org/XML/1998/namespace" '
            'xml:lang="xnb" dialect="" id="t">'
            f'{top}<S id="s1"><FORM kindOf="original">{words}</FORM>{s_audio}</S></TEXT>'
        )

    def _counts(self, root):
        transcribed, untranscribed = corpus_counts.split_audio_elements(root)
        return [e.get("file") for e in transcribed], [e.get("file") for e in untranscribed]

    def test_short_text_whole_recording_is_transcribed(self):
        assert self._counts(self._root(29)) == (["whole.wav"], [])

    def test_thirty_words_is_untranscribed(self):
        assert self._counts(self._root(30)) == ([], ["whole.wav"])

    def test_sentence_clips_keep_the_whole_recording_untranscribed(self):
        assert self._counts(self._root(5, sentence_audio=True)) == (["s1.wav"], ["whole.wav"])

    def test_file_of_only_untranscribed_clips_stays_untranscribed(self):
        root = ET.fromstring('<TEXT id="t_untranscribed"><AUDIO file="a.wav"/><AUDIO file="b.wav"/></TEXT>')
        assert self._counts(root) == ([], ["a.wav", "b.wav"])

    def test_analyze_root_uses_the_rule(self):
        rec = corpus_counts.analyze_root(self._root(10))
        assert (rec["transcribed_audio_count"], rec["untranscribed_audio_count"]) == (1, 0)
        assert corpus_counts.file_word_count(self._root(10)) == 10

    def test_short_text_words_count_as_transcribed_words(self):
        assert corpus_counts.analyze_root(self._root(10))["transcribed_words"] == 10

    def test_long_text_words_are_not_transcribed_words(self):
        assert corpus_counts.analyze_root(self._root(30))["transcribed_words"] == 0

    def test_sentence_clips_count_only_their_own_words(self):
        root = ET.fromstring(
            '<TEXT id="t"><AUDIO file="whole.wav"/>'
            '<S id="s1"><FORM kindOf="original">a b c</FORM><AUDIO file="s1.wav"/></S>'
            '<S id="s2"><FORM kindOf="original">d e</FORM></S></TEXT>'
        )
        assert corpus_counts.analyze_root(root)["transcribed_words"] == 3
