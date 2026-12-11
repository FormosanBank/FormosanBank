#!/usr/bin/env python3
"""
validate_duplicate_sentences.py - Detect duplicate <S> sentences within a corpus.

Severity model (POL-022, ruled 2026-08-11):
  Every duplicate group is SOFT by default — narratives and spontaneous
  speech may legitimately repeat sentences, so the maintainer decides what
  repetition means for a given corpus. Whether a corpus *should* be
  duplicate-free is that corpus's own choice, expressed in its pipeline:
  reference resources (dictionaries, wordlists, grammar example
  collections) run a dedup step in CodeAndDocs/. When the corpus's
  pipeline declares dedup (detected by grepping CodeAndDocs/ for
  'remove_duplicate_sentences' or 'dedup'), every finding upgrades to
  HARD: dedup should have removed it, so a leftover duplicate signals a
  pipeline defect.

  The within-file vs cross-file distinction (formerly the HARD/SOFT axis)
  is preserved as the `scope` column for triage.

Cross-corpus duplicate detection is *not* in scope here; for that, see
QC/utilities/find_duplicate_sentences.py.

Equivalence (resolved per B9.5 plan, open question 2):
  - Whitespace-normalized (collapse runs of whitespace, strip ends).
  - Case-sensitive.
  - Compared on the chosen tier (default kindOf="standard").

Usage (matches the by_path / by_corpus / by_language pattern used by other
validators in QC/validation/):

  # Scan a single path (file or directory) for duplicates.
  python validate_duplicate_sentences.py by_path --path Corpora/ePark/XML

  # Scan a single corpus folder by name (must be a sibling of Corpora/).
  python validate_duplicate_sentences.py by_corpus --corpora_path Corpora --corpus ePark

  # Scan every corpus under Corpora/ that contains <Language>/ XML files.
  python validate_duplicate_sentences.py by_language --corpora_path Corpora --language Paiwan

  # Choose tier for comparison (default: standard)
  python validate_duplicate_sentences.py by_path --path Corpora/ePark/XML --tier original

Output:
  - A CSV at --output (default: duplicate_sentences_findings.csv) with one row
    per (finding, occurrence) pair: severity, normalized_text, file, s_id.
  - A short summary printed to stdout.

Exit code is 0 even when findings exist; this validator is informational.
"""

import argparse
import csv
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

_DISC_HERE = Path(__file__).resolve()
if str(_DISC_HERE.parents[2]) not in sys.path:
    sys.path.insert(0, str(_DISC_HERE.parents[2]))
from QC.validation._discovery import discover_xml_files as _discover_xml_files  # noqa: E402
from QC.xml_forms import find_base_form  # noqa: E402
from QC.validation.rules._form_text import form_text  # noqa: E402
from QC.corpus_counts import resolve_language  # noqa: E402


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_WS = re.compile(r"\s+")


def normalize_for_comparison(text: str) -> str:
    """Collapse runs of whitespace to a single space and strip ends.

    Does NOT lowercase.  Case-sensitivity is intentional per the B9.5 plan;
    cross-corpus tooling can still choose to lowercase if it wants to.

    This is the FORM key - the language data, compared literally. The gloss
    gets a looser key; see ``normalize_gloss_for_comparison``.
    """
    return _WS.sub(" ", text).strip()


#: A word of a gloss: letters or digits, with an apostrophe or hyphen allowed
#: *inside* it so ``don't`` and ``five-colored`` stay whole. Everything else -
#: the slash, the comma, the semicolon, brackets, a trailing stop, a stray
#: quote - is a separator.
_GLOSS_WORD = re.compile(r"[^\W_]+(?:['\u2019-][^\W_]+)*")


def normalize_gloss_for_comparison(text: str) -> tuple[str, ...]:
    """The gloss as a sorted bag of words, for equivalence only.

    A gloss is prose a translator wrote, so two records of the *same* sentence
    routinely disagree about things that carry no meaning. Measured on Blust's
    Thao dictionary, where the same entry is printed twice (once under its
    headword, once in the index) and typeset independently each time:

      spacing around a slash   ``was/ were fed``      ``was/were fed``
      sentence case            ``Did you take ...``   ``did you take ...``
      a separator swapped      ``tamed or domesticated``  ``tamed, domesticated``
      the order of alternates  ``move slightly, stir``    ``stir, move slightly``
      a stray closing quote    ``was chewed by someone'`` (the book's own typo)

    Comparing the raw string keeps all of those apart, and every pair then
    reaches a human as a question with no answer to give. Comparing the bag of
    words settles them: 17 such groups in that corpus, 0 rows in any other
    corpus that currently runs the dedup.

    The cost is that word ORDER stops being meaningful, so two glosses built
    from the same words in a different arrangement compare equal - ``father of
    the bride`` and ``bride of the father`` are one key. That is the deliberate
    trade (maintainer, 2026-09-11): in a gloss the order of listed senses is
    presentation, and the pathological rearrangement does not occur in practice.
    The published text is never touched - this function only ever builds a key.
    """
    return tuple(sorted(_GLOSS_WORD.findall(text.casefold())))


