"""Tests for QC/validation/validate_glosses.py and QC/validation/rules/gloss.py.

Two layers of test:

1. Rule-level: invoke each rule function directly against an in-memory
   lxml tree. Fast, side-effect free, exercises the rule's logic without
   depending on the orchestrator. Used for V060–V065.

2. Orchestrator-level: subprocess-invoke validate_glosses.py against a
   fixture directory. Exercises the CLI surface, CSV outputs, and exit
   semantics (mirrors the test pattern in test_validate_xml.py).
"""
import subprocess
import sys
from io import BytesIO
from pathlib import Path

import pytest
from lxml import etree

from QC.validation.rules import gloss as gloss_rules
from QC.validation._finding import Severity


VALIDATE_GLOSSES = (
    Path(__file__).resolve().parents[2]
    / "QC"
    / "validation"
    / "validate_glosses.py"
)


def _parse(xml: str) -> etree._ElementTree:
    """Parse an inline XML string into an lxml ElementTree."""
    return etree.parse(BytesIO(xml.encode("utf-8")))


def _findings_for(rule, xml: str, path: Path | str = "test.xml"):
    """Run a single rule against the given XML and return its findings.

    The rule signature is (tree, path, index); index is None here
    because gloss rules don't consult the CorpusIndex.
    """
    tree = _parse(xml)
    return rule(tree, Path(path), None)


# Small reusable inline fixture. Use ``_TEXT_TEMPLATE.format(body=...)``
# inside tests for the smallest possible focused XML. Note the doubled
# braces in BibTeX_citation: ``{{t}}`` -> ``{t}`` after str.format.
_TEXT_TEMPLATE = """<?xml version="1.0" encoding="utf-8"?>
<TEXT id="T1" citation="t" BibTeX_citation="@t{{t}}" copyright="t" xml:lang="ami">
{body}
</TEXT>
"""


# ---------------------------------------------------------------------------
# V060: W-count vs. word-count (SOFT)
# ---------------------------------------------------------------------------


def test_V060_matching_W_and_word_count_clean():
    """Clean S: 3 whitespace words and 3 direct W children -> no V060."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">a b c</FORM>
        <W id="W1"><FORM kindOf="original">a</FORM></W>
        <W id="W2"><FORM kindOf="original">b</FORM></W>
        <W id="W3"><FORM kindOf="original">c</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v060_W_count_matches_word_count, xml)
    assert findings == [], f"expected no V060 finding; got {findings!r}"


def test_V060_mismatched_W_and_word_count_emits_SOFT():
    """3 words in FORM but 2 W children -> one SOFT V060 finding."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">a b c</FORM>
        <W id="W1"><FORM kindOf="original">a</FORM></W>
        <W id="W2"><FORM kindOf="original">b</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v060_W_count_matches_word_count, xml)
    assert len(findings) == 1, f"expected 1 V060 finding; got {findings!r}"
    f = findings[0]
    assert f.rule_id == "V060"
    assert f.severity is Severity.SOFT
    assert "S1" in f.location
    assert "3" in f.message and "2" in f.message


def test_V060_uses_original_FORM_in_preference_to_standard():
    """Original tier wins as the word-count source; standard tier ignored."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">a b c</FORM>
        <FORM kindOf="standard">a b c d e</FORM>
        <W id="W1"><FORM kindOf="original">a</FORM></W>
        <W id="W2"><FORM kindOf="original">b</FORM></W>
        <W id="W3"><FORM kindOf="original">c</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v060_W_count_matches_word_count, xml)
    assert findings == [], (
        f"V060 must use FORM[@kindOf='original'] (3 words) not standard "
        f"(5 words); got {findings!r}"
    )


def test_V060_no_FORM_at_all_emits_nothing():
    """S with no FORM at all: rule no-ops (V010/V013 handle that)."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <W id="W1"><FORM kindOf="original">a</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v060_W_count_matches_word_count, xml)
    assert findings == [], f"expected no V060 finding; got {findings!r}"


def test_V060_sentence_only_file_emits_nothing():
    """A file with no W tier anywhere is not word-segmented, so a W-count
    of zero is the intended state, not a mismatch. Without this guard the
    rule fired once per sentence on every sentence-only corpus."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">a b c</FORM>
      </S>
      <S id="S2">
        <FORM kindOf="original">d e</FORM>
      </S>""")
    findings = _findings_for(gloss_rules.v060_W_count_matches_word_count, xml)
    assert findings == [], f"expected no V060 finding; got {findings!r}"


def test_V060_skips_unsegmented_S_in_a_partially_segmented_file():
    """S2 has no W at all. That is a W-tier *presence* question, owned by
    V148 (POL-041); V060 only compares counts where a W tier exists, so it
    must not also report S2 as a count mismatch."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">a b</FORM>
        <W id="W1"><FORM kindOf="original">a</FORM></W>
        <W id="W2"><FORM kindOf="original">b</FORM></W>
      </S>
      <S id="S2">
        <FORM kindOf="original">d e</FORM>
      </S>""")
    findings = _findings_for(gloss_rules.v060_W_count_matches_word_count, xml)
    assert findings == [], f"expected no V060 finding; got {findings!r}"


def test_V060_still_flags_a_real_mismatch_in_a_segmented_S():
    """The guards must not silence the rule's actual job."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">a b c</FORM>
        <W id="W1"><FORM kindOf="original">a</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v060_W_count_matches_word_count, xml)
    assert len(findings) == 1, f"expected one V060 finding; got {findings!r}"


# ---------------------------------------------------------------------------
# V061: M-count vs. implied-morpheme-count (SOFT)
# ---------------------------------------------------------------------------


def test_V061_monomorphemic_with_no_M_clean():
    """W FORM 'ka' (1 morpheme) with 0 M children -> exception, no finding."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">ka</FORM>
        <W id="W1"><FORM kindOf="original">ka</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v061_M_count_matches_form_segmentation, xml)
    assert findings == [], f"expected no V061 finding; got {findings!r}"


def test_V061_hyphenated_with_matching_M_clean():
    """W FORM 'ika-doa' (2 morphemes) with 2 M children -> no finding."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">ika-doa</FORM>
        <W id="W1">
          <FORM kindOf="original">ika-doa</FORM>
          <M id="M1"><FORM>ika</FORM></M>
          <M id="M2"><FORM>doa</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v061_M_count_matches_form_segmentation, xml)
    assert findings == [], f"expected no V061 finding; got {findings!r}"


def test_V061_infix_with_matching_M_clean():
    """W FORM 'k<um>ita' (infix + root = 2 morphemes) with 2 M -> no finding."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">k&lt;um&gt;ita</FORM>
        <W id="W1">
          <FORM kindOf="original">k&lt;um&gt;ita</FORM>
          <M id="M1"><FORM>-um-</FORM></M>
          <M id="M2"><FORM>kita</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v061_M_count_matches_form_segmentation, xml)
    assert findings == [], f"expected no V061 finding; got {findings!r}"


def test_V061_hyphen_notated_infix_with_matching_M_clean():
    """W FORM 'G-m-ealu' writes the infix with hyphens (-m-) instead of
    <m>; the M tier confirms it (M2 FORM '-m-' is infix-shaped). Root
    'Gealu' + infix 'm' = 2 morphemes, matching the 2 M children -> no
    finding. Without infix awareness this would mis-count as 3."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">G-m-ealu</FORM>
        <W id="W1">
          <FORM kindOf="original">G-m-ealu</FORM>
          <M id="M1"><FORM>G-ealu</FORM></M>
          <M id="M2"><FORM>-m-</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v061_M_count_matches_form_segmentation, xml)
    assert findings == [], f"expected no V061 finding; got {findings!r}"


def test_V061_prefix_root_suffix_still_counts_three():
    """Disambiguation guard: 'k-anak-an' is prefix-root-suffix (no
    infix-shaped M), so it must still imply 3 morphemes. With 3 Ms ->
    clean; the hyphen-infix fix must NOT collapse genuine 3-way
    segmentation."""
    clean = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">k-anak-an</FORM>
        <W id="W1">
          <FORM kindOf="original">k-anak-an</FORM>
          <M id="M1"><FORM>k-</FORM></M>
          <M id="M2"><FORM>anak</FORM></M>
          <M id="M3"><FORM>-an</FORM></M>
        </W>
      </S>""")
    assert _findings_for(gloss_rules.v061_M_count_matches_form_segmentation, clean) == []
    # ...and with only 2 Ms it must STILL flag (expected 3, actual 2).
    short = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">k-anak-an</FORM>
        <W id="W1">
          <FORM kindOf="original">k-anak-an</FORM>
          <M id="M1"><FORM>k-</FORM></M>
          <M id="M2"><FORM>anak</FORM></M>
        </W>
      </S>""")
    assert len(_findings_for(gloss_rules.v061_M_count_matches_form_segmentation, short)) == 1


def test_V061_infix_with_too_few_M_emits_SOFT():
    """W FORM 'k<um>ita' (expected 2) with only 1 M -> SOFT V061."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">k&lt;um&gt;ita</FORM>
        <W id="W1">
          <FORM kindOf="original">k&lt;um&gt;ita</FORM>
          <M id="M1"><FORM>kita</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v061_M_count_matches_form_segmentation, xml)
    assert len(findings) == 1, f"expected 1 V061 finding; got {findings!r}"
    f = findings[0]
    assert f.rule_id == "V061"
    assert f.severity is Severity.SOFT
    assert "W1" in f.location


