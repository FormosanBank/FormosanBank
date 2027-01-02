"""Text-content rules for validate_text.py (B9.4).

These rules check the *textual content* of FORM and TRANSL elements —
punctuation conventions, character set, leftover segmentation markers,
null-symbol propagation between tiers. They operate on well-formed XML
(post-validate_xml.py) and complement the structural rules in
rules/hard.py / rules/soft.py.

Each rule is a function with signature:
    rule(tree: etree._ElementTree, path: Path, index: CorpusIndex | None)
    -> list[Finding]

The validate_text.py orchestrator calls them in pass 1 against each
parsed tree.

SOFT findings are pre-aggregated per (rule_id, file, language,
character) to keep CSV row counts manageable.

Rule ID assignments (B9.4):
  W1: V110 smart_quotes, V111 imbalanced_parens, V112 repeated_punct,
      V113 consecutive_dashes, V114 multiple_whitespace,
      V115 mismatched_quotes
  W2: V116 non_ascii_in_form
  W4: V120 TR1 null in S-standard FORM (HARD)
  W5: V121 TR2 parens/'/' in W/M FORM (HARD)
      V122 TR3 parens/'/' anywhere in FORM/TRANSL (SOFT)
  W6: V123 TR4 null in W/M std FORM ⇒ also in sister original (HARD)
  W7: V124 TR5 null in M FORM ⇒ also in parent W AND S-original (HARD)
  W8: V125 TR6 null in W FORM ⇒ also in some child M AND S-original (HARD)
  W9: V126 TR7 '=' in S-standard FORM (SOFT)
  W10: V127 TR8 smart quotes in either FORM tier (HARD)
       V128 TR10 control chars (<0x20 except \\t \\n \\r) in FORM/TRANSL (HARD)
       V129 TR11 '*' in standard-tier FORM (HARD)
       V130 TR15 leading/trailing whitespace in FORM (HARD)
       V131 TR16 zero-width / BOM chars in FORM/TRANSL (HARD)
       V132 TR9 HTML entities in FORM/TRANSL (SOFT)
       V133 TR12 '-' in S-standard FORM (SOFT)
       V134 TR13 '<'/'>' in S-level FORM either tier (SOFT)
       V135 TR14 trailing-punct mismatch original vs standard (SOFT)
       V136 TR18 mixed-script confusables (SOFT)
       V137 TR19 trailing-decimal footnote in FORM/TRANSL (SOFT)
       V138 TR20 superscript-digit footnote in FORM/TRANSL (SOFT)
       V139 TR21 bracketed-digit footnote in FORM/TRANSL (SOFT)
  W11 (2026-08-10):
       V142 TR22 UNgrammaticality/marginality visible only informally (SOFT)
       V143 TR23 TRANSL language/script mismatch, rate-based (SOFT)
       V146 TR24 malformed [x|y] variant group in PHON (SOFT)
       V147 TR25 legacy x~y variant notation in PHON (SOFT)
  2027-01-02:
       V178 each W FORM, read straight through, occurs in its S FORM (SOFT)
"""
import csv
import functools
import re
import unicodedata
from collections import Counter
from pathlib import Path

from lxml import etree

from QC.validation._corpus_index import CorpusIndex
from QC.validation._finding import Finding, Severity
from QC.validation.rules._form_text import form_text as whole_form_text
from QC.validation.rules._reconstruct import (
    DEFAULT_SIMILARITY_THRESHOLD,
    letter_skeleton,
    similarity,
)


_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

# Null symbol used in W/M-tier FORM to mark elided morphemes/words.
# Per the B9.4 plan (and Joshua's open question resolved on 2026-05-31),
# the canonical null symbol is U+2205 EMPTY SET ('∅').
NULL_SYMBOL = "∅"

# CJK ranges: characters in these blocks are NOT counted as non-ASCII for
# the V116 rule (preserves non_ascii_counts.py behavior).
_CJK_RANGES: tuple[tuple[int, int], ...] = (
    (0x4E00, 0x9FFF),   # CJK Unified Ideographs
    (0x3400, 0x4DBF),   # CJK Unified Ideographs Extension A
    (0x20000, 0x2A6DF), # Extension B
    (0x2A700, 0x2B73F), # Extension C
    (0x2B740, 0x2B81F), # Extension D
    (0x2B820, 0x2CEAF), # Extension E
    (0x2CEB0, 0x2EBEF), # Extension F
    (0x30000, 0x3134F), # Extension G
)


def _is_cjk(char: str) -> bool:
    code = ord(char)
    return any(lo <= code <= hi for lo, hi in _CJK_RANGES)


# Maps ISO 639-3 codes to the English language-name stem used in
# Orthographies/<subdir>/<Name>.tsv. ISO Ref_Name doesn't always match
# the filename (e.g. ISO has "Sediq" but the orthography file is
# "Seediq.tsv"; ISO has "Kanakanabu" but the file is "Kanakanavu.tsv"),
# so this mapping is maintained by hand. Limited to the 16 Formosan
# languages the project tracks; non-Formosan xml:lang values fall
# through to legacy V116 behavior (ASCII + CJK exclusion only).
import sys as _sys
_QC_ROOT = Path(__file__).resolve().parents[3]
if str(_QC_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_QC_ROOT))
from QC.corpus_counts import LANG_CODE_TO_NAME as _ISO_TO_ORTHO_NAME  # noqa: E402  (languages.csv, POL-039)
from QC.xml_forms import find_base_form  # noqa: E402


_ORTHOGRAPHIES_ROOT = Path(__file__).resolve().parents[3] / "Orthographies"


# Cache: lang ISO code -> frozenset of non-ASCII chars allowed by orthography.
# Populated lazily by _orthography_allowed_chars below. Module-level cache
# is fine because the Orthographies/ directory is not modified during a
# validator run. Tests that monkey-patch should clear this cache.
_ortho_cache: dict[str, frozenset[str]] = {}


def _orthography_allowed_chars(lang: str) -> frozenset[str]:
    """Return the set of non-ASCII characters that appear in the first
    column ('letter') of any Orthographies/**/<Lang>.tsv for the given
    ISO 639-3 code.

    Char-decompose semantics (per design choice on 2026-06-01): multi-
    character letters like 'ng' are decomposed into their component
    characters and each is added to the allow set. This is the simpler
    of the two tokenization approaches; the trade-off is that a digraph's
    components are individually exempted even when they never appear bare
    in the language. The first column also contains ASCII letters which
    are dropped from the set — V116 only cares about non-ASCII.

    Returns an empty frozenset if the ISO code is not in the Formosan
    mapping or if no orthography file is found for it.
    """
    if lang in _ortho_cache:
        return _ortho_cache[lang]
    name = _ISO_TO_ORTHO_NAME.get(lang)
    if name is None or not _ORTHOGRAPHIES_ROOT.is_dir():
        _ortho_cache[lang] = frozenset()
        return _ortho_cache[lang]
    chars: set[str] = set()
    for tsv_path in _ORTHOGRAPHIES_ROOT.glob(f"*/{name}.tsv"):
        try:
            with tsv_path.open(encoding="utf-8") as fh:
                # Skip header row.
                next(fh, None)
                for line in fh:
                    parts = line.split("\t")
                    if not parts:
                        continue
                    cell = parts[0]
                    for ch in cell:
                        if ord(ch) > 127:
                            chars.add(ch)
        except OSError:
            continue
    result = frozenset(chars)
    _ortho_cache[lang] = result
    return result


# Cache: (lang, subdir or None) -> every character in the 'letter' column.
# Unlike _orthography_allowed_chars this keeps ASCII, because the characters
# it exists to protect are ASCII: '?' writes the glottal stop in the Ferrell
# Paiwan, Montgomery Amis and Tsuchida Pazeh transcriptions.
_ortho_letter_cache: dict[tuple[str, str | None], frozenset[str]] = {}


def _orthography_letters(lang: str, subdir: str | None = None) -> frozenset[str]:
    """Every character in the 'letter' column of the matching profiles.

    `subdir` restricts the search to Orthographies/<subdir>/<Lang>.tsv;
    None searches every Orthographies/*/<Lang>.tsv. Multi-character letters
    are decomposed, following _orthography_allowed_chars.
    A '.' that occurs only inside multi-character letters is left out (see
    below).

    The unrestricted form is deliberately broad: nothing in the XML records
    which source orthography a corpus's original tier was written in, so a
    letter of *any* profile for the language is treated as a letter. That is
    the same trade-off V116 already takes. Callers that know the tier is in
    FormosanBank's common orthography should pass subdir="Ortho113".
    """
    key = (lang, subdir)
    if key in _ortho_letter_cache:
        return _ortho_letter_cache[key]
    name = _ISO_TO_ORTHO_NAME.get(lang)
    if name is None or not _ORTHOGRAPHIES_ROOT.is_dir():
        _ortho_letter_cache[key] = frozenset()
        return _ortho_letter_cache[key]
    chars: set[str] = set()
    single: set[str] = set()
    for tsv_path in _ORTHOGRAPHIES_ROOT.glob(f"{subdir or '*'}/{name}.tsv"):
        try:
            with tsv_path.open(encoding="utf-8") as fh:
                next(fh, None)  # header
                for line in fh:
                    parts = line.split("\t")
                    if parts:
                        letter = parts[0].strip()
                        chars.update(letter)
                        if len(letter) == 1:
                            single.add(letter)
        except OSError:
            continue
    # Ortho113 Thao writes l + h as `l.h` and t + h as `t.h`, so '.' occurs
    # only inside those letters and never ends a word: a final '.' is a
    # period (decision page card r3-v135, 2026-10-18). Only '.': Saisiyat's
    # ':' also appears only inside letters (`o:e`, `a:e`) in its profile, yet
    # ends words as the length mark (`hahila:`).
    if "." in chars and "." not in single:
        chars.discard(".")
    result = frozenset(chars)
    _ortho_letter_cache[key] = result
    return result