def is_bare_root_record(s, text_root) -> bool:
    """True for a dictionary entry that has no definition and is filed under no other root (POL-065).

    In a ``dictionary="yes"`` file, an S with no TRANSL whose ``root_id`` is
    its own id is the record of a root: a bound root the source prints with no
    definition, or a root the source names and never lists. Two of them with
    the same FORM are two roots (Blust's numbered homographs ``utu`` 1 and
    ``utu`` 2), not one sentence twice, so they are never duplicates of each
    other (maintainer, 2026-12-10: "Change the shared duplicate check (I
    approve the change)").

    An entry is its own root only when other entries name it as their root, so
    a definition-less entry that is the root of nothing has no root attributes
    at all. It is treated the same way: it is an entry of its own, not a
    repeat of another definition-less entry spelt alike. A definition-less
    entry filed under another root is not covered.
    """
    if not (text_root is not None and text_root.get("dictionary") == "yes"
            and s.find("TRANSL") is None and bool(s.get("id"))):
        return False
    if s.get("root_id") == s.get("id"):
        return True
    return not any(s.get(a) for a in ("original_root", "standard_root", "root_id"))


def root_record_meaning(s) -> tuple:
    """The meaning key of a bare root record: its own id, so no two are alike."""
    return (("", ("<root record>", s.get("id"))),)


def extract_sentences(xml_path: str, kind_of: str = "standard"):
    """Return [(s_id, raw_text), ...] for each <S> with a direct-child
    <FORM kindOf=kind_of> that has non-empty text after normalization.

    Mirrors the shape used by QC/utilities/find_duplicate_sentences.py.
    Skips files that can't be parsed (logs a WARNING to stderr).
    """
    out = []
    try:
        root = ET.parse(xml_path).getroot()
    except ET.ParseError as e:
        print(f"  WARNING: could not parse {xml_path}: {e}", file=sys.stderr)
        return out
    for s in root.iter("S"):
        sid = s.get("id", "")
        # The tier's BASE form, never a ver="alt" variant: two sentences
        # whose variants coincide are not duplicates of each other.
        form = find_base_form(s, kind_of)
        if form is not None:
            text = form_text(form)
            if normalize_for_comparison(text):
                meaning = (root_record_meaning(s) if is_bare_root_record(s, root)
                           else sentence_meaning(s))
                out.append((sid, text, meaning))
    return out


_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def file_language(xml_path: str) -> str:
    """The language a file's sentences belong to, as the bank names it.

    TEXT/@xml:lang resolved with TEXT/@dialect through the shared rule (trv +
    Truku is Truku, trv otherwise Seediq). Two sentences are only ever the
    same sentence inside one language: Saisiyat ``yako`` and Truku ``yako``
    are two words that happen to be spelt alike (Glosbe #180, 2026-09-13),
    and a corpus that holds several languages must not pair them. Unknown or
    missing codes fall back to the raw code so such files still compare
    among themselves.
    """
    try:
        root = ET.parse(xml_path).getroot()
    except ET.ParseError:
        return ""
    code = (root.get(_XML_LANG) or "").strip()
    return resolve_language(code, root.get("dialect")) or code.lower()


def sentence_meaning(s) -> tuple:
    """Every TRANSL on this S, as a comparable, order-independent key."""
    return tuple(sorted(
        ((t.get(_XML_LANG) or "").strip().lower(),
         normalize_gloss_for_comparison("".join(t.itertext())))
        for t in s.findall("TRANSL")
    ))


@dataclass(frozen=True)
class Occurrence:
    file: str          # path relative to scan root
    s_id: str
    raw_text: str      # text as it appeared, pre-normalization
    language: str = ""  # resolved language of the file (see file_language)


@dataclass
class Finding:
    severity: str                          # "HARD" or "SOFT" (POL-022)
    normalized_text: str
    occurrences: list = field(default_factory=list)
    scope: str = "within-file"             # "within-file" or "cross-file"
    language: str = ""                     # the one language every occurrence shares
    kind: str = "identical"                # "identical" (same TRANSL set) or "translation-differs"

    @property
    def s_ids(self):
        return [o.s_id for o in self.occurrences]


def _collect_xml_files(root_path: str):
    p = Path(root_path)
    if p.is_file() and p.suffix.lower() == ".xml":
        return [p]
    if p.is_file():
        return []
    return _discover_xml_files(p)