def test_V061_clitic_boundary_clean():
    """W FORM 'ma=luhay' (= boundary, 2 morphemes) with 2 M -> no finding."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">ma=luhay</FORM>
        <W id="W1">
          <FORM kindOf="original">ma=luhay</FORM>
          <M id="M1"><FORM>ma</FORM></M>
          <M id="M2"><FORM>luhay</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v061_M_count_matches_form_segmentation, xml)
    assert findings == [], f"expected no V061 finding; got {findings!r}"


def test_V061_W_with_no_FORM_emits_nothing():
    """W with no FORM at all: rule no-ops (V011 handles missing FORM)."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">x</FORM>
        <W id="W1"></W>
      </S>""")
    findings = _findings_for(gloss_rules.v061_M_count_matches_form_segmentation, xml)
    assert findings == [], f"expected no V061 finding; got {findings!r}"


# ---------------------------------------------------------------------------
# V062: infix M should have an angle-bracket gloss (SOFT)
# Moved from rules/hard.py to rules/gloss.py during B9.3. The pre-move
# fixture files (v062_infix_M_*.xml) are reused.
# ---------------------------------------------------------------------------


def test_V062_infix_M_without_angle_gloss_emits_SOFT(fixtures_dir):
    """V062 (negative): infix M FORM lacking angle-bracket gloss -> SOFT.

    SOFT, not HARD: a corpus may gloss infixes in prose rather than
    Leipzig angle-bracket notation, which is a notation difference
    rather than missing data. Reported, never fatal.
    """
    xml = (fixtures_dir / "v062_infix_M_without_angle_gloss.xml").read_text(encoding="utf-8")
    findings = _findings_for(gloss_rules.v062_infix_M_needs_angle_gloss, xml)
    assert len(findings) == 1, f"expected 1 V062 finding; got {findings!r}"
    f = findings[0]
    assert f.rule_id == "V062"
    assert f.severity is Severity.SOFT, f"V062 must not be HARD; got {f!r}"
    assert "infix" in f.message.lower()


def test_V062_infix_M_with_angle_gloss_emits_nothing(fixtures_dir):
    """V062 (positive): infix M FORM correctly paired with <AV> gloss."""
    xml = (fixtures_dir / "v062_infix_M_with_angle_gloss.xml").read_text(encoding="utf-8")
    findings = _findings_for(gloss_rules.v062_infix_M_needs_angle_gloss, xml)
    assert findings == [], f"expected no V062 finding; got {findings!r}"


def test_V062_non_infix_M_emits_nothing():
    """V062: non-infix-shaped M FORM doesn't trigger the rule."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">ka</FORM>
        <W id="W1">
          <FORM kindOf="original">ka</FORM>
          <M id="M1"><FORM>ka</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v062_infix_M_needs_angle_gloss, xml)
    assert findings == [], f"expected no V062 finding; got {findings!r}"


# ---------------------------------------------------------------------------
# V063: W-FORM segmentation preservation
# (HARD; SOFT when the FILE has no standard tier at all)
# ---------------------------------------------------------------------------


def test_V063_low_marker_count_below_threshold_emits_nothing():
    """S-level FORM has 3 markers (not > 3) -> V063 does not fire."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">M-kan =ku n-hapuy.</FORM>
        <W id="W1"><FORM kindOf="original">M-kan</FORM><FORM kindOf="standard">M-kan</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v063_W_FORM_retains_segmentation, xml)
    assert findings == [], (
        f"V063 should not fire when S-FORM has <=3 markers; got {findings!r}"
    )


def test_V063_above_threshold_with_preserved_markers_clean():
    """S has 5 markers (>3); W-original and W-standard each retain >=3 -> clean."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">Pa-rakat-en =ku n-hapuy=mu</FORM>
        <W id="W1">
          <FORM kindOf="original">Pa-rakat-en</FORM>
          <FORM kindOf="standard">Pa-rakat-en</FORM>
        </W>
        <W id="W2">
          <FORM kindOf="original">=ku</FORM>
          <FORM kindOf="standard">=ku</FORM>
        </W>
        <W id="W3">
          <FORM kindOf="original">n-hapuy=mu</FORM>
          <FORM kindOf="standard">n-hapuy=mu</FORM>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v063_W_FORM_retains_segmentation, xml)
    assert findings == [], f"expected no V063 findings; got {findings!r}"


def test_V063_above_threshold_with_stripped_original_emits_HARD():
    """S has 5 markers; W-original retains 0 -> HARD V063."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">Pa-rakat-en =ku n-hapuy=mu</FORM>
        <W id="W1">
          <FORM kindOf="original">Parakaten</FORM>
          <FORM kindOf="standard">Pa-rakat-en</FORM>
        </W>
        <W id="W2">
          <FORM kindOf="original">ku</FORM>
          <FORM kindOf="standard">=ku</FORM>
        </W>
        <W id="W3">
          <FORM kindOf="original">nhapuymu</FORM>
          <FORM kindOf="standard">n-hapuy=mu</FORM>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v063_W_FORM_retains_segmentation, xml)
    assert any(f.rule_id == "V063" and f.severity is Severity.HARD for f in findings), (
        f"expected at least one HARD V063 finding for stripped W-original; "
        f"got {findings!r}"
    )


def test_V063_above_threshold_with_stripped_standard_emits_HARD():
    """S has 5 markers; W-standard retains 0 -> HARD V063."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">Pa-rakat-en =ku n-hapuy=mu</FORM>
        <W id="W1">
          <FORM kindOf="original">Pa-rakat-en</FORM>
          <FORM kindOf="standard">Parakaten</FORM>
        </W>
        <W id="W2">
          <FORM kindOf="original">=ku</FORM>
          <FORM kindOf="standard">ku</FORM>
        </W>
        <W id="W3">
          <FORM kindOf="original">n-hapuy=mu</FORM>
          <FORM kindOf="standard">nhapuymu</FORM>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v063_W_FORM_retains_segmentation, xml)
    assert any(f.rule_id == "V063" and f.severity is Severity.HARD for f in findings), (
        f"expected at least one HARD V063 finding for stripped W-standard; "
        f"got {findings!r}"
    )


def test_V063_S_with_no_W_children_no_ops():
    """Legitimately unsegmented S (no W children) -> rule no-ops."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">a-b-c=d-e</FORM>
      </S>""")
    findings = _findings_for(gloss_rules.v063_W_FORM_retains_segmentation, xml)
    assert findings == [], f"expected no V063 finding; got {findings!r}"


def test_V063_S_with_no_segmentation_markers_no_ops():
    """S-FORM has 0 markers -> rule no-ops."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">abc def</FORM>
        <W id="W1">
          <FORM kindOf="original">abc</FORM>
          <FORM kindOf="standard">abc</FORM>
        </W>
        <W id="W2">
          <FORM kindOf="original">def</FORM>
          <FORM kindOf="standard">def</FORM>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v063_W_FORM_retains_segmentation, xml)
    assert findings == [], f"expected no V063 finding; got {findings!r}"


# --- V063 standard-tier severity split, decided PER FILE (a corpus may -----
# --- legitimately have no standard tier at all) -----------------------------


def test_V063_standard_tier_present_but_stripped_is_still_HARD():
    """The tier EXISTS and under-retains -> HARD, and no SOFT.

    Guards the regression case the rule was written for: a corpus that
    does maintain a standard tier whose cleaner dropped its markers.
    """
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">Pa-rakat-en =ku n-hapuy=mu</FORM>
        <W id="W1">
          <FORM kindOf="original">Pa-rakat-en</FORM>
          <FORM kindOf="standard">Parakaten</FORM>
        </W>
        <W id="W2">
          <FORM kindOf="original">=ku</FORM>
          <FORM kindOf="standard">ku</FORM>
        </W>
        <W id="W3">
          <FORM kindOf="original">n-hapuy=mu</FORM>
          <FORM kindOf="standard">nhapuymu</FORM>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v063_W_FORM_retains_segmentation, xml)
    assert len(findings) == 1, f"expected exactly one finding; got {findings!r}"
    assert findings[0].severity is Severity.HARD, (
        f"a present-but-stripped standard tier must stay HARD; got {findings[0]!r}"
    )
    assert "standard" in findings[0].message


def test_V063_no_standard_tier_at_all_is_exactly_one_SOFT():
    """No W in the file carries a standard FORM -> one SOFT, zero HARD.

    Nothing was stripped; there is no standard tier to check. Per the
    maintainer's ruling (and V014), that is a warning, not a failure —
    but it is still reported rather than silently skipped.
    """
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">Pa-rakat-en =ku n-hapuy=mu</FORM>
        <W id="W1"><FORM kindOf="original">Pa-rakat-en</FORM></W>
        <W id="W2"><FORM kindOf="original">=ku</FORM></W>
        <W id="W3"><FORM kindOf="original">n-hapuy=mu</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v063_W_FORM_retains_segmentation, xml)
    assert len(findings) == 1, f"expected exactly one finding; got {findings!r}"
    f = findings[0]
    assert f.rule_id == "V063"
    assert f.severity is Severity.SOFT, f"expected SOFT; got {f!r}"
    assert not any(x.severity is Severity.HARD for x in findings)
    assert "no standard tier" in f.message, (
        f"message should say plainly that there is no standard tier; got {f.message!r}"
    )


def test_V063_original_branch_still_HARD_when_no_standard_tier():
    """The original-tier branch is untouched and fires independently.

    Same no-standard-tier sentence, but the W originals are stripped:
    one HARD (original) plus one SOFT (unverifiable standard).
    """
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">Pa-rakat-en =ku n-hapuy=mu</FORM>
        <W id="W1"><FORM kindOf="original">Parakaten</FORM></W>
        <W id="W2"><FORM kindOf="original">ku</FORM></W>
        <W id="W3"><FORM kindOf="original">nhapuymu</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v063_W_FORM_retains_segmentation, xml)
    hard = [f for f in findings if f.severity is Severity.HARD]
    soft = [f for f in findings if f.severity is Severity.SOFT]
    assert len(hard) == 1 and "'original'" in hard[0].message, (
        f"expected one HARD original-tier finding; got {findings!r}"
    )
    assert len(soft) == 1, f"expected one SOFT standard-tier finding; got {findings!r}"


def test_V063_conforming_sentence_without_standard_tier_and_with_one():
    """Sanity pair: a fully conforming S emits nothing either way."""
    with_standard = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">Pa-rakat-en =ku n-hapuy=mu</FORM>
        <W id="W1">
          <FORM kindOf="original">Pa-rakat-en</FORM>
          <FORM kindOf="standard">Pa-rakat-en</FORM>
        </W>
        <W id="W2">
          <FORM kindOf="original">=ku</FORM>
          <FORM kindOf="standard">=ku</FORM>
        </W>
        <W id="W3">
          <FORM kindOf="original">n-hapuy=mu</FORM>
          <FORM kindOf="standard">n-hapuy=mu</FORM>
        </W>
      </S>""")
    assert _findings_for(
        gloss_rules.v063_W_FORM_retains_segmentation, with_standard) == []


