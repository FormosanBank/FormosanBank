"""
Tests for QC/validation/validate_duplicate_sentences.py

Per the B9.5 plan, this validator emits:
  - HARD findings for duplicate <S> within the same XML file
  - SOFT findings for duplicate <S> across different files in the same corpus

Equivalence: whitespace-normalized FORM text; comparison on kindOf="standard"
by default (--tier flag overrides).

Tests cover:
  - normalize_for_comparison helper (whitespace collapsing)
  - extract_sentences pulls only direct-child FORM @ chosen kindOf
  - within-file duplicates -> HARD
  - within-corpus cross-file duplicates -> SOFT
  - whitespace-only differences treated as duplicates
  - --tier original respects the chosen tier
  - empty FORM text skipped
"""

import os
import sys
import textwrap
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "QC" / "validation"))

import validate_duplicate_sentences as vds  # noqa: E402


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _write_xml(path: Path, sentences):
    """sentences: list of (s_id, [(kindOf, text), ...])"""
    parts = ['<?xml version="1.0" encoding="utf-8"?>',
             '<TEXT id="T1" xml:lang="ami" citation="x" BibTeX_citation="x" copyright="x">']
    for sid, forms in sentences:
        parts.append(f'  <S id="{sid}">')
        for kind, text in forms:
            parts.append(f'    <FORM kindOf="{kind}">{text}</FORM>')
        parts.append('  </S>')
    parts.append('</TEXT>')
    path.write_text("\n".join(parts), encoding="utf-8")


# ---------------------------------------------------------------------------
# normalize_for_comparison
# ---------------------------------------------------------------------------

def test_normalize_collapses_internal_whitespace():
    assert vds.normalize_for_comparison("hello   world") == "hello world"


def test_normalize_strips_leading_trailing_whitespace():
    assert vds.normalize_for_comparison("  hello world  ") == "hello world"


def test_normalize_handles_tabs_and_newlines():
    assert vds.normalize_for_comparison("hello\tworld\n  again") == "hello world again"


def test_normalize_does_not_lowercase():
    # Plan deliberately leaves case-sensitivity decision out of scope; do not lowercase.
    assert vds.normalize_for_comparison("Hello") != vds.normalize_for_comparison("hello")


# ---------------------------------------------------------------------------
# extract_sentences
# ---------------------------------------------------------------------------

def test_extract_sentences_returns_only_chosen_tier(tmp_path):
    f = tmp_path / "a.xml"
    _write_xml(f, [
        ("S_1", [("original", "Halo"), ("standard", "halo")]),
        ("S_2", [("original", "Yes"), ("standard", "yes")]),
    ])
    forms = [(sid, raw) for sid, raw, _m in
             vds.extract_sentences(str(f), kind_of="standard")]
    assert forms == [("S_1", "halo"), ("S_2", "yes")]

    orig = [(sid, raw) for sid, raw, _m in
            vds.extract_sentences(str(f), kind_of="original")]
    assert orig == [("S_1", "Halo"), ("S_2", "Yes")]


def test_extract_sentences_skips_empty(tmp_path):
    f = tmp_path / "a.xml"
    _write_xml(f, [
        ("S_1", [("standard", "hi")]),
        ("S_2", [("standard", "  ")]),  # only whitespace
        ("S_3", [("standard", "bye")]),
    ])
    forms = vds.extract_sentences(str(f), kind_of="standard")
    assert [sid for sid, _raw, _meaning in forms] == ["S_1", "S_3"]


# ---------------------------------------------------------------------------
# find_duplicates — POL-022 (ruled 2026-08-11): every duplicate is SOFT by
# default (narratives may legitimately repeat; the maintainer decides).
# Severity upgrades to HARD only when the corpus's own CodeAndDocs pipeline
# declares a dedup step — leftover duplicates then signal a pipeline defect.
# The within-file vs cross-file distinction survives as the `scope` field.
# ---------------------------------------------------------------------------

def test_within_file_duplicate_is_soft_by_default(tmp_path):
    f = tmp_path / "a.xml"
    _write_xml(f, [
        ("S_1", [("standard", "same sentence")]),
        ("S_2", [("standard", "other sentence")]),
        ("S_3", [("standard", "same sentence")]),  # duplicate of S_1
    ])
    findings = vds.find_duplicates(str(tmp_path), kind_of="standard")
    assert [f.severity for f in findings] == ["SOFT"]
    f0 = findings[0]
    assert f0.scope == "within-file"
    assert f0.normalized_text == "same sentence"
    assert sorted(f0.s_ids) == ["S_1", "S_3"]
    # All occurrences within one file
    assert len({occ.file for occ in f0.occurrences}) == 1