# POL-022 (ruled 2026-08-11): whether duplicates are acceptable is a
# per-corpus decision expressed in that corpus's own pipeline — reference
# resources (dictionaries, wordlists, grammars) run a dedup step in
# CodeAndDocs/; narratives don't. The validator therefore reads the
# corpus's pipeline: if it declares dedup, leftover duplicates are HARD
# (the pipeline should have removed them); otherwise everything is SOFT
# and the maintainer decides.
_DEDUP_TOKEN_RE = re.compile(r"remove_duplicate_sentences|dedup", re.IGNORECASE)
_PIPELINE_SUFFIXES = {".sh", ".py", ".md", ".txt", ".json", ".yaml", ".yml", ""}


def dedup_in_pipeline(scan_root: str) -> bool:
    """True if the corpus owning scan_root declares a dedup step.

    Ascends from scan_root looking for a directory with a CodeAndDocs/
    sibling-or-child (the corpus root), then greps its script/doc files
    for a dedup mention ('remove_duplicate_sentences' or 'dedup').
    Returns False when no corpus root is found — e.g. a bare test dir.
    """
    current = Path(scan_root).resolve()
    if current.is_file():
        current = current.parent
    for _ in range(4):
        code_dir = current / "CodeAndDocs"
        if code_dir.is_dir():
            for path in sorted(code_dir.rglob("*")):
                if not path.is_file() or path.suffix.lower() not in _PIPELINE_SUFFIXES:
                    continue
                try:
                    if path.stat().st_size > 2_000_000:
                        continue
                    text = path.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                if _DEDUP_TOKEN_RE.search(text):
                    return True
            return False
        if current.parent == current:
            break
        current = current.parent
    return False


def find_duplicates(root_path: str, kind_of: str = "standard",
                    dedup_expected: bool = False):
    """Walk root_path, build (normalized_text -> [Occurrence]) index, return
    Findings.

    Severity (POL-022): SOFT for every duplicate group by default — the
    maintainer decides what repetition means for this corpus. When
    ``dedup_expected`` is True (the corpus's CodeAndDocs pipeline declares
    a dedup step), every group upgrades to HARD: dedup should have removed
    it, so a leftover signals a pipeline defect. The within-file vs
    cross-file distinction is preserved as ``Finding.scope`` for triage.
    """
    root_p = Path(root_path).resolve()
    if root_p.is_file():
        rel_base = root_p.parent
    else:
        rel_base = root_p

    # Keyed on the FORM alone, so that a repeated spelling is still reported;
    # the MEANING decides how loudly (maintainer, 2026-09-11):
    #
    #   same FORM and same TRANSL  the sentence really is there twice. In a
    #                              corpus whose pipeline dedups, that is HARD -
    #                              the dedup step should have removed it.
    #   same FORM, different TRANSL  two words that happen to be spelt alike, or
    #                              one word whose glosses should be merged into
    #                              one S with ver="alt" (POL-025). Never
    #                              deletable without a human, so always SOFT.
    # The key carries the language: the same spelling in two languages of a
    # multi-language corpus is never a duplicate (see file_language).
    index: dict[tuple[str, str], list[tuple[Occurrence, tuple]]] = defaultdict(list)
    for xml_path in _collect_xml_files(str(root_p)):
        rel = os.path.relpath(str(xml_path), str(rel_base))
        language = file_language(str(xml_path))
        for sid, raw, meaning in extract_sentences(str(xml_path), kind_of=kind_of):
            norm = normalize_for_comparison(raw)
            if not norm:
                continue
            index[(language, norm)].append(
                (Occurrence(file=rel, s_id=sid, raw_text=raw, language=language), meaning))

    findings: list[Finding] = []
    for (language, norm_text), entries in index.items():
        if len(entries) < 2:
            continue
        if all(m and m[0][1][:1] == ("<root record>",) for _o, m in entries):
            # Dictionary entries with no definition and no other root: the
            # same spelling twice is two entries (see is_bare_root_record).
            continue
        occs = [o for o, _m in entries]
        same_meaning = len({m for _o, m in entries}) == 1
        severity = "HARD" if (dedup_expected and same_meaning) else "SOFT"
        kind = "identical" if same_meaning else "translation-differs"
        files = {o.file for o in occs}
        scope = "within-file" if len(files) == 1 else "cross-file"
        findings.append(Finding(severity=severity, normalized_text=norm_text,
                                occurrences=list(occs), scope=scope,
                                language=language, kind=kind))

    # Stable order: within-file first, then by text, then first occurrence.
    findings.sort(key=lambda f: (0 if f.scope == "within-file" else 1,
                                 f.normalized_text,
                                 f.occurrences[0].file,
                                 f.occurrences[0].s_id))
    return findings


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _resolve_scan_root(args, parser) -> str:
    if args.search_by == "by_path":
        if not args.path:
            parser.error("For 'by_path', --path is required.")
        return args.path
    if args.search_by == "by_corpus":
        if not args.corpora_path or not args.corpus:
            parser.error("For 'by_corpus', --corpora_path and --corpus are required.")
        return os.path.join(args.corpora_path, args.corpus)
    # by_language
    if not args.corpora_path:
        parser.error("For 'by_language', --corpora_path is required.")
    # by_language scans the whole Corpora root but filters XML files later by language path component.
    return args.corpora_path