def test_V063_partial_standard_tier_counts_as_having_one():
    """One W has a standard FORM, the others none -> the tier EXISTS.

    Locks in the granularity choice: presence is decided from any
    standard-tier W FORM in the file, so under-retention here is a real
    HARD rather than the unverifiable-SOFT case. A partially populated
    standard tier is an anomaly in its own right (V014 counts it), not
    a reason to soften V063.
    """
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">Pa-rakat-en =ku n-hapuy=mu</FORM>
        <W id="W1">
          <FORM kindOf="original">Pa-rakat-en</FORM>
          <FORM kindOf="standard">Parakaten</FORM>
        </W>
        <W id="W2"><FORM kindOf="original">=ku</FORM></W>
        <W id="W3"><FORM kindOf="original">n-hapuy=mu</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v063_W_FORM_retains_segmentation, xml)
    assert len(findings) == 1, f"expected exactly one finding; got {findings!r}"
    assert findings[0].severity is Severity.HARD, (
        f"a partially present standard tier still counts as present; got {findings[0]!r}"
    )


def test_V063_severity_is_decided_per_file_not_per_sentence():
    """A mixed file: S1 has a stripped standard tier, S2 has none -> BOTH HARD.

    A standard tier is all-or-nothing for a file: if the file has one,
    it should appear in every sentence. So S2's missing tier does not
    buy it a SOFT — in a file that has the tier, a sentence lacking it
    is a defect worth failing on. A per-sentence test would wrongly
    make S2 SOFT.
    """
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">Pa-rakat-en =ku n-hapuy=mu</FORM>
        <W id="W1">
          <FORM kindOf="original">Pa-rakat-en</FORM>
          <FORM kindOf="standard">Parakaten</FORM>
        </W>
        <W id="W2">
          <FORM kindOf="original">=ku</FORM>
          <FORM kindOf="standard">ku</FORM>
        </W>
        <W id="W3">
          <FORM kindOf="original">n-hapuy=mu</FORM>
          <FORM kindOf="standard">nhapuymu</FORM>
        </W>
      </S>
      <S id="S2">
        <FORM kindOf="original">Pa-rakat-en =ku n-hapuy=mu</FORM>
        <W id="W4"><FORM kindOf="original">Pa-rakat-en</FORM></W>
        <W id="W5"><FORM kindOf="original">=ku</FORM></W>
        <W id="W6"><FORM kindOf="original">n-hapuy=mu</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v063_W_FORM_retains_segmentation, xml)
    by_loc = {f.location: f.severity for f in findings}
    assert by_loc == {"S=S1": Severity.HARD, "S=S2": Severity.HARD}, (
        f"expected both sentences HARD in a file that has a standard tier; "
        f"got {findings!r}"
    )
    assert all("standard" in f.message for f in findings)


def test_V063_file_with_no_standard_tier_anywhere_is_all_SOFT():
    """Two sentences, no standard FORM anywhere in the file.

    The file-level test finds no standard tier, so every qualifying
    sentence gets the SOFT unverifiable finding and the run has zero
    HARD V063 — the WakelinTexts-on-work/b3-wakelin case.
    """
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">Pa-rakat-en =ku n-hapuy=mu</FORM>
        <W id="W1"><FORM kindOf="original">Pa-rakat-en</FORM></W>
        <W id="W2"><FORM kindOf="original">=ku</FORM></W>
        <W id="W3"><FORM kindOf="original">n-hapuy=mu</FORM></W>
      </S>
      <S id="S2">
        <FORM kindOf="original">Pa-rakat-en =ku n-hapuy=mu</FORM>
        <W id="W4"><FORM kindOf="original">Pa-rakat-en</FORM></W>
        <W id="W5"><FORM kindOf="original">=ku</FORM></W>
        <W id="W6"><FORM kindOf="original">n-hapuy=mu</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v063_W_FORM_retains_segmentation, xml)
    assert [f.severity for f in findings] == [Severity.SOFT, Severity.SOFT], (
        f"expected one SOFT per sentence and no HARD; got {findings!r}"
    )
    assert not any(f.severity is Severity.HARD for f in findings)
    assert all("no standard tier in this file" in f.message for f in findings)


def test_V063_sentence_without_standard_tier_in_a_file_that_has_one_is_HARD():
    """A single tier-less sentence in a standard-tier file -> HARD, not SOFT.

    The other sentence establishes that the file has a standard tier
    (and is itself clean, emitting nothing). S2 carries no standard
    FORM at all, so its standard_sum is 0 and the standard branch
    fails it exactly as it always did.
    """
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">Pa-rakat-en =ku n-hapuy=mu</FORM>
        <W id="W1">
          <FORM kindOf="original">Pa-rakat-en</FORM>
          <FORM kindOf="standard">Pa-rakat-en</FORM>
        </W>
        <W id="W2">
          <FORM kindOf="original">=ku</FORM>
          <FORM kindOf="standard">=ku</FORM>
        </W>
        <W id="W3">
          <FORM kindOf="original">n-hapuy=mu</FORM>
          <FORM kindOf="standard">n-hapuy=mu</FORM>
        </W>
      </S>
      <S id="S2">
        <FORM kindOf="original">Pa-rakat-en =ku n-hapuy=mu</FORM>
        <W id="W4"><FORM kindOf="original">Pa-rakat-en</FORM></W>
        <W id="W5"><FORM kindOf="original">=ku</FORM></W>
        <W id="W6"><FORM kindOf="original">n-hapuy=mu</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v063_W_FORM_retains_segmentation, xml)
    assert len(findings) == 1, f"expected exactly one finding; got {findings!r}"
    f = findings[0]
    assert f.location == "S=S2" and f.severity is Severity.HARD, (
        f"a tier-less sentence inside a standard-tier file must be HARD; got {f!r}"
    )
    assert "standard" in f.message


# ---------------------------------------------------------------------------
# V064: every M should have a TRANSL (SOFT)
# ---------------------------------------------------------------------------


def test_V064_M_with_TRANSL_clean():
    """Every M with a TRANSL child -> no V064."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">a-b</FORM>
        <W id="W1">
          <FORM kindOf="original">a-b</FORM>
          <M id="M1"><FORM>a</FORM><TRANSL xml:lang="eng">A</TRANSL></M>
          <M id="M2"><FORM>b</FORM><TRANSL xml:lang="eng">B</TRANSL></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v064_every_M_has_TRANSL, xml)
    assert findings == [], f"expected no V064 finding; got {findings!r}"


def test_V064_one_M_missing_TRANSL_emits_one_SOFT():
    """One M lacks TRANSL -> one SOFT V064 citing that M's id.

    SOFT, not HARD: for some corpora only some words are glossed, so
    gloss completeness is flagged in case it is unexpected but can
    never fail the run.
    """
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">a-b</FORM>
        <W id="W1">
          <FORM kindOf="original">a-b</FORM>
          <M id="M1"><FORM>a</FORM><TRANSL xml:lang="eng">A</TRANSL></M>
          <M id="M2"><FORM>b</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v064_every_M_has_TRANSL, xml)
    assert len(findings) == 1, f"expected 1 V064 finding; got {findings!r}"
    f = findings[0]
    assert f.rule_id == "V064"
    assert f.severity is Severity.SOFT, f"V064 must not be HARD; got {f!r}"
    assert "M2" in f.location


def test_V064_all_M_missing_TRANSL_emits_per_M():
    """All M missing TRANSL -> one Finding per M."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">a-b</FORM>
        <W id="W1">
          <FORM kindOf="original">a-b</FORM>
          <M id="M1"><FORM>a</FORM></M>
          <M id="M2"><FORM>b</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v064_every_M_has_TRANSL, xml)
    assert len(findings) == 2, f"expected 2 V064 findings; got {findings!r}"
    locations = {f.location for f in findings}
    assert "M=M1" in locations
    assert "M=M2" in locations


def test_V064_no_M_at_all_no_ops():
    """W with no M children -> V064 doesn't fire."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">a</FORM>
        <W id="W1"><FORM kindOf="original">a</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v064_every_M_has_TRANSL, xml)
    assert findings == [], f"expected no V064 finding; got {findings!r}"


# ---------------------------------------------------------------------------
# V065: every W has TRANSL (SOFT)
# ---------------------------------------------------------------------------


def test_V065_W_with_TRANSL_clean():
    """W with a TRANSL child -> no V065."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">a</FORM>
        <W id="W1">
          <FORM kindOf="original">a</FORM>
          <TRANSL xml:lang="eng">A</TRANSL>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v065_every_W_has_TRANSL, xml)
    assert findings == [], f"expected no V065 finding; got {findings!r}"


def test_V065_W_without_TRANSL_emits_SOFT():
    """W with no TRANSL -> SOFT V065 finding."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">a</FORM>
        <W id="W1"><FORM kindOf="original">a</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v065_every_W_has_TRANSL, xml)
    assert len(findings) == 1, f"expected 1 V065 finding; got {findings!r}"
    f = findings[0]
    assert f.rule_id == "V065"
    assert f.severity is Severity.SOFT
    assert "W1" in f.location


def test_V065_no_W_at_all_no_ops():
    """Unsegmented S (no W) -> V065 doesn't fire."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">a b c</FORM>
      </S>""")
    findings = _findings_for(gloss_rules.v065_every_W_has_TRANSL, xml)
    assert findings == [], f"expected no V065 finding; got {findings!r}"


# ---------------------------------------------------------------------------
# V066: clitic boundary '=' in W FORM must propagate into a child M FORM (HARD)
# ---------------------------------------------------------------------------


def test_V066_clitic_in_W_with_no_clitic_in_any_M_emits_HARD():
    """W FORM 'akia=cu with Ms 'akia' and 'cu' (neither carries '=') -> HARD."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">'akia=cu</FORM>
        <W id="W1">
          <FORM kindOf="original">'akia=cu</FORM>
          <M id="M1"><FORM kindOf="original">'akia</FORM></M>
          <M id="M2"><FORM kindOf="original">cu</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v066_clitic_in_W_requires_clitic_in_M, xml)
    assert len(findings) == 1, f"expected 1 V066 finding; got {findings!r}"
    f = findings[0]
    assert f.rule_id == "V066"
    assert f.severity is Severity.HARD
    assert "W1" in f.location


