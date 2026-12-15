"""Tests for QC/cleaning/clean_xml.py per design at
.claude/plans/2026-05-29-clean-xml-extension-tests-design.md.

This is the EXTENSION round, layered on top of the basic round in
tests/cleaners/test_clean_xml.py. Many rules in the design require new
infrastructure (language-aware cleaning, CSV warning output, canonical-
orthography lookup, --hard-remove-segmentation flag, transformation
counter) that sub-project B will add. Tests for those behaviors are
pytest.mark.xfail(strict=True). When B implements them, the tests
flip to passing and pytest flags XPASS so the marker can be removed.

Test pattern: copy fixture to tmp_path, subprocess-invoke clean_xml.py
via `--corpora_path tmp_path`, assert on parsed FORM/TRANSL text via
lxml (not raw file bytes — fixture comments and re-serialization make
raw bytes unreliable).
"""
import subprocess
import sys
import unicodedata
from pathlib import Path

import pytest
from lxml import etree

from _helpers import csv_warning_exists as _csv_warning_exists
from _helpers import has_marker as _has_warning_signal


CLEAN_XML = Path(__file__).resolve().parents[2] / "QC" / "cleaning" / "clean_xml.py"

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

XFAIL_NOT_YET_IMPLEMENTED = (
    "Per design doc 2026-05-29-clean-xml-extension-tests-design.md: this "
    "behavior is deferred to sub-project B (language-aware cleaning, "
    "CSV warnings, --hard-remove-segmentation, transformation counter)."
)


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------


def _run_clean(corpora_path: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(CLEAN_XML), "--corpora_path", str(corpora_path),
         # isolate legacy tests from the quote-correction dictionary
         "--reference_dir", str(corpora_path / "_noref")],
        capture_output=True,
        text=True,
    )


def _form_texts_with_kindof(xml_path: Path, parent_tag: str, kindOf: str) -> list:
    """Return text values of all FORM elements with the given kindOf that
    are direct children of <parent_tag>.

    parent_tag: "S", "W", or "M".
    """
    tree = etree.parse(str(xml_path))
    return [
        f.text or ""
        for f in tree.findall(f".//{parent_tag}/FORM[@kindOf='{kindOf}']")
    ]


def _all_form_texts_under(xml_path: Path, parent_tag: str) -> list:
    """Return text values of every FORM that is a direct child of parent_tag,
    regardless of kindOf. Used for W/FORM and M/FORM positives (which have
    no kindOf attribute in the fixtures).
    """
    tree = etree.parse(str(xml_path))
    return [f.text or "" for f in tree.findall(f".//{parent_tag}/FORM")]


def _transl_texts(xml_path: Path, parent_tag: str = "S") -> list:
    """Return text values of all <TRANSL> elements directly under parent_tag."""
    tree = etree.parse(str(xml_path))
    return [t.text or "" for t in tree.findall(f".//{parent_tag}/TRANSL")]


def _s_ids(xml_path: Path) -> list:
    tree = etree.parse(str(xml_path))
    return [s.get("id") for s in tree.findall(".//S")]


# -----------------------------------------------------------------------------
# Plain-pass list (drives the C025 idempotency parametrization at end of file)
#
# Fixtures listed here are run through the cleaner twice; the second run
# must produce byte-identical output to the first run. Only include
# fixtures the cleaner can process successfully (no syntax problems);
# do NOT include xfail-target fixtures, because their "expected" result
# is the post-B behavior, not today's behavior.
# -----------------------------------------------------------------------------
IDEMPOTENT_FIXTURES = [
    "c001_fullwidth_paren_in_form.xml",
    "c001_fullwidth_paren_in_W_and_M_FORM.xml",
    "c001_fullwidth_paren_in_chinese_transl.xml",
    "c001_cjk_punctuation_in_japanese_transl.xml",
    "c001_fullwidth_paren_in_nonchinese_transl.xml",
    "c002_apostrophe_variants_in_form.xml",
    "c002_double_quote_variants_in_form.xml",
    "c002_apostrophe_in_nonchinese_transl.xml",
    "c002_ascii_apostrophe_in_chinese_transl.xml",
    "c002_double_quotes_in_chinese_transl.xml",
    "c002_title_marks_in_chinese_transl_preserved.xml",
    "c002_modifier_apostrophe_in_chinese_transl.xml",
    "c002b_ipa_stress_in_form.xml",
    "c003_repeated_terminal_punct.xml",
    "c004_nbsp_in_form_and_transl.xml",
    "c005_fullwidth_space_in_form.xml",
    "c006_caret_variant_in_form_and_transl.xml",
    "c010_nfd_in_form_all_tiers.xml",
    "c011_hyphens_preserved_in_original.xml",
    "c012_hyphens_in_standard_amis.xml",
    "c012_hyphens_in_standard_bunun.xml",
    "c012_hyphens_in_standard_thao.xml",
    "c012_null_morpheme_in_standard_trv.xml",
    "c012_null_morpheme_in_standard_bunun.xml",
    "c013_W_segmentation_preserved.xml",
    "c014_angle_gloss_in_W_transl.xml",
    "c019_d_stroke_in_bunun_form.xml",
    "c020_underscore_in_form.xml",
    "c024_parens_in_transl_preserved.xml",
    "c007_bopomofo_in_form.xml",
    "c022_sentence_initial_asterisk.xml",
    "c027_zero_width_in_form_and_transl.xml",
    "c028_double_encoded_entities.xml",
    "c029_tilde_lookalikes_in_form.xml",
]


# Fixtures whose target behavior is xfailed and therefore not idempotent
# under the current cleaner. When B implements a rule, remove its
# fixture from XFAIL_FIXTURES — the import-time drift assertion below
# will then require the fixture to be added to IDEMPOTENT_FIXTURES.
XFAIL_FIXTURES: set = set()