def test_within_corpus_cross_file_is_soft(tmp_path):
    a = tmp_path / "a.xml"
    b = tmp_path / "b.xml"
    _write_xml(a, [("S_1", [("standard", "shared sentence")])])
    _write_xml(b, [("S_1", [("standard", "shared sentence")])])
    findings = vds.find_duplicates(str(tmp_path), kind_of="standard")
    assert [f.severity for f in findings] == ["SOFT"]
    f0 = findings[0]
    assert f0.scope == "cross-file"
    assert f0.normalized_text == "shared sentence"
    assert len({occ.file for occ in f0.occurrences}) == 2


def test_within_corpus_with_within_file_separately_categorized(tmp_path):
    a = tmp_path / "a.xml"
    b = tmp_path / "b.xml"
    _write_xml(a, [
        ("S_1", [("standard", "alpha")]),
        ("S_2", [("standard", "alpha")]),  # within-file dup
    ])
    _write_xml(b, [
        ("S_3", [("standard", "beta")]),
    ])
    # Also a cross-file pair on "beta"
    c = tmp_path / "c.xml"
    _write_xml(c, [
        ("S_4", [("standard", "beta")]),
    ])
    findings = vds.find_duplicates(str(tmp_path), kind_of="standard")
    by_text = {f.normalized_text: f for f in findings}
    assert by_text["alpha"].scope == "within-file"
    assert by_text["beta"].scope == "cross-file"
    assert {f.severity for f in findings} == {"SOFT"}


def test_whitespace_only_differences_are_duplicates(tmp_path):
    f = tmp_path / "a.xml"
    _write_xml(f, [
        ("S_1", [("standard", "hello  world")]),
        ("S_2", [("standard", "hello world")]),
    ])
    findings = vds.find_duplicates(str(tmp_path), kind_of="standard")
    assert len(findings) == 1
    assert findings[0].severity == "SOFT"
    assert findings[0].normalized_text == "hello world"


def test_no_duplicates_returns_empty(tmp_path):
    f = tmp_path / "a.xml"
    _write_xml(f, [
        ("S_1", [("standard", "one")]),
        ("S_2", [("standard", "two")]),
        ("S_3", [("standard", "three")]),
    ])
    findings = vds.find_duplicates(str(tmp_path), kind_of="standard")
    assert findings == []


def test_tier_flag_only_affects_chosen_tier(tmp_path):
    """Original tier matches but standard differs -> only original-tier scan finds the dup."""
    f = tmp_path / "a.xml"
    _write_xml(f, [
        ("S_1", [("original", "spelled-the-old-way"), ("standard", "spelled the new way")]),
        ("S_2", [("original", "spelled-the-old-way"), ("standard", "completely different")]),
    ])
    std_findings = vds.find_duplicates(str(tmp_path), kind_of="standard")
    orig_findings = vds.find_duplicates(str(tmp_path), kind_of="original")
    assert std_findings == []
    assert len(orig_findings) == 1
    assert orig_findings[0].severity == "SOFT"
    assert orig_findings[0].scope == "within-file"


# ---------------------------------------------------------------------------
# CLI smoke - exits 0 even with findings (informational, not a HARD failure of the run)
# ---------------------------------------------------------------------------

def test_cli_smoke_runs(tmp_path, capsys, monkeypatch):
    f = tmp_path / "a.xml"
    _write_xml(f, [
        ("S_1", [("standard", "same")]),
        ("S_2", [("standard", "same")]),
    ])
    out_csv = tmp_path / "out.csv"
    monkeypatch.setattr(sys, "argv", [
        "validate_duplicate_sentences.py",
        "by_path", "--path", str(tmp_path),
        "--output", str(out_csv),
    ])
    rc = vds.main()
    assert rc == 0
    assert out_csv.exists()
    contents = out_csv.read_text(encoding="utf-8")
    assert "SOFT,within-file" in contents
    assert "S_1" in contents and "S_2" in contents


# ---------------------------------------------------------------------------
# POL-022 upgrade: dedup declared in the corpus pipeline -> HARD
# ---------------------------------------------------------------------------

def _corpus_with_dup(tmp_path, with_dedup_script):
    corpus = tmp_path / "Corpora" / "Toy"
    xml_dir = corpus / "XML"
    xml_dir.mkdir(parents=True)
    _write_xml(xml_dir / "a.xml", [
        ("S_1", [("standard", "same sentence")]),
        ("S_2", [("standard", "same sentence")]),
    ])
    code = corpus / "CodeAndDocs"
    code.mkdir()
    if with_dedup_script:
        (code / "make.sh").write_text(
            "python QC/cleaning/remove_duplicate_sentences.py --in XML\n",
            encoding="utf-8")
    else:
        (code / "make.sh").write_text("python build.py\n", encoding="utf-8")
    return xml_dir