def test_V066_clitic_preserved_in_one_M_clean():
    """W FORM 'akia=cu with one M containing '=' -> no V066."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">'akia=cu</FORM>
        <W id="W1">
          <FORM kindOf="original">'akia=cu</FORM>
          <M id="M1"><FORM kindOf="original">'akia</FORM></M>
          <M id="M2"><FORM kindOf="original">=cu</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v066_clitic_in_W_requires_clitic_in_M, xml)
    assert findings == [], f"expected no V066 finding; got {findings!r}"


def test_V066_no_clitic_in_W_no_ops():
    """W FORM with no '=' -> V066 never fires."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">aba</FORM>
        <W id="W1">
          <FORM kindOf="original">aba</FORM>
          <M id="M1"><FORM kindOf="original">a</FORM></M>
          <M id="M2"><FORM kindOf="original">ba</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v066_clitic_in_W_requires_clitic_in_M, xml)
    assert findings == [], f"expected no V066 finding; got {findings!r}"


def test_V066_clitic_in_W_with_no_M_children_no_ops():
    """W FORM has '=' but no M children -> V066 doesn't fire.

    V061 already handles the morpheme-count side; V066's scope is the
    type of boundary carried into the M tier, which only makes sense
    when an M tier exists.
    """
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">'akia=cu</FORM>
        <W id="W1"><FORM kindOf="original">'akia=cu</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v066_clitic_in_W_requires_clitic_in_M, xml)
    assert findings == [], f"expected no V066 finding; got {findings!r}"


def test_V066_uses_W_original_FORM_in_preference_to_standard():
    """V066 inspects the W's preferred FORM (original > any FORM)."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">'akia=cu</FORM>
        <W id="W1">
          <FORM kindOf="original">'akia=cu</FORM>
          <FORM kindOf="standard">'akiacu</FORM>
          <M id="M1"><FORM kindOf="original">'akia</FORM></M>
          <M id="M2"><FORM kindOf="original">cu</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v066_clitic_in_W_requires_clitic_in_M, xml)
    # W-original has '='; no M carries it -> finding.
    assert len(findings) == 1, f"expected 1 V066 finding; got {findings!r}"


# ---------------------------------------------------------------------------
# V067: angle-bracket notation in M FORM is forbidden (HARD)
# ---------------------------------------------------------------------------


def test_V067_angle_brackets_in_M_FORM_emits_HARD():
    """M FORM '<n>' -> HARD V067. Infix M FORMs must use '-X-' notation."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">n&lt;n&gt;daha</FORM>
        <W id="W1">
          <FORM kindOf="original">n&lt;n&gt;daha</FORM>
          <M id="M1"><FORM kindOf="original">&lt;n&gt;</FORM></M>
          <M id="M2"><FORM kindOf="original">n-daha</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v067_no_angle_brackets_in_M_FORM, xml)
    assert len(findings) == 1, f"expected 1 V067 finding; got {findings!r}"
    f = findings[0]
    assert f.rule_id == "V067"
    assert f.severity is Severity.HARD
    assert "M1" in f.location


def test_V067_dash_infix_notation_clean():
    """M FORM '-um-' (canonical infix notation) -> no V067."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">k-um-ita</FORM>
        <W id="W1">
          <FORM kindOf="original">k-um-ita</FORM>
          <TRANSL xml:lang="eng">see&lt;AV&gt;</TRANSL>
          <M id="M1"><FORM kindOf="original">-um-</FORM></M>
          <M id="M2"><FORM kindOf="original">kita</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v067_no_angle_brackets_in_M_FORM, xml)
    assert findings == [], f"expected no V067 finding; got {findings!r}"


def test_V067_plain_M_FORM_clean():
    """M FORM 'kaen' (no angle brackets) -> no V067."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">kaen</FORM>
        <W id="W1">
          <FORM kindOf="original">kaen</FORM>
          <M id="M1"><FORM kindOf="original">kaen</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v067_no_angle_brackets_in_M_FORM, xml)
    assert findings == [], f"expected no V067 finding; got {findings!r}"


def test_V067_checks_both_kindOf_tiers():
    """V067 fires on either kindOf='original' or kindOf='standard' M FORM."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">x</FORM>
        <W id="W1">
          <FORM kindOf="original">x</FORM>
          <M id="M1">
            <FORM kindOf="original">x</FORM>
            <FORM kindOf="standard">&lt;n&gt;</FORM>
          </M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v067_no_angle_brackets_in_M_FORM, xml)
    assert len(findings) == 1, f"expected 1 V067 finding; got {findings!r}"
    assert findings[0].rule_id == "V067"


def test_V067_angle_brackets_in_W_FORM_do_not_trigger():
    """V067 is M-scoped only; '<X>' in W FORM (legitimate infix marker) is fine."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">k&lt;um&gt;ita</FORM>
        <W id="W1">
          <FORM kindOf="original">k&lt;um&gt;ita</FORM>
          <M id="M1"><FORM kindOf="original">-um-</FORM></M>
          <M id="M2"><FORM kindOf="original">kita</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v067_no_angle_brackets_in_M_FORM, xml)
    assert findings == [], f"expected no V067 finding; got {findings!r}"


# ---------------------------------------------------------------------------
# Orchestrator-level: validate_glosses.py (W4)
# ---------------------------------------------------------------------------


def _write_xml(target_dir: Path, basename: str, body: str) -> Path:
    """Materialize an XML fixture from inline body into target_dir/XML/."""
    xml_dir = target_dir / "XML"
    xml_dir.mkdir(parents=True, exist_ok=True)
    path = xml_dir / basename
    path.write_text(_TEXT_TEMPLATE.format(body=body), encoding="utf-8")
    return path


def _run_validate_glosses(
    xml_folder: Path,
    output_dir: Path | None = None,
    extra_args: tuple[str, ...] = (),
) -> subprocess.CompletedProcess:
    """Invoke validate_glosses.py as a subprocess."""
    cmd = [
        sys.executable,
        str(VALIDATE_GLOSSES),
        "by_path",
        "--path",
        str(xml_folder),
    ]
    if output_dir is not None:
        cmd.extend(["--output_dir", str(output_dir)])
    cmd.extend(extra_args)
    return subprocess.run(cmd, capture_output=True, text=True)


def test_validate_glosses_clean_fixture_zero_findings(tmp_path):
    """Clean fixture: validate_glosses.py exits 0, emits no findings.

    Specifically:
    - exit code 0
    - validation_results.csv is either absent or header-only
    - validation_m_mismatches.csv is either absent or header-only
    """
    _write_xml(tmp_path, "clean.xml", """
      <S id="S1">
        <FORM kindOf="original">a b</FORM>
        <W id="W1"><FORM kindOf="original">a</FORM><TRANSL xml:lang="eng">A</TRANSL></W>
        <W id="W2"><FORM kindOf="original">b</FORM><TRANSL xml:lang="eng">B</TRANSL></W>
      </S>""")
    out = tmp_path / "out"
    proc = _run_validate_glosses(tmp_path / "XML", output_dir=out)
    assert proc.returncode == 0, (
        f"clean fixture should pass; stdout={proc.stdout!r} stderr={proc.stderr!r}"
    )
    w_csv = out / "validation_results.csv"
    m_csv = out / "validation_m_mismatches.csv"
    for csv_path in (w_csv, m_csv):
        if csv_path.exists():
            lines = [
                l for l in csv_path.read_text(encoding="utf-8").splitlines() if l.strip()
            ]
            # Header may or may not be written when there are no rows;
            # either way there must be no data rows.
            assert len(lines) <= 1, (
                f"{csv_path.name} unexpectedly has data rows: {lines!r}"
            )


def test_validate_glosses_W_mismatch_emits_finding_and_csv_row(tmp_path):
    """W-count mismatch -> SOFT V060 + row in validation_results.csv. Exit 0."""
    _write_xml(tmp_path, "wmm.xml", """
      <S id="S1">
        <FORM kindOf="original">a b c</FORM>
        <W id="W1"><FORM kindOf="original">a</FORM><TRANSL xml:lang="eng">A</TRANSL></W>
        <W id="W2"><FORM kindOf="original">b</FORM><TRANSL xml:lang="eng">B</TRANSL></W>
      </S>""")
    out = tmp_path / "out"
    proc = _run_validate_glosses(tmp_path / "XML", output_dir=out)
    assert proc.returncode == 0, (
        f"SOFT-only run should exit 0; stdout={proc.stdout!r} stderr={proc.stderr!r}"
    )
    csv_path = out / "validate_glosses_findings.csv"
    assert csv_path.exists(), "findings CSV should exist"
    contents = csv_path.read_text(encoding="utf-8")
    assert "V060" in contents and "S1" in contents, (
        f"expected a V060 row for S1 in CSV; got {contents!r}"
    )


def test_validate_glosses_M_mismatch_emits_finding_and_csv_row(tmp_path):
    """M-count mismatch -> SOFT V061 + row in validation_m_mismatches.csv. Exit 0."""
    _write_xml(tmp_path, "mmm.xml", """
      <S id="S1">
        <FORM kindOf="original">k&lt;um&gt;ita</FORM>
        <W id="W1">
          <FORM kindOf="original">k&lt;um&gt;ita</FORM>
          <TRANSL xml:lang="eng">walk &lt;AV&gt;</TRANSL>
          <M id="M1"><FORM>kita</FORM><TRANSL xml:lang="eng">walk</TRANSL></M>
        </W>
      </S>""")
    out = tmp_path / "out"
    proc = _run_validate_glosses(tmp_path / "XML", output_dir=out)
    assert proc.returncode == 0, (
        f"SOFT-only run should exit 0; stdout={proc.stdout!r} stderr={proc.stderr!r}"
    )
    csv_path = out / "validate_glosses_findings.csv"
    assert csv_path.exists(), "findings CSV should exist"
    contents = csv_path.read_text(encoding="utf-8")
    assert "V061" in contents and "W1" in contents, (
        f"expected a V061 row for W1 in CSV; got {contents!r}"
    )