# Drift guard: enforce that IDEMPOTENT_FIXTURES + XFAIL_FIXTURES exactly
# cover every c-prefix fixture on disk. Adding a new c### fixture without
# updating one of these sets fails at import time, before any test runs.
_FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"
_ALL_C_FIXTURES = {p.name for p in _FIXTURES_DIR.glob("c[0-9][0-9][0-9]*_*.xml")}
_EXPECTED_IDEMPOTENT = _ALL_C_FIXTURES - XFAIL_FIXTURES
_UNEXPECTED = set(IDEMPOTENT_FIXTURES) - _EXPECTED_IDEMPOTENT
_MISSING = _EXPECTED_IDEMPOTENT - set(IDEMPOTENT_FIXTURES)
assert not _UNEXPECTED and not _MISSING, (
    "IDEMPOTENT_FIXTURES / XFAIL_FIXTURES drifted from c*_*.xml fixtures on disk.\n"
    f"  In IDEMPOTENT_FIXTURES but not on disk (or are xfail): {sorted(_UNEXPECTED)}\n"
    f"  On disk and not xfail, but missing from IDEMPOTENT_FIXTURES: {sorted(_MISSING)}"
)


# =============================================================================
# C001 — Full-width punctuation (language-aware)
# =============================================================================


def test_C001_fullwidth_paren_in_S_FORM_collapses_to_ASCII(
    tmp_path, fixtures_dir, copy_fixture
):
    """C001 positive: non-Chinese S/FORM[@kindOf='original'] has （X） collapsed to (X).

    clean_xml no longer touches FORM[@kindOf='standard'] — standardize.py owns
    that tier. Only the original tier is asserted here.
    """
    work = copy_fixture(fixtures_dir / "c001_fullwidth_paren_in_form.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    orig = _form_texts_with_kindof(work, "S", "original")
    assert orig == ["Halo (X)."], f"original FORM: {orig!r}"


def test_C001_fullwidth_paren_in_W_and_M_FORM_collapses(
    tmp_path, fixtures_dir, copy_fixture
):
    """C001 positive: W/FORM and M/FORM also have full-width parens collapsed.

    Per OQ1 resolution: the cleaner's .//FORM XPath intentionally
    matches W/FORM and M/FORM descendants, so swap_punctuation applies
    at every tier.
    """
    work = copy_fixture(
        fixtures_dir / "c001_fullwidth_paren_in_W_and_M_FORM.xml", tmp_path
    )
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    w_forms = _all_form_texts_under(work, "W")
    m_forms = _all_form_texts_under(work, "M")
    assert w_forms == ["Pa-rakat(X)-en"], f"W/FORM: {w_forms!r}"
    assert m_forms == ["rakat(Y)"], f"M/FORM: {m_forms!r}"


def test_C001_chinese_transl_fullwidth_paren_preserved(
    tmp_path, fixtures_dir, copy_fixture
):
    """C001 positive: full-width parens in Chinese TRANSL are NOT collapsed.

    This passes today because clean_trans never calls swap_punctuation
    (implicit asymmetry, not language-aware). After B lands explicit
    xml:lang branching the assertion should continue to hold for Chinese.
    """
    work = copy_fixture(
        fixtures_dir / "c001_fullwidth_paren_in_chinese_transl.xml", tmp_path
    )
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    transls = _transl_texts(work, "S")
    assert transls == ["你好（世界）。"], f"TRANSL: {transls!r}"


def test_C001_japanese_transl_cjk_punctuation_preserved(
    tmp_path, fixtures_dir, copy_fixture
):
    """C002 Branch C: Japanese TRANSL keeps its CJK punctuation verbatim.

    Japanese shares the punctuation repertoire Branch B protects for
    Chinese, but only Chinese was exempt from swap_punctuation, so a jpn
    TRANSL had 、 turned into ',' and （） into '()'. Corner brackets 「」
    are Japanese quotation marks, so Branch B's collapse to U+FF02 must
    not apply to them either.
    """
    work = copy_fixture(
        fixtures_dir / "c001_cjk_punctuation_in_japanese_transl.xml", tmp_path
    )
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    transls = _transl_texts(work, "S")
    assert transls == ["サボンカイシ（人名、長者ノ妹）。「起唱之語」"], (
        f"TRANSL: {transls!r}"
    )


def test_C001_nonchinese_transl_fullwidth_paren_collapses(
    tmp_path, fixtures_dir, copy_fixture
):
    """C001 xfail: full-width parens in a non-Chinese TRANSL should collapse.

    Currently clean_trans is xml:lang-blind and skips swap_punctuation
    for ALL TRANSL. After B branches on xml:lang, English (non-Chinese)
    TRANSL should be normalised.
    """
    work = copy_fixture(
        fixtures_dir / "c001_fullwidth_paren_in_nonchinese_transl.xml", tmp_path
    )
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    transls = _transl_texts(work, "S")
    assert transls == ["Hello (world)."], f"TRANSL: {transls!r}"


# =============================================================================
# C002 — Quote and apostrophe rules (language-aware, with warnings)
# =============================================================================


def test_C002_apostrophe_variants_in_form_collapse_to_ascii(
    tmp_path, fixtures_dir, copy_fixture
):
    """C002 Branch A positive (FORM): mixed apostrophe variants → ASCII U+0027
    in the original tier. clean_xml no longer touches the standard tier.
    """
    work = copy_fixture(
        fixtures_dir / "c002_apostrophe_variants_in_form.xml", tmp_path
    )
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    orig = _form_texts_with_kindof(work, "S", "original")[0]
    # Every single-quote-shape character must be U+0027 in the original tier.
    forbidden = {"’", "’", "ʼ", "ʻ", "`"}
    for ch in forbidden:
        assert ch not in orig, (
            f"original still contains {ch!r} (U+{ord(ch):04X}): {orig!r}"
        )
    # And the visible apostrophe characters should now be ASCII.
    assert orig.count("'") == 5, (
        f"original: expected 5 ASCII apostrophes; got {orig!r}"
    )


def test_C002_double_quote_variants_in_form_collapse_to_ascii(
    tmp_path, fixtures_dir, copy_fixture
):
    """C002 Branch A positive (FORM): mixed double-quote variants to ASCII U+0022
    in the original tier. clean_xml no longer touches the standard tier.
    """
    work = copy_fixture(
        fixtures_dir / "c002_double_quote_variants_in_form.xml", tmp_path
    )
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    orig = _form_texts_with_kindof(work, "S", "original")[0]
    forbidden = {
        "“", "”",  # LEFT/RIGHT DOUBLE QUOTATION MARK
        "《", "》",  # 《 》
        "「", "」",  # 「 」
        "『", "』",  # 『 』
    }
    for ch in forbidden:
        assert ch not in orig, (
            f"original still contains {ch!r} (U+{ord(ch):04X}): {orig!r}"
        )
    # Eight non-ASCII double-quote shapes in the input -> eight ASCII doubles out.
    assert orig.count('"') == 8, (
        f"original: expected 8 ASCII double quotes; got {orig!r}"
    )


def test_C002_apostrophe_in_nonchinese_transl_collapses(
    tmp_path, fixtures_dir, copy_fixture
):
    """C002 Branch A xfail (TRANSL): non-Chinese TRANSL should collapse U+2019 → '."""
    work = copy_fixture(
        fixtures_dir / "c002_apostrophe_in_nonchinese_transl.xml", tmp_path
    )
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    transls = _transl_texts(work, "S")
    assert transls == ["It's here."], f"TRANSL: {transls!r}"


def test_C002_double_quotes_in_chinese_transl_collapse_to_canonical(
    tmp_path, fixtures_dir, copy_fixture
):
    """C002 Branch B: Chinese TRANSL double quotes → full-width straight U+FF02."""
    work = copy_fixture(
        fixtures_dir / "c002_double_quotes_in_chinese_transl.xml", tmp_path
    )
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    transls = _transl_texts(work, "S")
    text = transls[0]
    # Curly typographic doubles must be gone...
    assert "“" not in text and "”" not in text, (
        f"curly doubles U+201C/U+201D should collapse to full-width "
        f"straight U+FF02: {text!r}"
    )
    # ...replaced by two full-width straight double quotes (U+FF02).
    assert text.count("＂") == 2, (
        f"expected two full-width straight double quotes (U+FF02); got {text!r}"
    )


def test_C002_title_marks_in_chinese_transl_preserved(
    tmp_path, fixtures_dir, copy_fixture
):
    """C002 Branch B: 《》/〈〉 are title marks, not quotes — left untouched.

    Genuine quotation 「讚」 still collapses to U+FF02, but the whole-work
    title mark 《》 (書名號) and part-work mark 〈〉 (篇名號) are preserved.
    """
    work = copy_fixture(
        fixtures_dir / "c002_title_marks_in_chinese_transl_preserved.xml", tmp_path
    )
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    text = _transl_texts(work, "S")[0]
    # Title marks survive verbatim.
    for ch in ("《", "》", "〈", "〉"):
        assert ch in text, f"title mark {ch!r} should be preserved: {text!r}"
    # The genuine corner-bracket quotation still collapses to U+FF02.
    assert "「" not in text and "」" not in text, (
        f"corner-bracket quotes should collapse to U+FF02: {text!r}"
    )
    assert text.count("＂") == 2, (
        f"expected the 「」 quote to become two U+FF02; got {text!r}"
    )


def test_C002_modifier_apostrophe_in_chinese_transl_warns(
    tmp_path, fixtures_dir, copy_fixture
):
    """C002 Branch B xfail: U+02BC in Chinese TRANSL should WARN (and not change).

    We assert on warning indicators (stderr text or CSV existence)
    because warn infrastructure is what's deferred. The character
    surviving is already trivially true; the meaningful new behavior
    is the warning.
    """
    work = copy_fixture(
        fixtures_dir / "c002_modifier_apostrophe_in_chinese_transl.xml", tmp_path
    )
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    # Character must survive unchanged.
    transls = _transl_texts(work, "S")
    assert "ʼ" in transls[0], f"TRANSL: {transls!r}"

    # Warning must be emitted (this is the xfail part).
    warned = _has_warning_signal(
        proc, ("c002", "u+02bc", "warning", "modifier apostrophe"), tmp_path
    )
    csv_ok = _csv_warning_exists(tmp_path, "c002")
    assert warned or csv_ok, (
        f"expected warning indicator for U+02BC in Chinese TRANSL; "
        f"stdout={proc.stdout!r}, stderr={proc.stderr!r}"
    )


def test_C002_ascii_apostrophe_in_chinese_transl_warns(
    tmp_path, fixtures_dir, copy_fixture
):
    """C002 Branch B xfail: ASCII U+0027 in Chinese TRANSL should WARN.

    Latin apostrophes in Chinese text are typically IME mistakes worth
    flagging.
    """
    work = copy_fixture(
        fixtures_dir / "c002_ascii_apostrophe_in_chinese_transl.xml", tmp_path
    )
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    transls = _transl_texts(work, "S")
    assert "'" in transls[0], f"TRANSL: {transls!r}"

    warned = _has_warning_signal(
        proc, ("c002", "ascii apostrophe", "warning", "latin apostrophe"), tmp_path
    )
    csv_ok = _csv_warning_exists(tmp_path, "c002")
    assert warned or csv_ok, (
        f"expected warning indicator for ASCII apostrophe in Chinese TRANSL; "
        f"stdout={proc.stdout!r}, stderr={proc.stderr!r}"
    )


# =============================================================================
# C002b — U+02C8 IPA primary stress mark
# =============================================================================


def test_C002b_ipa_stress_in_form_collapses_to_apostrophe(
    tmp_path, fixtures_dir, copy_fixture
):
    """C002b positive: U+02C8 in original FORM → ASCII U+0027 via swap_punctuation.
    clean_xml no longer touches the standard tier.
    """
    work = copy_fixture(fixtures_dir / "c002b_ipa_stress_in_form.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    orig = _form_texts_with_kindof(work, "S", "original")[0]
    assert "ˈ" not in orig, f"original still contains U+02C8: {orig!r}"
    assert orig == "pa'tas", f"original: {orig!r}"


def test_C002b_ipa_stress_warning_emitted(tmp_path, fixtures_dir, copy_fixture):
    """C002b xfail: U+02C8 transformation should also produce a WARN.

    Stress markers should not normally appear in Formosan corpora;
    visibility helps catch unexpected use. Currently no warning infra.
    """
    copy_fixture(fixtures_dir / "c002b_ipa_stress_in_form.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    warned = _has_warning_signal(
        proc, ("c002b", "u+02c8", "ipa stress", "stress mark"), tmp_path
    )
    csv_ok = _csv_warning_exists(tmp_path, "c002b")
    assert warned or csv_ok, (
        f"expected warning indicator for U+02C8; "
        f"stdout={proc.stdout!r}, stderr={proc.stderr!r}"
    )


# =============================================================================
# C003 — Repeated terminal punctuation
# =============================================================================


def test_C003_repeated_punct_collapses_in_form_and_transl(
    tmp_path, fixtures_dir, copy_fixture
):
    """C003 positive: !!, ??, --- collapse to single in FORM and TRANSL."""
    work = copy_fixture(fixtures_dir / "c003_repeated_terminal_punct.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    orig = _form_texts_with_kindof(work, "S", "original")[0]
    std = _form_texts_with_kindof(work, "S", "standard")[0]
    transl = _transl_texts(work, "S")[0]

    expected_orig = "Halo! Hapinangha? Pa-tas."
    expected_transl = "Hello! How are you? Wri-ting."
    assert orig == expected_orig, f"original: {orig!r}"
    # clean_xml no longer touches FORM[@kindOf='standard'] — standardize.py owns
    # that tier. The standard FORM is left byte-exact from the fixture.
    assert std == "Halo!! Hapinangha?? Pa---tas.", f"standard (untouched): {std!r}"
    assert transl == expected_transl, f"TRANSL: {transl!r}"


# =============================================================================
# C004 — Non-breaking space (U+00A0)
# =============================================================================


def test_C004_nbsp_collapses_in_form_and_transl(
    tmp_path, fixtures_dir, copy_fixture
):
    """C004 positive: U+00A0 disappears from FORM and TRANSL (raw-text pass)."""
    work = copy_fixture(fixtures_dir / "c004_nbsp_in_form_and_transl.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    # No NBSP anywhere in the cleaned file bytes.
    assert " " not in work.read_text(encoding="utf-8"), (
        "NBSP survived raw-text pass"
    )

    # And specifically not in any FORM or TRANSL text.
    for text in (
        _form_texts_with_kindof(work, "S", "original")
        + _form_texts_with_kindof(work, "S", "standard")
        + _transl_texts(work, "S")
    ):
        assert " " not in text, f"NBSP survived in: {text!r}"


# =============================================================================
# C005 — Full-width space (U+3000)
# =============================================================================


def test_C005_fullwidth_space_collapses_in_form(
    tmp_path, fixtures_dir, copy_fixture
):
    """C005 positive: U+3000 in original FORM disappears via normalize_whitespace.

    U+3000 is not in swap_punctuation's table but matches \\s+, so the
    cleaner incidentally collapses it. Pinning this so a future stricter
    regex doesn't silently break it.

    clean_xml no longer touches FORM[@kindOf='standard'] — only asserted
    on the original tier.
    """
    work = copy_fixture(fixtures_dir / "c005_fullwidth_space_in_form.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    orig = _form_texts_with_kindof(work, "S", "original")[0]
    assert "　" not in orig, f"original still has U+3000: {orig!r}"
    assert orig == "Halo hapinangha.", f"original: {orig!r}"


# =============================================================================
# C006 — Caret variant ⌃ (U+2303) → ^ on FORM, NEGATIVE PIN on TRANSL
# =============================================================================


def test_C006_caret_variants_normalize_everywhere_regardless_of_lang(
    tmp_path, fixtures_dir, copy_fixture
):
    """C006: every caret-variant Unicode character normalizes to ASCII '^'
    in FORM[@kindOf='original'] and both TRANSL tiers, regardless of language.
    The Chinese TRANSL assertion is the regression pin — a future coupling to
    the language-aware swap (which skips Chinese) would fail this loudly.

    clean_xml no longer touches FORM[@kindOf='standard'] — standardize.py owns
    that tier, so only the original FORM is asserted here.
    """
    work = copy_fixture(
        fixtures_dir / "c006_caret_variant_in_form_and_transl.xml", tmp_path
    )
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    orig = _form_texts_with_kindof(work, "S", "original")[0]
    assert orig == "a^b^c^d^e", f"FORM original: {orig!r}"

    tree = etree.parse(str(work))
    transls = {
        t.get(XML_LANG): t.text for t in tree.findall(".//S/TRANSL")
    }
    assert transls["eng"] == "arrowhead ^ caret ^ circ ^ fullwidth ^", (
        f"non-Chinese TRANSL: {transls['eng']!r}"
    )
    assert transls["zho"] == "^^^^", (
        f"Chinese TRANSL (caret normalization MUST happen regardless of lang): "
        f"{transls['zho']!r}"
    )


# =============================================================================
# C027 — Zero-width / BOM stripping (cleaner companion to V131 / TR16)
# =============================================================================


def test_C027_zero_width_stripped_everywhere_regardless_of_lang(
    tmp_path, fixtures_dir, copy_fixture
):
    """C027: the four zero-width / BOM codepoints (U+200B/200C/200D/FEFF)
    are stripped from FORM[@kindOf='original'] and both TRANSL tiers, regardless
    of language. The Chinese TRANSL assertion is the regression pin — a future
    coupling to the language-aware swap (which skips Chinese) would leave them
    in place.

    clean_xml no longer touches FORM[@kindOf='standard'] — standardize.py owns
    that tier, so only the original FORM is asserted here.
    """
    work = copy_fixture(
        fixtures_dir / "c027_zero_width_in_form_and_transl.xml", tmp_path
    )
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    zero_width = {"​", "‌", "‍", "﻿"}

    orig = _form_texts_with_kindof(work, "S", "original")[0]
    assert orig == "abcde", f"FORM original: {orig!r}"

    tree = etree.parse(str(work))
    transls = {t.get(XML_LANG): t.text for t in tree.findall(".//S/TRANSL")}
    # Non-Chinese: zero-width chars gone, visible words + spacing intact.
    assert not (zero_width & set(transls["eng"])), (
        f"non-Chinese TRANSL still has zero-width chars: {transls['eng']!r}"
    )
    assert transls["eng"] == "zwsp zwnj zwj bom", f"eng TRANSL: {transls['eng']!r}"
    # Chinese: the strip MUST run regardless of language → text becomes empty.
    assert not (zero_width & set(transls["zho"] or "")), (
        f"Chinese TRANSL still has zero-width chars (strip MUST be "
        f"language-agnostic): {transls['zho']!r}"
    )


# =============================================================================
# C007 — All named Bopomofo codepoints retained with per-occurrence warnings
# =============================================================================


def _all_bopomofo_chars() -> list[str]:
    """Return every named Bopomofo codepoint (verified set, runtime-computed)."""
    import unicodedata as _ud
    out = []
    for code in list(range(0x3100, 0x3130)) + list(range(0x31A0, 0x31C0)):
        try:
            if _ud.name(chr(code)).startswith("BOPOMOFO"):
                out.append(chr(code))
        except ValueError:
            continue
    return out


def test_C007_bopomofo_preserved(tmp_path, fixtures_dir, copy_fixture):
    """C007: every named Bopomofo codepoint must survive cleaning."""
    work = copy_fixture(fixtures_dir / "c007_bopomofo_in_form.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    expected = _all_bopomofo_chars()
    orig = _form_texts_with_kindof(work, "S", "original")[0]
    std = _form_texts_with_kindof(work, "S", "standard")[0]
    for ch in expected:
        assert ch in orig, f"original lost {ch!r} (U+{ord(ch):04X})"
        assert ch in std, f"standard lost {ch!r} (U+{ord(ch):04X})"


def test_C007_bopomofo_warning_emitted(tmp_path, fixtures_dir, copy_fixture):
    """C007: a c007 warning row is emitted for EACH Bopomofo character."""
    copy_fixture(fixtures_dir / "c007_bopomofo_in_form.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    csv_path = tmp_path / "cleaner_warnings.csv"
    assert csv_path.exists(), f"expected {csv_path} to exist"
    import csv as _csv
    rows = list(_csv.DictReader(csv_path.open(encoding="utf-8")))
    c007_chars = {r["character"] for r in rows if r["rule_id"] == "c007"}

    expected = set(_all_bopomofo_chars())
    missing = expected - c007_chars
    assert not missing, (
        f"missing c007 warnings for: {[(c, hex(ord(c))) for c in sorted(missing)]}"
    )


# =============================================================================
# C010 — NFC normalisation at S, W, M tiers
# =============================================================================


def test_C010_nfc_normalisation_at_all_form_tiers(
    tmp_path, fixtures_dir, copy_fixture
):
    """C010 positive: NFD input at S/FORM[@kindOf='original'], W/FORM, M/FORM
    → NFC after cleaning. clean_xml no longer touches S/FORM[@kindOf='standard']
    — standardize.py owns that tier, so it is not asserted here.
    """
    work = copy_fixture(fixtures_dir / "c010_nfd_in_form_all_tiers.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    s_orig = _form_texts_with_kindof(work, "S", "original")[0]
    w_forms = _all_form_texts_under(work, "W")
    m_forms = _all_form_texts_under(work, "M")

    for text, label in (
        (s_orig, "S/FORM original"),
        (w_forms[0], "W/FORM"),
        (m_forms[0], "M/FORM"),
    ):
        nfc = unicodedata.normalize("NFC", text)
        assert text == nfc, (
            f"{label} is not NFC: {text!r} vs NFC {nfc!r}"
        )
        # Specifically: the combining acute U+0301 must not survive as
        # a standalone codepoint.
        assert "́" not in text, (
            f"{label} still contains COMBINING ACUTE ACCENT: {text!r}"
        )


# =============================================================================
# C011 — Hyphens preserved in S/FORM original
# =============================================================================


def test_C011_hyphens_preserved_in_S_FORM_original(
    tmp_path, fixtures_dir, copy_fixture
):
    """C011 positive pin: hyphens in S/FORM[@kindOf="original"] are byte-exact.

    Today this is trivially true (the cleaner has no segmentation rule).
    Pin guards against future "strip segmentation" feature accidentally
    targeting the original tier.
    """
    work = copy_fixture(
        fixtures_dir / "c011_hyphens_preserved_in_original.xml", tmp_path
    )
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    orig = _form_texts_with_kindof(work, "S", "original")[0]
    assert orig == "M-kan =ku n-hapuy.", f"original: {orig!r}"


# =============================================================================
# C012b — clean_xml must never modify the standard tier (regression guard)
# =============================================================================


def test_clean_xml_leaves_standard_forms_untouched(tmp_path):
    xml = ('<TEXT id="t" citation="c" copyright="c" xml:lang="ami">'
           '<S id="S1"><FORM kindOf="original">a-b</FORM>'
           '<FORM kindOf="standard">a-b</FORM></S></TEXT>')
    d = tmp_path / "XML"; d.mkdir(parents=True)
    (d / "t.xml").write_text(xml, encoding="utf-8")
    proc = subprocess.run([sys.executable, str(CLEAN_XML),
                           "--corpora_path", str(tmp_path)],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    tree = etree.parse(str(d / "t.xml"))
    assert tree.find(".//S/FORM[@kindOf='standard']").text == "a-b"  # untouched


# =============================================================================
# C013 — W tier segmentation preserved
# =============================================================================


def test_C013_W_segmentation_markers_preserved(
    tmp_path, fixtures_dir, copy_fixture
):
    """C013 positive pin: W/FORM "-", "=", and "<um>" all survive verbatim.

    The angle-bracket form is on disk as "r&lt;um&gt;akat" and parses to
    "r<um>akat"; lxml re-serialises it correctly on write.
    """
    work = copy_fixture(fixtures_dir / "c013_W_segmentation_preserved.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    w_forms = _all_form_texts_under(work, "W")
    assert w_forms == ["Pa-rakat-en", "r<um>akat", "=ku"], (
        f"W/FORM list: {w_forms!r}"
    )


# =============================================================================
# C014 — Angle-bracket gloss survives cleaning in W/TRANSL
# =============================================================================


def test_C014_angle_gloss_in_W_transl_preserved(
    tmp_path, fixtures_dir, copy_fixture
):
    """C014 positive pin: W/TRANSL "walk<AV>-FAC" survives.

    The cleaner does not iterate W-level TRANSL at all (only direct
    S/TRANSL), so this is currently a free pass. The pin guards against
    a future TRANSL-descent change that might html.unescape or remove
    angle-bracket tokens.
    """
    work = copy_fixture(fixtures_dir / "c014_angle_gloss_in_W_transl.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    w_transls = _transl_texts(work, "W")
    assert w_transls == ["walk<AV>-FAC"], f"W/TRANSL: {w_transls!r}"


# =============================================================================
# C019 — đ preserved (negative pin)
# =============================================================================


def test_C019_d_stroke_preserved_in_bunun_form(
    tmp_path, fixtures_dir, copy_fixture
):
    """C019 positive pin: đ in Bunun FORM survives cleaning verbatim."""
    work = copy_fixture(fixtures_dir / "c019_d_stroke_in_bunun_form.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    orig = _form_texts_with_kindof(work, "S", "original")[0]
    std = _form_texts_with_kindof(work, "S", "standard")[0]
    assert "đ" in orig, f"original: đ should survive: {orig!r}"
    assert "đ" in std, f"standard: đ should survive: {std!r}"
    assert orig == "manaq đaiŋaz.", f"original: {orig!r}"
    assert std == "manaq đaiŋaz.", f"standard: {std!r}"


# =============================================================================
# C020 — Underscores preserved (negative pin)
# =============================================================================


def test_C020_underscores_preserved_in_form(
    tmp_path, fixtures_dir, copy_fixture
):
    """C020 positive pin: "_" in FORM survives cleaning."""
    work = copy_fixture(fixtures_dir / "c020_underscore_in_form.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    orig = _form_texts_with_kindof(work, "S", "original")[0]
    std = _form_texts_with_kindof(work, "S", "standard")[0]
    assert orig == "is_saiv.", f"original: {orig!r}"
    assert std == "is_saiv.", f"standard: {std!r}"


# =============================================================================
# C022 — Sentence-initial * warn but don't remove (xfail)
# =============================================================================


def test_C022_asterisk_in_form_warns_and_preserves(
    tmp_path, fixtures_dir, copy_fixture
):
    """C022: '*' may appear at ANY position in a FORM (not just
    sentence-initial). The cleaner warns per occurrence and preserves
    the FORM text unchanged.
    """
    work = copy_fixture(
        fixtures_dir / "c022_sentence_initial_asterisk.xml", tmp_path
    )
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    # All S elements still exist (no structural removal).
    ids = _s_ids(work)
    for sid in ("S_1", "S_2", "S_3", "S_4"):
        assert sid in ids, f"S ids: {ids!r}"

    # Each starred S still carries '*' in both FORM tiers.
    tree = etree.parse(str(work))
    for sid in ("S_1", "S_2", "S_3"):
        forms = [
            f.text
            for s in tree.findall(".//S")
            if s.get("id") == sid
            for f in s.findall("FORM")
        ]
        for form_text in forms:
            assert form_text and "*" in form_text, (
                f"S={sid} should preserve '*': {form_text!r}"
            )

    # Parse the warnings CSV and confirm c022 rows.
    csv_path = tmp_path / "cleaner_warnings.csv"
    assert csv_path.exists(), f"expected {csv_path}"
    import csv as _csv
    rows = list(_csv.DictReader(csv_path.open(encoding="utf-8")))
    c022_rows = [r for r in rows if r["rule_id"] == "c022"]
    starred_s_ids = {r["s_id"] for r in c022_rows}
    assert {"S_1", "S_2", "S_3"} <= starred_s_ids, (
        f"expected c022 warnings for S_1, S_2, S_3; got: {starred_s_ids}"
    )
    assert "S_4" not in starred_s_ids, (
        f"S_4 has no '*' and should NOT carry a c022 warning"
    )


# =============================================================================
# C024 — Parentheses in TRANSL preserved (negative pin)
# =============================================================================


def test_C024_parens_in_transl_preserved(tmp_path, fixtures_dir, copy_fixture):
    """C024 negative pin: ASCII parens in TRANSL survive cleaning."""
    work = copy_fixture(fixtures_dir / "c024_parens_in_transl_preserved.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    transl = _transl_texts(work, "S")[0]
    assert transl == "she (has) gone", f"TRANSL: {transl!r}"


# =============================================================================
# C025 — Idempotency (parametrized over every positive fixture)
# =============================================================================


@pytest.mark.parametrize("fixture_name", IDEMPOTENT_FIXTURES)
def test_C025_idempotency_for_positive_fixtures(
    tmp_path, fixtures_dir, copy_fixture, fixture_name
):
    """C025: running the cleaner twice produces the same result as once.

    For each plain-passing positive fixture we set up two parallel
    corpora directories: one gets a single clean pass, the other gets
    two. The file contents must be byte-identical at the end.
    """
    once_dir = tmp_path / "once"
    twice_dir = tmp_path / "twice"
    work_once = copy_fixture(fixtures_dir / fixture_name, once_dir)
    work_twice = copy_fixture(fixtures_dir / fixture_name, twice_dir)

    proc1 = _run_clean(once_dir)
    assert proc1.returncode == 0, f"first run stderr: {proc1.stderr}"
    proc2a = _run_clean(twice_dir)
    assert proc2a.returncode == 0, f"second-run #1 stderr: {proc2a.stderr}"
    proc2b = _run_clean(twice_dir)
    assert proc2b.returncode == 0, f"second-run #2 stderr: {proc2b.stderr}"

    assert work_once.read_bytes() == work_twice.read_bytes(), (
        f"cleaner is not idempotent for {fixture_name}: "
        f"once vs twice produces different bytes"
    )


# =============================================================================
# Infrastructure unit tests (no xfail — tests the helpers directly)
# =============================================================================

def test_get_xml_lang_from_direct_attribute():
    """_get_xml_lang finds xml:lang on the element itself."""
    from QC.cleaning.clean_xml import _get_xml_lang
    xml = b'<TEXT xml:lang="ami"><S><TRANSL xml:lang="eng">hi</TRANSL></S></TEXT>'
    tree = etree.fromstring(xml)
    transl = tree.find(".//TRANSL")
    assert _get_xml_lang(transl) == "eng"


def test_get_xml_lang_walks_up_to_ancestor():
    """_get_xml_lang walks up to the TEXT root if element has no xml:lang."""
    from QC.cleaning.clean_xml import _get_xml_lang
    xml = b'<TEXT xml:lang="ami"><S><FORM kindOf="original">x</FORM></S></TEXT>'
    tree = etree.fromstring(xml)
    form = tree.find(".//FORM")
    assert _get_xml_lang(form) == "ami"


def test_get_xml_lang_returns_none_when_missing():
    """_get_xml_lang returns None when no ancestor carries xml:lang."""
    from QC.cleaning.clean_xml import _get_xml_lang
    xml = b'<TEXT><S><FORM>x</FORM></S></TEXT>'
    tree = etree.fromstring(xml)
    form = tree.find(".//FORM")
    assert _get_xml_lang(form) is None


def test_cleaner_warnings_appends_rows(tmp_path):
    """CleanerWarnings.add() accumulates rows; write_csv() creates a CSV."""
    from QC.cleaning.clean_xml import CleanerWarnings
    w = CleanerWarnings(tmp_path / "out.csv")
    w.add("c002", str(tmp_path / "foo.xml"), "S_1", "ʼ", 3)
    w.add("c007", str(tmp_path / "bar.xml"), "S_2", "ㄇ", 0)
    w.write_csv()
    text = (tmp_path / "out.csv").read_text(encoding="utf-8").lower()
    assert "c002" in text
    assert "c007" in text
    assert "ʼ".lower() in text or "02bc" in text  # char or unicode point


def test_cleaner_warnings_no_file_when_empty(tmp_path):
    """CleanerWarnings.write_csv() does NOT create the file if no rows."""
    from QC.cleaning.clean_xml import CleanerWarnings
    w = CleanerWarnings(tmp_path / "out.csv")
    w.write_csv()
    assert not (tmp_path / "out.csv").exists()


def test_transform_counter_accumulates_and_formats():
    """TransformCounter.record() tallies pairs; summary() returns sorted rows."""
    from QC.cleaning.clean_xml import TransformCounter
    tc = TransformCounter()
    tc.record("（", "(", count=3)
    tc.record("）", ")", count=1)
    tc.record("（", "(", count=2)   # same pair, different call
    summary = tc.summary()
    # First row should be the highest-count pair (（ → (, total 5).
    assert summary[0]["count"] == 5
    assert summary[0]["input"] == "（"
    assert summary[0]["output"] == "("
    assert summary[1]["count"] == 1
    assert len(summary) == 2


def test_null_marker_glyphs_normalized_in_all_tiers(
    tmp_path, fixtures_dir, copy_fixture
):
    """ø/Ø/∅ in morpheme position normalize to canonical ∅ in every FORM
    (original AND standard, S/W/M levels). Letter-adjacent ø (Danish
    'Grønland') is untouched — it is a foreign letter, not an annotation."""
    work = copy_fixture(
        fixtures_dir / "null_morpheme_normalization.xml", tmp_path
    )
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"

    orig = _form_texts_with_kindof(work, "S", "original")[0]
    assert orig == "∅-sitangah bangcal-∅ ∅ ma-kero Grønland.", f"original: {orig!r}"
    assert _form_texts_with_kindof(work, "W", "original") == ["∅-sitangah"]
    assert _form_texts_with_kindof(work, "M", "original") == ["∅", "sitangah"]


@pytest.mark.parametrize("variant,name", [
    ("‐", "HYPHEN"),
    ("‑", "NON-BREAKING HYPHEN"),
    ("‒", "FIGURE DASH"),
    ("–", "EN DASH"),
    ("—", "EM DASH"),
    ("―", "HORIZONTAL BAR"),
    ("−", "MINUS SIGN"),
    ("﹘", "SMALL EM DASH"),
    ("﹣", "SMALL HYPHEN-MINUS"),
    ("－", "FULLWIDTH HYPHEN-MINUS"),
])
def test_clean_xml_canonicalizes_dashes_to_hyphen(tmp_path, variant, name):
    """Each dash/hyphen look-alike canonicalizes to ASCII '-' in original tier."""
    xml = (f'<TEXT id="t" citation="c" copyright="c" xml:lang="ami">'
           f'<S id="S1"><FORM kindOf="original">a{variant}b</FORM></S></TEXT>')
    d = tmp_path / "XML"; d.mkdir(parents=True)
    (d / "t.xml").write_text(xml, encoding="utf-8")
    proc = subprocess.run([sys.executable, str(CLEAN_XML),
                           "--corpora_path", str(tmp_path)],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    tree = etree.parse(str(d / "t.xml"))
    text = tree.find(".//S/FORM[@kindOf='original']").text
    assert text == "a-b", f"{name} (U+{ord(variant):04X}) did not canonicalize to '-'"


# =============================================================================
# C028 — double-encoded entity residue decoded to fixed point
# =============================================================================


def test_C028_double_encoded_angle_brackets_in_FORM_decoded(
    tmp_path, fixtures_dir, copy_fixture
):
    """C028 positive: post-parse '&lt;um&gt;' in FORM becomes real '<um>'."""
    work = copy_fixture(
        fixtures_dir / "c028_double_encoded_entities.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    orig = _form_texts_with_kindof(work, "S", "original")
    assert orig[0] == "a <um> b"


def test_C028_multiply_wrapped_residue_reaches_fixed_point(
    tmp_path, fixtures_dir, copy_fixture
):
    """C028: '&amp;lt;' (triple-encoded source) decodes all the way to '<'.

    Fixed-point decoding is what keeps the cleaner idempotent: a
    single-level decode would leave '&lt;' for the NEXT run to decode,
    changing output run over run.
    """
    work = copy_fixture(
        fixtures_dir / "c028_double_encoded_entities.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    orig = _form_texts_with_kindof(work, "S", "original")
    assert orig[1] == "x < y"


def test_C028_numeric_reference_decodes_then_flows_through_pipeline(
    tmp_path, fixtures_dir, copy_fixture
):
    """C028: '&#8212;' decodes to an em-dash, which the later dash pass
    canonicalizes to ASCII '-' — decode runs FIRST so decoded characters
    flow through the rest of the cleaning pipeline."""
    work = copy_fixture(
        fixtures_dir / "c028_double_encoded_entities.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    transl = _transl_texts(work)
    assert transl[0] == "dash - here"
    assert transl[1] == 'quote "word" end'


def test_C028_bare_ampersand_untouched(tmp_path, fixtures_dir, copy_fixture):
    """C028 negative: a lone '&' is not entity residue and must survive."""
    work = copy_fixture(
        fixtures_dir / "c028_double_encoded_entities.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    orig = _form_texts_with_kindof(work, "S", "original")
    transl = _transl_texts(work)
    assert orig[2] == "salt & pepper"
    assert transl[2] == "AT&T stays"


def test_C028_warning_rows_emitted(tmp_path, fixtures_dir, copy_fixture):
    """C028: each decoded residue occurrence emits a c028 warning row."""
    import csv as _csv
    copy_fixture(fixtures_dir / "c028_double_encoded_entities.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    warnings_csv = tmp_path / "cleaner_warnings.csv"
    assert warnings_csv.exists()
    with open(warnings_csv, newline="", encoding="utf-8") as f:
        rows = [r for r in _csv.DictReader(f) if r["rule_id"] == "c028"]
    assert rows, "expected c028 warning rows for decoded residue"


# =============================================================================
# C029 — tilde look-alikes canonicalize to ASCII '~' (POL-013 codepoint)
# =============================================================================


def test_C029_math_tilde_and_wave_dash_become_ascii(
    tmp_path, fixtures_dir, copy_fixture
):
    """U+223C (LaTeX math tilde) and U+301C (wave dash) -> '~' U+007E in
    FORM and non-Chinese TRANSL, so reduplication notation is one
    codepoint corpus-wide."""
    work = copy_fixture(
        fixtures_dir / "c029_tilde_lookalikes_in_form.xml", tmp_path)
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    orig = _form_texts_with_kindof(work, "S", "original")
    assert orig[0] == "Pa~pakat"
    assert orig[1] == "ma~kero"
    transl = _transl_texts(work)
    assert transl[0] == "RED~walk"
    assert "∼" not in " ".join(orig + transl)


def test_original_root_apostrophes_are_straightened_like_the_entry(tmp_path):
    """A dictionary entry's original_root gets the POL-010 apostrophe canonicalization its root's FORM gets, so the
    root keeps matching its own entry (V167 root_exists)."""
    d = tmp_path / "XML"
    d.mkdir()
    (d / "dict.xml").write_text(
        '<TEXT id="t" xml:lang="ami" dictionary="yes">'
        '<S id="r"><FORM kindOf="original">ma\u2019ulah</FORM></S>'
        '<S id="d" original_root="ma\u2019ulah,ka\u02bcen" root_id="r,k"><FORM kindOf="original">mi-ma\u2019ulah</FORM></S>'
        '<S id="k"><FORM kindOf="original">ka\u02bcen</FORM></S>'
        '</TEXT>', encoding="utf-8")
    proc = _run_clean(tmp_path)
    assert proc.returncode == 0, proc.stderr
    root = etree.parse(str(d / "dict.xml")).getroot()
    forms = {s.get("id"): s.find("FORM").text for s in root.iter("S")}
    assert forms == {"r": "ma'ulah", "d": "mi-ma'ulah", "k": "ka'en"}
    assert root.find(".//S[@id='d']").get("original_root") == "ma'ulah,ka'en"