def test_findings_upgrade_to_hard_when_pipeline_declares_dedup(tmp_path):
    xml_dir = _corpus_with_dup(tmp_path, with_dedup_script=True)
    assert vds.dedup_in_pipeline(str(xml_dir))
    findings = vds.find_duplicates(str(xml_dir), kind_of="standard",
                                   dedup_expected=True)
    assert [f.severity for f in findings] == ["HARD"], (
        "dedup ran in this corpus's pipeline; leftovers are pipeline defects")


def test_findings_stay_soft_without_dedup_declaration(tmp_path):
    xml_dir = _corpus_with_dup(tmp_path, with_dedup_script=False)
    assert not vds.dedup_in_pipeline(str(xml_dir))
    findings = vds.find_duplicates(str(xml_dir), kind_of="standard",
                                   dedup_expected=False)
    assert [f.severity for f in findings] == ["SOFT"]


def test_dedup_detection_survives_missing_codeanddocs(tmp_path):
    xml_dir = tmp_path / "XML"
    xml_dir.mkdir()
    _write_xml(xml_dir / "a.xml", [("S_1", [("standard", "x y")])])
    assert not vds.dedup_in_pipeline(str(xml_dir))


def _write_xml_with_transls(path, sentences):
    """sentences: [(s_id, form_text, [(lang, transl_text), ...])]"""
    body = []
    for sid, form, transls in sentences:
        ts = "".join(
            f'<TRANSL xml:lang="{lang}">{text}</TRANSL>'
            for lang, text in transls)
        body.append(
            f'<S id="{sid}"><FORM kindOf="standard">{form}</FORM>{ts}</S>')
    path.write_text(
        '<?xml version="1.0" ?>\n<TEXT id="t" xml:lang="ami">'
        + "".join(body) + "</TEXT>", encoding="utf-8")


def test_same_form_different_transl_is_soft_even_when_dedup_is_declared(tmp_path):
    """A homophone is not a leftover duplicate (maintainer, 2026-09-11).

    Blust's Thao dictionary has `a` the future marker and `a` the linking
    particle: one spelling, two words, two glosses. A corpus that declares dedup
    should still be told about the pair - it might be one entry whose glosses
    belong together as ver="alt" - but it is not a failure of the dedup step, so
    it stays SOFT. Only same words AND same meaning is HARD.
    """
    f = tmp_path / "a.xml"
    _write_xml_with_transls(f, [
        ("S_1", "a", [("en", "future marker")]),
        ("S_2", "a", [("en", "linking particle")]),
        ("S_3", "b", [("en", "same")]),
        ("S_4", "b", [("en", "same")]),
    ])
    findings = vds.find_duplicates(str(tmp_path), kind_of="standard",
                                   dedup_expected=True)
    by_text = {f_.normalized_text: f_ for f_ in findings}
    assert by_text["a"].severity == "SOFT"
    assert by_text["b"].severity == "HARD"


# ---------------------------------------------------------------------------
# The gloss key (maintainer, 2026-09-11)
# ---------------------------------------------------------------------------
#
# The FORM key is compared literally; the GLOSS key is a bag of words. Every
# pair below is a real one from Blust's Thao dictionary, which prints each
# entry twice - under its headword and again in the index - typeset
# independently each time, so the two copies disagree about presentation
# without disagreeing about meaning.

def _gloss(text):
    return vds.normalize_gloss_for_comparison(text)


@pytest.mark.parametrize("a,b", [
    # spacing around a slash
    ("was/ were fed", "was/were fed"),
    ("(don't) give it/ get it", "(don't) give it/get it"),
    # sentence case
    ("Did you take my money?", "did you take my money?"),
    # one separator swapped for another
    ("was put on, of clothing, was dressed",
     "was put on, of clothing; was dressed"),
    # the alternates listed the other way round
    ("move slightly, stir", "stir, move slightly"),
    ("I counted; I studied; I read", "I read; I studied; I counted"),
    # p.469 prints `k-in-arkar [PFc] was chewed by someone' -> karkar:4`.
    # 23 definitions end in an unpaired quote; it is the book's own typo and
    # must not keep an entry from its index twin.
    ("was chewed by someone", "was chewed by someone'"),
])
def test_presentation_differences_are_one_gloss(a, b):
    assert _gloss(a) == _gloss(b)