def test_validate_glosses_SOFT_V062_reported_but_exits_zero(tmp_path):
    """A V062 violation is reported in the CSV but does not fail the run.

    Gloss notation is SOFT: an infix glossed in prose rather than with
    '<AV>' is flagged, never fatal.
    """
    _write_xml(tmp_path, "v062.xml", """
      <S id="S1">
        <FORM kindOf="original">rumakat</FORM>
        <W id="W1">
          <FORM kindOf="original">rumakat</FORM>
          <TRANSL xml:lang="eng">walk</TRANSL>
          <M id="M1"><FORM>-um-</FORM><TRANSL xml:lang="eng">AV</TRANSL></M>
          <M id="M2"><FORM>rkt</FORM><TRANSL xml:lang="eng">walk</TRANSL></M>
        </W>
      </S>""")
    out = tmp_path / "out"
    proc = _run_validate_glosses(tmp_path / "XML", output_dir=out)
    assert proc.returncode == 0, (
        f"SOFT V062 must not fail the run; got rc={proc.returncode}, "
        f"stdout={proc.stdout!r} stderr={proc.stderr!r}"
    )
    csv_path = out / "validate_glosses_findings.csv"
    assert csv_path.exists(), "findings CSV should exist"
    contents = csv_path.read_text(encoding="utf-8")
    assert "V062" in contents, f"expected a V062 row in CSV; got {contents!r}"


def test_validate_glosses_SOFT_V064_reported_but_exits_zero(tmp_path):
    """An unglossed M is reported in the CSV but does not fail the run."""
    _write_xml(tmp_path, "v064.xml", """
      <S id="S1">
        <FORM kindOf="original">a-b</FORM>
        <W id="W1">
          <FORM kindOf="original">a-b</FORM>
          <TRANSL xml:lang="eng">A-B</TRANSL>
          <M id="M1"><FORM>a</FORM><TRANSL xml:lang="eng">A</TRANSL></M>
          <M id="M2"><FORM>b</FORM></M>
        </W>
      </S>""")
    out = tmp_path / "out"
    proc = _run_validate_glosses(tmp_path / "XML", output_dir=out)
    assert proc.returncode == 0, (
        f"SOFT V064 must not fail the run; got rc={proc.returncode}, "
        f"stdout={proc.stdout!r} stderr={proc.stderr!r}"
    )
    contents = (out / "validate_glosses_findings.csv").read_text(encoding="utf-8")
    assert "V064" in contents, f"expected a V064 row in CSV; got {contents!r}"


def test_validate_glosses_HARD_V067_causes_nonzero_exit(tmp_path):
    """A HARD finding still causes a nonzero exit (V067: '<n>' in an M FORM)."""
    _write_xml(tmp_path, "v067.xml", """
      <S id="S1">
        <FORM kindOf="original">n&lt;n&gt;daha</FORM>
        <W id="W1">
          <FORM kindOf="original">n&lt;n&gt;daha</FORM>
          <TRANSL xml:lang="eng">walk</TRANSL>
          <M id="M1"><FORM kindOf="original">&lt;n&gt;</FORM><TRANSL xml:lang="eng">PFV</TRANSL></M>
          <M id="M2"><FORM kindOf="original">n-daha</FORM><TRANSL xml:lang="eng">walk</TRANSL></M>
        </W>
      </S>""")
    out = tmp_path / "out"
    proc = _run_validate_glosses(tmp_path / "XML", output_dir=out)
    assert proc.returncode != 0, (
        f"HARD V067 should cause nonzero exit; got rc={proc.returncode}, "
        f"stdout={proc.stdout!r} stderr={proc.stderr!r}"
    )
    combined = (proc.stdout + proc.stderr).lower()
    assert "v067" in combined, (
        f"expected V067 mention; got stdout={proc.stdout!r} stderr={proc.stderr!r}"
    )


def test_validate_glosses_csv_preserves_space_containing_ids(tmp_path):
    """Regression: ids containing spaces survive intact in the findings CSV.

    NTU filenames produce S ids like 'RukaiNr-princess balenge_S_19'. The
    old legacy CSVs re-parsed `location` with re.search(r'S=([^\\s]+)', ...)
    and truncated such ids at the first space. The unified CSV writes
    `location` verbatim, so the full id (including the space) is preserved.
    """
    _write_xml(tmp_path, "spaceid.xml", """
      <S id="princess balenge_S_19">
        <FORM kindOf="original">a b c</FORM>
        <W id="princess balenge_W1"><FORM kindOf="original">a</FORM><TRANSL xml:lang="eng">A</TRANSL></W>
        <W id="princess balenge_W2"><FORM kindOf="original">b</FORM><TRANSL xml:lang="eng">B</TRANSL></W>
      </S>""")
    out = tmp_path / "out"
    proc = _run_validate_glosses(tmp_path / "XML", output_dir=out)
    assert proc.returncode == 0, f"stderr={proc.stderr!r}"
    contents = (out / "validate_glosses_findings.csv").read_text(encoding="utf-8")
    # Full id with the space must be present (not truncated to 'princess').
    assert "princess balenge_S_19" in contents, (
        f"space-containing id was truncated in CSV; got {contents!r}"
    )


def test_validate_glosses_ignores_non_xml_files(tmp_path):
    """The validator must only process .xml files; a README in the tree is
    ignored (not parsed/validated)."""
    _write_xml(tmp_path, "real.xml", """
      <S id="S1"><FORM kindOf="original">a</FORM>
        <W id="W1"><FORM kindOf="original">a</FORM><TRANSL xml:lang="eng">A</TRANSL></W>
      </S>""")
    (tmp_path / "XML" / "README.md").write_text("# not xml\n<S> this is not xml </S>\n")
    proc = _run_validate_glosses(tmp_path / "XML", output_dir=tmp_path / "out")
    combined = proc.stdout + proc.stderr
    assert "README" not in combined, (
        f"validator should not touch README.md; output={combined!r}"
    )
    assert "1 files" in combined, (
        f"expected exactly 1 (xml) file processed; output={combined!r}"
    )


# -----------------------------------------------------------------------------
# Regression: comprehensive_test.xml
#
# Companion to test_validate_xml.py's comprehensive_test_xml_regression
# and test_validate_text.py's regression test. See those for the
# maintenance protocol.
# -----------------------------------------------------------------------------


def test_comprehensive_test_xml_regression(tmp_path):
    """Lock in validate_glosses.py findings on comprehensive_test.xml."""
    repo_root = Path(__file__).resolve().parents[2]
    fixture = repo_root / "tests" / "fixtures" / "comprehensive_test.xml"
    assert fixture.exists(), f"comprehensive fixture missing at {fixture}"
    out = tmp_path / "out"
    proc = subprocess.run(
        [
            sys.executable, str(VALIDATE_GLOSSES),
            "by_path", "--path", str(fixture),
            "--output_dir", str(out),
        ],
        capture_output=True,
        text=True,
    )
    # Per-finding detail (rule ids, element ids) now lives in the CSV.
    combined = (out / "validate_glosses_findings.csv").read_text(encoding="utf-8").lower()
    expected: tuple[tuple[str, str], ...] = (
        # V066 clitic-propagation on the two clitic-bearing Ws of S=3_S_10.
        ("v066", "3_s_10_w6"),
        ("v066", "3_s_10_w7"),
        # V067 angle-bracket-in-M on the infix M of ap2_S_1_W3.
        ("v067", "ap2_s_1_w3_m0_0_0"),
        # V060 W-count vs word-count mismatch on S=1.
        ("v060", "s=1"),
    )
    missing: list[tuple[str, str]] = []
    for rule, marker in expected:
        if rule not in combined or marker not in combined:
            missing.append((rule, marker))
    assert not missing, (
        f"comprehensive_test.xml regression: missing expected findings "
        f"{missing!r}; stdout={proc.stdout!r} stderr={proc.stderr!r}"
    )


# ---------------------------------------------------------------------------
# V068: M FORMs reconstruct the W FORM (SOFT)
# ---------------------------------------------------------------------------


def test_V068_clean_decomposition_no_finding():
    """W 'ka-en' decomposed into M 'ka' + 'en' reconstructs cleanly."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">ka-en</FORM>
        <W id="W1">
          <FORM kindOf="original">ka-en</FORM>
          <M id="W1M1"><FORM kindOf="original">ka</FORM></M>
          <M id="W1M2"><FORM kindOf="original">en</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v068_M_reconstructs_W, xml)
    assert findings == [], f"expected no V068 finding; got {findings!r}"


def test_V068_infix_decomposition_no_finding():
    """Infix: W 'sumulat' = M 's' + '-um-' + 'ulat'. Multiset is identical
    despite the infix being inserted, so no finding."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">sumulat</FORM>
        <W id="W1">
          <FORM kindOf="original">s&lt;um&gt;ulat</FORM>
          <M id="W1M1"><FORM kindOf="original">s</FORM></M>
          <M id="W1M2"><FORM kindOf="original">-um-</FORM></M>
          <M id="W1M3"><FORM kindOf="original">ulat</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v068_M_reconstructs_W, xml)
    assert findings == [], f"infix must reconstruct cleanly; got {findings!r}"


