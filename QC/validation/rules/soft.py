"""SOFT-severity rules: violations populate the SOFT CSV but do not
affect exit code.

Each rule pre-aggregates per (rule_id, file, language, character).
Returning thousands of un-aggregated Findings per file would flood
the CSV writer.

Signature: same as HARD rules.
"""
import difflib
import re
import unicodedata
from pathlib import Path

from lxml import etree

from QC.validation._corpus_index import CorpusIndex
from QC.validation._finding import Finding, Severity
from QC.validation.rules._form_text import form_text as whole_form_text


_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

# POL-028 alternate-FORM thresholds. Deliberately here rather than in
# POLICIES.md: the policy states the requirement in words so these can be
# tuned from evidence without a re-ruling.
_ALT_OVERLAP_RATIO = 0.6      # below this, the pair does not look related
_ALT_SHORT_EXEMPT = 2         # shorter form <= this: ratio is meaningless
_ALT_LENGTH_FACTOR = 2        # longer form may not exceed this * shorter


def _fold(text: str | None) -> str:
    """Casefold and drop combining marks, so 'tâu' compares as 'tau'."""
    decomposed = unicodedata.normalize("NFD", (text or "").strip().lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def v010_count_s_without_form(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V010 SOFT: count S elements that have no FORM children.

    Per design, this is informational rather than fatal: the S has no
    sentence-level text but the file is still well-formed (e.g., a
    diarized-audio S that has not yet been transcribed). Aggregated per
    (rule, file, language) — one Finding per file with the total count.

    Does NOT consult index; runs in pass 1.
    """
    count = sum(
        1 for s in tree.iter("S")
        if not any(child.tag == "FORM" for child in s)
    )
    if count == 0:
        return []
    # Resolve language: from index if available, else from tree root.
    if index is not None and path in index.langs:
        lang = index.langs[path]
    else:
        lang = tree.getroot().get(_XML_LANG) or ""
    return [Finding(
        rule_id="V010",
        severity=Severity.SOFT,
        message=f"V010 SOFT: count={count} S elements missing FORM",
        path=path,
        count=count,
        language=lang,
        character="",
    )]


def v014_count_missing_standard_form(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V014 SOFT: count S/W/M elements that have FORM children but none
    with kindOf='standard'.

    Per design, missing a standard-tier FORM is informational rather
    than fatal. Some corpora legitimately lack a standard tier because
    the orthography is unsettled. Aggregated per (rule, file, language)
    — one Finding per file with the total count.

    Does NOT consult index; runs in pass 1.
    """
    count = 0
    for elem in tree.iter("S", "W", "M"):
        forms = [child for child in elem if child.tag == "FORM"]
        if not forms:
            # No FORMs at all — V010 (SOFT) handles this case for S;
            # V011/V012 (HARD) handle it for W/M.
            continue
        has_standard = any(f.get("kindOf") == "standard" for f in forms)
        if not has_standard:
            count += 1
    if count == 0:
        return []
    # Resolve language: from index if available, else from tree root.
    if index is not None and path in index.langs:
        lang = index.langs[path]
    else:
        lang = tree.getroot().get(_XML_LANG) or ""
    return [Finding(
        rule_id="V014",
        severity=Severity.SOFT,
        message=f"V014 SOFT: count={count} S/W/M elements missing standard FORM (missing-standard tier)",
        path=path,
        count=count,
        language=lang,
        character="",
    )]


def _children(elem: etree._Element, tag: str) -> list:
    """Direct children of `elem` with the given tag."""
    return [child for child in elem if child.tag == tag]


def _sentence_words(tree: etree._ElementTree) -> list:
    """Per sentence, its direct-child W elements (sentences with W only)."""
    return [ws for ws in (_children(s, "W") for s in tree.iter("S")) if ws]


def _first_form_text(elem: etree._Element) -> str:
    """Text of the element's first FORM child, whitespace-stripped."""
    for child in elem:
        if child.tag == "FORM":
            return whole_form_text(child).strip()
    return ""


def _carries_parsing(ws: list) -> bool:
    """Does this sentence carry *some* morphological analysis?

    Two clauses, either one sufficient — the same criterion applied by
    YeddaPalemeqBlog's CodeAndDocs/fix_m_tier.py, kept identical so a
    corpus fixed by that script validates clean:

    1. some W has two or more M children; or
    2. some M's FORM differs from its parent W's FORM (an infix split
       such as ``l<em>angeda`` -> ``l-angeda`` / ``-em-`` carries an
       analysis even at one M per W).

    Anything else is an all-single-M mirror tier: no analysis at all.
    """
    for w in ws:
        ms = _children(w, "M")
        if len(ms) >= 2:
            return True
        w_form = _first_form_text(w)
        if any(_first_form_text(m) != w_form for m in ms):
            return True
    return False


def _tree_language(tree: etree._ElementTree, path: Path,
                   index: CorpusIndex | None) -> str:
    if index is not None and path in index.langs:
        return index.langs[path]
    return tree.getroot().get(_XML_LANG) or ""


def v144_M_less_W_in_parsed_sentence(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V144 SOFT (POL-057): a morphologically parsed sentence with M-less Ws.

    A W with no M is legitimate: it means the word's segmentation is not
    known (POL-057, which withdrew POL-023's "every W gets at least one M"
    on 2026-10-17). The finding is kept as a prompt, not a defect: in a
    sentence where some words are segmented, the reviewer confirms that
    the M-less ones are deliberately unsegmented. Maintainer
    (2026-10-17): "V144 as providing SOFT warnings can be kept. It's good
    to be aware that there are missing Ms and confirm that's intentional."

    Per sentence (2026-08-12): a sentence the author never analyzed carries
    no M tier and is not a finding, even beside a parsed sentence.
    Aggregated per file (one Finding, counting the M-less Ws inside parsed
    sentences).
    """
    parsed = [ws for ws in _sentence_words(tree) if _carries_parsing(ws)]
    if not parsed:
        return []
    missing = 0
    sentences = 0
    for ws in parsed:
        m_less = sum(1 for w in ws if not _children(w, "M"))
        if m_less:
            missing += m_less
            sentences += 1
    if missing == 0:
        return []
    return [Finding(
        rule_id="V144",
        severity=Severity.SOFT,
        message=(
            f"V144 SOFT: {missing} W elements in {sentences} of "
            f"{len(parsed)} morphologically parsed sentences have no M "
            f"child — allowed (no M = segmentation unknown, POL-057); "
            f"confirm each is deliberately unsegmented"
        ),
        path=path,
        count=missing,
        language=_tree_language(tree, path, index),
        character="",
    )]


def v148_W_less_S_in_segmented_file(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V148 SOFT (POL-041): a partially word-segmented file.

    The W tier asks the same question as the M tier (POL-023) one level
    up, and gets the same answer at file scope: a corpus with no word
    segmentation has **no W level at all**, and that is the normal state
    for most of the bank — never a finding. But a file where *some*
    sentences carry a W tier and others do not is an incomplete
    segmentation pass, and the unsegmented sentences are worth
    surfacing.

    Deliberately **file-scoped**, unlike V144. V144 can be per sentence
    because a parsed sentence announces itself (a W with 2+ M, or an M
    FORM differing from its W FORM). A sentence with no W announces
    nothing at all — there is no per-sentence signal distinguishing
    "not segmented yet" from "not segmented, by design". Only the
    presence of segmented siblings in the same file makes the omission
    legible, so the file is the unit.

    An S with no FORM is never counted: an untranscribed-audio shell has
    no text to segment (V010 already reports it). Aggregated per file.
    """
    with_form = [s for s in tree.iter("S") if s.find("./FORM") is not None]
    if not with_form:
        return []
    w_less = [s for s in with_form if s.find("./W") is None]
    # No W anywhere -> not a segmented corpus. All W -> nothing to report.
    if not w_less or len(w_less) == len(with_form):
        return []
    return [Finding(
        rule_id="V148",
        severity=Severity.SOFT,
        message=(
            f"V148 SOFT: {len(w_less)} of {len(with_form)} sentences have "
            f"no W tier while others in the file do — incomplete word "
            f"segmentation (POL-041)"
        ),
        path=path,
        count=len(w_less),
        language=_tree_language(tree, path, index),
        character="",
    )]


def v150_alternate_FORM_low_overlap(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V150 SOFT (POL-028): an alternate FORM that does not look like a
    spelling variant of its sibling.

    Two independent conditions, either of which flags:

    * **overlap** — the similarity ratio against the closest non-alternate
      sibling is below 0.6. Pairs whose *shorter* form is 2 characters or
      fewer are exempt, because a one- or two-letter form cannot produce a
      meaningful ratio (Wakelin's `a`/`u` scores 0.00 and is correct).
    * **proportion** — the longer form is more than twice the shorter.
      Catches *disproportionate* pairs specifically: on its own the overlap
      exemption above would wave through any short form paired with a long
      one, and a truncation or expansion is not a spelling variant however
      it scores. It does not close every hole that exemption opens — any
      pair with the shorter form <=2 chars and the longer at most 2x that
      escapes both conditions regardless of overlap; those are left to
      review by design (see POL-028).

    The two conditions are asymmetric on purpose, not by oversight: the
    overlap condition has a short-form floor (`lo > _ALT_SHORT_EXEMPT`) so
    a 1- or 2-character pair is never judged on an unmeasurable ratio, but
    the proportion condition has no such floor. At length 1, doubling is a
    difference of a single extra character, so `a`/`aya` (1 vs 3) fails
    proportion while POL-028's own worked example `a`/`u` (1 vs 1) passes
    both. This is deliberate — proportion is about the *ratio* of lengths,
    which is genuinely more volatile at length 1 — and is not to be
    "fixed" by adding a floor here without a re-ruling.

    SOFT, not HARD: legitimate pairs sit below the ratio and cannot be
    separated by any threshold (`pipangn-epen`/`pipangengne-eben`, 0.57).
    A reviewer resolves each; confirmed-fine pairs are recorded in the
    worklist so they are not re-litigated.

    Emits one Finding per offending alternate rather than aggregating: the
    population is ~12 bank-wide, and an aggregate count tells a reviewer
    nothing about which pair to look at.
    """
    findings: list[Finding] = []
    for parent in tree.iter("S", "W", "M"):
        forms = [child for child in parent if child.tag == "FORM"]
        # (variant, candidate bases) pairs. Since POL-028's 2026-09-09
        # revision a variant is kindOf="<tier>" ver="alt" and varies from
        # that tier's own base, so the comparison is within the tier rather
        # than against whichever sibling happens to score best. The
        # deprecated kindOf="alternate" spelling names no tier, so it keeps
        # the old any-sibling behaviour until it is migrated out (V157).
        pairs: list[tuple[etree._Element, list[etree._Element]]] = []
        for form in forms:
            if form.get("kindOf") == "alternate":
                bases = [f for f in forms if f.get("kindOf") != "alternate"]
                if bases:
                    pairs.append((form, bases))
            elif form.get("ver") is not None:
                bases = [
                    f for f in forms
                    if f.get("kindOf") == form.get("kindOf")
                    and f.get("ver") is None
                ]
                if bases:
                    pairs.append((form, bases))
        for alt, bases in pairs:          # baseless variants are V149's business
            alt_text = whole_form_text(alt).strip()
            ratio, base_text = max(
                (
                    (
                        difflib.SequenceMatcher(
                            None, _fold(alt_text), _fold(whole_form_text(base)),
                            autojunk=False,
                        ).ratio(),
                        whole_form_text(base).strip(),
                    )
                    for base in bases
                ),
                key=lambda pair: pair[0],
            )
            lo = min(len(alt_text), len(base_text))
            hi = max(len(alt_text), len(base_text))
            reasons: list[str] = []
            if ratio < _ALT_OVERLAP_RATIO and lo > _ALT_SHORT_EXEMPT:
                reasons.append(f"overlap {ratio:.2f} < {_ALT_OVERLAP_RATIO}")
            if hi > _ALT_LENGTH_FACTOR * lo:
                reasons.append(
                    f"lengths {lo} vs {hi}, more than "
                    f"{_ALT_LENGTH_FACTOR}x apart"
                )
            if not reasons:
                continue
            p_id = parent.get("id")
            findings.append(Finding(
                rule_id="V150",
                severity=Severity.SOFT,
                message=(
                    f"{parent.tag} id={p_id!r}: variant {alt_text!r} does "
                    f"not look like a spelling variant of {base_text!r} "
                    f"({'; '.join(reasons)}) — POL-028"
                ),
                path=path,
                location=f"{parent.tag}={p_id}" if p_id else parent.tag,
                language=_tree_language(tree, path, index),
                character="",
            ))
    return findings


def v157_legacy_alternate_kindOf(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V157 SOFT: FORM[@kindOf='alternate'] is the deprecated variant spelling.

    POL-028 was revised on 2026-09-09 so a variant reading names the tier it
    varies from: `kindOf="<tier>" ver="alt"`. The old `alternate` value names
    no tier, which is why a node could carry two variants with nothing saying
    which base each belonged to.

    SOFT, not HARD, because the published data still uses it: this is the
    migration worklist, not a defect in the corpora. It goes away — rule and
    enumeration value together — once the count reaches zero.
    """
    findings: list[Finding] = []
    for parent in tree.iter("S", "W", "M"):
        legacy = [
            child for child in parent
            if child.tag == "FORM" and child.get("kindOf") == "alternate"
        ]
        if not legacy:
            continue
        p_id = parent.get("id")
        findings.append(Finding(
            rule_id="V157",
            severity=Severity.SOFT,
            message=(
                f"{parent.tag} id={p_id!r} has {len(legacy)} "
                "FORM[@kindOf='alternate']; the current spelling is "
                'kindOf="<tier>" ver="alt" (POL-028, 2026-09-09)'
            ),
            path=path,
            location=f"{parent.tag}={p_id}" if p_id else parent.tag,
            count=len(legacy),
            language=_tree_language(tree, path, index),
            character="",
        ))
    return findings


# A printed alternative inside a sentence: "Qbhni/qduda ka ni", "lemang(e)da",
# "tualʉhlʉlʉhlʉ(tamana)". The recording can only have read one of them.
_ALTERNATIVE_SLASH_RE = re.compile(r"[^\W\d_]/[^\W\d_]")
_ALTERNATIVE_PAREN_RE = re.compile(r"[^\W\d_]\([^\W\d_]+\)|\([^\W\d_]+\)[^\W\d_]")


def v163_audio_on_sentence_with_printed_alternative(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """An S carrying AUDIO whose original FORM still prints an alternative (a slash
    between words, or an optional part in parentheses) should not carry that
    audio: the clip read one option, and the sentence states two.

    V163 (2026-10-17, skills review D5), after the maintainer's 2026-10-16
    ruling: "when there are multiple options in a single item, we do NOT
    include the audio with that item ... The audio should still be used, but is
    included as an untranscribed audio item". SOFT: a human decides which.
    """
    findings: list[Finding] = []
    for s in tree.iter("S"):
        if s.find("AUDIO") is None:
            continue
        original = next((f for f in s.findall("FORM")
                         if f.get("kindOf") == "original" and f.get("ver") is None), None)
        text = whole_form_text(original) if original is not None else ""
        hit = _ALTERNATIVE_SLASH_RE.search(text) or _ALTERNATIVE_PAREN_RE.search(text)
        if not hit:
            continue
        s_id = s.get("id") or ""
        findings.append(Finding(
            rule_id="V163",
            severity=Severity.SOFT,
            message=(f"V163 SOFT audio_on_sentence_with_printed_alternative: S={s_id} has "
                     f"AUDIO but its original FORM prints an alternative "
                     f"({hit.group(0)!r} in {text[:60]!r}); attach the clip as "
                     f"untranscribed audio instead"),
            path=path,
            location=f"S={s_id}" if s_id else "S",
            character=hit.group(0),
        ))
    return findings


def v173_file_audio_beside_sentence_audio(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """A TEXT with an AUDIO child whose S or W also carry AUDIO. An AUDIO
    directly under TEXT is a recording of the whole file (POL-068); beside
    clips of its own sentences it is usually a leftover clip, which belongs in
    <name>_untranscribed.xml.

    V173, POL-068 (maintainer, 2026-12-14: "An <AUDIO> attached to the XML root
    is assumed to cover the whole file."). SOFT (maintainer, 2026-12-14: "May
    just mean there is an overall audio file and also some individual clips.").
    One finding per file.
    """
    root = tree.getroot()
    top = [a for a in root if a.tag == "AUDIO"]
    if not top:
        return []
    inner = sum(1 for a in root.iter("AUDIO") if a.getparent() is not root)
    if not inner:
        return []
    return [Finding(
        rule_id="V173",
        severity=Severity.SOFT,
        message=(f"V173 SOFT file_audio_beside_sentence_audio: {len(top)} AUDIO directly "
                 f"under TEXT in a file whose S/W carry {inner} AUDIO of their own; a "
                 f"TEXT-level AUDIO is a recording of the whole file (POL-068): move "
                 f"leftover clips to <name>_untranscribed.xml"),
        path=path,
        location="TEXT",
        count=len(top),
    )]


def v151_S_TRANSL_has_no_kindOf(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V151 SOFT: an S-level TRANSL must not carry @kindOf.

    `kindOf` on a TRANSL is a gloss-level distinction. At W and M level a
    TRANSL carries a gloss, and `kindOf` separates the source's own gloss
    (`original`) from a standardized one (`standard`) — the axis a future
    gloss-standardization pass will use, and the reason
    HundredPaiwanStories' 61,493 W/M uses are correct and must not be
    stripped. At S level a TRANSL is a free translation: there is no
    original-vs-standard axis and the attribute carries no information.

    SOFT while Glosbe's 4,157 legacy S-level attributes remain in published
    XML. This is not about CI: `.github/workflows/xml-validation.yaml`'s
    PR job only blocks HARD fingerprints newly introduced in files a PR
    actually touches, and its full-corpus job runs with
    --no-exit-on-hard, so a HARD V151 would block only PRs that themselves
    touch Glosbe's three `_tmem.xml` files. The real cost is local and
    tooling-wide: a HARD rule firing 4,157 times makes validate_xml.py
    exit 1 on every local run over Glosbe (or the whole corpus) and on
    every run-qc-pipeline invocation that includes it, and it poisons the
    longitudinal finding baseline with 4,157 entries that never clear. It
    is promoted to HARD by the Glosbe remediation, not here.

    Aggregated per file — unlike V150, the population is in the thousands
    and the fix is one scripted strip per file.
    """
    count = sum(
        1 for s in tree.iter("S")
        for child in s
        if child.tag == "TRANSL" and child.get("kindOf") is not None
    )
    if count == 0:
        return []
    return [Finding(
        rule_id="V151",
        severity=Severity.SOFT,
        message=(
            f"{count} S-level TRANSL elements carry @kindOf; kindOf is a "
            "gloss-level distinction and is meaningless on a free "
            "translation (POL-025 amendment)"
        ),
        path=path,
        count=count,
        language=_tree_language(tree, path, index),
        character="",
    )]


def _letters_only(form: str) -> str:
    """The form without notation that is not letters: infixes in angle
    brackets, hyphens, spaces and stress accents (`k<m>an` -> `kan`)."""
    text = re.sub(r"<[^>]*>", "", form)
    text = unicodedata.normalize("NFD", text).replace("\u0301", "")
    return unicodedata.normalize("NFC", re.sub(r"[-\s]", "", text))


def _edits_to_nearest_substring(root: str, form: str) -> int:
    """Fewest single-letter edits (insert, delete, replace) that turn `root`
    into some substring of `form`; 0 when it already is one."""
    previous = [0] * (len(form) + 1)
    for i, root_char in enumerate(root, 1):
        current = [i] + [0] * len(form)
        for j, form_char in enumerate(form, 1):
            current[j] = min(previous[j] + 1, current[j - 1] + 1,
                             previous[j - 1] + (root_char != form_char))
        previous = current
    return min(previous)


def _original_base_form(elem: etree._Element) -> str:
    for form in elem.findall("FORM"):
        if form.get("kindOf") == "original" and form.get("ver") is None:
            return unicodedata.normalize("NFC", "".join(form.itertext())).strip()
    return ""


def _split_root_in_form(root: str, form: str, gap: int = 2) -> bool:
    """The root breaks into two pieces that are both in the form, in order, with at most
    `gap` letters between them (an infix: root 'cengaw' in 'comengaw')."""
    for k in range(1, len(root)):
        first, second = root[:k], root[k:]
        start = form.find(first)
        while start != -1:
            end = start + len(first)
            if form.find(second, end, end + gap + len(second)) != -1:
                return True
            start = form.find(first, start + 1)
    return False


def v168_root_not_in_form(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V168 SOFT (POL-065): in a dictionary="yes" file, a root in S/@original_root that is not a substring of the entry's original FORM once hyphens, stress accents and infixes in angle brackets are removed, and that does not break into two pieces both in the form, in order, with at most two letters between them (an infix). The message says whether it is within one letter of a substring."""
    root = tree.getroot()
    if root.get("dictionary") != "yes":
        return []
    findings: list[Finding] = []
    for s in root.iter("S"):
        if s.get("original_root") is None:
            continue
        form = _original_base_form(s)
        form_letters = _letters_only(form)
        for root_form in unicodedata.normalize("NFC", s.get("original_root")).split(","):
            root_form = root_form.strip()
            root_letters = _letters_only(root_form)
            if not root_letters or root_letters in form_letters or _split_root_in_form(root_letters, form_letters):
                continue
            edits = _edits_to_nearest_substring(root_letters, form_letters)
            how = "within one edit of a substring" if edits <= 1 else "not within one edit of a substring"
            findings.append(Finding(
                rule_id="V168",
                severity=Severity.SOFT,
                message=f"V168 SOFT: root {root_form!r} is not in the form {form!r}: {how} (POL-065)",
                path=path,
                location=f"S[@id={s.get('id')!r}]",
            ))
    return findings


def v169_entry_with_several_roots(
    tree: etree._ElementTree,
    path: Path,
    index: CorpusIndex | None,
) -> list[Finding]:
    """V169 SOFT (POL-065): in a dictionary="yes" file, an entry whose S/@original_root lists several roots, separated by commas. A few are expected; many are worth a look."""
    root = tree.getroot()
    if root.get("dictionary") != "yes":
        return []
    findings: list[Finding] = []
    for s in root.iter("S"):
        roots = [part for part in (s.get("original_root") or "").split(",") if part.strip()]
        if len(roots) > 1:
            findings.append(Finding(
                rule_id="V169",
                severity=Severity.SOFT,
                message=f"V169 SOFT: {len(roots)} roots: {s.get('original_root')} (POL-065)",
                path=path,
                location=f"S[@id={s.get('id')!r}]",
            ))
    return findings


def looks_like_an_affix(form: str) -> bool:
    """`X-`, `-X`, `-X-`, or an infix alone (`<X>`): the markup of a bound form."""
    text = form.strip()
    return bool(text) and (text.startswith("-") or text.endswith("-")
                           or re.fullmatch(r"(<[^<>]+>)+", text) is not None)


RULES: list = [
    v010_count_s_without_form,
    v014_count_missing_standard_form,
    # M-tier awareness (POL-023 2026-08-10, per sentence 2026-08-12; POL-057
    # 2026-10-17). V145 moved to hard.py (HARD, 2026-10-17).
    v144_M_less_W_in_parsed_sentence,
    # POL-041 W-tier presence (2026-09-03), file-scoped
    v148_W_less_S_in_segmented_file,
    # POL-028 alternate FORMs (2026-09-08)
    v150_alternate_FORM_low_overlap,
    v157_legacy_alternate_kindOf,
    # POL-025 S-level TRANSL @kindOf (2026-09-08)
    v151_S_TRANSL_has_no_kindOf,
    # V163: 2026-10-17 skills review D5 (audio consistency without audio files)
    v163_audio_on_sentence_with_printed_alternative,
    # V173: POL-068 (2026-12-14), recordings directly under TEXT
    v173_file_audio_beside_sentence_audio,
    # POL-065 roots (2026-12-01)
    v168_root_not_in_form,
    v169_entry_with_several_roots,
]
CROSS_FILE_RULES: list = []