_DECLARED_TABLE_FLAG = re.compile(r'--tsv_path[ =]+"?([^"\s]+)"?')
_DECLARED_TABLE_NAME = re.compile(r"^([A-Za-z]+)_([A-Za-z0-9]+)_113\.tsv$")
_declared_cache: dict[Path, dict[str, str]] = {}


def _declared_source_orthographies(path: Path) -> dict[str, str]:
    """{language name: source orthography folder} declared by the corpus's
    CodeAndDocs/generate_xml.sh through its conversion tables
    (`--tsv_path …/Amis_Church_113.tsv` → {"Amis": "Church"}; `94` is
    Ortho94), read as declared_vs_detected.py reads them but per language,
    since one script may standardize several languages. The corpus is the
    nearest folder above the file that has CodeAndDocs/generate_xml.sh;
    without one, or with only shell variables in the table names, nothing is
    declared.
    """
    for folder in path.resolve().parents:
        if folder in _declared_cache:
            return _declared_cache[folder]
        script = folder / "CodeAndDocs" / "generate_xml.sh"
        if not script.is_file():
            continue
        declared: dict[str, str] = {}
        try:
            text = script.read_text(encoding="utf-8")
        except OSError:
            text = ""
        for m in _DECLARED_TABLE_FLAG.finditer(text):
            n = _DECLARED_TABLE_NAME.match(Path(m.group(1)).name)
            if n:
                source = n.group(2)
                declared.setdefault(n.group(1), "Ortho" + source if source.isdigit() else source)
        _declared_cache[folder] = declared
        return declared
    return {}


def _original_tier_letters(lang: str, path: Path) -> frozenset[str]:
    """Letters of the original tier: those of the source orthography the
    corpus declares for this language, when Orthographies/<Source>/<Lang>.tsv
    exists; otherwise every profile's letters (_orthography_letters(lang)),
    as before.
    """
    name = _ISO_TO_ORTHO_NAME.get(lang)
    source = _declared_source_orthographies(path).get(name or "")
    if source and (_ORTHOGRAPHIES_ROOT / source / f"{name}.tsv").is_file():
        return _orthography_letters(lang, source)
    return _orthography_letters(lang)


def _resolve_language(tree: etree._ElementTree) -> str:
    """Read xml:lang from the TEXT root, or empty string if absent."""
    root = tree.getroot()
    if root.tag == "TEXT":
        return root.get(_XML_LANG) or ""
    return ""


def _form_or_transl_text(elem: etree._Element) -> str:
    """A FORM read whole, past any inline <UNCLEAR/>; a TRANSL as ``.text``."""
    if elem.tag == "FORM":
        return whole_form_text(elem)
    return elem.text or ""


def _s_standard_form_text(s: etree._Element) -> str | None:
    """Text of the S's direct-child standard *base* FORM, or None.

    Base, not a POL-028 ver="alt" variant: these helpers answer "what does
    this sentence say", and a variant is a second reading of it.
    """
    return _direct_form_by_kind(s, "standard")


def _s_original_form_text(s: etree._Element) -> str | None:
    """Text of the S's direct-child original *base* FORM, or None."""
    return _direct_form_by_kind(s, "original")


def _direct_form_by_kind(elem: etree._Element, kind: str) -> str | None:
    """Text of the direct-child *base* FORM of the given kindOf, or None.

    None also covers "this tier has only variants" — V149 (HARD) owns that
    shape, and no other rule should reason about a variant as if it were
    the base (maintainer ruling 2026-09-10).
    """
    form = find_base_form(elem, kind)
    return whole_form_text(form) if form is not None else None


def _iter_standard_texts(s: etree._Element):
    """Yield the text of every standard FORM of ``s`` -- base and variants.

    The character-level rules below ask "is this published text clean?",
    and a POL-028 ``ver="alt"`` variant is published text: standardize
    derives it from the original-tier variant exactly as it derives the
    base, so it is machine-owned and held to the same standard.

    That is the opposite of what most consumers want. A rule that asks
    "what does this sentence say?" -- alignment, duplicate detection,
    tier-vs-tier comparison -- must take the base alone, because a
    variant is a secondary reading and substituting it changes the
    question. Those rules keep using ``find_base_form`` and are listed in
    QC/xml_forms.py's docstring. The split is per rule, deliberately, and
    was drawn after two defects were found sitting in variants that no
    validator looked at (NTUFormosanCorpus, 2026-09-11).

    Document order, base first where one exists. A tier with only
    variants still yields them: V149 (HARD) reports the missing base, and
    suppressing the text here would hide a second defect behind the first.
    """
    for form in s.findall("FORM"):
        if form.get("kindOf") != "standard":
            continue
        yield "".join(form.itertext())


def _s_standard_pairs(tree: etree._ElementTree):
    """Yield (s_id, standard_text) for each S whose standard FORM exists."""
    for s in tree.iter("S"):
        for text in _iter_standard_texts(s):
            yield s.get("id") or "", text


def _s_standard_triples(tree: etree._ElementTree):
    """Yield (s_elem, s_id, standard_text) for each S with a standard FORM.

    Variant of `_s_standard_pairs` that exposes the S element itself so
    per-occurrence Findings can populate `location` (S id) and `line`
    (sourceline). Added 2026-06-01 alongside the SOFT-CSV upgrade.
    """
    for s in tree.iter("S"):
        for text in _iter_standard_texts(s):
            yield s, s.get("id") or "", text


def _location_for(elem: etree._Element) -> str:
    """Return 'S=<id>' / 'W=<id>' / 'M=<id>' for an element with an id,
    or just the tag if no id. For non-S/W/M elements (like FORM/TRANSL),
    falls back to the parent's location.
    """
    if elem is None:
        return ""
    if elem.tag in ("S", "W", "M") and elem.get("id"):
        return f"{elem.tag}={elem.get('id')}"
    parent = elem.getparent()
    if parent is not None and parent.tag in ("S", "W", "M") and parent.get("id"):
        return f"{parent.tag}={parent.get('id')}"
    return elem.tag


def _sourceline(elem: etree._Element) -> int | None:
    """lxml's 1-indexed source line for elem, or None if unavailable."""
    return getattr(elem, "sourceline", None)


def _soft_finding(
    rule_id: str,
    message: str,
    path: Path,
    elem: etree._Element,
    *,
    language: str | None = None,
    character: str = "",
    count: int = 1,
) -> Finding:
    """Build a per-occurrence SOFT Finding rooted at `elem`.

    Populates `location` (S/W/M id of elem or its parent) and `line`
    (elem.sourceline) so the SOFT CSV's new location/line columns are
    informative. Stderr aggregation happens later in validate_text.py.
    """
    return Finding(
        rule_id=rule_id,
        severity=Severity.SOFT,
        message=message,
        path=path,
        location=_location_for(elem),
        count=count,
        language=language,
        character=character,
        line=_sourceline(elem),
    )


# ---------------------------------------------------------------------------
# W1: ported validate_punct.py rules
# ---------------------------------------------------------------------------

_LEFT_SQUOTE = "‘"
_RIGHT_SQUOTE = "’"
_LEFT_DQUOTE = "“"
_RIGHT_DQUOTE = "”"