def test_V068_null_morpheme_tolerated_no_finding():
    """A single null-morpheme letter (ø) not present in the W stays above
    threshold (0.75) -> tolerated, no finding."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">kan</FORM>
        <W id="W1">
          <FORM kindOf="original">kan</FORM>
          <M id="W1M1"><FORM kindOf="original">kan</FORM></M>
          <M id="W1M2"><FORM kindOf="original">ø</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v068_M_reconstructs_W, xml)
    assert findings == [], f"null morpheme should be tolerated; got {findings!r}"


def test_V068_misaligned_Ms_emit_SOFT():
    """M FORMs spell a different word than the W FORM -> SOFT V068."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">sumulat</FORM>
        <W id="W1">
          <FORM kindOf="original">sumulat</FORM>
          <M id="W1M1"><FORM kindOf="original">ka</FORM></M>
          <M id="W1M2"><FORM kindOf="original">cedas</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v068_M_reconstructs_W, xml)
    assert len(findings) == 1, f"expected 1 V068 finding; got {findings!r}"
    f = findings[0]
    assert f.rule_id == "V068"
    assert f.severity is Severity.SOFT
    assert "W1" in f.location


def test_V068_uses_original_tier_only():
    """Original tiers reconstruct; standard tiers diverge wildly -> still no
    finding, because V068 compares the original tier only."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">kaen</FORM>
        <W id="W1">
          <FORM kindOf="original">kaen</FORM>
          <FORM kindOf="standard">zzzz</FORM>
          <M id="W1M1"><FORM kindOf="original">ka</FORM><FORM kindOf="standard">qq</FORM></M>
          <M id="W1M2"><FORM kindOf="original">en</FORM><FORM kindOf="standard">pp</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v068_M_reconstructs_W, xml)
    assert findings == [], f"V068 must ignore the standard tier; got {findings!r}"


def test_V068_W_without_M_skipped():
    """A monomorphemic W with no M children is skipped (nothing to check)."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">kan</FORM>
        <W id="W1"><FORM kindOf="original">kan</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v068_M_reconstructs_W, xml)
    assert findings == [], f"W with no M must be skipped; got {findings!r}"


# ---------------------------------------------------------------------------
# V069: null morpheme in W FORM requires a null M child (HARD)
# ---------------------------------------------------------------------------


def test_v069_fires_when_W_has_null_but_no_null_M():
    xml = _TEXT_TEMPLATE.format(body=(
        '<S id="s1"><FORM kindOf="original">∅-dhuq</FORM>'
        '<W id="w1"><FORM kindOf="original">∅-dhuq</FORM>'
        '<M id="m1"><FORM>dhuq</FORM></M>'
        "</W></S>"
    ))
    findings = _findings_for(
        gloss_rules.v069_null_morpheme_in_W_requires_null_M, xml
    )
    assert len(findings) == 1
    assert findings[0].rule_id == "V069"
    assert findings[0].severity is Severity.HARD
    assert "w1" in findings[0].message


def test_v069_passes_when_null_M_present():
    xml = _TEXT_TEMPLATE.format(body=(
        '<S id="s1"><FORM kindOf="original">∅-dhuq</FORM>'
        '<W id="w1"><FORM kindOf="original">∅-dhuq</FORM>'
        '<M id="m1"><FORM>∅</FORM></M>'
        '<M id="m2"><FORM>dhuq</FORM></M>'
        "</W></S>"
    ))
    assert _findings_for(
        gloss_rules.v069_null_morpheme_in_W_requires_null_M, xml
    ) == []


def test_v069_noop_without_M_children():
    xml = _TEXT_TEMPLATE.format(body=(
        '<S id="s1"><FORM kindOf="original">∅-dhuq</FORM>'
        '<W id="w1"><FORM kindOf="original">∅-dhuq</FORM></W></S>'
    ))
    assert _findings_for(
        gloss_rules.v069_null_morpheme_in_W_requires_null_M, xml
    ) == []


def test_v069_ignores_non_standalone_null_glyph():
    """A ∅ embedded between letters is not a null morpheme (morpheme
    position requires edge/whitespace/'-' neighbors)."""
    xml = _TEXT_TEMPLATE.format(body=(
        '<S id="s1"><FORM kindOf="original">a∅b</FORM>'
        '<W id="w1"><FORM kindOf="original">a∅b</FORM>'
        '<M id="m1"><FORM>a∅b</FORM></M>'
        "</W></S>"
    ))
    assert _findings_for(
        gloss_rules.v069_null_morpheme_in_W_requires_null_M, xml
    ) == []


# ---------------------------------------------------------------------------
# V070: gloss-code-like FORM (WARN) — impostor wordforms / annotation debris
# ---------------------------------------------------------------------------


def test_V070_gloss_code_as_W_FORM_warns():
    """A W whose FORM is a bare gloss code ('PFV') is annotation debris."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">kaen PFV</FORM>
        <W id="W1"><FORM kindOf="original">kaen</FORM></W>
        <W id="W2"><FORM kindOf="original">PFV</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v070_gloss_code_as_FORM, xml)
    assert len(findings) == 1, f"expected one V070; got {findings!r}"
    assert findings[0].severity is Severity.WARN
    assert "PFV" in findings[0].message


def test_V070_person_number_code_in_M_FORM_warns():
    """An M FORM of '3SG.NOM' is a gloss that leaked into the form tier."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">kako</FORM>
        <W id="W1"><FORM kindOf="original">kako</FORM>
          <M id="M1"><FORM kindOf="original">3SG.NOM</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v070_gloss_code_as_FORM, xml)
    assert len(findings) == 1 and findings[0].severity is Severity.WARN