def _write_csv(findings, output_path: str):
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["severity", "scope", "language", "kind", "normalized_text",
                    "file", "s_id", "raw_text"])
        for fnd in findings:
            for occ in fnd.occurrences:
                w.writerow([fnd.severity, fnd.scope, fnd.language, fnd.kind,
                            fnd.normalized_text, occ.file, occ.s_id, occ.raw_text])


def _summarize(findings, dedup_expected: bool = False):
    n_within = sum(1 for f in findings if f.scope == "within-file")
    n_cross = sum(1 for f in findings if f.scope == "cross-file")
    # Severity is per finding now, not per run: a group whose glosses differ is
    # SOFT even where the pipeline dedups, because it may be two words rather
    # than one sentence twice (maintainer, 2026-09-11).
    hard = sum(1 for f in findings if f.severity == "HARD")
    soft = len(findings) - hard
    note = (" (corpus pipeline declares dedup — a same-gloss leftover is a "
            "pipeline defect)" if dedup_expected else
            " (no dedup step declared — maintainer's call per POL-022)")
    print(f"Duplicate sentence findings{note}: "
          f"HARD={hard} (same gloss), SOFT={soft} (gloss differs); "
          f"within-file={n_within} groups, cross-file={n_cross} groups")
    by_lang = defaultdict(int)
    for f in findings:
        by_lang[f.language or "?"] += 1
    if by_lang:
        print("  groups by language: " + ", ".join(f"{k}={v}" for k, v in sorted(by_lang.items())))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Detect duplicate <S> sentences within a corpus.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("search_by",
                        choices=["by_path", "by_corpus", "by_language"],
                        help="Search mode.")
    parser.add_argument("--path", help="Path to XML file or directory (by_path).")
    parser.add_argument("--corpora_path",
                        help="Path to corpora directory (by_corpus / by_language).")
    parser.add_argument("--corpus", help="Corpus name (by_corpus).")
    parser.add_argument("--language", help="Language name (by_language).")
    parser.add_argument("--tier", default="standard",
                        choices=["standard", "original"],
                        help='Value of FORM @kindOf to compare (default: standard).')
    parser.add_argument("--output", default="duplicate_sentences_findings.csv",
                        help="CSV output path.")
    parser.add_argument("--verbose", action="store_true",
                        help="Print one line per finding to stdout.")

    args = parser.parse_args(argv)
    scan_root = _resolve_scan_root(args, parser)

    if args.search_by == "by_language":
        if not args.language:
            parser.error("For 'by_language', --language is required.")
        # Build a virtual scan: walk the corpora dir, keep only files under
        # */<language>/* (matching the existing find_duplicate_sentences.py
        # convention).  We delegate to find_duplicates per-corpus so HARD/SOFT
        # remains scoped within a corpus (cross-corpus is out of scope).
        corpora_root = Path(scan_root).resolve()
        findings = []
        dedup_expected = False
        for corpus_dir in sorted(corpora_root.iterdir()):
            if not corpus_dir.is_dir():
                continue
            xml_dir = corpus_dir / "XML" / args.language
            if not xml_dir.is_dir():
                continue
            corpus_dedup = dedup_in_pipeline(str(xml_dir))
            dedup_expected = dedup_expected or corpus_dedup
            findings.extend(find_duplicates(str(xml_dir), kind_of=args.tier,
                                            dedup_expected=corpus_dedup))
    else:
        dedup_expected = dedup_in_pipeline(scan_root)
        findings = find_duplicates(scan_root, kind_of=args.tier,
                                   dedup_expected=dedup_expected)

    _write_csv(findings, args.output)
    _summarize(findings, dedup_expected=dedup_expected)
    print(f"Findings CSV: {args.output}")

    if args.verbose:
        for fnd in findings:
            ids = ", ".join(f"{o.file}#{o.s_id}" for o in fnd.occurrences)
            preview = fnd.normalized_text[:80].replace("\n", " ")
            print(f"  {fnd.severity}  '{preview}'  [{ids}]")

    return 0


if __name__ == "__main__":
    sys.exit(main())