def v110_smart_quotes(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V110 SOFT: smart quotes in S-level standard FORM.

    Emits one Finding per smart-quote occurrence so the SOFT CSV pins
    each row to the offending S id and source line. Stderr aggregates
    by (rule, character) before printing.
    """
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for s, _s_id, text in _s_standard_triples(tree):
        for ch in (_LEFT_SQUOTE, _RIGHT_SQUOTE, _LEFT_DQUOTE, _RIGHT_DQUOTE):
            for _ in range(text.count(ch)):
                findings.append(_soft_finding(
                    rule_id="V110",
                    message=f"V110 SOFT smart_quote {ch!r} in S-standard FORM",
                    path=path,
                    elem=s,
                    language=lang,
                    character=ch,
                ))
    return findings


def v111_imbalanced_parens(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V111 SOFT: imbalanced ASCII parentheses in S-level standard FORM.

    One finding per offending S; `count` carries the per-S excess
    (number of unmatched parens) so stderr aggregation can sum across
    sentences."""
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for s, _s_id, text in _s_standard_triples(tree):
        diff = abs(text.count("(") - text.count(")"))
        if diff:
            findings.append(_soft_finding(
                rule_id="V111",
                message=(
                    f"V111 SOFT imbalanced_parens: {diff} unmatched () "
                    "in S-standard FORM"
                ),
                path=path,
                elem=s,
                language=lang,
                character="()",
                count=diff,
            ))
    return findings


_REPEATED_PUNCT = re.compile(r"([?!])\1+")


def v112_repeated_punct(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V112 SOFT: repeated terminal punctuation (??, !!) in S-standard FORM.

    One finding per match (each run of `??`/`!!`)."""
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for s, _s_id, text in _s_standard_triples(tree):
        for _ in _REPEATED_PUNCT.findall(text):
            findings.append(_soft_finding(
                rule_id="V112",
                message="V112 SOFT repeated_punct in S-standard FORM",
                path=path,
                elem=s,
                language=lang,
            ))
    return findings


_CONSECUTIVE_DASHES = re.compile(r"--+")


def v113_consecutive_dashes(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V113 SOFT: two or more consecutive dashes in S-standard FORM.

    One finding per run of consecutive dashes."""
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for s, _s_id, text in _s_standard_triples(tree):
        for _ in _CONSECUTIVE_DASHES.findall(text):
            findings.append(_soft_finding(
                rule_id="V113",
                message="V113 SOFT consecutive_dashes (-- or longer) in S-standard FORM",
                path=path,
                elem=s,
                language=lang,
                character="-",
            ))
    return findings


_MULTI_WS = re.compile(r" {2,}")


def v114_multiple_whitespace(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V114 SOFT: two or more consecutive spaces in S-standard FORM.

    One finding per run of consecutive spaces."""
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for s, _s_id, text in _s_standard_triples(tree):
        for _ in _MULTI_WS.findall(text):
            findings.append(_soft_finding(
                rule_id="V114",
                message="V114 SOFT multiple_whitespace run in S-standard FORM",
                path=path,
                elem=s,
                language=lang,
                character=" ",
            ))
    return findings


def v115_mismatched_quotes(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V115 SOFT: left/right smart quotes do not balance in S-standard FORM.

    One finding per offending S."""
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for s, _s_id, text in _s_standard_triples(tree):
        if (text.count(_LEFT_SQUOTE) != text.count(_RIGHT_SQUOTE)) or (
            text.count(_LEFT_DQUOTE) != text.count(_RIGHT_DQUOTE)
        ):
            findings.append(_soft_finding(
                rule_id="V115",
                message=(
                    "V115 SOFT mismatched_quotes: S-standard FORM has "
                    "mismatched smart-quote pairs"
                ),
                path=path,
                elem=s,
                language=lang,
            ))
    return findings


# ---------------------------------------------------------------------------
# W2: ported non_ascii_counts.py rule
# ---------------------------------------------------------------------------

def v116_non_ascii_in_form(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V116 SOFT: count non-ASCII characters in ALL FORM tiers.

    Mirrors non_ascii_counts.py: walks FORM elements across S, W, M
    and counts characters with codepoint > 127, excluding CJK ranges
    AND characters that appear in the first ('letter') column of any
    Orthographies/<subdir>/<Lang>.tsv for the file's TEXT@xml:lang
    (Formosan-language exclusion added 2026-06-01).

    FORM[@kindOf="original"] is skipped (2026-06-11): the original tier
    is source-faithful by policy and legitimately carries annotation
    characters (e.g. NTU Grammar stress accents like á/ʉ́, null-morpheme
    symbols) that are deliberately preserved there and removed from the
    standard tier. Flagging them contradicts that policy; cleanliness is
    only an invariant of the non-original tiers.

    Findings are pre-aggregated per (file, character) to keep the CSV
    compact — one row per unique non-ASCII character per file.
    """
    lang = _resolve_language(tree)
    allowed_ortho_chars = _orthography_allowed_chars(lang)
    findings: list[Finding] = []
    for form in tree.iter("FORM"):
        if form.get("kindOf") == "original":
            continue
        text = whole_form_text(form)
        for ch in text:
            if ord(ch) <= 127:
                continue
            if _is_cjk(ch):
                continue
            if ch in allowed_ortho_chars:
                continue
            # Case-fold: orthography tables list letters in lowercase, but the
            # corpus capitalizes them sentence-initially (e.g. 'Ʉ' for
            # Kanakanavu's 'ʉ'). A char whose lower- or upper-case form is in
            # the language's orthography is still legitimate. This does NOT
            # relax the cross-language check — 'ʉ' in an Atayal file still
            # flags, because neither 'ʉ' nor 'Ʉ' is in Atayal's orthography.
            if ch.lower() in allowed_ortho_chars or ch.upper() in allowed_ortho_chars:
                continue
            findings.append(_soft_finding(
                rule_id="V116",
                message=f"V116 SOFT non_ascii_in_form: {ch!r}",
                path=path,
                elem=form,
                language=lang,
                character=ch,
            ))
    return findings


# ---------------------------------------------------------------------------
# W4: TR1 — null symbol in S-level standard FORM (SOFT)
# ---------------------------------------------------------------------------

# An asterisked Neogrammarian reconstruction label: the '∅' names the
# reconstructed segment, so it is the label's content, not an absent morpheme.
# standardize.remove_null_units keeps these; V120 must not then flag them.
# Kept in step with QC/utilities/standardize.py's _NULL_UNIT_RE, which carries
# the same alternative first — duplicated rather than imported for the same
# reason hard.py duplicates the null glyph itself (no cross-package import
# between rules and utilities).
_RECONSTRUCTION_NULL_RE = re.compile(r"\*-?∅")

def v120_null_in_S_standard(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V120 SOFT (TR1): null symbol '∅' in S-level standard FORM is a warning.

    S-standard should normally have null units removed by standardize.py
    (non-``--copy`` modes), but ``--copy`` corpora legitimately retain them
    (2026-08-09 null-morpheme spec): standardize.py's ``--copy`` mode is a
    pure duplication that keeps the original tier unchanged, so a corpus that
    has not yet been re-standardized in TSV or ``--remove_accents`` mode will
    retain ``∅`` in its S-standard FORM. V120 is therefore a heads-up (SOFT)
    rather than a failure — it flags a state that is normal for ``--copy``
    corpora and should be cleaned up only when full standardization runs.

    Downgraded HARD → SOFT on 2026-08-09 so that ``--copy`` corpora
    (e.g. NTUFormosanCorpus) do not newly fail QC after null-marker
    normalization lands in clean_xml.

    An asterisked reconstruction label (``*-∅``) is exempt: there the ``∅``
    names a reconstructed segment rather than marking an absent morpheme, and
    ``standardize.remove_null_units`` keeps it on purpose (2026-09-09). Without
    the exemption V120 would fire on every rebuild of such a sentence and never
    clear, which is the standing-finding antipattern this file already warns
    about elsewhere.
    """
    findings: list[Finding] = []
    for s in tree.iter("S"):
        for text in _iter_standard_texts(s):
            text = _RECONSTRUCTION_NULL_RE.sub("", text)
            if NULL_SYMBOL not in text:
                continue
            s_id = s.get("id") or ""
            findings.append(Finding(
                rule_id="V120",
                severity=Severity.SOFT,
                message=(
                    f"V120 SOFT: null symbol '{NULL_SYMBOL}' in S-level standard "
                    f"FORM (null in s-level standard); S id={s_id!r}"
                ),
                path=path,
                location=f"S={s_id}" if s_id else "S",
            ))
    return findings


# ---------------------------------------------------------------------------
# W5: TR2 + TR3 — parens/slashes in W/M FORM (HARD) and anywhere SOFT
# ---------------------------------------------------------------------------

_PAREN_OR_SLASH_RE = re.compile(r"[()/]")


def v121_parens_slashes_in_W_or_M_FORM(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V121 HARD (TR2): parens or '/' in W- or M-level FORM is forbidden.

    W/M FORM elements are token / morpheme surface forms. Parens and
    slashes there indicate stray metalinguistic annotation that escaped
    cleaning.
    """
    findings: list[Finding] = []
    for parent in tree.iter("W", "M"):
        for child in parent:
            if child.tag != "FORM":
                continue
            text = whole_form_text(child)
            if _PAREN_OR_SLASH_RE.search(text):
                p_id = parent.get("id") or ""
                findings.append(Finding(
                    rule_id="V121",
                    severity=Severity.HARD,
                    message=(
                        f"V121 HARD: parens or slash in W/M FORM "
                        f"(paren in w/m or slash in w/m); {parent.tag} id={p_id!r} "
                        f"FORM kindOf={child.get('kindOf')!r}"
                    ),
                    path=path,
                    location=f"{parent.tag}={p_id}" if p_id else parent.tag,
                ))
    return findings


_GLOSSING_DIR = _QC_ROOT / "Glossing"
_V122_GROUP = re.compile(r"\(([^()]+)\)")


@functools.lru_cache(maxsize=1)
def _registered_gloss_codes() -> frozenset[str]:
    """Leipzig codes (Glossing/leipzig_codes.tsv) plus the ruled codes of Glossing/supplementary_codes.tsv."""
    codes: set[str] = set()
    with (_GLOSSING_DIR / "leipzig_codes.tsv").open(encoding="utf-8") as handle:
        codes.update(row["code"] for row in csv.DictReader(handle, delimiter="\t"))
    with (_GLOSSING_DIR / "supplementary_codes.tsv").open(encoding="utf-8") as handle:
        codes.update(row["code"] for row in csv.DictReader(handle, delimiter="\t")
                     if row["status"].startswith("RULED"))
    return frozenset(codes)


def _v122_exempt_parens(elem: etree._Element, text: str) -> set[int]:
    """Positions in ``text`` of the parens V122 skips (see its docstring)."""
    parent = elem.getparent()
    if elem.tag != "TRANSL" or parent is None or parent.tag not in ("W", "M"):
        return set()
    codes = _registered_gloss_codes()
    exempt: set[int] = set()
    for m in _V122_GROUP.finditer(text):
        outside = (text[:m.start()] + text[m.end():]).strip()
        if outside and all(part in codes for part in m.group(1).split(".")):
            exempt.update((m.start(), m.end() - 1))
    return exempt


def v122_parens_slashes_anywhere(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V122 SOFT (TR3): parens or '/' anywhere in FORM or TRANSL, except parens holding only gloss codes in a word or morpheme gloss that has other text.

    Closes roadmap C023 ('/' = alternative forms) and C024 (parens in
    free translations: flag-only, no auto-normalize). One finding per
    occurrence so the SOFT CSV pins each row to the offending element.

    Exempt (maintainer, 2026-11-16: "exempt any gloss registered gloss code
    (including Leipzig codes) found inside parentheses when there is also
    other content in the gloss"): the two parens of a group in a W- or
    M-level TRANSL whose content is registered or Leipzig codes only
    (joined by '.'), when the gloss has text outside that group, e.g. the
    Leipzig Rule 7 see(AV). A gloss that is only '(OBL)' is still flagged.

    Exempt (POL-024, maintainer 2026-11-30: "update the shared validators so
    they ignore parentheses in the TRANSLs of dictionaries"): parentheses in
    any TRANSL of a file whose TEXT is dictionary="yes". A dictionary's
    definitions keep the source's parenthesised notes. A slash there, and
    parens or slashes in its FORMs, are still flagged.
    """
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    is_dictionary = tree.getroot().get("dictionary") == "yes"
    for elem in tree.iter("FORM", "TRANSL"):
        text = _form_or_transl_text(elem)
        exempt = _v122_exempt_parens(elem, text)
        for i, ch in enumerate(text):
            if is_dictionary and elem.tag == "TRANSL" and ch in "()":
                continue
            if ch in "()/" and i not in exempt:
                findings.append(_soft_finding(
                    rule_id="V122",
                    message=(
                        f"V122 SOFT: {ch!r} (paren or slash) in {elem.tag}"
                    ),
                    path=path,
                    elem=elem,
                    language=lang,
                    character=ch,
                ))
    return findings


# ---------------------------------------------------------------------------
# W6: TR4 — null in W/M std FORM ⇒ also in sister original FORM (HARD)
# ---------------------------------------------------------------------------

def v123_null_in_WM_std_requires_sister_original_null(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V123 HARD (TR4): if a W- or M-level standard FORM contains the null
    symbol, the W's or M's direct-child kindOf='original' FORM must also
    contain it.

    Rationale: the standardized morpheme/word tier is a transliteration
    of the original. A null in the standardized form without a null in
    the sister original means the elision was introduced during
    standardization rather than preserved from the source. Either both
    tiers should carry the null, or neither.
    """
    findings: list[Finding] = []
    for parent in tree.iter("W", "M"):
        std = _direct_form_by_kind(parent, "standard")
        if std is None or NULL_SYMBOL not in std:
            continue
        orig = _direct_form_by_kind(parent, "original")
        if orig is not None and NULL_SYMBOL in orig:
            continue
        p_id = parent.get("id") or ""
        findings.append(Finding(
            rule_id="V123",
            severity=Severity.HARD,
            message=(
                f"V123 HARD: null in {parent.tag}-level standard FORM but not "
                f"in sister original (null propagation TR4); {parent.tag} id={p_id!r}"
            ),
            path=path,
            location=f"{parent.tag}={p_id}" if p_id else parent.tag,
        ))
    return findings


# ---------------------------------------------------------------------------
# W7: TR5 — null in M FORM ⇒ also in parent W FORM AND S-original (HARD)
# ---------------------------------------------------------------------------

def _form_contains_null(elem: etree._Element) -> bool:
    """Return True if elem has any direct-child FORM whose text contains '∅'."""
    for child in elem:
        if child.tag == "FORM" and NULL_SYMBOL in whole_form_text(child):
            return True
    return False


def v124_null_in_M_requires_parent_W_and_S_original(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V124 HARD (TR5): if an M FORM contains '∅', the parent W must also
    have a FORM containing '∅', AND the S-level original-tier FORM must
    also contain '∅'.

    This enforces that a morpheme-level null propagates UP to the W
    surface form and to the S-level original surface form. A null at M
    that isn't in the containing W or S indicates inconsistent
    annotation.
    """
    findings: list[Finding] = []
    for m in tree.iter("M"):
        if not _form_contains_null(m):
            continue
        # Find parent W
        parent_w = m.getparent()
        if parent_w is None or parent_w.tag != "W":
            # Schema enforces M under W; if not, V005 / schema reports.
            continue
        parent_w_has_null = _form_contains_null(parent_w)
        # Find ancestor S
        ancestor_s = parent_w.getparent()
        s_orig_has_null = False
        if ancestor_s is not None and ancestor_s.tag == "S":
            orig_text = _s_original_form_text(ancestor_s) or ""
            s_orig_has_null = NULL_SYMBOL in orig_text
        if parent_w_has_null and s_orig_has_null:
            continue
        m_id = m.get("id") or ""
        missing: list[str] = []
        if not parent_w_has_null:
            missing.append("parent W FORM")
        if not s_orig_has_null:
            missing.append("S-level original FORM")
        findings.append(Finding(
            rule_id="V124",
            severity=Severity.HARD,
            message=(
                f"V124 HARD: null in M-level FORM but not in {', '.join(missing)} "
                f"(M null propagation TR5); M id={m_id!r}"
            ),
            path=path,
            location=f"M={m_id}" if m_id else "M",
        ))
    return findings


# ---------------------------------------------------------------------------
# W8: TR6 — null in W FORM ⇒ also in some child M FORM AND S-original (HARD)
# ---------------------------------------------------------------------------

def v125_null_in_W_requires_child_M_and_S_original(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V125 HARD (TR6): if a W FORM contains '∅', AT LEAST ONE child M
    FORM must also contain '∅', AND the S-level original-tier FORM must
    contain '∅'.

    This enforces propagation DOWN to morpheme tier and UP to the S
    original surface form.

    Edge case: a W with no M children at all (monomorphemic) and a null
    W FORM cannot satisfy the "some child M has null" requirement — the
    rule still fires. That is intentional: a null W form without any
    morpheme structure to explain the elision is anomalous. Adjust the
    rule (or add a separate exemption) if real corpora demonstrate that
    pattern is legitimate.

    Overlap with V069 (QC/validation/rules/gloss.py): V069 is a gloss-level
    rule that requires an M FORM to be *exactly* '∅' in standalone morpheme
    position, and does not check S-original. V125 uses substring containment
    for the M-side check and additionally requires the S-level original FORM
    to contain '∅'. Both rules intentionally coexist — V125 is the
    text-validation anchor; V069 adds stricter morpheme-position enforcement
    at the gloss-validation level (added 2026-08-09).
    """
    findings: list[Finding] = []
    for w in tree.iter("W"):
        if not _form_contains_null(w):
            continue
        child_m_has_null = any(
            child.tag == "M" and _form_contains_null(child)
            for child in w
        )
        ancestor_s = w.getparent()
        s_orig_has_null = False
        if ancestor_s is not None and ancestor_s.tag == "S":
            orig_text = _s_original_form_text(ancestor_s) or ""
            s_orig_has_null = NULL_SYMBOL in orig_text
        if child_m_has_null and s_orig_has_null:
            continue
        w_id = w.get("id") or ""
        missing: list[str] = []
        if not child_m_has_null:
            missing.append("child M FORM")
        if not s_orig_has_null:
            missing.append("S-level original FORM")
        findings.append(Finding(
            rule_id="V125",
            severity=Severity.HARD,
            message=(
                f"V125 HARD: null in W-level FORM but not in {', '.join(missing)} "
                f"(W null propagation TR6); W id={w_id!r}"
            ),
            path=path,
            location=f"W={w_id}" if w_id else "W",
        ))
    return findings


# ---------------------------------------------------------------------------
# W9: TR7 — '=' in S-level standard FORM (SOFT)
# ---------------------------------------------------------------------------

def v126_equal_sign_in_S_standard(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V126 SOFT (TR7): '=' in S-level standard FORM, likely a leftover
    clitic boundary marker that should have been resolved.

    One finding per offending S so the SOFT CSV pins each row to a
    specific sentence. Original-tier '=' is preserved verbatim and is
    not flagged.
    """
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for s, _s_id, text in _s_standard_triples(tree):
        if "=" in text:
            findings.append(_soft_finding(
                rule_id="V126",
                message=(
                    "V126 SOFT '=' (clitic marker leftover) in S-standard FORM"
                ),
                path=path,
                elem=s,
                language=lang,
                character="=",
            ))
    return findings


# ---------------------------------------------------------------------------
# W10: brainstorm-derived rules (V127-V139)
# ---------------------------------------------------------------------------


# TR8 V127 HARD — smart quotes in either FORM tier.
#
# Per W3 sign-off (2026-06-01): ASCII straight `'` U+0027 and `"` U+0022 are
# the only acceptable apostrophe/quote characters in either FORM tier. Curly
# smart quotes (U+2018/U+2019/U+201C/U+201D) and Chinese full-width quote
# brackets (「 」 『 』 《 》) HARD-fail in either FORM tier. Scope is FORM
# only; TRANSL is intentionally excluded.
_SMART_QUOTE_CHARS: tuple[str, ...] = (
    "‘",  # ‘ LEFT SINGLE QUOTATION MARK
    "’",  # ’ RIGHT SINGLE QUOTATION MARK
    "“",  # “ LEFT DOUBLE QUOTATION MARK
    "”",  # ” RIGHT DOUBLE QUOTATION MARK
    "「",  # 「 LEFT CORNER BRACKET
    "」",  # 」 RIGHT CORNER BRACKET
    "『",  # 『 LEFT WHITE CORNER BRACKET
    "』",  # 』 RIGHT WHITE CORNER BRACKET
    "《",  # 《 LEFT DOUBLE ANGLE BRACKET
    "》",  # 》 RIGHT DOUBLE ANGLE BRACKET
)
_SMART_QUOTE_SET = frozenset(_SMART_QUOTE_CHARS)


def v127_smart_quotes_in_FORM_hard(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V127 HARD (TR8): smart-quote characters in any FORM (either tier).

    Only ASCII straight `'` (U+0027) and `"` (U+0022) are acceptable in
    a FORM element. Curly smart quotes U+2018/U+2019/U+201C/U+201D and
    Chinese full-width corner/angle brackets are HARD failures because
    the project's standard convention forbids them outright. One finding
    per offending FORM (severity HARD requires per-element location).
    """
    findings: list[Finding] = []
    for form in tree.iter("FORM"):
        text = whole_form_text(form)
        offenders = sorted({ch for ch in text if ch in _SMART_QUOTE_SET})
        if not offenders:
            continue
        # Locate parent and id for diagnostics.
        parent = form.getparent()
        parent_tag = parent.tag if parent is not None else ""
        parent_id = (parent.get("id") if parent is not None else None) or ""
        location = f"{parent_tag}={parent_id}" if parent_id else parent_tag
        offenders_str = "".join(offenders)
        findings.append(Finding(
            rule_id="V127",
            severity=Severity.HARD,
            message=(
                f"V127 HARD smart quote(s) in FORM: non-ASCII quote "
                f"chars={offenders_str!r}; "
                f"{parent_tag} id={parent_id!r} FORM kindOf={form.get('kindOf')!r}"
            ),
            path=path,
            location=location,
        ))
    return findings


# TR10 V128 HARD — control characters (codepoint < 0x20) other than
# \t (0x09), \n (0x0A), \r (0x0D) — anywhere in FORM or TRANSL.
#
# Defensive in practice: lxml/libxml2 refuses to load most C0 controls
# from disk and lxml's API setter raises on them, so the rule normally
# cannot fire end-to-end. It is implemented because the plan calls for
# it (W3 sign-off) and to catch the case where a tree was constructed
# in a way that bypasses lxml's checks (or a future relaxation in
# libxml2). The companion `_disallowed_control_chars` helper is unit-
# testable directly.
_ALLOWED_CONTROL_CHARS: frozenset[str] = frozenset("\t\n\r")


def _disallowed_control_chars(text: str) -> frozenset[str]:
    """Return the set of C0 control chars in `text` other than \\t \\n \\r."""
    return frozenset(
        ch for ch in text
        if ord(ch) < 0x20 and ch not in _ALLOWED_CONTROL_CHARS
    )


def v128_control_chars_in_FORM_TRANSL(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V128 HARD (TR10): C0 control chars (<0x20 except \\t \\n \\r) in
    FORM or TRANSL elements.
    """
    findings: list[Finding] = []
    for elem in tree.iter("FORM", "TRANSL"):
        text = _form_or_transl_text(elem)
        offenders = _disallowed_control_chars(text)
        if not offenders:
            continue
        parent = elem.getparent()
        parent_tag = parent.tag if parent is not None else ""
        parent_id = (parent.get("id") if parent is not None else None) or ""
        location = f"{parent_tag}={parent_id}" if parent_id else parent_tag
        offenders_str = "+".join(f"U+{ord(ch):04X}" for ch in sorted(offenders))
        findings.append(Finding(
            rule_id="V128",
            severity=Severity.HARD,
            message=(
                f"V128 HARD control character(s) in {elem.tag}: codepoints "
                f"{offenders_str}; {parent_tag} id={parent_id!r} "
                f"{elem.tag} kindOf={elem.get('kindOf')!r}"
            ),
            path=path,
            location=location,
        ))
    return findings


# TR11 V129 HARD — '*' in any FORM (original or standard, any level).
#
# Originally scoped to standard-tier only (rationale: original tier could
# preserve source-text metalinguistic ungrammaticality markers). Joshua
# extended the scope on 2026-06-01 — FormosanBank corpora aren't
# faithful verbatim source preservation, so the asterisk should not
# leak into either tier.


def v129_asterisk_in_standard_FORM(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V129 HARD (TR11): '*' in any FORM, either tier (original or standard)."""
    findings: list[Finding] = []
    for form in tree.iter("FORM"):
        text = whole_form_text(form)
        if "*" not in text:
            continue
        parent = form.getparent()
        parent_tag = parent.tag if parent is not None else ""
        parent_id = (parent.get("id") if parent is not None else None) or ""
        location = f"{parent_tag}={parent_id}" if parent_id else parent_tag
        findings.append(Finding(
            rule_id="V129",
            severity=Severity.HARD,
            message=(
                f"V129 HARD asterisk in FORM (kindOf={form.get('kindOf')!r}): "
                f"'*' in {parent_tag} id={parent_id!r}"
            ),
            path=path,
            location=location,
        ))
    return findings


# TR15 V130 HARD — leading/trailing whitespace in any FORM.
#
# clean_xml.py's `normalize_whitespace` already strips this at the
# cleaner stage; the validator HARD just guarantees the cleaner ran.
# Empty FORMs are not flagged (legitimate elision marker handling).


def v130_leading_trailing_whitespace_in_FORM(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V130 HARD (TR15): FORM text has leading or trailing whitespace."""
    findings: list[Finding] = []
    for form in tree.iter("FORM"):
        text = form.text
        if not text:
            continue
        if text == text.strip():
            continue
        # Carve-out: pretty-printers (notably xml.dom.minidom in
        # standardize.py / add_phonology.py) indent every child element
        # of a mixed-content parent, which puts \n+spaces into
        # `form.text` around any inline child like <UNCLEAR/>. That's a
        # serialization artifact, not a content bug — the cleaner-stage
        # signal V130 exists to catch doesn't apply here. Mirrors the
        # V017/V073 carve-outs for UNCLEAR. Added 2026-06-08.
        if form.find("UNCLEAR") is not None:
            continue
        sides: list[str] = []
        if text != text.lstrip():
            sides.append("leading")
        if text != text.rstrip():
            sides.append("trailing")
        parent = form.getparent()
        parent_tag = parent.tag if parent is not None else ""
        parent_id = (parent.get("id") if parent is not None else None) or ""
        location = f"{parent_tag}={parent_id}" if parent_id else parent_tag
        findings.append(Finding(
            rule_id="V130",
            severity=Severity.HARD,
            message=(
                f"V130 HARD {'/'.join(sides)} whitespace in FORM; "
                f"{parent_tag} id={parent_id!r} "
                f"FORM kindOf={form.get('kindOf')!r}"
            ),
            path=path,
            location=location,
        ))
    return findings


# TR16 V131 HARD — zero-width / BOM in FORM or TRANSL, anywhere.
#
# Per W3 sign-off: U+200B ZWSP, U+200C ZWNJ, U+200D ZWJ, U+FEFF BOM are
# invisible characters with no legitimate use in Formosan / English /
# Chinese content. Subsumes the earlier TR17 "BOM at position 0" idea
# (broader scope; one rule). Cleaner-side strip queued for B5.
_ZERO_WIDTH_CHARS: frozenset[str] = frozenset((
    "​",  # ZERO WIDTH SPACE
    "‌",  # ZERO WIDTH NON-JOINER
    "‍",  # ZERO WIDTH JOINER
    "﻿",  # ZERO WIDTH NO-BREAK SPACE (BOM)
))


def v131_zero_width_or_BOM_in_FORM_TRANSL(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V131 HARD (TR16): zero-width or BOM in FORM or TRANSL."""
    findings: list[Finding] = []
    for elem in tree.iter("FORM", "TRANSL"):
        text = _form_or_transl_text(elem)
        offenders = sorted({ch for ch in text if ch in _ZERO_WIDTH_CHARS})
        if not offenders:
            continue
        parent = elem.getparent()
        parent_tag = parent.tag if parent is not None else ""
        parent_id = (parent.get("id") if parent is not None else None) or ""
        location = f"{parent_tag}={parent_id}" if parent_id else parent_tag
        offenders_str = "+".join(f"U+{ord(ch):04X}" for ch in offenders)
        findings.append(Finding(
            rule_id="V131",
            severity=Severity.HARD,
            message=(
                f"V131 HARD zero-width/BOM char(s) in {elem.tag}: codepoints "
                f"{offenders_str}; {parent_tag} id={parent_id!r} "
                f"{elem.tag} kindOf={elem.get('kindOf')!r}"
            ),
            path=path,
            location=location,
        ))
    return findings


# TR9 V132 SOFT — HTML entity-like substrings in FORM or TRANSL.
#
# XML parsers decode well-formed entities, so `&amp;` in source becomes
# `&` in element.text. Finding a literal `&amp;`, `&apos;`, `&lt;`, or
# `&gt;` in element.text means the source was double-encoded
# (e.g., `&amp;amp;` in the XML). Aggregated per (file, entity) for the
# SOFT CSV.

_HTML_ENTITY_RE = re.compile(
    r"&(?:amp|apos|lt|gt|quot|#\d{1,7}|#x[0-9A-Fa-f]{1,6});"
)


def v132_html_entities_in_FORM_TRANSL(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V132 SOFT (TR9): HTML entity-like substrings in FORM or TRANSL.

    One finding per match so the SOFT CSV pins each row to the
    offending element.
    """
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for elem in tree.iter("FORM", "TRANSL"):
        text = _form_or_transl_text(elem)
        for match in _HTML_ENTITY_RE.findall(text):
            findings.append(_soft_finding(
                rule_id="V132",
                message=(
                    f"V132 SOFT html entity-like residue {match!r} "
                    f"in {elem.tag} (likely double-encoded source)"
                ),
                path=path,
                elem=elem,
                language=lang,
                character=match,
            ))
    return findings


# TR12 V133 SOFT — '-' (segmentation marker) in S-level standard FORM.


def v133_dash_in_S_standard_FORM(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V133 SOFT (TR12): '-' in S-level standard FORM, likely a leftover
    segmentation/hyphenation marker that should have been removed.

    One finding per offending S."""
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for s, _s_id, text in _s_standard_triples(tree):
        if "-" in text:
            findings.append(_soft_finding(
                rule_id="V133",
                message=(
                    "V133 SOFT '-' (segmentation leftover) in S-standard FORM"
                ),
                path=path,
                elem=s,
                language=lang,
                character="-",
            ))
    return findings


# TR13 V134 SOFT — '<' or '>' (infix delimiter) in S-level FORM, either tier.
#
# Scope: S-level (direct-child FORM of S). Lower-tier FORMs (W, M) may
# legitimately use angle-bracket annotation for infixes (e.g., m<um>law)
# and are out of scope for V134.


def v134_angle_brackets_in_S_FORM(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V134 SOFT (TR13): '<' or '>' in S-level FORM at either tier.

    One finding per occurrence; location is the S id of the parent."""
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for s in tree.iter("S"):
        for child in s:
            if child.tag != "FORM":
                continue
            text = whole_form_text(child)
            for ch in text:
                if ch in "<>":
                    findings.append(_soft_finding(
                        rule_id="V134",
                        message=(
                            f"V134 SOFT angle bracket / infix delimiter "
                            f"{ch!r} in S-level FORM"
                        ),
                        path=path,
                        elem=child,
                        language=lang,
                        character=ch,
                    ))
    return findings


# TR14 V135 SOFT — trailing-punctuation mismatch between original and
# standard tiers (per-S).
#
# We compare the trailing run of recognized punctuation (after stripping
# trailing whitespace) between the S-level original and standard FORMs.
# Recognized punctuation set is intentionally conservative: ASCII
# `.,!?;:` plus full-width Chinese counterparts. A mismatch on the
# trailing run is flagged per S (aggregated to one finding per file).
_TRAILING_PUNCT_CHARS: frozenset[str] = frozenset(".,!?;:" + "。，！？；：")


def _trailing_punct(text: str, letters: frozenset[str] = frozenset()) -> str:
    """Return the run of recognized trailing-punct chars at the end of text,
    ignoring trailing whitespace. Returns '' if none.

    `letters` are characters the tier's orthography spells words with, and
    they are never punctuation however much they look like it. Without this
    a Montgomery Amis sentence ending in `roma?` 'home' reads as ending in a
    question mark.
    """
    punct = _TRAILING_PUNCT_CHARS - letters
    stripped = text.rstrip()
    end = len(stripped)
    i = end
    while i > 0 and stripped[i - 1] in punct:
        i -= 1
    return stripped[i:end]


def v135_trailing_punct_mismatch(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V135 SOFT (TR14): trailing-punct mismatch in S-level FORM pair.

    One finding per offending S."""
    lang = _resolve_language(tree)
    # The two tiers are in different orthographies, so they get different
    # letter sets: the original tier is in the source orthography the corpus
    # declares (any profiled one when it declares none), the standard tier is
    # in Ortho113 by definition (POL-002). A Church text ending in `mahacra?`
    # ends in a question mark; a Montgomery one ending in `roma?` does not.
    original_letters = _original_tier_letters(lang, path)
    standard_letters = _orthography_letters(lang, "Ortho113")
    findings: list[Finding] = []
    for s in tree.iter("S"):
        orig = _s_original_form_text(s)
        std = _s_standard_form_text(s)
        if orig is None or std is None:
            # Need both tiers to compare.
            continue
        if (_trailing_punct(orig, original_letters)
                != _trailing_punct(std, standard_letters)):
            findings.append(_soft_finding(
                rule_id="V135",
                message=(
                    "V135 SOFT trailing-punct mismatch: original and "
                    "standard S FORM tiers end in different punctuation"
                ),
                path=path,
                elem=s,
                language=lang,
            ))
    return findings


# TR18 V136 SOFT — mixed-script confusables.
#
# Pragmatic heuristic, not a full Unicode script-property analysis: flag
# a FORM that contains characters from two or more of
# {Latin, Cyrillic, Greek} simultaneously. Other scripts (CJK / Hiragana
# / Katakana / Hangul / Arabic / Hebrew) are NOT considered for the
# mixed-script test because the corpus legitimately mixes Latin with CJK
# annotation and with other scripts in TRANSL; the confusable concern is
# specifically about Latin homograph attacks (Cyrillic 'а' vs Latin 'a',
# Greek omicron vs Latin 'o', etc.). Aggregated per file.
#
# Scope: FORM only. TRANSL is intentionally excluded — TRANSL into
# Chinese, Japanese, etc. legitimately mixes scripts.

_LATIN_BLOCKS = (
    (0x0041, 0x005A),  # Basic Latin upper
    (0x0061, 0x007A),  # Basic Latin lower
    (0x00C0, 0x00FF),  # Latin-1 Supplement letters
    (0x0100, 0x017F),  # Latin Extended-A
    (0x0180, 0x024F),  # Latin Extended-B
)
_CYRILLIC_BLOCKS = (
    (0x0400, 0x04FF),
    (0x0500, 0x052F),
)
_GREEK_BLOCKS = (
    (0x0370, 0x03FF),
)


def _in_ranges(code: int, ranges) -> bool:
    return any(lo <= code <= hi for lo, hi in ranges)


def _script_for(ch: str) -> str | None:
    """Return 'latin' / 'cyrillic' / 'greek' or None for chars not in
    the confusable-script set."""
    code = ord(ch)
    if _in_ranges(code, _LATIN_BLOCKS):
        return "latin"
    if _in_ranges(code, _CYRILLIC_BLOCKS):
        return "cyrillic"
    if _in_ranges(code, _GREEK_BLOCKS):
        return "greek"
    return None


def v136_mixed_script_confusables(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V136 SOFT (TR18): mixed Latin/Cyrillic/Greek scripts in FORM text.

    One finding per offending FORM."""
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for form in tree.iter("FORM"):
        text = whole_form_text(form)
        scripts = {s for s in (_script_for(ch) for ch in text) if s is not None}
        if len(scripts) >= 2:
            findings.append(_soft_finding(
                rule_id="V136",
                message=(
                    "V136 SOFT mixed-script / confusable: FORM mixes "
                    "two or more of {Latin, Cyrillic, Greek}"
                ),
                path=path,
                elem=form,
                language=lang,
            ))
    return findings


# V137 SOFT — footnote-like markers anywhere in any FORM or TRANSL.
#
# Two patterns, both treated as likely footnote leaks from scraped source:
#   - `.<digits>` not preceded by another digit (e.g. 'world.1', not '3.14')
#   - `<letter><digits>` (e.g. 'nganai12', 'B12')
#
# Scope was originally narrow (end-of-string, S-level only, per-file
# aggregated). Broadened on 2026-06-01 to scan every FORM (S/W/M, both
# tiers) and every TRANSL, anywhere in the text, with one Finding per
# occurrence so the stderr summary lists each call-site.

_FOOTNOTE_RE = re.compile(r"(?<!\d)\.\d+|[A-Za-z]\d+")


def v137_trailing_decimal_footnote_in_S_FORM_TRANSL(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V137 SOFT: footnote-like substrings (`.<digits>` not preceded by a
    digit, or `<letter><digits>`) anywhere in any FORM (S/W/M, either
    kindOf) or any TRANSL element.

    Emits one Finding per matched occurrence so per-FORM locations are
    visible in the stderr summary (the SOFT CSV remains aggregated).

    False-positive guard: plain decimal numerals like '3.14' are not
    flagged (digit before '.' blocks the first pattern, and there is no
    letter immediately before the digit run).
    """
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for elem in tree.iter("FORM", "TRANSL"):
        parent_tag = elem.tag
        host = elem.getparent()
        host_tag = host.tag if host is not None else ""
        host_id = (host.get("id") if host is not None else None) or ""
        # W/M-level TRANSL is the interlinear gloss tier: digit-bearing
        # Leipzig gloss codes (e.g. '.3SG', '1SG.2PL', numbered morpheme
        # labels like 'A2'/'G0') are expected notation, not scrape
        # footnotes. Skip them. FORM at every tier stays covered — that is
        # V137's original purpose (e.g. catching 'speak12' footnotes glued
        # onto a morpheme), as does S-level TRANSL.
        if parent_tag == "TRANSL" and host_tag in ("W", "M"):
            continue
        text = _form_or_transl_text(elem)
        for match in _FOOTNOTE_RE.finditer(text):
            location = (
                f"{host_tag}={host_id} {parent_tag}"
                if host_id else f"{host_tag} {parent_tag}".strip()
            )
            findings.append(Finding(
                rule_id="V137",
                severity=Severity.SOFT,
                message=(
                    f"V137 SOFT footnote-like substring {match.group(0)!r} "
                    f"in {parent_tag} (kindOf={elem.get('kindOf')!r}); "
                    f"{host_tag} id={host_id!r}"
                ),
                path=path,
                location=location,
                count=1,
                language=lang,
                character="",
            ))
    return findings


# TR20 V138 SOFT — superscript-digit footnote in FORM or TRANSL.
#
# Superscript digits in element text are almost always footnote leaks
# from scrape. Recognized codepoints:
#   U+00B9 ¹ SUPERSCRIPT ONE
#   U+00B2 ² SUPERSCRIPT TWO
#   U+00B3 ³ SUPERSCRIPT THREE
#   U+2070 ⁰ SUPERSCRIPT ZERO
#   U+2074-U+2079 ⁴-⁹ SUPERSCRIPT FOUR through NINE
# Aggregated per (file, character).

_SUPERSCRIPT_DIGITS: frozenset[str] = frozenset(
    "¹²³⁰" + "".join(chr(c) for c in range(0x2074, 0x207A))
)


def v138_superscript_digit_footnote(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V138 SOFT (TR20): superscript digit (¹²³…) in FORM or TRANSL.

    One finding per occurrence."""
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for elem in tree.iter("FORM", "TRANSL"):
        text = _form_or_transl_text(elem)
        for ch in text:
            if ch in _SUPERSCRIPT_DIGITS:
                findings.append(_soft_finding(
                    rule_id="V138",
                    message=(
                        f"V138 SOFT superscript-digit footnote {ch!r} "
                        f"in {elem.tag} (likely footnote leak)"
                    ),
                    path=path,
                    elem=elem,
                    language=lang,
                    character=ch,
                ))
    return findings


# V140 HARD — null in S-original FORM must propagate DOWN to at least
# one W (and that same W must have at least one M FORM with the null).
# Converse of V125 (which propagates UP from W to S-original); closes
# the round-trip so a `∅` cannot live only at the surface tier.


def v140_null_in_S_original_requires_child_W_and_M(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V140 HARD: if an S-level FORM[@kindOf='original'] contains '∅',
    then S must have at least one child W with '∅' in some FORM, AND
    that same W must have at least one child M with '∅' in some FORM.

    Symmetric with V125 (which fires when a W carries '∅' but the
    upward propagation is missing). V140 catches the opposite failure
    mode: '∅' marked at the sentence surface but never grounded in the
    morpheme tier.

    No-ops on S elements with no W children (unsegmented S). The lack
    of a tokenization tier is V060's domain, not V140's.
    """
    findings: list[Finding] = []
    for s in tree.iter("S"):
        orig_text = _s_original_form_text(s)
        if orig_text is None or NULL_SYMBOL not in orig_text:
            continue
        ws = [child for child in s if child.tag == "W"]
        if not ws:
            continue
        satisfied = False
        for w in ws:
            if not _form_contains_null(w):
                continue
            if any(child.tag == "M" and _form_contains_null(child) for child in w):
                satisfied = True
                break
        if satisfied:
            continue
        s_id = s.get("id") or ""
        findings.append(Finding(
            rule_id="V140",
            severity=Severity.HARD,
            message=(
                f"V140 HARD: S-original FORM has null '{NULL_SYMBOL}' but no W "
                "child has both a null FORM and a child M with a null FORM "
                "(S-original null propagation); "
                f"S id={s_id!r}"
            ),
            path=path,
            location=f"S={s_id}" if s_id else "S",
        ))
    return findings


# TR21 V139 SOFT — bracketed-digit footnote (`word[1]`, `[1]`) anywhere
# in FORM or TRANSL. Pattern is conservative: ASCII square brackets
# wrapping digit(s).

_BRACKETED_DIGIT_RE = re.compile(r"\[\d+\]")


def v139_bracketed_digit_footnote(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V139 SOFT (TR21): bracketed-digit footnote in FORM or TRANSL.

    One finding per match."""
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for elem in tree.iter("FORM", "TRANSL"):
        text = _form_or_transl_text(elem)
        for match in _BRACKETED_DIGIT_RE.findall(text):
            findings.append(_soft_finding(
                rule_id="V139",
                message=(
                    f"V139 SOFT bracketed-digit footnote {match!r} "
                    f"in {elem.tag} (likely footnote / citation leak)"
                ),
                path=path,
                elem=elem,
                language=lang,
                character=match,
            ))
    return findings


def v141_W_reconstructs_S(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V141 SOFT: the W FORMs of an S should spell the S FORM.

    Sentence-level sibling of the gloss rule V068 (M->W). Compares the
    letter-skeleton (Unicode-letter multiset, casefolded) of S
    FORM[@kindOf='original'] against the summed skeletons of its direct W
    children's FORM[@kindOf='original']. SOFT finding when ``similarity``
    falls below ``DEFAULT_SIMILARITY_THRESHOLD`` — i.e., the word tier is
    likely misaligned with the sentence (e.g., the W decomposition belongs
    to a different sentence). Content check, not the word-count check V060.

    Original tier only. No-ops on unsegmented corpora (S with no direct W)
    and skips S/W elements missing an original FORM (other rules own those).
    """
    findings: list[Finding] = []
    for s in tree.iter("S"):
        ws = [child for child in s if child.tag == "W"]
        if not ws:
            continue  # unsegmented; nothing to reconstruct
        s_form = find_base_form(s, "original")
        if s_form is None:
            continue
        s_skel = letter_skeleton(whole_form_text(s_form))
        if not s_skel:
            continue
        w_skel: Counter = Counter()
        saw_w_form = False
        for w in ws:
            w_form = find_base_form(w, "original")
            if w_form is not None and whole_form_text(w_form).strip():
                saw_w_form = True
                w_skel += letter_skeleton(whole_form_text(w_form))
        if not saw_w_form:
            continue  # W FORMs missing -> structural rules own this
        sim = similarity(s_skel, w_skel)
        if sim >= DEFAULT_SIMILARITY_THRESHOLD:
            continue
        s_id = s.get("id")
        findings.append(Finding(
            rule_id="V141",
            severity=Severity.SOFT,
            message=(
                f"S id={s_id!r}: child W FORMs reconstruct only {sim:.0%} of the "
                f"S FORM letters; the word tier may be misaligned with the "
                f"sentence. S FORM={whole_form_text(s_form)!r}"
            ),
            path=path,
            location=f"S={s_id}" if s_id else "S",
            count=1,
        ))
    return findings


# V178 SOFT — each word, read straight through, occurs in its sentence.
#
# Maintainer, 2027-01-02: "Please write a validator for the word-by-word check and then a github issue to
# investigate the warnings." V141 compares the letters of all the words with the letters of the sentence as an
# unordered bag, so it cannot see a word whose pieces are in a different order from the sentence's word
# (`<em>kuda` beside `kemuda`) and it never looks at one word. This rule looks at each word.

_V178_NULLS = frozenset("∅øØ")


def _v178_letters(text: str | None) -> str:
    """The casefolded letters of ``text`` in order: cut marks, punctuation, spaces and null glyphs dropped."""
    return "".join(ch.casefold() for ch in text or ""
                   if unicodedata.category(ch).startswith("L") and ch not in _V178_NULLS)


def v178_W_occurs_in_S(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V178 SOFT: each W FORM, read straight through, should occur in the S FORM.

    Original tier. The letters of a direct W child's FORM (cut marks ``- = ~ < >``, punctuation and null glyphs
    dropped, case ignored) must occur, in that order and without a gap, in the letters of the S FORM with its
    spaces dropped. One finding per word that does not. It fires on a word line that writes something other
    than the sentence's word: pieces in another order (an infix or a reduplication written in front), an
    underlying form where the sentence has the pronounced one (``kesa-un`` beside ``kesun``), a ``RED``
    placeholder, or a typing difference. Skips an S or W with no original FORM and a W with no letters.
    """
    findings: list[Finding] = []
    for s in tree.iter("S"):
        ws = [child for child in s if child.tag == "W"]
        if not ws:
            continue
        s_form = find_base_form(s, "original")
        if s_form is None:
            continue
        s_letters = _v178_letters(whole_form_text(s_form))
        if not s_letters:
            continue
        s_id = s.get("id")
        for w in ws:
            w_form = find_base_form(w, "original")
            if w_form is None:
                continue
            w_text = whole_form_text(w_form)
            w_letters = _v178_letters(w_text)
            if not w_letters or w_letters in s_letters:
                continue
            w_id = w.get("id")
            findings.append(Finding(
                rule_id="V178",
                severity=Severity.SOFT,
                message=(
                    f"W id={w_id!r}: the word {w_text.strip()!r}, read straight through, does not occur in "
                    f"its sentence. S FORM={whole_form_text(s_form)!r}"
                ),
                path=path,
                location=f"W={w_id}" if w_id else (f"S={s_id}" if s_id else "S"),
                count=1,
            ))
    return findings


# TR22 V142 SOFT — UNgrammaticality/marginality visible only informally.
#
# POL-016 (ruled 2026-08-10): ungrammatical (*) and marginal (?) examples
# are EXCLUDED from FormosanBank corpora at intake. '*' in FORM is already
# V129 HARD (any tier, since 2026-06-01). V142 covers the two remaining
# shapes: a leading `? ` marker left inline in an S-level FORM, and a
# sentence called ungrammatical/marginal only in @source/@notes free text.
# A hit means "this sentence should have been excluded — or the marker is
# stray punctuation to clean; review and remove one or the other."
# Positive judgments ("this is grammatical") never fire.

_GRAMMATICALITY_CLAIM_RE = re.compile(r"ungrammatic|marginal", re.IGNORECASE)


def v142_unmarked_grammaticality(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V142 SOFT (TR22): UNgrammaticality/marginality visible only informally.

    This rule is about sentences the source marks as *defective*
    (ungrammatical `*` or marginal `?`). A note saying a sentence IS
    grammatical describes an ordinary attested sentence and never fires
    (the claim regex matches the substrings 'ungrammatic'/'marginal'
    only — 'grammatical' contains neither).

    (a) An S-level FORM whose text begins with `? ` — the marginality
        marker reads as punctuation downstream and inflates word counts
        (2 of the 7 V060 findings in the Lin-Interrogative audit were
        this marker counted as a word).
    (b) An S whose @source, or whose S-level FORM/TRANSL @notes, calls
        the example ungrammatical or marginal in free text — downstream
        consumers (token counts, LM training) cannot distinguish these
        from ordinary attested sentences.

    Per POL-016 (ruled 2026-08-10: such examples are excluded at
    intake), a hit is a sentence that should have been excluded — or a
    stray marker to clean. Review and remove one or the other.
    """
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for s in tree.iter("S"):
        for form in s.findall("FORM"):
            text = whole_form_text(form).lstrip()
            if text.startswith("? "):
                findings.append(_soft_finding(
                    rule_id="V142",
                    message=(
                        "V142 SOFT grammaticality marker '? ' inline in "
                        f"S-level FORM (kindOf={form.get('kindOf')!r})"
                    ),
                    path=path,
                    elem=form,
                    language=lang,
                    character="?",
                ))
        claims = [s.get("source") or ""]
        claims += [el.get("notes") or "" for el in s.findall("FORM")]
        claims += [el.get("notes") or "" for el in s.findall("TRANSL")]
        claimed = [c for c in claims if _GRAMMATICALITY_CLAIM_RE.search(c)]
        if claimed:
            findings.append(_soft_finding(
                rule_id="V142",
                message=(
                    "V142 SOFT sentence called ungrammatical/marginal only "
                    f"in free text ({claimed[0][:60]!r}); nothing "
                    "machine-readable marks it"
                ),
                path=path,
                elem=s,
                language=lang,
            ))
    return findings


# TR23 V143 SOFT — TRANSL declared-language vs script mismatch, rate-based.
#
# Catches wholesale eng/zho swaps and column-shifted gloss grids (NTU
# Bunun: ~16,300 swapped values, zero validator signal at the time).
# Aggregated per (file, declared language) with a rate gate so sporadic
# loanwords, code-switching, and Leipzig gloss codes stay silent.

_V143_MIN_MISMATCHES = 5
_V143_MIN_RATE = 0.2


def v143_transl_language_script_mismatch(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V143 SOFT (TR23): TRANSL script contradicts its declared language.

    Per TRANSL (all levels) with xml:lang eng or zho, classify script
    content: eng text whose CJK chars outnumber Latin letters, or zho
    text with >=3 lowercase Latin letters outnumbering CJK chars (the
    lowercase gate exempts ALL-CAPS Leipzig codes like '3SG.NOM', which
    are legitimate in either language). One aggregated finding per
    (file, language) when >= _V143_MIN_MISMATCHES elements mismatch AND
    they are >= _V143_MIN_RATE of that language's considered TRANSLs.
    """
    per_lang: dict[str, list[int]] = {}
    for elem in tree.iter("TRANSL"):
        declared = (elem.get(_XML_LANG) or "").strip().lower()
        if declared not in ("eng", "zho"):
            continue
        text = elem.text or ""
        latin = sum(1 for ch in text if ("a" <= ch <= "z") or ("A" <= ch <= "Z"))
        lower_latin = sum(1 for ch in text if "a" <= ch <= "z")
        cjk = sum(1 for ch in text if _is_cjk(ch))
        if latin + cjk < 2:
            continue
        considered_mismatched = per_lang.setdefault(declared, [0, 0])
        considered_mismatched[0] += 1
        if declared == "eng":
            mismatch = cjk > latin
        else:
            mismatch = lower_latin >= 3 and lower_latin > cjk
        if mismatch:
            considered_mismatched[1] += 1
    findings: list[Finding] = []
    for declared, (considered, mismatched) in sorted(per_lang.items()):
        if mismatched < _V143_MIN_MISMATCHES:
            continue
        if mismatched / considered < _V143_MIN_RATE:
            continue
        wrong_script = "CJK" if declared == "eng" else "lowercase Latin"
        findings.append(Finding(
            rule_id="V143",
            severity=Severity.SOFT,
            message=(
                f"V143 SOFT transl language/script mismatch: {mismatched} of "
                f"{considered} TRANSL[@xml:lang='{declared}'] are majority-"
                f"{wrong_script} — likely swapped languages or a "
                f"column-shifted gloss grid"
            ),
            path=path,
            language=declared,
            count=mismatched,
        ))
    return findings


# TR24/TR25 V146/V147 SOFT — PHON variant-group notation (POL-013,
# ruled 2026-08-10). Phonemic variants in PHON are written [x|y]; the
# values flow verbatim from profile IPA cells. V146 = malformed group
# (generation/profile bug). V147 = legacy bare-tilde variant left from
# pre-migration PHON — regenerate with the migrated profiles.

_VARIANT_GROUP_RE = re.compile(r"\[([^\[\]]*)\]")
_LEGACY_PHON_VARIANT_RE = re.compile(r"[^\s~]~[^\s~]")


def _malformed_variant_reason(text: str) -> str | None:
    depth = 0
    for ch in text:
        if ch == "[":
            depth += 1
            if depth > 1:
                return "nested '['"
        elif ch == "]":
            depth -= 1
            if depth < 0:
                return "']' without '['"
    if depth != 0:
        return "unbalanced brackets"
    stripped = _VARIANT_GROUP_RE.sub("", text)
    if "|" in stripped:
        return "'|' outside a variant group"
    for group in _VARIANT_GROUP_RE.findall(text):
        alternatives = group.split("|")
        if len(alternatives) < 2 or any(not a for a in alternatives):
            return f"group '[{group}]' needs 2+ non-empty alternatives"
    return None


def v146_phon_variant_group_malformed(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V146 SOFT (TR24): malformed [x|y] variant group in a PHON."""
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for phon in tree.iter("PHON"):
        text = phon.text or ""
        if "[" not in text and "]" not in text and "|" not in text:
            continue
        reason = _malformed_variant_reason(text)
        if reason is None:
            continue
        findings.append(_soft_finding(
            rule_id="V146",
            message=(
                f"V146 SOFT malformed PHON variant group ({reason}) in "
                f"{text!r} — profile value or generation bug (POL-013)"
            ),
            path=path,
            elem=phon,
            language=lang,
        ))
    return findings


# V158: terminal punctuation fused to the next word (Safolu ruling, 2026-10-16).
_FUSED_PUNCT_BEFORE_LETTER = re.compile(r"[!?](?=[^\W\d_])")
_SPACE_BEFORE_TERMINAL_PUNCT = re.compile(r"\s[!?]")


def v158_fused_terminal_punctuation(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V158 SOFT: '!' or '?' glued to the following word, or a space before
    '!'/'?', in S-standard FORM.

    A source that prints ``Tayra!ko wawa`` or ``nga'ay ho ?`` has lost or
    gained a space at a sentence boundary; add_phonology then renders the
    two words as one, and the word tier cannot align. Maintainer ruling
    (Safolu, 2026-10-16): "There should be no space before a ? or a ! and
    there should be space between any ! or ? and a following Amis
    character." Standard tier only: in Ferrell's Paiwan, Montgomery's Amis
    and Tsuchida's Pazeh ``?`` writes the glottal stop in the ORIGINAL tier,
    and no standard orthography uses it as a letter. One finding per
    offending position."""
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for s, _s_id, text in _s_standard_triples(tree):
        for m in _FUSED_PUNCT_BEFORE_LETTER.finditer(text):
            findings.append(_soft_finding(
                rule_id="V158",
                message=("V158 SOFT fused_terminal_punctuation: '?' or '!' glued "
                         "to the next word in S-standard FORM"),
                path=path,
                elem=s,
                language=lang,
                character=m.group(0),
            ))
        for m in _SPACE_BEFORE_TERMINAL_PUNCT.finditer(text):
            findings.append(_soft_finding(
                rule_id="V158",
                message=("V158 SOFT fused_terminal_punctuation: space before "
                         "'?' or '!' in S-standard FORM"),
                path=path,
                elem=s,
                language=lang,
                character=m.group(0).strip(),
            ))
    return findings


# ---------------------------------------------------------------------------
# V159: a null-morpheme glyph glued to a word in the S-standard tier
# ---------------------------------------------------------------------------
# A null morpheme written inline (Ø, ø or the canonical ∅) belongs to the
# ORIGINAL tier, where it is faithful to the source; `clean_xml` canonicalises
# a null that stands alone between separators and the standard tier is meant
# to drop them. One that is still glued to letters in the STANDARD tier was
# missed by both. The glyph ø/Ø is also a letter in Danish and Norwegian
# names (Grønland, Børn), so only a word-EDGE ø/Ø is reported, and the
# message says it may be a foreign letter; the canonical ∅ is never a letter,
# so it is reported wherever it touches one.
_NULL_CANONICAL_GLUED = re.compile(r"[^\W\d_]∅|∅[^\W\d_]")
_NULL_LATIN_AT_WORD_EDGE = re.compile(r"(?<!\S)[øØ](?=[^\W\d_])|(?<=[^\W\d_])[øØ](?!\S)")


def v159_null_glyph_glued_to_word(tree, path, index) -> list[Finding]:
    """V159 SOFT null_glyph_glued_to_word: a null-morpheme glyph (∅ anywhere,
    or ø/Ø at a word edge) touching a letter in the S-standard FORM."""
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for s, _s_id, text in _s_standard_triples(tree):
        for m in _NULL_CANONICAL_GLUED.finditer(text):
            findings.append(_soft_finding(
                rule_id="V159",
                message="V159 SOFT null_glyph_glued_to_word: canonical null ∅ glued to a word in "
                        "S-standard FORM (the standard tier should not carry null morphemes)",
                path=path, elem=s, language=lang, character="∅"))
        for m in _NULL_LATIN_AT_WORD_EDGE.finditer(text):
            findings.append(_soft_finding(
                rule_id="V159",
                message="V159 SOFT null_glyph_glued_to_word: ø/Ø at a word edge in S-standard FORM; "
                        "a null-morpheme glyph left in the text, or a Danish/Norwegian letter in a name "
                        "(check the word)",
                path=path, elem=s, language=lang, character=m.group(0)))
    return findings


def v147_phon_legacy_tilde_variant(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V147 SOFT (TR25): legacy x~y variant notation in a PHON.

    Pre-migration PHON carries 'b~v' style variants; the profiles now
    write '[b|v]'. Regenerate PHON (add_phonology) to migrate.
    """
    lang = _resolve_language(tree)
    findings: list[Finding] = []
    for phon in tree.iter("PHON"):
        text = phon.text or ""
        if _LEGACY_PHON_VARIANT_RE.search(text):
            findings.append(_soft_finding(
                rule_id="V147",
                message=(
                    f"V147 SOFT legacy '~' variant notation in PHON "
                    f"{text!r}; regenerate PHON with the migrated "
                    f"profiles (POL-013: canonical is '[x|y]')"
                ),
                path=path,
                elem=phon,
                language=lang,
            ))
    return findings


RULES: list = [
    # W1 (V110-V115): ported from validate_punct.py
    v110_smart_quotes,
    v111_imbalanced_parens,
    v112_repeated_punct,
    v113_consecutive_dashes,
    v114_multiple_whitespace,
    v115_mismatched_quotes,
    # W2 (V116): ported from non_ascii_counts.py
    v116_non_ascii_in_form,
    # W4-W9 (V120-V126): source-text quality rules
    # V120 is SOFT (downgraded HARD→SOFT 2026-08-09: --copy corpora legitimately
    # retain ∅ in S-standard; see v120_null_in_S_standard docstring).
    v120_null_in_S_standard,
    v121_parens_slashes_in_W_or_M_FORM,
    v122_parens_slashes_anywhere,
    v123_null_in_WM_std_requires_sister_original_null,
    v124_null_in_M_requires_parent_W_and_S_original,
    v125_null_in_W_requires_child_M_and_S_original,
    v126_equal_sign_in_S_standard,
    # W10 (V127-V139): brainstorm-derived rules
    v127_smart_quotes_in_FORM_hard,
    v128_control_chars_in_FORM_TRANSL,
    v129_asterisk_in_standard_FORM,
    v130_leading_trailing_whitespace_in_FORM,
    v131_zero_width_or_BOM_in_FORM_TRANSL,
    v132_html_entities_in_FORM_TRANSL,
    v133_dash_in_S_standard_FORM,
    v134_angle_brackets_in_S_FORM,
    v135_trailing_punct_mismatch,
    v136_mixed_script_confusables,
    v137_trailing_decimal_footnote_in_S_FORM_TRANSL,
    v138_superscript_digit_footnote,
    v139_bracketed_digit_footnote,
    # V140: converse of V125 (null in S-original requires W and M)
    v140_null_in_S_original_requires_child_W_and_M,
    # V141: W FORMs reconstruct the S FORM (sibling of gloss V068)
    v141_W_reconstructs_S,
    # V142/V143: 2026-08-10 audit-driven rules (POL-016; NTU gloss swaps)
    v142_unmarked_grammaticality,
    v143_transl_language_script_mismatch,
    # V146/V147: PHON variant-group notation (POL-013)
    v146_phon_variant_group_malformed,
    v147_phon_legacy_tilde_variant,
    # V158: '!'/'?' fused to the next word, or a space before it (Safolu, 2026-10-16)
    v158_fused_terminal_punctuation,
    # V159: 2026-10-17 skills-review round 3 (D10): detection only, cleaner untouched
    v159_null_glyph_glued_to_word,
    # V178: each word occurs in its sentence (word-by-word sibling of V141; maintainer 2027-01-02)
    v178_W_occurs_in_S,
]
CROSS_FILE_RULES: list = []