def test_V070_L2_marker_debris_warns():
    """Malformed language-switch tag residue ('L2M-L2M') as an M FORM."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">word</FORM>
        <W id="W1"><FORM kindOf="original">word</FORM>
          <M id="M1"><FORM kindOf="original">L2M-L2M</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v070_gloss_code_as_FORM, xml)
    assert len(findings) == 1 and findings[0].severity is Severity.WARN


def test_V070_ordinary_and_lookalike_forms_stay_silent():
    """Lowercase words never fire; nor does an S-level FORM; nor short
    all-caps that isn't in the code list ('OK' is not a gloss code)."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">NOM kaen OK</FORM>
        <W id="W1"><FORM kindOf="original">nom</FORM></W>
        <W id="W2"><FORM kindOf="original">kaen</FORM></W>
        <W id="W3"><FORM kindOf="original">OK</FORM></W>
      </S>""")
    findings = _findings_for(gloss_rules.v070_gloss_code_as_FORM, xml)
    assert findings == [], f"expected silence; got {findings!r}"


# ---------------------------------------------------------------------------
# V153/V154/V155 — glossing quality for corpora that carry glosses (2026-09-09)
# ---------------------------------------------------------------------------

def _w(w_id: str, form: str, glosses: dict) -> str:
    """A W with a FORM and one TRANSL per language in `glosses`."""
    tr = "".join(
        f'<TRANSL xml:lang="{lang}">{text}</TRANSL>'
        for lang, text in glosses.items()
    )
    return f'<W id="{w_id}"><FORM kindOf="original">{form}</FORM>{tr}</W>'


def test_V153_gloss_with_too_few_pieces_flagged(tmp_path):
    """'ka-kaun-un' is three morphemes; a two-piece gloss has lost one."""
    body = ('<S id="S1"><FORM kindOf="original">ka-kaun-un</FORM>'
            + _w("W1", "ka-kaun-un", {"zho": "使動-吃"}) + "</S>")
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "V153" in proc.stdout + proc.stderr


def test_V153_infix_gloss_counts_as_its_own_morpheme(tmp_path):
    """The form side counts '<um>' as a morpheme, so the gloss side must count
    '<AV>' the same way -- otherwise every infixed word looks broken."""
    body = ('<S id="S1"><FORM kindOf="original">t&lt;um&gt;a-tang</FORM>'
            + _w("W1", "t&lt;um&gt;a-tang", {"zho": "重疊&lt;主事焦點&gt;-哭"}) + "</S>")
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "V153" not in proc.stdout + proc.stderr


# A word written with no boundary sign is still checked when its gloss marks an infix
# (maintainer 2026-12-25, page "Case or Voice Label: Decisions", card "Validator rule V153:
# your question, and the same choice again": "Change V153 as described").
def test_V153_unsigned_form_with_infix_gloss_is_flagged(tmp_path):
    """"si'ael" is one piece; '<主焦>吃' claims two."""
    body = ('<S id="S1"><FORM kindOf="original">si\'ael</FORM>'
            + _w("W1", "si'ael", {"zho": "&lt;主焦&gt;吃", "eng": "eat"}) + "</S>")
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "V153" in proc.stdout + proc.stderr


def test_V153_unsigned_form_with_plain_gloss_is_still_skipped(tmp_path):
    """No sign in the form and no infix bracket in a gloss: not checked, as before."""
    body = ('<S id="S1"><FORM kindOf="original">mavang</FORM>'
            + _w("W1", "mavang", {"eng": "to-board"}) + "</S>")
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "V153" not in proc.stdout + proc.stderr


def test_V153_unsigned_form_whose_gloss_is_only_a_bracket_is_skipped(tmp_path):
    """'<FIL>' alone is a label in brackets, not an infix on a stem."""
    body = ('<S id="S1"><FORM kindOf="original">a</FORM>'
            + _w("W1", "a", {"eng": "&lt;FIL&gt;"}) + "</S>")
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "V153" not in proc.stdout + proc.stderr


# G001, a rule of the scrape audit, is run by validate_glosses too and is HARD there
# (maintainer 2026-12-25, page "Case or Voice Label: Decisions", card "G001 in the gloss
# validator": "Add it as HARD as it stands").
def test_G001_runs_in_validate_glosses_and_fails_the_run(tmp_path):
    ms = "".join(f'<M id="W1M{i}"><FORM kindOf="original">{f}</FORM><TRANSL xml:lang="zho">{g}</TRANSL></M>'
                 for i, (f, g) in enumerate([("S", "s"), ("m", "AF"), ("huda", "雪")]))
    word = _w("W1", "S-m-huda", {"zho": "s-&lt;AF&gt;-雪"}).replace("</W>", ms + "</W>")
    body = '<S id="S1"><FORM kindOf="original">S-m-huda</FORM>' + word + "</S>"
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "G001" in proc.stdout + proc.stderr
    assert proc.returncode == 1


def test_G001_does_not_fail_the_run_when_no_morpheme_is_glossed(tmp_path):
    """SOFT then (maintainer 2026-12-25: "raise a SOFT warning rather than HARD")."""
    body = ('<S id="S1"><FORM kindOf="original">S-m-huda</FORM>'
            + _w("W1", "S-m-huda", {"zho": "s-&lt;AF&gt;-雪"}) + "</S>")
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "G001" in proc.stdout + proc.stderr
    assert proc.returncode == 0


def test_G001_silent_when_word_and_gloss_signs_match(tmp_path):
    body = ('<S id="S1"><FORM kindOf="original">t&lt;um&gt;a-tang</FORM>'
            + _w("W1", "t&lt;um&gt;a-tang", {"zho": "重疊&lt;主事焦點&gt;-哭"}) + "</S>")
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "G001" not in proc.stdout + proc.stderr


def test_V154_a_run_of_english_in_the_mandarin_slot_is_flagged(tmp_path):
    """A shifted gloss column shows up as several neighbouring words all
    carrying the wrong script -- that agreement is the evidence."""
    body = ('<S id="S1"><FORM kindOf="original">a b c</FORM>'
            + _w("W1", "a", {"zho": "then"})
            + _w("W2", "b", {"zho": "say"})
            + _w("W3", "c", {"zho": "this"}) + "</S>")
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "V154" in proc.stdout + proc.stderr


def test_V154_one_isolated_untranslated_word_is_not_flagged(tmp_path):
    """A single wrong-script gloss among well-formed neighbours is an
    untranslated word, not a swapped column, and reporting it is noise."""
    body = ('<S id="S1"><FORM kindOf="original">a b c</FORM>'
            + _w("W1", "a", {"zho": "然後"})
            + _w("W2", "b", {"zho": "then"})
            + _w("W3", "c", {"zho": "這個"}) + "</S>")
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "V154" not in proc.stdout + proc.stderr


def test_V154_leipzig_code_and_proper_name_are_not_wrong_script(tmp_path):
    """A category code is written the same way in any gloss language, and a
    proper name stays in Latin script. Neither is evidence of a swap."""
    body = ('<S id="S1"><FORM kindOf="original">kaen kako</FORM>'
            + _w("W1", "kaen", {"zho": "3SG.GEN"})
            + _w("W2", "kako", {"zho": "Kanakanavu"}) + "</S>")
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "V154" not in proc.stdout + proc.stderr


def test_V155_half_glossed_word_in_a_two_language_file_flagged(tmp_path):
    body = ('<S id="S1"><FORM kindOf="original">a b c d</FORM>'
            + _w("W1", "a", {"zho": "一", "eng": "one"})
            + _w("W2", "b", {"zho": "二", "eng": "two"})
            + _w("W3", "c", {"zho": "三", "eng": "three"})
            + _w("W4", "d", {"zho": "四"}) + "</S>")
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "V155" in proc.stdout + proc.stderr


def test_V155_single_language_corpus_never_trips(tmp_path):
    """A file glossing only in Mandarin must not be asked for English -- and one
    stray English gloss must not make it a two-language file."""
    body = ('<S id="S1"><FORM kindOf="original">a b c</FORM>'
            + _w("W1", "a", {"zho": "一"})
            + _w("W2", "b", {"zho": "二"})
            + _w("W3", "c", {"zho": "三", "eng": "three"}) + "</S>")
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "V155" not in proc.stdout + proc.stderr


def test_V154_leipzig_code_is_normal_in_an_english_gloss(tmp_path):
    """A bare category code IS what an English gloss looks like, so it is never
    evidence of a swap there -- even when the Mandarin slot says something
    different, which it always does ('3SG.GEN' vs '3SG.屬格')."""
    body = ('<S id="S1"><FORM kindOf="original">a b c</FORM>'
            + _w("W1", "a", {"zho": "3SG.屬格", "eng": "3SG.GEN"})
            + _w("W2", "b", {"zho": "1SG.主格", "eng": "1SG.NOM"})
            + _w("W3", "c", {"zho": "遠距.主格", "eng": "DIST.NOM"}) + "</S>")
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "V154" not in proc.stdout + proc.stderr


def test_V154_leipzig_code_in_the_mandarin_slot_is_suspicious(tmp_path):
    """This corpus writes Mandarin glosses in Chinese, so a bare code there is
    an untranslated gloss -- unless the English slot carries the very same
    label, which makes it one shared transcription category."""
    body = ('<S id="S1"><FORM kindOf="original">a b c d</FORM>'
            + _w("W1", "a", {"zho": "3SG.GEN", "eng": "3SG.GEN"})   # shared label: fine
            + _w("W2", "b", {"zho": "1SG.NOM", "eng": "one"})       # untranslated
            + _w("W3", "c", {"zho": "DIST.NOM", "eng": "that"})
            + _w("W4", "d", {"zho": "AUX.AF", "eng": "aux"}) + "</S>")
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "V154" in proc.stdout + proc.stderr


# ---------------------------------------------------------------------------
# Inline <UNCLEAR/> in a gloss (approved shared-tool fix, 2026-10-18)
#
# lxml's ``.text`` is only the text BEFORE the first child element, so a
# gloss written ``if-main-<UNCLEAR/>-outsider-nom`` used to be read as
# ``if-main-`` and a gloss that is only ``<UNCLEAR/>`` as empty. The rules
# now read the whole gloss and count each <UNCLEAR/> as one piece. The
# examples are the shapes HundredPaiwanStories publishes.
# ---------------------------------------------------------------------------

def _unclear_s(*ws: str, form: str = "x") -> str:
    return _TEXT_TEMPLATE.format(
        body=f'<S id="S1"><FORM kindOf="original">{form}</FORM>{"".join(ws)}</S>')


def test_gloss_text_reads_whole_gloss_with_unclear_as_one_piece():
    from QC.validation.rules._gloss_text import gloss_text
    t = etree.fromstring('<TRANSL>if-main-<UNCLEAR/>-outsider-nom</TRANSL>')
    assert gloss_text(t) == "if-main-?-outsider-nom"
    assert gloss_text(etree.fromstring("<TRANSL> <UNCLEAR/> </TRANSL>")) == "?"
    assert gloss_text(etree.fromstring("<TRANSL>go</TRANSL>")) == "go"
    assert gloss_text(etree.fromstring("<TRANSL/>")) == ""
    assert gloss_text(etree.fromstring("<TRANSL>a<!--c-->b</TRANSL>")) == "ab"


def test_V153_inline_unclear_counts_as_one_gloss_piece():
    """5 morphemes, 5 gloss pieces once <UNCLEAR/> is one of them."""
    xml = _unclear_s(_w("W1", "ka-ki-tja-djalan-an",
                        {"eng": "if-main-<UNCLEAR/>-outsider-nom"}))
    assert _findings_for(gloss_rules.v153_gloss_pieces_match_morphemes, xml) == []


def test_V153_whole_unclear_gloss_is_one_piece_not_empty():
    """A gloss that is only <UNCLEAR/> claims one morpheme -- exactly what the
    source's '?' claimed -- so a two-morpheme form is still compared."""
    xml = _unclear_s(_w("W1", "ka-un", {"eng": "<UNCLEAR/>"}))
    findings = _findings_for(gloss_rules.v153_gloss_pieces_match_morphemes, xml)
    assert len(findings) == 1
    assert "'?' (1)" in findings[0].message


def test_V062_angle_gloss_after_inline_unclear_is_seen():
    """HundredPaiwanStories 037S5W12: the <qal> infix gloss follows the
    <UNCLEAR/>, so a read that stops at the element misses it."""
    xml = _TEXT_TEMPLATE.format(body=(
        '<S id="S1"><FORM kindOf="original">x</FORM><W id="W1">'
        '<FORM kindOf="original">pu-tsu-q&lt;ar&gt;uɫquɫ-an</FORM>'
        '<TRANSL xml:lang="eng">have-<UNCLEAR/>-hoof&lt;qal&gt;-nom</TRANSL>'
        '<M id="M1"><FORM kindOf="original">-ar-</FORM><TRANSL xml:lang="eng">qal</TRANSL></M>'
        '</W></S>'))
    assert _findings_for(gloss_rules.v062_infix_M_needs_angle_gloss, xml) == []


def test_V155_whole_unclear_gloss_counts_as_present():
    """A word whose Mandarin gloss is <UNCLEAR/> carries both gloss languages;
    the unclarity is recorded, not missing."""
    xml = _unclear_s(
        _w("W1", "a", {"zho": "一", "eng": "one"}),
        _w("W2", "b", {"zho": "二", "eng": "two"}),
        _w("W3", "c", {"zho": "<UNCLEAR/>", "eng": "three"}))
    assert _findings_for(gloss_rules.v155_gloss_language_set_incomplete, xml) == []
    assert gloss_rules.gloss_languages(_parse(xml)) == {"zho", "eng"}


def test_V154_text_after_inline_unclear_is_read():
    """Read only up to <UNCLEAR/>, each slot looks like the other script (a
    cross-slot swap); read whole, both slots carry their own script."""
    xml = _unclear_s(_w("W1", "a", {"zho": "go<UNCLEAR/>去",
                                    "eng": "去<UNCLEAR/>go"}))
    assert _findings_for(gloss_rules.v154_gloss_script_matches_language, xml) == []


# ---------------------------------------------------------------------------
# V164: a W FORM that is only punctuation (SOFT)
# ---------------------------------------------------------------------------

def _v164(*forms: str) -> list:
    ws = "".join(f'<W id="W{i}"><FORM kindOf="original">{f}</FORM>'
                 f'<FORM kindOf="standard">{f}</FORM></W>' for i, f in enumerate(forms))
    body = f'<S id="S1"><FORM kindOf="original">x</FORM>{ws}</S>'
    return _findings_for(gloss_rules.v164_W_form_only_punctuation,
                         _TEXT_TEMPLATE.format(body=body))