@pytest.mark.parametrize("a,b", [
    # a different word is a different gloss, however small
    ("leaf of a tree", "leaves of a tree"),
    ("be put on, of clothes, shoes", "be put on, of clothing, shoes"),
    ("place where one has walked", "the place where one has walked"),
    # "or" is a word, not a separator: this pair stays a question
    ("raised; tamed or domesticated", "raised; tamed, domesticated"),
    # one side saying more is a different gloss
    ("5,000", "5,000 (function of /da/- unknown)"),
    ("walk around it", "walk around it, circumambulate it"),
    ("be drunk (by someone)", "be drunk by someone, as water, be imbibed"),
])
def test_real_differences_survive(a, b):
    assert _gloss(a) != _gloss(b)


def test_an_apostrophe_or_hyphen_inside_a_word_is_part_of_it():
    assert _gloss("(don't) be quiet") == ("be", "don't", "quiet")
    assert _gloss("don't go") != _gloss("do go")
    assert _gloss("five-colored bird") != _gloss("five colored bird")


def test_a_gloss_of_pure_punctuation_keys_empty():
    assert _gloss("") == ()
    assert _gloss("  ,;  ") == ()


def test_the_form_key_stays_literal():
    """Only the gloss loosened. The FORM is language data."""
    assert vds.normalize_for_comparison("Yaku") != \
        vds.normalize_for_comparison("yaku")
    assert vds.normalize_for_comparison("a  b") == "a b"


def test_reordered_glosses_do_not_become_ver_alt_variants(tmp_path):
    """A survivor must not collect its own gloss back as a ver="alt".

    apply_removals merges any TRANSL the removed S had and the survivor
    lacked (POL-025). It uses the same key, so an arrangement the survivor
    already says is not a distinct translation of it.
    """
    from lxml import etree
    sys.path.insert(0, str(REPO / "QC" / "cleaning"))
    import remove_duplicate_sentences as rds

    (tmp_path / "a.xml").write_text(textwrap.dedent("""\
        <?xml version="1.0" encoding="utf-8"?>
        <TEXT id="T1" xml:lang="ami" citation="x" BibTeX_citation="x" copyright="x">
          <S id="s1">
            <FORM kindOf="standard">ma-ka-kakri</FORM>
            <TRANSL xml:lang="eng">move slightly, stir</TRANSL>
          </S>
          <S id="s2">
            <FORM kindOf="standard">ma-ka-kakri</FORM>
            <TRANSL xml:lang="eng">stir, move slightly</TRANSL>
          </S>
        </TEXT>
        """), encoding="utf-8")

    removals = rds.plan_removals(str(tmp_path), scope="file")
    assert [r[1] for r in removals] == ["s2"], removals
    rds.apply_removals(removals)

    survivors = etree.parse(str(tmp_path / "a.xml")).getroot().findall("S")
    assert len(survivors) == 1
    transls = survivors[0].findall("TRANSL")
    assert [t.text for t in transls] == ["move slightly, stir"]
    assert transls[0].get("ver") is None


# ---------------------------------------------------------------------------
# The key carries the language (Glosbe #180, 2026-09-13: Saisiyat `yako` and
# Truku `yako` collided in a multi-language corpus). trv + Truku resolves to
# Truku, trv otherwise to Seediq, through the shared QC/corpus_counts rule.
# ---------------------------------------------------------------------------

def _write_xml_lang(path: Path, lang: str, dialect: str, sentences):
    parts = ['<?xml version="1.0" encoding="utf-8"?>',
             f'<TEXT id="T_{path.stem}" xml:lang="{lang}" dialect="{dialect}" '
             'citation="x" BibTeX_citation="x" copyright="x">']
    for sid, forms in sentences:
        parts.append(f'  <S id="{sid}">')
        for kind, text in forms:
            parts.append(f'    <FORM kindOf="{kind}">{text}</FORM>')
        parts.append('  </S>')
    parts.append('</TEXT>')
    path.write_text("\n".join(parts), encoding="utf-8")


def test_same_spelling_in_two_languages_is_not_a_duplicate(tmp_path):
    _write_xml_lang(tmp_path / "xsy.xml", "xsy", "Saisiyat",
                    [("U000475", [("standard", "yako")])])
    _write_xml_lang(tmp_path / "trv.xml", "trv", "Truku",
                    [("U000111", [("standard", "yako")])])
    assert vds.find_duplicates(str(tmp_path), kind_of="standard") == []


