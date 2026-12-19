"""HARD-severity rules: violations cause the validator to exit nonzero.

Each rule is a function with signature:
    rule(tree: etree._ElementTree, path: Path, index: CorpusIndex | None) -> list[Finding]

Rules that do NOT consult `index` go in RULES; the runner calls them
in pass 1. Rules that DO consult `index` go in CROSS_FILE_RULES; the
runner calls them in pass 2 after the index is built.
"""
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from lxml import etree

from QC.corpus_counts import resolve_language
from QC.validation._corpus_index import CorpusIndex
from QC.validation._dialect_inventory import valid_dialects
from QC.validation._finding import Finding, Severity
from QC.validation._rights import load_rights_vocabulary
from QC.validation._swadesh import registered_ids as registered_swadesh_ids, split_ids as split_swadesh_ids
from QC.validation.rules._form_text import form_text as whole_form_text
from QC.validation.rules.soft import (
    _carries_parsing, _children, _original_base_form, _sentence_words, _tree_language,
    looks_like_an_affix,
)


_XSD_PATH = Path(__file__).resolve().parents[1] / "xml_template.xsd"
with open(_XSD_PATH) as _f:
    _XSD = etree.XMLSchema(etree.parse(_f))


def v000_schema_validation(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """Validate the parsed tree against the canonical XSD.

    Migrated from DTD validation in Phase 4.5. XSD covers all the
    structural rules the DTD did, plus FORM/@kindOf enumeration (V016),
    PHON/@kindOf enumeration (V071), AUDIO/@start and @end numeric
    type (subsumes the v050 numeric branch), and xs:unique id
    uniqueness across S/W/M within a file (V039).
    """
    if _XSD.validate(tree):
        return []
    findings: list[Finding] = []
    for entry in _XSD.error_log:
        findings.append(Finding(
            rule_id="V000",
            severity=Severity.HARD,
            message=f"Schema violation: {entry.message}",
            path=path,
            location=f"line={entry.line}",
        ))
    return findings


def v001_root_must_be_TEXT(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V001: The document root element must be TEXT.

    The DTD does not enforce which element is the root (it validates
    any declared element at the root), so this check is a direct
    inspection of the root tag.
    """
    root = tree.getroot()
    if root.tag == "TEXT":
        return []
    return [Finding(
        rule_id="V001",
        severity=Severity.HARD,
        message=f"root element must be TEXT, got <{root.tag}>",
        path=path,
        location="line=1",
    )]



def v052_audio_single_file_mode_requires_start_end(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """AUDIO start/end attributes: required only when the AUDIO element has
    no @file of its own (single-file mode).

    Per the canonical spec:
      - If <AUDIO> has its own @file attribute, the whole referenced file
        IS the clip — start/end are NOT required.
        If they are given, they say where the clip was cut from the
        source recording (url or TEXT/@audio); see the schema.
      - If <AUDIO> has no @file attribute, the audio is shared across the
        XML (the file is named at TEXT/@audio); start and end pinpoint
        the clip within that file and are required (single-file mode).

    V052: single-file mode requires missing start and missing end to be
    reported explicitly.
    """
    findings: list[Finding] = []
    for audio in tree.iter("AUDIO"):
        start = audio.get("start")
        end = audio.get("end")
        has_file = audio.get("file") is not None
        parent = audio.getparent()
        s_id = parent.get("id") if parent is not None else None
        location = f"S={s_id}" if s_id else "AUDIO"

        if not has_file and (start is None or end is None):
            missing = []
            if start is None:
                missing.append("missing start")
            if end is None:
                missing.append("missing end")
            findings.append(Finding(
                rule_id="V052",
                severity=Severity.HARD,
                message=(
                    f"AUDIO in single-file mode must have start and end attributes "
                    f"({', '.join(missing)}); "
                    f"audio is shared at TEXT level via TEXT/@audio"
                ),
                path=path,
                location=location,
            ))
        # Non-numeric start/end is now rejected by XSD (xs:double), so the
        # float() try/except branch that was here is no longer reachable.
    return findings


def v054_audio_end_after_start(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """Each <AUDIO> element with numeric start/end must have start < end.

    V054: end < start (end before start) is a violation.
    """
    findings: list[Finding] = []
    for audio in tree.iter("AUDIO"):
        start = audio.get("start")
        end = audio.get("end")
        if start is None or end is None:
            continue  # v050/v052 already reports
        try:
            s = float(start)
            e = float(end)
        except ValueError:
            continue  # v050 already reports
        if s >= e:
            parent = audio.getparent()
            s_id = parent.get("id") if parent is not None else None
            location = f"S={s_id}" if s_id else "AUDIO"
            findings.append(Finding(
                rule_id="V054",
                severity=Severity.HARD,
                message=f"AUDIO end < start: start ({start}) >= end ({end}); end before start violation",
                path=path,
                location=location,
            ))
    return findings


def v051_audio_empty_file(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V051: AUDIO/@file, if present, must be non-empty.

    An AUDIO with file="" is neither valid single-file mode (no @file)
    nor valid segmented mode (has @file but the path is empty).
    """
    findings: list[Finding] = []
    for audio in tree.iter("AUDIO"):
        file_val = audio.get("file")
        if file_val is not None and file_val.strip() == "":
            parent = audio.getparent()
            s_id = parent.get("id") if parent is not None else None
            location = f"S={s_id}" if s_id else "AUDIO"
            findings.append(Finding(
                rule_id="V051",
                severity=Severity.HARD,
                message="AUDIO has empty @file attribute (empty audio/@file); "
                        "@file must be a non-empty path",
                path=path,
                location=location,
            ))
    return findings


def v053_orphan_audio(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V053: AUDIO with no @file when TEXT/@audio is also absent is an orphan.

    Without either an AUDIO/@file (segmented mode) or TEXT/@audio
    (single-file mode), the AUDIO element is unmoored — there is no
    audio source to reference.
    """
    root = tree.getroot()
    text_audio = root.get("audio") if root.tag == "TEXT" else None
    if text_audio is not None:
        return []  # single-file mode: TEXT/@audio is the source
    findings: list[Finding] = []
    for audio in tree.iter("AUDIO"):
        if audio.get("file") is None:
            parent = audio.getparent()
            s_id = parent.get("id") if parent is not None else None
            location = f"S={s_id}" if s_id else "AUDIO"
            findings.append(Finding(
                rule_id="V053",
                severity=Severity.HARD,
                message="orphan AUDIO: no @file attribute and TEXT/@audio is not set; "
                        "AUDIO is unmoored with no audio source",
                path=path,
                location=location,
            ))
    return findings


def _load_iso_639_3() -> frozenset[str]:
    """Load valid ISO 639-3 codes from the bundled reference file.

    The reference file is QC/validation/iso-639-3.txt: tab-separated,
    header on line 1, 3-letter code in column 1.
    """
    iso_path = Path(__file__).resolve().parents[1] / "iso-639-3.txt"
    codes: set[str] = set()
    with open(iso_path, encoding="utf-8") as f:
        next(f)  # skip header
        for line in f:
            parts = line.split("\t")
            if parts and parts[0].strip():
                codes.add(parts[0].strip())
    return frozenset(codes)


_ISO_CODES = _load_iso_639_3()
_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

# Explicitly-allowed non-ISO-639-3 language tags. ISO 639-3 has no way to
# distinguish Simplified vs Traditional Chinese script (both collapse to
# "zho"), but in the Glosbe corpus the distinction is load-bearing —
# zh-Hans (IETF BCP 47 Simplified Chinese) is preserved as-is. The
# Traditional-script variant zh-Hant is remediated to "zho" because the
# script is preserved by the rest of the corpus structure.
_ALLOWED_NON_ISO_LANGS: frozenset[str] = frozenset({"zh-Hans"})


def v035_xml_lang_is_iso_639_3(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """Every xml:lang attribute on every element must be a valid ISO 639-3 code,
    or in the explicit allow-list of non-ISO tags FormosanBank accepts.

    Extends the legacy validate_lang_code (which only checked TEXT-level)
    to walk all elements with an xml:lang attribute. Code-switching at the
    S/W/M/TRANSL level is rare but real; when present, the language code
    must still be a valid ISO 639-3 entry from QC/validation/iso-639-3.txt
    (or be in `_ALLOWED_NON_ISO_LANGS`).

    The TEXT-level case is also covered here: a missing xml:lang on TEXT
    raises a finding (xml:lang is required on TEXT, but the DTD-driven
    enforcement may not surface a finding shaped the same way as this rule).
    """
    findings: list[Finding] = []
    root = tree.getroot()
    if root.tag == "TEXT" and root.get(_XML_LANG) is None:
        findings.append(Finding(
            rule_id="V035",
            severity=Severity.HARD,
            message="TEXT element missing xml:lang attribute",
            path=path,
            location="TEXT",
        ))
    for element in tree.iter():
        lang = element.get(_XML_LANG)
        if lang is None:
            continue
        if lang in _ISO_CODES or lang in _ALLOWED_NON_ISO_LANGS:
            continue
        elem_id = element.get("id")
        location = f"{element.tag}={elem_id}" if elem_id else element.tag
        findings.append(Finding(
            rule_id="V035",
            severity=Severity.HARD,
            message=f"{element.tag} xml:lang={lang!r} is not a valid ISO 639-3 code",
            path=path,
            location=location,
        ))
    return findings


def v011_W_must_have_FORM(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V011: every <W> element must have at least one FORM child.

    Previously enforced via the XSD sequence requirement (FORM at the
    start of W's content model). When the XSD was relaxed (2026-05-31)
    to allow FORM/PHON/AUDIO/TRANSL in any order, the FORM requirement
    became expressible only as a Python rule.
    """
    findings: list[Finding] = []
    for w in tree.iter("W"):
        if not any(child.tag == "FORM" for child in w):
            w_id = w.get("id")
            findings.append(Finding(
                rule_id="V011",
                severity=Severity.HARD,
                message=f"W id={w_id!r} has no FORM child; W must have at least one FORM",
                path=path,
                location=f"W={w_id}" if w_id else "W",
            ))
    return findings


def v012_M_must_have_FORM(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V012: every <M> element must have at least one FORM child.

    Same rationale as V011: previously enforced by XSD sequence; now a
    Python rule after the 2026-05-31 XSD relaxation to allow
    sibling-element order flexibility within W/M/S content models.
    """
    findings: list[Finding] = []
    for m in tree.iter("M"):
        if not any(child.tag == "FORM" for child in m):
            m_id = m.get("id")
            findings.append(Finding(
                rule_id="V012",
                severity=Severity.HARD,
                message=f"M id={m_id!r} has no FORM child; M must have at least one FORM",
                path=path,
                location=f"M={m_id}" if m_id else "M",
            ))
    return findings


def v017_form_must_have_content(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V017: every <FORM> element must have non-empty text content.

    The DTD allows mixed content on FORM, so this constraint cannot be
    expressed in pure XSD/DTD — it requires a Python rule.

    Carve-out: FORM containing one or more <UNCLEAR/> children is not
    empty in the V017 sense — it positively asserts "we tried to
    transcribe and the audio is unintelligible." This is distinct from
    the no-attempt case (V010 SOFT, S with no FORM at all). See the
    UNCLEAR comment in xml_template.xsd. Added 2026-06-08.
    """
    findings: list[Finding] = []
    for form in tree.iter("FORM"):
        text = form.text or ""
        if text.strip():
            continue
        if form.find("UNCLEAR") is not None:
            continue
        parent = form.getparent()
        # Untranscribed-audio carve-out: exempt an empty S-level FORM only
        # when the WHOLE FILE is a shell — every <S> is an audio-backed
        # sentence with empty FORM/PHON (a deliberate pointer to
        # not-yet-transcribed audio). A blank tier in a file that has any
        # real transcription is still a HARD error.
        if (
            parent is not None
            and _is_untranscribed_audio_sentence(parent)
            and _is_untranscribed_audio_shell_file(tree)
        ):
            continue
        parent_id = parent.get("id") if parent is not None else None
        parent_tag = parent.tag if parent is not None else "FORM"
        kind = form.get("kindOf") or "(no kindOf)"
        findings.append(Finding(
            rule_id="V017",
            severity=Severity.HARD,
            message=f"empty FORM (kindOf={kind!r}) — form is empty",
            path=path,
            location=f"{parent_tag}={parent_id}" if parent_id else parent_tag,
        ))
    return findings


# ---------------------------------------------------------------------------
# Category 1: FORM tier (V013, V015)
# ---------------------------------------------------------------------------

def v013_S_must_have_original_FORM(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V013: every S that HAS at least one FORM must have one with kindOf='original'.

    DTD/XSD content models cannot express attribute-conditional cardinality,
    so this is a Python check.

    S elements with NO FORM children at all are skipped here — that case
    is the SOFT V010 rule's territory (diarized audio not yet transcribed).
    V013 only fires when there IS a FORM child but none is kindOf='original'.
    """
    findings: list[Finding] = []
    for s in tree.iter("S"):
        forms = [child for child in s if child.tag == "FORM"]
        if not forms:
            # No FORMs at all — V010 (SOFT) handles this case.
            continue
        has_original = any(f.get("kindOf") == "original" for f in forms)
        if not has_original:
            s_id = s.get("id")
            findings.append(Finding(
                rule_id="V013",
                severity=Severity.HARD,
                message=f"S id={s_id!r} has no original FORM (missing original tier); "
                        "each S must have a kindOf='original' FORM",
                path=path,
                location=f"S={s_id}" if s_id else "S",
            ))
    return findings


def v015_S_at_most_one_original_FORM(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V015: each S must have at most one direct-child *base* FORM kindOf='original'.

    Duplicate kindOf on sibling FORMs under the same S is forbidden — but
    since POL-028's 2026-09-09 revision a tier may legitimately carry variant
    readings alongside its base, all sharing that tier's ``kindOf`` and
    discriminated by ``ver="alt"``. So the count is of FORMs *without* ``ver``,
    exactly as V085 lets several same-language TRANSLs coexist when all but
    one carry ``ver``. That there is exactly one base per tier is V149's job;
    this rule is the "no two bases" half of it for the original tier.
    """
    findings: list[Finding] = []
    for s in tree.iter("S"):
        originals = [
            child for child in s
            if child.tag == "FORM"
            and child.get("kindOf") == "original"
            and child.get("ver") is None
        ]
        if len(originals) > 1:
            s_id = s.get("id")
            findings.append(Finding(
                rule_id="V015",
                severity=Severity.HARD,
                message=f"S id={s_id!r} has {len(originals)} FORM kindOf='original' "
                        "elements; duplicate kindOf is forbidden",
                path=path,
                location=f"S={s_id}" if s_id else "S",
            ))
    return findings


# ---------------------------------------------------------------------------
# Category 2: TRANSL rules (V022, V023, V026)
# V021 was removed 2026-05-31 — TRANSL does not need to have kindOf at all;
# the original framing ("lone M-TRANSL must be kindOf=original") was an
# overspecification that did not reflect how the corpora are actually
# authored (per user direction; corpus-cleanup tasks captured in
# .claude/plans/2026-05-31-corpus-cleanup-tasks.md).
# ---------------------------------------------------------------------------

_XML_LANG_ATTR = "{http://www.w3.org/XML/1998/namespace}lang"


def v022_M_originals_distinct_lang(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V022: on an M element, multiple TRANSL kindOf='original' must have distinct xml:lang.

    Duplicate xml:lang among original-tier TRANSLs on the same M is
    ambiguous (which one is canonical?).
    """
    findings: list[Finding] = []
    for m in tree.iter("M"):
        originals = [
            child for child in m
            if child.tag == "TRANSL" and child.get("kindOf") == "original"
        ]
        seen: dict[str, int] = {}
        for t in originals:
            lang = t.get(_XML_LANG_ATTR) or ""
            seen[lang] = seen.get(lang, 0) + 1
        for lang, count in seen.items():
            if count > 1:
                m_id = m.get("id")
                findings.append(Finding(
                    rule_id="V022",
                    severity=Severity.HARD,
                    message=f"M id={m_id!r} has {count} TRANSL kindOf='original' with "
                            f"duplicate xml:lang={lang!r}; same xml:lang among originals "
                            "is forbidden",
                    path=path,
                    location=f"M={m_id}" if m_id else "M",
                ))
    return findings


def v023_transl_must_have_xml_lang(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V023: every TRANSL element must have an xml:lang attribute.

    XSD enforces this via #REQUIRED/use='required', so this Python rule
    is redundant with V000's XSD finding. It exists to ensure a finding
    with rule-specific markers (v023, 'TRANSL has no xml:lang') is
    emitted even when the XSD message wording differs.
    """
    findings: list[Finding] = []
    for transl in tree.iter("TRANSL"):
        if transl.get(_XML_LANG_ATTR) is None:
            parent = transl.getparent()
            p_id = parent.get("id") if parent is not None else None
            p_tag = parent.tag if parent is not None else "?"
            findings.append(Finding(
                rule_id="V023",
                severity=Severity.HARD,
                message="TRANSL has no xml:lang attribute; "
                        "xml:lang is required on every TRANSL",
                path=path,
                location=f"{p_tag}={p_id}" if p_id else p_tag,
            ))
    return findings


def v026_M_transl_kindof_enum(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V026: TRANSL/@kindOf at M level must be 'original' or 'standard' when set.

    Free-form values (e.g., 'DeepL', 'freeform') are not valid anywhere as
    of 2026-09-08 (TRANSL_kindOf_Type); S-level TRANSL/@kindOf is forbidden
    outright (V151). M-level TRANSL kindOf is strictly enumerated, as it
    always was.

    Partly redundant since 2026-09-08: the XSD's TRANSL_kindOf_Type now
    restricts this value at every level, so a bad value fails V000 first.
    Kept because a named rule reports the offending element far more
    legibly than an XSD error, and because V026 is M-scoped by design
    while the schema type is shared by S, W and M.
    """
    _ALLOWED = {"original", "standard"}
    findings: list[Finding] = []
    for m in tree.iter("M"):
        for transl in m:
            if transl.tag != "TRANSL":
                continue
            kind = transl.get("kindOf")
            if kind is not None and kind not in _ALLOWED:
                m_id = m.get("id")
                findings.append(Finding(
                    rule_id="V026",
                    severity=Severity.HARD,
                    message=f"M id={m_id!r}: M-level TRANSL kindOf={kind!r} is not "
                            "allowed; transl kindof on M must be 'original' or 'standard'",
                    path=path,
                    location=f"M={m_id}" if m_id else "M",
                ))
    return findings


# ---------------------------------------------------------------------------
# Category 3: TEXT attribute rules (V036, V039)
# ---------------------------------------------------------------------------

def v036_text_dialect_valid(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V036: TEXT/@dialect is required and must be valid for the language.

    Convention (see QC/validation/_dialect_inventory.py for the full table):
      - Every TEXT MUST have a `dialect` attribute. Use "unknown" when the
        dialect cannot be identified — that distinguishes "we don't know"
        from "we forgot to record it".
      - For multi-dialect languages, the value must be one of the Official
        dialects in dialects.csv, or "unknown".
      - For single-dialect languages, the value is the language name itself
        (e.g., xml:lang="tsu" -> dialect="Tsou"), or "unknown".
      - xml:lang="trv" accepts Truku + Seediq's three Official dialects
        + "unknown" (the one ISO code that lumps two FormosanBank languages
        together).
    """
    root = tree.getroot()
    if root.tag != "TEXT":
        return []
    lang_code = root.get(_XML_LANG_ATTR) or root.get("xml:lang") or ""
    dialect = root.get("dialect")

    if not dialect:
        return [Finding(
            rule_id="V036",
            severity=Severity.HARD,
            message=(
                "TEXT/@dialect is required; use 'unknown' if the dialect "
                "is not known. See dialects.csv for valid values."
            ),
            path=path,
            location="TEXT",
        )]

    allowed = valid_dialects(lang_code)
    if allowed is None:
        # Unknown xml:lang — V035 handles that finding; don't double-report.
        return []
    if dialect not in allowed:
        return [Finding(
            rule_id="V036",
            severity=Severity.HARD,
            message=(
                f"TEXT dialect={dialect!r} is not valid for xml:lang={lang_code!r}; "
                f"expected one of {sorted(allowed)}"
            ),
            path=path,
            location="TEXT",
        )]
    return []


def v039_id_unique_within_file(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V039: id values must be unique across S, W, M within a single file.

    XSD enforces this via xs:unique, but the Python rule emits a finding
    with rule-specific markers ('duplicate id', 'id collision') so that
    the corresponding test can match on rule ID rather than relying on
    V000's XSD message wording.
    """
    seen: dict[str, list[str]] = {}
    for elem in tree.iter("S", "W", "M"):
        elem_id = elem.get("id")
        if elem_id:
            seen.setdefault(elem_id, []).append(elem.tag)
    findings: list[Finding] = []
    for elem_id, tags in seen.items():
        if len(tags) > 1:
            tag_str = " and ".join(f"<{t}>" for t in tags)
            findings.append(Finding(
                rule_id="V039",
                severity=Severity.HARD,
                message=f"duplicate id {elem_id!r} appears as both {tag_str}; "
                        "id collision within file",
                path=path,
                location=f"id={elem_id}",
            ))
    return findings


# ---------------------------------------------------------------------------
# Category 5: W/M segmentation
# (V062 moved to rules/gloss.py during B9.3 — conceptually a gloss rule.)
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Category 6: PHON rules (V070, V071, V072, V073)
# ---------------------------------------------------------------------------

_PHON_ALLOWED_PARENTS = {"S", "W", "M"}
_PHON_KINDOF_ALLOWED = {"original", "standard"}


def _audio_clip_key(audio: etree._Element, root: etree._Element) -> tuple:
    """What a sentence's AUDIO points at: (url or file or TEXT/@audio, start, end)."""
    return (
        audio.get("url") or audio.get("file") or root.get("audio") or "",
        audio.get("start"),
        audio.get("end"),
    )


def _original_form_text(s: etree._Element) -> str:
    for form in s.findall("FORM"):
        if form.get("kindOf") == "original" and form.get("ver") is None:
            return " ".join(whole_form_text(form).split())
    return ""


def v162_shared_clip_under_different_sentences(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """Two S in one file whose AUDIO names the same clip (same url/file, start and
    end) must carry the same original FORM; one clip cannot be two sentences.

    V162 (2026-10-17, skills review D5): the ILRDF v2 port attached 13 clips to
    26 different readings. A clip that genuinely covers several sentences is
    attached to none of them and kept as untranscribed audio (maintainer,
    2026-10-16: "We don't have a mechanism for multiple audio files for one S
    block, and i don't want one").
    """
    findings: list[Finding] = []
    root = tree.getroot()
    first_seen: dict[tuple, tuple[str, str]] = {}
    for s in tree.iter("S"):
        audio = s.find("AUDIO")
        if audio is None:
            continue
        key = _audio_clip_key(audio, root)
        if key == ("", None, None):
            continue  # orphan: V053's business
        text = _original_form_text(s)
        s_id = s.get("id") or ""
        if key not in first_seen:
            first_seen[key] = (s_id, text)
            continue
        other_id, other_text = first_seen[key]
        if other_text == text:
            continue  # a genuine duplicate sentence; V-dedup territory, not audio
        clip = key[0] + (f" [{key[1]}-{key[2]}]" if key[1] is not None else "")
        findings.append(Finding(
            rule_id="V162",
            severity=Severity.HARD,
            message=(f"V162 HARD shared_clip_under_different_sentences: AUDIO {clip} is "
                     f"attached to S={other_id} ({other_text[:40]!r}) and to S={s_id} "
                     f"({text[:40]!r}); one clip, two sentences"),
            path=path,
            location=f"S={s_id}" if s_id else "S",
        ))
    return findings


def v070_phon_placement(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V070: PHON is only permitted as a child of S, W, or M.

    XSD already rejects PHON under TEXT (it's not in TEXT's content
    model), so this Python rule is partly redundant with V000. It exists
    to emit a finding with the marker 'PHON placement' / 'PHON must be
    a child of S, W, or M' so the V070 test can match on rule-specific
    text.
    """
    findings: list[Finding] = []
    for phon in tree.iter("PHON"):
        parent = phon.getparent()
        parent_tag = parent.tag if parent is not None else None
        if parent_tag not in _PHON_ALLOWED_PARENTS:
            findings.append(Finding(
                rule_id="V070",
                severity=Severity.HARD,
                message=f"PHON placement error: PHON must be a child of S, W, or M "
                        f"(found under <{parent_tag}>)",
                path=path,
                location=parent_tag or "PHON",
            ))
    return findings


def v071_phon_kindof_enum(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V071: PHON/@kindOf must be 'original' or 'standard' when set.

    XSD enforces this via an enum, making this rule redundant with V000.
    The Python rule exists to emit a finding with 'PHON kindOf' /
    'PHON/@kindOf' markers for the V071 test.
    """
    findings: list[Finding] = []
    for phon in tree.iter("PHON"):
        kind = phon.get("kindOf")
        if kind is not None and kind not in _PHON_KINDOF_ALLOWED:
            parent = phon.getparent()
            p_id = parent.get("id") if parent is not None else None
            p_tag = parent.tag if parent is not None else "?"
            findings.append(Finding(
                rule_id="V071",
                severity=Severity.HARD,
                message=f"PHON kindOf={kind!r} is not valid; "
                        "PHON/@kindOf must be 'original' or 'standard'",
                path=path,
                location=f"{p_tag}={p_id}" if p_id else p_tag,
            ))
    return findings


def v072_duplicate_phon_kindof(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V072: at most one PHON per kindOf value per parent element (S, W, M).

    Duplicate PHON kindOf siblings under the same parent are ambiguous.
    """
    findings: list[Finding] = []
    for parent in tree.iter("S", "W", "M"):
        counts: dict[str, int] = {}
        for child in parent:
            if child.tag == "PHON":
                kind = child.get("kindOf") or ""
                counts[kind] = counts.get(kind, 0) + 1
        for kind, count in counts.items():
            if count > 1:
                p_id = parent.get("id")
                findings.append(Finding(
                    rule_id="V072",
                    severity=Severity.HARD,
                    message=f"{parent.tag} id={p_id!r} has {count} PHON elements with "
                            f"kindOf={kind!r}; duplicate PHON kindOf is forbidden",
                    path=path,
                    location=f"{parent.tag}={p_id}" if p_id else parent.tag,
                ))
    return findings


# Null symbol used in W/M-tier FORM to mark elided morphemes. Canonical
# source is QC.validation.rules.text.NULL_SYMBOL; duplicated here as a
# literal to avoid a hard.py -> text.py dependency.
_NULL_SYMBOL_CHAR = "∅"


def v073_phon_non_empty(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V073: PHON must have non-empty text content.

    A PHON with empty or whitespace-only text is a data error — UNLESS
    the PHON's parent (W or M) has a direct-child FORM whose stripped
    text equals '∅'. A null morpheme has no phonological content by
    definition, so the original and standard PHON for a null
    parent are legitimately empty. Joshua flagged this on 2026-06-01.
    """
    findings: list[Finding] = []
    for phon in tree.iter("PHON"):
        text = phon.text or ""
        if text.strip():
            continue
        # Carve-out: PHON containing <UNCLEAR/> is not empty in the V073
        # sense — it positively asserts "audio is unintelligible." Same
        # logic as the V017 carve-out for FORM; added 2026-06-08.
        if phon.find("UNCLEAR") is not None:
            continue
        parent = phon.getparent()
        if parent is not None and _parent_form_is_null(parent):
            continue
        # Carve-out: empty PHON is also legitimate when its sibling FORM
        # contains <UNCLEAR/> — when the transcription itself is
        # unintelligible, there's no phonology to record. This matches
        # the published pattern in WilangYutasVideos where each <S> with
        # an UNCLEAR FORM has empty PHON siblings (no UNCLEAR child on
        # PHON itself). Added 2026-06-08.
        if parent is not None and _parent_form_is_unclear(parent):
            continue
        # Untranscribed-audio carve-out: exempt an empty PHON only when the
        # WHOLE FILE is a shell — every <S> is an audio-backed sentence with
        # empty FORM/PHON. A blank tier in a file with any real
        # transcription is still a HARD error.
        if (
            parent is not None
            and _is_untranscribed_audio_sentence(parent)
            and _is_untranscribed_audio_shell_file(tree)
        ):
            continue
        p_id = parent.get("id") if parent is not None else None
        p_tag = parent.tag if parent is not None else "?"
        findings.append(Finding(
            rule_id="V073",
            severity=Severity.HARD,
            message="PHON is empty; PHON must have non-empty text content",
            path=path,
            location=f"{p_tag}={p_id}" if p_id else p_tag,
        ))
    return findings


def _parent_form_is_null(parent: etree._Element) -> bool:
    """True if `parent` has any direct-child FORM whose text == '∅' (after strip).

    Used by V073 to exempt PHONs whose parent W/M is a null morpheme.
    Either tier counts; per V123, a `∅` in one FORM must also be in the
    sister, so checking 'any FORM' is equivalent to 'either FORM' in
    well-formed corpora.
    """
    for child in parent:
        if child.tag == "FORM" and whole_form_text(child).strip() == _NULL_SYMBOL_CHAR:
            return True
    return False


def _parent_form_is_unclear(parent: etree._Element) -> bool:
    """True if `parent` has any direct-child FORM that contains an <UNCLEAR/>.

    Used by V073 to exempt empty PHONs whose sibling FORM positively
    asserts that the audio is unintelligible. Added 2026-06-08 to
    accommodate the published WilangYutasVideos pattern where an
    UNCLEAR FORM sits next to empty PHON siblings.
    """
    for child in parent:
        if child.tag == "FORM" and child.find("UNCLEAR") is not None:
            return True
    return False


def _is_untranscribed_audio_sentence(
    parent: etree._Element,
) -> bool:
    """True for an audio-backed S with no transcribed FORM/PHON content."""
    if parent.tag != "S" or parent.find("AUDIO") is None:
        return False
    transcription_tiers = [
        child
        for child in parent
        if child.tag in {"FORM", "PHON"}
    ]
    return bool(transcription_tiers) and all(
        not "".join(tier.itertext()).strip()
        and tier.find("UNCLEAR") is None
        for tier in transcription_tiers
    )


def _is_untranscribed_audio_shell_file(tree: etree._ElementTree) -> bool:
    """True if the file is a deliberate untranscribed-audio shell.

    A shell has at least one <S> and EVERY <S> is an untranscribed audio
    sentence (an <AUDIO> child with all FORM/PHON tiers empty). Such files
    are pointers to not-yet-transcribed audio, so their empty tiers are
    expected. A file with any transcribed <S> is not a shell, so a blank
    tier there stays a HARD V017/V073 finding (which catches accidental
    blanks). No per-corpus configuration is needed — the file shape decides.
    """
    sentences = list(tree.iter("S"))
    return bool(sentences) and all(
        _is_untranscribed_audio_sentence(s) for s in sentences
    )


# Allowed values for TRANSL/@ver. Per user direction (2026-06-01 follow-up to
# the Bril Amis Basecamp card, Mar 3, 2026): when multiple translations share
# the same xml:lang on the same parent, at least one carries a discriminating
# `ver` attribute. The only well-known value so far is "alt"; extend this set
# as new ver semantics are agreed on.
_ALLOWED_VER_VALUES = {"alt"}


def v084_transl_ver_value_in_allowlist(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V084: when TRANSL/@ver is set, its value must be in the project allowlist.

    Source: 2026-06-01 follow-up to the Bril Amis Basecamp card (Mar 3, 2026)
    establishing the `ver="alt"` convention. The allowlist is `{"alt"}` for
    now; expand `_ALLOWED_VER_VALUES` as new values are agreed on.
    """
    findings: list[Finding] = []
    for transl in tree.iter("TRANSL"):
        ver = transl.get("ver")
        if ver is None or ver in _ALLOWED_VER_VALUES:
            continue
        parent = transl.getparent()
        p_id = parent.get("id") if parent is not None else None
        p_tag = parent.tag if parent is not None else "?"
        findings.append(Finding(
            rule_id="V084",
            severity=Severity.HARD,
            message=(
                f"TRANSL has ver={ver!r}; not in the allowed set "
                f"{sorted(_ALLOWED_VER_VALUES)!r}"
            ),
            path=path,
            location=f"{p_tag}={p_id}" if p_id else p_tag,
        ))
    return findings


def v085_multi_same_lang_transl_requires_ver(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V085: when a parent has multiple TRANSL children sharing the same
    xml:lang *and* the same `kindOf`, at least one must carry a `ver`
    attribute to discriminate them.

    Per the Bril Amis Basecamp card (Mar 3, 2026): "If there are multiple
    translations in the same language, mark one with a `ver=\"alt\"` attribute."
    The convention is one canonical TRANSL (bare) plus one or more alternatives
    marked with `ver`. Two bare same-language TRANSLs on the same parent are
    ambiguous about which one is canonical and which is the alternative.

    `kindOf` joins the grouping key (2026-09-11) because it is an independent
    axis, not a competing spelling of `ver` (POL-025). At W/M level a gloss
    carries `kindOf="original"` for the source's own gloss and
    `kindOf="standard"` for a standardized one, and POL-036 requires the
    standardized gloss to be recorded *alongside* the original rather than
    replacing it. Grouping on xml:lang alone made that pair indistinguishable
    from two competing readings, so the only way to publish POL-036's
    prescribed shape was to add a `ver="alt"` that asserts "alternative
    reading" about something that is not one. A gloss pair already
    discriminated by `kindOf` needs no `ver`; two TRANSLs sharing *both*
    attributes are still ambiguous and still flag.
    """
    findings: list[Finding] = []
    for parent in tree.iter():
        # Group this parent's direct TRANSL children by (xml:lang, kindOf).
        by_key: dict[tuple[str, str], list] = {}
        for child in parent:
            if child.tag != "TRANSL":
                continue
            lang = child.get(_XML_LANG_ATTR) or ""
            kind_of = child.get("kindOf") or ""
            by_key.setdefault((lang, kind_of), []).append(child)
        for (lang, kind_of), group in by_key.items():
            if len(group) < 2:
                continue
            if any(t.get("ver") for t in group):
                continue
            p_id = parent.get("id")
            p_tag = parent.tag
            shared = f"xml:lang={lang!r}"
            if kind_of:
                shared += f" and kindOf={kind_of!r}"
            findings.append(Finding(
                rule_id="V085",
                severity=Severity.HARD,
                message=(
                    f"{p_tag} id={p_id!r} has {len(group)} TRANSL children with "
                    f"{shared}; at least one must carry a ver attribute "
                    "to discriminate them"
                ),
                path=path,
                location=f"{p_tag}={p_id}" if p_id else p_tag,
            ))
    return findings


def v149_alternate_FORM_requires_base_sibling(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V149: a variant FORM must have exactly one base FORM in its own tier.

    Per POL-028 a variant is a spelling variant *of something*, and since
    2026-09-09 it says which tier it varies from: `kindOf` names the tier
    and `ver="alt"` marks the variant, so `kindOf="original" ver="alt"`
    varies from the tier's one FORM without `ver`. A tier may carry several
    variants; it may not carry several bases, because then no variant knows
    what it varies from.

    The deprecated pre-2026-09-09 spelling, `kindOf="alternate"`, carries no
    tier at all. It is still checked the old way — it needs some
    non-alternate sibling — until the published FORMs using it are migrated
    (V157 counts them).
    """
    findings: list[Finding] = []
    for parent in tree.iter("S", "W", "M"):
        forms = [child for child in parent if child.tag == "FORM"]
        if not forms:
            continue
        p_id = parent.get("id")
        location = f"{parent.tag}={p_id}" if p_id else parent.tag

        # Current spelling: ver="alt" on a tier value.
        tiers: dict[str, list[etree._Element]] = {}
        for form in forms:
            kind = form.get("kindOf")
            if kind == "alternate":
                continue                      # legacy, handled below
            tiers.setdefault(kind, []).append(form)
        for kind, group in sorted(tiers.items()):
            variants = [f for f in group if f.get("ver") is not None]
            bases = [f for f in group if f.get("ver") is None]
            if not variants:
                continue
            if len(bases) == 1:
                continue
            findings.append(Finding(
                rule_id="V149",
                severity=Severity.HARD,
                message=(
                    f"{parent.tag} id={p_id!r}: kindOf={kind!r} has "
                    f"{len(variants)} variant FORM(s) with @ver but "
                    f"{len(bases)} base FORM(s) without it; a tier carrying "
                    "variants must carry exactly one base for them to vary "
                    "from (POL-028)"
                ),
                path=path,
                location=location,
            ))

        # Deprecated spelling: kindOf="alternate", which names no tier.
        alternates = [f for f in forms if f.get("kindOf") == "alternate"]
        if alternates and all(f.get("kindOf") == "alternate" for f in forms):
            findings.append(Finding(
                rule_id="V149",
                severity=Severity.HARD,
                message=(
                    f"{parent.tag} id={p_id!r} has {len(alternates)} "
                    "FORM[@kindOf='alternate'] but no non-alternate FORM to "
                    "vary from (POL-028)"
                ),
                path=path,
                location=location,
            ))
    return findings


def v156_form_ver_value_in_allowlist(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V156: when FORM/@ver is set, its value must be in the project allowlist.

    The FORM counterpart of V084, sharing `_ALLOWED_VER_VALUES` so the two
    elements cannot drift apart on what a version marker may say. POL-028
    adopted TRANSL's `ver="alt"` shape for FORM on 2026-09-09; the allowlist
    is the same one place to update.
    """
    findings: list[Finding] = []
    for form in tree.iter("FORM"):
        ver = form.get("ver")
        if ver is None or ver in _ALLOWED_VER_VALUES:
            continue
        parent = form.getparent()
        p_id = parent.get("id") if parent is not None else None
        p_tag = parent.tag if parent is not None else "?"
        findings.append(Finding(
            rule_id="V156",
            severity=Severity.HARD,
            message=(
                f"FORM has ver={ver!r}; not in the allowed set "
                f"{sorted(_ALLOWED_VER_VALUES)!r}"
            ),
            path=path,
            location=f"{p_tag}={p_id}" if p_id else p_tag,
        ))
    return findings


def v081_text_id_unique_across_published_corpora(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V081: a TEXT/@id in the corpus-under-test must not collide with
    any TEXT/@id in published Corpora/. Cross-file rule; consults the
    CorpusIndex's published_ids.
    """
    if index is None:
        return []
    root = tree.getroot()
    if root.tag != "TEXT":
        return []
    text_id = root.get("id")
    if text_id is None:
        return []
    collisions = index.published_ids.get(text_id, [])
    collisions = [p for p in collisions if p.resolve() != path.resolve()]
    if not collisions:
        return []
    return [Finding(
        rule_id="V081",
        severity=Severity.HARD,
        message=(
            f"TEXT/@id={text_id!r} collides with id in published corpora: "
            f"{', '.join(str(p) for p in collisions)}"
            f" (cross-corpus id collision)"
        ),
        path=path,
        location=f"TEXT[@id={text_id!r}]",
    )]



def v145_degenerate_all_single_M_tier(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V145 HARD (POL-023, POL-057): M level present but the file carries no parsing.

    HARD since 2026-10-17. Maintainer: "V145 can be retained. That's a HARD
    validator, please. Formosan languages are not monomorphemic, so if there
    is an M tier but no split words anywhere, that's weird."

    Ruling 2026-08-10: corpora without morpheme segmentation should have
    no M level at all — an M tier where every M-bearing W has exactly
    one M identical in role to its W adds no information (historically:
    ~100 spurious M shells shipped in YeddaPalemeqBlog).

    Deliberately kept **file-scoped** when V144 went per-sentence
    (2026-08-12). "Every M mirrors its W" is only evidence of a fake
    tier in bulk: a single sentence whose handful of words really are
    monomorphemic is indistinguishable from a mirror tier, and POL-023
    explicitly blesses single-M Ws as "analyzed as monomorphemic". A
    whole file with no multi-morphemic word anywhere is the reliable
    signal; one sentence is not.
    """
    sentences = _sentence_words(tree)
    if not sentences or any(_carries_parsing(ws) for ws in sentences):
        return []
    singles = sum(1 for ws in sentences for w in ws if _children(w, "M"))
    if singles == 0:
        return []
    return [Finding(
        rule_id="V145",
        severity=Severity.HARD,
        message=(
            f"V145 HARD: M level present but no sentence in the file "
            f"carries any morphological parsing ({singles} mirror single-M "
            f"Ws) — an M tier needs some segmented word (POL-023, POL-057)"
        ),
        path=path,
        count=singles,
        language=_tree_language(tree, path, index),
        character="",
    )]


# V172: how much segmentation markup in the original tier means "this file is segmented".
# Measured on main 8bf8ab5bf, original S FORMs of sentences with no M, words = whitespace chunks
# with a letter, a word "marked" when it has `-` or `=` between letters or an infix in `<...>`:
# files of corpora that are not segmented (ePark, Presidential_Apologies, Wikipedias; 6,689 files
# with 100+ words) reach at most 23.5% (ePark Wanshan Rukai, whose spelling writes clitics with a
# hyphen; the highest Wikipedia file, syllable-hyphenated loan names, is 21.7%), while most files of
# segmented corpora with no M tier run 25-76% (Ferrell, Siraya_Gospels, Sato-Pazeh-Songs).
# The margin is small: two Siraya chapters (24.3%, 24.7%) and the MontgomeryTexts files (13-18%)
# are under the line.
# Files under 100 words are not judged: one hyphenated name is 1 word in 3.
V172_MIN_WORDS = 100
V172_MIN_SHARE = 0.25
_V172_LETTER = r"[^\W\d_]"
_V172_MARKED = re.compile(
    rf"{_V172_LETTER}[-=]{_V172_LETTER}|{_V172_LETTER}=|={_V172_LETTER}|<{_V172_LETTER}+>")


def v172_segmented_original_needs_M_tier(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V172 HARD: frequent segmentation in the original tier with no M tier.

    Maintainer (2026-12-12): "add a validator for that for the CI (frequent
    segmentation in the original tier should lead to Ms). Why frequent? Because
    obviously we don't mean just the occasional hyphenation!"

    Counted over the sentences that have no M (a sentence with Ms already has
    its segmentation in the M tier): the share of words of their original
    base FORM that carry a morpheme boundary (`-` or `=` between letters, an
    infix in `<...>`). The file is flagged when it has at least
    V172_MIN_WORDS such words and the share is at least V172_MIN_SHARE; the
    measurements behind the two numbers are above their definitions.
    File-scoped, like V145 and V148: one hyphenated word is not segmentation,
    a file full of them is. HARD is the severity the maintainer's "for the CI"
    was read as.
    """
    words = marked = 0
    examples: list[str] = []
    for s in tree.iter("S"):
        if s.find(".//M") is not None:
            continue
        text = _original_base_form(s)
        for tok in text.split():
            if not re.search(_V172_LETTER, tok):
                continue
            words += 1
            if _V172_MARKED.search(tok):
                marked += 1
                if len(examples) < 3:
                    examples.append(tok)
    if words < V172_MIN_WORDS or marked / words < V172_MIN_SHARE:
        return []
    return [Finding(
        rule_id="V172",
        severity=Severity.HARD,
        message=(
            f"V172 HARD: {marked} of {words} words ({100 * marked / words:.0f}%) in the "
            f"original FORMs of sentences with no M tier carry morpheme boundaries "
            f"(e.g. {', '.join(examples)}); a file segmented this often needs an M tier"
        ),
        path=path,
        count=marked,
        language=_tree_language(tree, path, index),
        character="",
    )]


def v160_copyright_present(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """TEXT/@copyright must be present and non-empty (POL-042)."""
    root = tree.getroot()
    if (root.get("copyright") or "").strip():
        return []
    return [Finding(
        rule_id="V160",
        severity=Severity.HARD,
        message=(
            "TEXT/@copyright is missing or empty; every published TEXT "
            "declares a licence (POL-042)"
        ),
        path=path,
        location=f"TEXT[@id={root.get('id')!r}]",
    )]


def v161_copyright_in_vocabulary(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """TEXT/@copyright must equal a rights_vocabulary.csv value exactly."""
    root = tree.getroot()
    value = (root.get("copyright") or "").strip()
    if not value:
        return []  # V160 owns the empty case
    vocabulary = load_rights_vocabulary()
    if value in vocabulary:
        return []
    return [Finding(
        rule_id="V161",
        severity=Severity.HARD,
        message=(
            f"TEXT/@copyright {value!r} is not a rights_vocabulary.csv value; "
            f"allowed: {', '.join(sorted(vocabulary))} (POL-042)"
        ),
        path=path,
        location=f"TEXT[@id={root.get('id')!r}]",
    )]


def v165_root_attributes_need_a_dictionary_file(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """S/@original_root, S/@standard_root, S/@root_id and S/@bound belong to dictionary="yes" files, and standard_root and root_id need original_root (POL-065)."""
    root = tree.getroot()
    is_dictionary = root.get("dictionary") == "yes"
    findings: list[Finding] = []
    for s in root.iter("S"):
        has_original = s.get("original_root") is not None
        has_standard = s.get("standard_root") is not None
        has_id = s.get("root_id") is not None
        has_bound = s.get("bound") is not None
        if not (has_original or has_standard or has_id or has_bound):
            continue
        if not is_dictionary and (has_original or has_standard or has_id):
            problem = 'a root attribute on an S whose TEXT is not dictionary="yes"'
        elif not is_dictionary:
            problem = 'bound on an S whose TEXT is not dictionary="yes"'
        elif has_standard and not has_original:
            problem = "standard_root without original_root (the standard root is derived from the original)"
        elif has_id and not has_original:
            problem = "root_id without original_root"
        else:
            continue
        findings.append(Finding(
            rule_id="V165",
            severity=Severity.HARD,
            message=f"{problem} (POL-065)",
            path=path,
            location=f"S[@id={s.get('id')!r}]",
        ))
    return findings


def _base_original_form(elem: etree._Element) -> str:
    """Text of the element's original FORM that is not a ver variant ("" if none)."""
    for form in elem.findall("FORM"):
        if form.get("kindOf") == "original" and form.get("ver") is None:
            return unicodedata.normalize("NFC", "".join(form.itertext())).strip()
    return ""


@lru_cache(maxsize=8)
def _corpus_entry_forms(xml_root: str) -> dict[str, frozenset[str]]:
    """S id -> its original FORMs (base and variants), over every dictionary file of one corpus.

    V167 needs the other files of the corpus: a dictionary published as one file
    per dialect files a word of one dialect under a root that is in another
    file. Only dictionary="yes" files count: a record in a file of example
    sentences or phrases is not an entry and is never a root. The corpus is the
    nearest ancestor folder named ``XML`` (POL-059), or the file's own folder
    when there is none.
    """
    forms: dict[str, frozenset[str]] = {}
    for xml_path in sorted(Path(xml_root).rglob("*.xml")):
        try:
            other = etree.parse(str(xml_path))
        except (etree.XMLSyntaxError, OSError):
            continue
        if other.getroot().get("dictionary") != "yes":
            continue
        for s in other.getroot().iter("S"):
            sid = s.get("id")
            if sid:
                forms[sid] = frozenset(
                    unicodedata.normalize("NFC", "".join(f.itertext())).strip()
                    for f in s.findall("FORM") if f.get("kindOf") == "original")
    return forms


def _corpus_xml_root(path: Path) -> Path:
    resolved = path.resolve()
    for parent in resolved.parents:
        if parent.name == "XML":
            return parent
    return resolved.parent


_SEGMENTATION_MARKS = re.compile(r"[-<>]")


def _without_segmentation_marks(form: str) -> str:
    """The form with its segmentation markup (-X, X-, -X-, <X>) removed.

    Capitals are kept: a capitalised headword and its lower-case homograph are
    different entries with different roots.
    """
    return _SEGMENTATION_MARKS.sub("", form)


#: Per-corpus validator settings, in the corpus's CodeAndDocs/ beside XML/.
QC_SETTINGS_FILENAME = "qc_settings.json"
#: V167 also accepts a root that differs from its entry only in capitals. For
#: a source that writes ordinary words with a capital (first case: the ILRDF
#: dictionaries, Truku). A reason is mandatory.
V167_CAPITALS_SETTING = "V167_root_match_ignores_capitals"
#: V167 also accepts a root that differs from its entry only in the glottal
#: marks ' and ^. For a source that names a root with or without a glottal
#: mark its entry has (first case: the ILRDF dictionaries). A reason is mandatory.
V167_GLOTTAL_SETTING = "V167_root_match_ignores_glottal_marks"
V167_SETTINGS = (V167_CAPITALS_SETTING, V167_GLOTTAL_SETTING)
GLOTTAL_MARKS = "'^"


@lru_cache(maxsize=8)
def _v167_settings(xml_root: str) -> tuple[frozenset[str], tuple[str, ...]]:
    """(the V167 settings that are on, what is wrong with the settings file)."""
    settings_path = Path(xml_root).parent / "CodeAndDocs" / QC_SETTINGS_FILENAME
    if not settings_path.is_file():
        return frozenset(), ()
    try:
        settings = json.loads(settings_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return frozenset(), (f"{QC_SETTINGS_FILENAME} cannot be read: {error}",)
    if not isinstance(settings, dict):
        return frozenset(), ()
    on: set[str] = set()
    problems: list[str] = []
    for name in V167_SETTINGS:
        if name not in settings:
            continue
        entry = settings[name]
        reason = entry.get("reason") if isinstance(entry, dict) else None
        if isinstance(reason, str) and reason.strip():
            on.add(name)
        else:
            problems.append(f"{QC_SETTINGS_FILENAME}: {name} needs a reason")
    return frozenset(on), tuple(problems)


@lru_cache(maxsize=32)
def _capitals_that_are_letters(language: str | None) -> frozenset[str]:
    """Capitals the language's standard orthography lists as letters of their own.

    Read from Orthographies/Ortho113/<Language>.tsv (Kavalan R, Saisiyat S):
    such a capital is a different sound from its lower-case letter, so it is
    never folded.
    """
    if not language:
        return frozenset()
    table = Path(__file__).resolve().parents[3] / "Orthographies" / "Ortho113" / f"{language}.tsv"
    if not table.is_file():
        return frozenset()
    letters = (line.split("\t")[0].strip() for line in table.read_text(encoding="utf-8").splitlines()[1:])
    return frozenset(letter for letter in letters if len(letter) == 1 and letter.isupper())


def _without_capitals(form: str, kept: frozenset[str]) -> str:
    return "".join(char if char in kept else char.lower() for char in form)


def _file_language(text: etree._Element) -> str:
    """The language of a file: its name (trv is Seediq or Truku by dialect), else its code."""
    code = text.get("{http://www.w3.org/XML/1998/namespace}lang")
    return resolve_language(code, text.get("dialect")) or (code or "")


@lru_cache(maxsize=8)
def _corpus_ids_by_form(xml_root: str) -> dict[tuple[str, str], tuple[str, ...]]:
    """(language, original FORM without segmentation markup) -> ids of the S that have it.

    Keyed by language: a corpus can hold dictionaries of several languages
    under one XML/ folder, and a word of one language is never the other
    spelling of a root in another.
    """
    by_form: dict[tuple[str, str], list[str]] = {}
    for xml_path in sorted(Path(xml_root).rglob("*.xml")):
        try:
            other = etree.parse(str(xml_path)).getroot()
        except (etree.XMLSyntaxError, OSError):
            continue
        if other.get("dictionary") != "yes":
            continue
        language = _file_language(other)
        for s in other.iter("S"):
            sid = s.get("id")
            if not sid:
                continue
            for form in {_without_segmentation_marks(unicodedata.normalize("NFC", "".join(f.itertext())).strip())
                         for f in s.findall("FORM") if f.get("kindOf") == "original"}:
                by_form.setdefault((language, form), []).append(sid)
    return {key: tuple(ids) for key, ids in by_form.items()}


def _split_roots(value: str | None) -> list[str]:
    return [part.strip() for part in (value or "").split(",") if part.strip()]


def v167_root_exists(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """In a dictionary="yes" file, every root has an entry: each id in S/@root_id is the id of an S in a dictionary="yes" file of the same corpus whose original FORM is the matching root in S/@original_root, compared without segmentation markup (- < >) and with capitals kept; a corpus whose CodeAndDocs/qc_settings.json sets V167_root_match_ignores_capitals or V167_root_match_ignores_glottal_marks also passes a root that differs from its entry only in capitals or only in the glottal marks ' and ^, unless another entry (in a dictionary file) of the same language has the root's exact spelling; a root never has a space (several roots are separated by commas) (POL-065)."""
    root = tree.getroot()
    if root.get("dictionary") != "yes":
        return []
    findings: list[Finding] = []
    forms = None
    xml_root = str(_corpus_xml_root(path))
    settings_on, settings_problems = _v167_settings(xml_root)
    for settings_problem in settings_problems:
        findings.append(Finding(
            rule_id="V167",
            severity=Severity.HARD,
            message=f"{settings_problem} (POL-065)",
            path=path,
            location="TEXT",
        ))
    language = _file_language(root)
    kept_capitals = _capitals_that_are_letters(language)
    ignored = " and ".join(what for name, what in ((V167_CAPITALS_SETTING, "capitals"),
                                                   (V167_GLOTTAL_SETTING, "the glottal marks ' and ^"))
                           if name in settings_on)

    def loose(form: str) -> str:
        form = _without_segmentation_marks(form)
        if V167_CAPITALS_SETTING in settings_on:
            form = _without_capitals(form, kept_capitals)
        if V167_GLOTTAL_SETTING in settings_on:
            form = "".join(char for char in form if char not in GLOTTAL_MARKS)
        return form

    for s in root.iter("S"):
        if s.get("original_root") is None:
            continue
        roots = _split_roots(unicodedata.normalize("NFC", s.get("original_root")))
        ids = _split_roots(s.get("root_id"))
        problems: list[str] = [
            f"the root {root_form!r} has a space: a multi-word phrase is never a root"
            for root_form in roots if any(char.isspace() for char in root_form)]
        if not ids:
            problems.append("original_root without root_id: every root has an S of its own")
        elif len(ids) != len(roots):
            problems.append(f"original_root names {len(roots)} root(s) and root_id {len(ids)}")
        else:
            if forms is None:
                forms = _corpus_entry_forms(xml_root)
            for root_form, root_id in zip(roots, ids):
                if root_id not in forms:
                    problems.append(f"root_id {root_id!r} is not the id of an entry in a dictionary file of this corpus")
                elif root_form not in forms[root_id] and _without_segmentation_marks(root_form) not in {
                        _without_segmentation_marks(form) for form in forms[root_id]}:
                    if settings_on and loose(root_form) in {loose(form) for form in forms[root_id]}:
                        twins = _corpus_ids_by_form(xml_root).get(
                            (language, _without_segmentation_marks(root_form)))
                        if twins:
                            problems.append(
                                f"root_id {root_id!r} matches the root {root_form!r} only when {ignored} "
                                f"are ignored, and {twins[0]!r} has the root's exact spelling: "
                                "the exact spelling decides when both spellings are entries")
                        continue
                    problems.append(
                        f"root_id {root_id!r} is an S whose original FORM is "
                        f"{', '.join(sorted(forms[root_id])) or '(none)'}, not the root {root_form!r}")
        for problem in problems:
            findings.append(Finding(
                rule_id="V167",
                severity=Severity.HARD,
                message=f"{problem} (POL-065)",
                path=path,
                location=f"S[@id={s.get('id')!r}]",
            ))
    return findings


def v171_homograph_as_root(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """In a dictionary="yes" file, homographs are not each other's root: an id in S/@root_id that names a different S with the same original FORM as the entry. A homograph is its own root, has another word as its root, or has no root (POL-065)."""
    root = tree.getroot()
    if root.get("dictionary") != "yes":
        return []
    findings: list[Finding] = []
    forms = None
    for s in root.iter("S"):
        ids = _split_roots(s.get("root_id"))
        if not ids:
            continue
        own_id = s.get("id")
        own_form = _base_original_form(s)
        if not own_form:
            continue
        for root_id in ids:
            if root_id == own_id:
                continue
            if forms is None:
                forms = _corpus_entry_forms(str(_corpus_xml_root(path)))
            if own_form in forms.get(root_id, ()):
                findings.append(Finding(
                    rule_id="V171",
                    severity=Severity.HARD,
                    message=(f"root_id {root_id!r} is another entry with the same form {own_form!r}; "
                             f"homographs are their own root, have another word as root, or have no root (POL-065)"),
                    path=path,
                    location=f"S[@id={own_id!r}]",
                ))
    return findings


def v170_affix_markup_needs_bound(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """In a dictionary="yes" file, an entry whose original FORM begins or ends with a hyphen, or is wholly in angle brackets, carries bound="yes" (POL-065). Affixes get no entry unless they are the root of other entries; a bound form that has one is tagged."""
    root = tree.getroot()
    if root.get("dictionary") != "yes":
        return []
    findings: list[Finding] = []
    for s in root.iter("S"):
        form = _original_base_form(s)
        if looks_like_an_affix(form) and s.get("bound") != "yes":
            findings.append(Finding(
                rule_id="V170",
                severity=Severity.HARD,
                message=(f"entry {form!r} has the markup of a bound form and is not tagged bound=\"yes\"; "
                         "an affix gets no entry, a bound form that has one is tagged (POL-065)"),
                path=path,
                location=f"S[@id={s.get('id')!r}]",
            ))
    return findings


STANDARD_VOICES = ("AV", "PV", "LV", "OV")
#: One of the four, or several joined: "/" between alternative readings of the
#: word (AV/PV: one or the other), "." between voices that all apply to the one
#: word (AV.LV). The same two signs the standard gloss tier uses.
_STANDARD_VOICE_VALUE = re.compile(
    r"(?:{v})(?:[./](?:{v}))*".format(v="|".join(STANDARD_VOICES))
)


def _standard_voice_problem(voice: str, original_voice: str | None) -> str | None:
    """What is wrong with a standard FORM's voice, or None.

    One of the four, or a cluster. In a cluster a label that is not a voice is
    allowed beside at least one voice, but only as the source's own label: the
    word's original FORM must have the same label at the same place in its own
    cluster (original 使役.受事, standard 使役.PV). That keeps a typing slip
    (AV.PVV) or a converted gloss code (AV.CAUS) a finding.
    """
    if _STANDARD_VOICE_VALUE.fullmatch(voice):
        return None
    pieces = re.split(r"[./]", voice)
    if len(pieces) > 1 and all(pieces) and any(p in STANDARD_VOICES for p in pieces):
        original_pieces = re.split(r"[./]", original_voice or "")
        if len(original_pieces) == len(pieces) and all(
                p in STANDARD_VOICES or p == o for p, o in zip(pieces, original_pieces)):
            return None
        return (f"standard FORM voice {voice!r} has a label that is not one of {', '.join(STANDARD_VOICES)} "
                f"and is not the label at the same place in the original FORM's voice {original_voice!r}")
    return (f"standard FORM voice {voice!r} is not one of {', '.join(STANDARD_VOICES)}, "
            'or a cluster joined by "/" or "." with at least one of them')


def v166_voice_attribute(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """FORM/@voice only on the FORM of a word (a W, or a single-word S with no W); on a standard FORM only AV, PV, LV or OV, or a cluster joined by "/" (alternatives) or "." (all apply) of at least one of them and labels the original FORM's voice has at the same place (POL-066)."""
    findings: list[Finding] = []
    for form in tree.getroot().iter("FORM"):
        voice = form.get("voice")
        if voice is None:
            continue
        parent = form.getparent()
        text = "".join(form.itertext()).strip()
        single_word_s = (parent is not None and parent.tag == "S"
                         and parent.find("W") is None and not re.search(r"\s", text))
        if parent is None or not (parent.tag == "W" or single_word_s):
            if parent is not None and parent.tag == "S":
                problem = ("voice on the FORM of an S that has W children or is more than one word; "
                           "put it on the word's own FORM")
            else:
                problem = f"voice on a FORM whose parent is {parent.tag if parent is not None else 'missing'}"
        elif form.get("kindOf") == "standard" and (standard_problem := _standard_voice_problem(
                voice, next((f.get("voice") for f in parent.findall("FORM")
                             if f.get("kindOf") == "original" and f.get("ver") is None), None))):
            problem = standard_problem
        elif not voice.strip():
            problem = "empty voice attribute"
        else:
            continue
        findings.append(Finding(
            rule_id="V166",
            severity=Severity.HARD,
            message=f"{problem} (POL-066)",
            path=path,
            location=f"{parent.tag if parent is not None else '?'}[@id={parent.get('id')!r}]" if parent is not None else "FORM",
        ))
    return findings


def v174_swadesh_id_registered(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """Every S/@swadesh_id and W/@swadesh_id (each value, when several are comma-separated) is listed in QC/validation/swadesh_registry.tsv (POL-069)."""
    known = registered_swadesh_ids()
    findings: list[Finding] = []
    for elem in tree.getroot().iter("S", "W"):
        for value in split_swadesh_ids(elem.get("swadesh_id")):
            if value in known:
                continue
            findings.append(Finding(
                rule_id="V174",
                severity=Severity.HARD,
                message=(f"swadesh_id={value!r} is not in QC/validation/swadesh_registry.tsv "
                         f"(add the id to the registry, or correct it; POL-069)"),
                path=path,
                location=f"{elem.tag}[@id={elem.get('id')!r}]",
            ))
    return findings


RULES: list = [
    v145_degenerate_all_single_M_tier,  # POL-023/POL-057, HARD since 2026-10-17
    v172_segmented_original_needs_M_tier,  # maintainer 2026-12-12
    v000_schema_validation,
    v001_root_must_be_TEXT,
    v013_S_must_have_original_FORM,
    v015_S_at_most_one_original_FORM,
    v011_W_must_have_FORM,
    v012_M_must_have_FORM,
    v017_form_must_have_content,
    v022_M_originals_distinct_lang,
    v023_transl_must_have_xml_lang,
    v026_M_transl_kindof_enum,
    v035_xml_lang_is_iso_639_3,
    v036_text_dialect_valid,
    v039_id_unique_within_file,
    v051_audio_empty_file,
    v052_audio_single_file_mode_requires_start_end,
    v053_orphan_audio,
    v054_audio_end_after_start,
    # V162: 2026-10-17 skills review D5 (audio consistency without audio files)
    v162_shared_clip_under_different_sentences,
    v070_phon_placement,
    v071_phon_kindof_enum,
    v072_duplicate_phon_kindof,
    v073_phon_non_empty,
    v084_transl_ver_value_in_allowlist,
    v085_multi_same_lang_transl_requires_ver,
    # POL-028 alternate FORMs (2026-09-08)
    v149_alternate_FORM_requires_base_sibling,
    v156_form_ver_value_in_allowlist,
    # POL-042 rights vocabulary (2026-09, PR #236)
    v160_copyright_present,
    v161_copyright_in_vocabulary,
    v165_root_attributes_need_a_dictionary_file,
    v166_voice_attribute,
    v170_affix_markup_needs_bound,
    # POL-065 roots (2026-12-01)
    v167_root_exists,
    v171_homograph_as_root,
    # POL-069 swadesh_id (2026-12-15)
    v174_swadesh_id_registered,
]
CROSS_FILE_RULES: list = [v081_text_id_unique_across_published_corpora]