@pytest.mark.parametrize("form", [".", ",", "?", "...", "!", '"', "？", "。", "「」", ". ,", "<UNCLEAR/>?", "#", "%"])
def test_V164_punctuation_only_W_FORM_flagged(form):
    findings = _v164(form)
    assert [f.rule_id for f in findings] == ["V164"]          # once per W, not per FORM
    assert findings[0].severity == Severity.SOFT
    assert findings[0].location == "W=W0"
    assert "2 such FORM(s)" in findings[0].message


@pytest.mark.parametrize("form", [
    "haca", "haca,", "'", "’", "ʼ", "ˈ", "^", "-", "=", "&lt;", "&gt;", "~", "∅", "Ø", "ø",
    "=?", "-.", "<UNCLEAR/>", "<UNCLEAR/>,ka", "1", "不要", "a.b",
])
def test_V164_word_or_marker_not_flagged(form):
    assert _v164(form) == []


def test_V164_one_finding_per_offending_W():
    assert [f.location for f in _v164("ka", ".", "ta", ",")] == ["W=W1", "W=W3"]


# ---------------------------------------------------------------------------
# '~' (reduplication, Leipzig Rule 10) is a morpheme boundary for V061 and V153
# (maintainer 2026-11-27: "Yes, please fix V153 and V061."). HPS shapes.
# ---------------------------------------------------------------------------


def test_V061_tilde_with_matching_M_clean():
    """W FORM 'kuda~kuda-en' (reduplicant + stem + suffix = 3) with 3 M -> no finding."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">kuda~kuda-en</FORM>
        <W id="W1">
          <FORM kindOf="original">kuda~kuda-en</FORM>
          <M id="M1"><FORM>kuda</FORM></M>
          <M id="M2"><FORM>kuda</FORM></M>
          <M id="M3"><FORM>en</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v061_M_count_matches_form_segmentation, xml)
    assert findings == [], f"expected no V061 finding; got {findings!r}"


def test_V061_tilde_with_too_few_M_emits_SOFT():
    """W FORM 'tsua~tsuay' (2 morphemes) with 1 M -> one finding."""
    xml = _TEXT_TEMPLATE.format(body="""
      <S id="S1">
        <FORM kindOf="original">tsua~tsuay</FORM>
        <W id="W1">
          <FORM kindOf="original">tsua~tsuay</FORM>
          <M id="M1"><FORM>tsuay</FORM></M>
        </W>
      </S>""")
    findings = _findings_for(gloss_rules.v061_M_count_matches_form_segmentation, xml)
    assert len(findings) == 1 and "(2)" in findings[0].message, findings


def test_V153_tilde_counts_on_both_sides(tmp_path):
    """'kuda~kuda-en' (3) glossed 'red~do.what-pf' (3): no finding."""
    body = ('<S id="S1"><FORM kindOf="original">kuda~kuda-en</FORM>'
            + _w("W1", "kuda~kuda-en", {"eng": "red~do.what-pf"}) + "</S>")
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "V153" not in proc.stdout + proc.stderr


def test_V153_gloss_that_lost_the_reduplicant_is_flagged(tmp_path):
    """'kuda~kuda-en' is three morphemes; 'do.what-pf' claims two."""
    body = ('<S id="S1"><FORM kindOf="original">kuda~kuda-en</FORM>'
            + _w("W1", "kuda~kuda-en", {"eng": "do.what-pf"}) + "</S>")
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "V153" in proc.stdout + proc.stderr


def test_V153_tilde_only_form_is_checked(tmp_path):
    """'tsua~tsuay' (2, no '-' at all) glossed 'long.time' (1) is now checked and flagged."""
    body = ('<S id="S1"><FORM kindOf="original">tsua~tsuay</FORM>'
            + _w("W1", "tsua~tsuay", {"eng": "long.time"}) + "</S>")
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "V153" in proc.stdout + proc.stderr


def test_V153_cjk_placeholder_tilde_is_not_a_boundary(tmp_path):
    """'把~抓住' means "catch ~" (gloss_scrape._gloss_notation_text): two pieces, not three."""
    body = ('<S id="S1"><FORM kindOf="original">pa-alap</FORM>'
            + _w("W1", "pa-alap", {"zho": "使動-把~抓住"}) + "</S>")
    proc = _run_validate_glosses(_write_xml(tmp_path, "a.xml", body).parent)
    assert "V153" not in proc.stdout + proc.stderr


# The hyphen before an infix gloss is not written under the Leipzig rules, so V153 also
# reads '動詞化<主事焦點>刷' as '動詞化-<主事焦點>刷' (maintainer, 2026-11-30).
def test_V153_accepts_unwritten_hyphen_before_infix_gloss():
    xml = _unclear_s(_w("W1", "emp-t-r&lt;m&gt;isuh", {"zho": "將要-動詞化&lt;主事焦點&gt;刷"})
                     + _w("W2", "ne-h&lt;em&gt;ici", {"zho": "完成貌&lt;主事焦點&gt;留"}))
    assert _findings_for(gloss_rules.v153_gloss_pieces_match_morphemes, xml) == []


def test_V153_one_stem_glossed_around_its_infix_still_passes():
    """'主事焦點<完成貌>吃' for m<n>ekan: the form has one stem plus the infix; the reading
    as written still matches, so the alternative reading must not create a finding."""
    xml = _unclear_s(_w("W1", "m&lt;n&gt;ekan", {"zho": "主事焦點&lt;完成貌&gt;吃"}))
    assert _findings_for(gloss_rules.v153_gloss_pieces_match_morphemes, xml) == []


def test_V153_infix_reading_does_not_hide_a_real_shortfall():
    xml = _unclear_s(_w("W1", "a-b-c&lt;um&gt;d", {"zho": "甲&lt;主事焦點&gt;丁"}))
    assert len(_findings_for(gloss_rules.v153_gloss_pieces_match_morphemes, xml)) == 1


# ---------------------------------------------------------------------------
# V177: the M glosses rebuild the W gloss (SOFT)
# ---------------------------------------------------------------------------

def _v177_word(w_glosses: dict, m_glosses: list) -> str:
    """One W of three Ms; w_glosses = {lang: text}, m_glosses = [{lang: text}, ...]."""
    def tr(d):
        return "".join(f'<TRANSL xml:lang="{l}" kindOf="original">{t}</TRANSL>' for l, t in d.items())
    ms = "".join(f'<M id="W1M{i}"><FORM kindOf="original">m{i}</FORM>{tr(g)}</M>'
                 for i, g in enumerate(m_glosses))
    return _TEXT_TEMPLATE.format(body=f"""
      <S id="S1"><FORM kindOf="original">x</FORM>
        <W id="W1"><FORM kindOf="original">m&lt;n&gt;ddengu</FORM>{tr(w_glosses)}{ms}</W>
      </S>""")


def test_V177_rebuilding_glosses_no_finding():
    """W 'AF&lt;PFV&gt;dry' = Ms 'AF' + '&lt;PFV&gt;' + 'dry' (order and brackets ignored)."""
    xml = _v177_word({"eng": "AF&lt;PFV&gt;dry"},
                     [{"eng": "&lt;PFV&gt;"}, {"eng": "AF"}, {"eng": "dry"}])
    assert _findings_for(gloss_rules.v177_W_gloss_rebuilds_from_M_glosses, xml) == []


def test_V177_run_together_morpheme_gloss_emits_SOFT():
    """The infix-gloss defect: the host's morpheme gloss runs 'AF' and 'dry' together."""
    xml = _v177_word({"eng": "AF&lt;PFV&gt;dry"}, [{"eng": "&lt;PFV&gt;"}, {"eng": "AFdry"}])
    findings = _findings_for(gloss_rules.v177_W_gloss_rebuilds_from_M_glosses, xml)
    assert len(findings) == 1
    assert findings[0].rule_id == "V177"
    assert findings[0].severity == Severity.SOFT
    assert "AFdry" in findings[0].message and "(eng)" in findings[0].message


def test_V177_word_gloss_lost_comma_emits_SOFT():
    """RauDong: W 'pillarfoot' over M 'pillar,foot'."""
    xml = _v177_word({"eng": "pillarfoot"}, [{"eng": "pillar,foot"}])
    assert len(_findings_for(gloss_rules.v177_W_gloss_rebuilds_from_M_glosses, xml)) == 1


def test_V177_each_gloss_language_judged_alone():
    """English rebuilds, Chinese does not: one finding, for zho."""
    xml = _v177_word({"eng": "AF-dry", "zho": "主焦-乾"},
                     [{"eng": "AF", "zho": "主焦乾"}, {"eng": "dry"}])
    findings = _findings_for(gloss_rules.v177_W_gloss_rebuilds_from_M_glosses, xml)
    assert len(findings) == 1 and "(zho)" in findings[0].message


def test_V177_skips_missing_glosses():
    """No W gloss, or no M gloss in that language: V064/V065 own those, V177 is silent."""
    no_m = _v177_word({"eng": "AF-dry"}, [{"zho": "主焦"}, {"zho": "乾"}])
    no_w = _v177_word({}, [{"eng": "AF"}, {"eng": "dry"}])
    rule = gloss_rules.v177_W_gloss_rebuilds_from_M_glosses
    assert _findings_for(rule, no_m) == [] and _findings_for(rule, no_w) == []


def test_V177_reads_original_tier_only():
    """A standard-tier gloss that differs is not compared."""
    xml = _v177_word({"eng": "AF-dry"}, [{"eng": "AF"}, {"eng": "dry"}]).replace(
        '<M id="W1M0">', '<M id="W1M0"><TRANSL xml:lang="eng" kindOf="standard">AV</TRANSL>', 1)
    assert _findings_for(gloss_rules.v177_W_gloss_rebuilds_from_M_glosses, xml) == []


def test_V177_unclear_reads_as_one_piece_on_both_sides():
    xml = _v177_word({"eng": "AF-<UNCLEAR/>"}, [{"eng": "AF"}, {"eng": "<UNCLEAR/>"}])
    assert _findings_for(gloss_rules.v177_W_gloss_rebuilds_from_M_glosses, xml) == []