def test_same_spelling_in_one_language_across_files_is_a_duplicate(tmp_path):
    _write_xml_lang(tmp_path / "a.xml", "xsy", "Saisiyat",
                    [("S_1", [("standard", "yako")])])
    _write_xml_lang(tmp_path / "b.xml", "xsy", "Saisiyat",
                    [("S_9", [("standard", "yako")])])
    findings = vds.find_duplicates(str(tmp_path), kind_of="standard")
    assert len(findings) == 1
    assert findings[0].language == "Saisiyat"
    assert findings[0].scope == "cross-file"
    assert findings[0].kind == "identical"
    assert {o.language for o in findings[0].occurrences} == {"Saisiyat"}


def test_trv_without_truku_dialect_is_seediq():
    assert vds.resolve_language("trv", "Truku") == "Truku"
    assert vds.resolve_language("trv", "Tegudaya") == "Seediq"
    assert vds.resolve_language("trv", None) == "Seediq"


def test_csv_carries_language_and_kind(tmp_path):
    _write_xml_lang(tmp_path / "a.xml", "ami", "Coastal",
                    [("S_1", [("standard", "nga'ay ho")]),
                     ("S_2", [("standard", "nga'ay ho")])])
    findings = vds.find_duplicates(str(tmp_path), kind_of="standard")
    out = tmp_path / "f.csv"
    vds._write_csv(findings, str(out))
    header, *rows = out.read_text(encoding="utf-8").splitlines()
    assert header.split(",")[:4] == ["severity", "scope", "language", "kind"]
    assert all(",Amis,identical," in r for r in rows), rows


# ---------------------------------------------------------------------------
# Dictionary roots with no definition (POL-065) are not duplicates of each other
# ---------------------------------------------------------------------------

def _write_dictionary(path: Path, body: str, dictionary: bool = True):
    attr = ' dictionary="yes"' if dictionary else ""
    path.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        f'<TEXT id="T1" xml:lang="ssf" citation="x" BibTeX_citation="x" copyright="x"{attr}>\n'
        f'{body}\n</TEXT>', encoding="utf-8")


def _root(sid, form="utu", root_id=None, transl=""):
    rid = sid if root_id is None else root_id
    return (f'<S id="{sid}" original_root="{form}" standard_root="{form}" root_id="{rid}">'
            f'<FORM kindOf="original">{form}</FORM><FORM kindOf="standard">{form}</FORM>{transl}</S>')


def test_two_roots_with_no_definition_are_not_duplicates(tmp_path):
    _write_dictionary(tmp_path / "d.xml", _root("r1") + _root("r2"))
    assert vds.find_duplicates(str(tmp_path), dedup_expected=True) == []


def test_a_root_with_no_definition_beside_a_defined_homograph_stays_soft(tmp_path):
    _write_dictionary(tmp_path / "d.xml", _root("r1") + _root("r2")
                      + _root("e1", transl='<TRANSL xml:lang="eng">grandchild</TRANSL>'))
    findings = vds.find_duplicates(str(tmp_path), dedup_expected=True)
    assert [(f.severity, f.kind) for f in findings] == [("SOFT", "translation-differs")]


def test_the_root_exception_needs_a_dictionary_file_and_a_self_root(tmp_path):
    # outside a dictionary file, and for entries filed under another root,
    # two S with the same FORM and no TRANSL are still the same sentence twice
    _write_dictionary(tmp_path / "a.xml", '<S id="a1"><FORM kindOf="standard">utu</FORM></S>'
                      '<S id="a2"><FORM kindOf="standard">utu</FORM></S>', dictionary=False)
    assert [f.severity for f in vds.find_duplicates(str(tmp_path), dedup_expected=True)] == ["HARD"]
    other = tmp_path / "other"
    other.mkdir()
    _write_dictionary(other / "b.xml", _root("b1", root_id="b9") + _root("b2", root_id="b9"))
    assert [f.severity for f in vds.find_duplicates(str(other), dedup_expected=True)] == ["HARD"]


def test_definition_less_entries_with_no_root_attributes_are_not_duplicates(tmp_path):
    # POL-065: an entry that is the root of nothing has no root attributes; two
    # such entries spelt alike, with no definition, are still two entries
    _write_dictionary(tmp_path / "d.xml", '<S id="n1"><FORM kindOf="original">utu</FORM>'
                      '<FORM kindOf="standard">utu</FORM></S>'
                      '<S id="n2"><FORM kindOf="original">utu</FORM><FORM kindOf="standard">utu</FORM></S>')
    assert vds.find_duplicates(str(tmp_path), dedup_expected=True) == []
