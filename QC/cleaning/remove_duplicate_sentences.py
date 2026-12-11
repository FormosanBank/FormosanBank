#!/usr/bin/env python3
"""
remove_duplicate_sentences.py - Delete duplicate <S> elements from XML files.

IMPORTANT: This script modifies XML in place when --apply is passed.  Per repo
convention (CLAUDE.md: "clean_xml.py modify XML in place — diff before
committing"), always run with the default --dry-run first, inspect the planned
removals, then re-run with --apply only when satisfied.

Companion to QC/validation/validate_duplicate_sentences.py - uses the same
equivalence (whitespace-normalized, --tier-selected FORM text).

Determinism rule (B9.5 plan, OQ4):
  Within each duplicate group, keep the first occurrence by (file, S id) sort
  order; remove the rest.  This produces stable, reproducible results
  regardless of file walk order.

Scope (B9.5 plan, OQ3):
  --scope file (default):  only within-file duplicates are removed (HARD).
  --scope corpus:          within-corpus cross-file duplicates also removed.

Usage:

  # Plan what would be removed; nothing is written.
  python remove_duplicate_sentences.py by_path --path Corpora/ePark/XML

  # Apply changes after reviewing the dry-run output.
  python remove_duplicate_sentences.py by_path --path Corpora/ePark/XML --apply

  # Restrict to file-scope (default) or include cross-file dupes in the corpus
  python remove_duplicate_sentences.py by_path --path Corpora/ePark/XML \
      --scope corpus --apply
"""

import argparse
import copy
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

from lxml import etree

# Reuse the validator's normalize + extract logic so equivalence stays in sync.
_THIS = Path(__file__).resolve()
sys.path.insert(0, str(_THIS.parents[1] / "validation"))
if str(_THIS.parents[2]) not in sys.path:
    sys.path.insert(0, str(_THIS.parents[2]))
from QC.corpus_counts import is_reproduction_path  # noqa: E402
from QC.xml_forms import find_base_form  # noqa: E402
from validate_duplicate_sentences import (  # noqa: E402
    is_bare_root_record,
    normalize_for_comparison,
    normalize_gloss_for_comparison,
)


# ---------------------------------------------------------------------------
# Planning
# ---------------------------------------------------------------------------

def _extract_sentences_lxml(xml_path: str, kind_of: str):
    """Return [(s_id, key), ...] where the key is (FORM text, TRANSLs).

    Two sentences are the same sentence only when they say the same thing AND
    mean the same thing. Keying on the FORM alone deletes homophones: Blust's
    Thao dictionary has `a` the future marker and `a` the linking particle, one
    spelling and two words, and FORM-only equivalence silently merged them. In a
    dictionary that is the common case, not the corner case (maintainer,
    2026-09-11).

    Where the FORM matches and the TRANSL does not, this returns two different
    keys and neither is removed - validate_duplicate_sentences reports it SOFT,
    for a human to decide whether it is a homophone or one entry that should
    carry both glosses as ver="alt" (POL-025).
    """
    out = []
    try:
        root = etree.parse(xml_path).getroot()
    except etree.XMLSyntaxError as e:
        print(f"  WARNING: could not parse {xml_path}: {e}", file=sys.stderr)
        return out
    for s in root.iter("S"):
        sid = s.get("id", "")
        # The tier's BASE form, never a ver="alt" variant: two sentences
        # whose variants coincide are not duplicates of each other.
        child = find_base_form(s, kind_of)
        if child is not None:
            norm = normalize_for_comparison(child.text or "")
            if norm:
                if is_bare_root_record(s, root):
                    # A dictionary root with no definition is never a copy of
                    # another one (POL-065): keyed on its own id, it is kept.
                    out.append((sid, (norm, ("<root record>", sid))))
                else:
                    out.append((sid, (norm, sentence_meaning(s))))
    return out


def sentence_meaning(s) -> tuple:
    """Every TRANSL on this S, as a comparable, order-independent key."""
    return tuple(sorted(_transl_key(t) for t in s.findall("TRANSL")))


def _collect_xml_files(root_path: str):
    p = Path(root_path)
    if p.is_file() and p.suffix.lower() == ".xml":
        return [p]
    if not p.is_dir():
        return []
    # CodeAndDocs/ is reproduction material, never published data.
    return sorted(x for x in p.rglob("*.xml")
                  if not is_reproduction_path(x, p))


def plan_removals(root_path: str, scope: str = "file",
                  tier: str = "standard"):
    """Return a deterministic removal plan: (abs_file_path, s_id,
    survivor_abs_file_path, survivor_s_id) tuples.

    Within each duplicate group, the first occurrence by (file, s_id) sort
    order is kept; later occurrences are scheduled for removal.

    scope="file":   only consider duplicates inside the same file.
    scope="corpus": consider duplicates across every file under root_path.
    """
    if scope not in ("file", "corpus"):
        raise ValueError(f"scope must be 'file' or 'corpus', got {scope!r}")

    xml_files = _collect_xml_files(root_path)

    removals: list[tuple[str, str]] = []

    if scope == "file":
        for xml_path in xml_files:
            by_text: dict[tuple, list[str]] = defaultdict(list)
            for sid, norm in _extract_sentences_lxml(str(xml_path), tier):
                by_text[norm].append(sid)
            for norm, sids in by_text.items():
                if len(sids) < 2:
                    continue
                sorted_sids = sorted(sids, key=_s_id_sort_key)
                # Keep first, remove rest.
                abs_path = str(xml_path.resolve())
                for sid in sorted_sids[1:]:
                    removals.append((abs_path, sid, abs_path, sorted_sids[0]))
    else:
        # corpus scope: build (norm_text -> [(file, sid), ...]) over all files.
        by_text: dict[tuple, list[tuple[str, str]]] = defaultdict(list)
        for xml_path in xml_files:
            abs_path = str(xml_path.resolve())
            for sid, norm in _extract_sentences_lxml(str(xml_path), tier):
                by_text[norm].append((abs_path, sid))
        for norm, occs in by_text.items():
            if len(occs) < 2:
                continue
            sorted_occs = sorted(occs, key=lambda fs: (fs[0], _s_id_sort_key(fs[1])))
            # Keep first; schedule the rest for removal.
            keep_f, keep_sid = sorted_occs[0]
            for f, sid in sorted_occs[1:]:
                removals.append((f, sid, keep_f, keep_sid))

    # Stable global order: by file path, then by s_id sort key.
    removals.sort(key=lambda fs: (fs[0], _s_id_sort_key(fs[1])))
    return removals


def _s_id_sort_key(sid: str):
    """Sort 'S_2' before 'S_10' by parsing the trailing integer if present."""
    m = re.match(r"^(.*?)(\d+)$", sid)
    if m:
        prefix, n = m.group(1), int(m.group(2))
        return (prefix, n)
    return (sid, 0)


# ---------------------------------------------------------------------------
# Apply
# ---------------------------------------------------------------------------

_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def _transl_key(transl) -> tuple[str, tuple[str, ...]]:
    """This TRANSL's identity for equivalence, never for output.

    The gloss is keyed on its bag of words, so the same gloss typeset twice -
    a space after a slash, the alternates listed the other way round - is one
    key. See ``normalize_gloss_for_comparison`` for what that costs.

    Used twice, and both uses want the loose key: deciding whether two S are
    the same sentence, and deciding whether a removed S carried a gloss the
    survivor lacks. A survivor glossed ``move slightly, stir`` should not
    collect ``stir, move slightly`` as a ver="alt" variant of itself.
    """
    lang = (transl.get(_XML_LANG) or "").strip().lower()
    return (lang, normalize_gloss_for_comparison("".join(transl.itertext())))


def apply_removals(removals):
    """Mutate XML files in place: delete each removed (file, s_id), merging
    any of its TRANSLs the survivor lacks into the survivor as ``ver="alt"``
    (POL-025: alternative translations of the same sentence live in one S
    block; dropping a duplicate must not lose its distinct translations).

    Files are grouped so each XML is parsed and written at most twice
    (removal pass, then survivor-merge pass). Returns the number of TRANSLs
    merged.
    """
    by_file: dict[str, set[str]] = defaultdict(set)
    survivor_of: dict[tuple[str, str], tuple[str, str]] = {}
    for f, sid, keep_f, keep_sid in removals:
        by_file[f].add(sid)
        survivor_of[(f, sid)] = (keep_f, keep_sid)

    # Pass 1: remove duplicates, harvesting their TRANSLs for the survivor.
    pending: dict[tuple[str, str], list] = defaultdict(list)
    for f, sids_to_drop in by_file.items():
        try:
            tree = etree.parse(f)
        except etree.XMLSyntaxError as e:
            print(f"  WARNING: could not parse {f}: {e}", file=sys.stderr)
            continue
        root = tree.getroot()
        # Walk a list-copy because we mutate during iteration.
        for s in list(root.iter("S")):
            sid = s.get("id")
            if sid in sids_to_drop:
                key = survivor_of.get((f, sid))
                if key is not None:
                    pending[key].extend(
                        copy.deepcopy(t) for t in s.findall("TRANSL"))
                parent = s.getparent()
                if parent is not None:
                    parent.remove(s)
        tree.write(f, pretty_print=False, encoding="utf-8",
                   xml_declaration=True)

    # Pass 2: merge harvested TRANSLs into survivors (skipping ones the
    # survivor already has, by (lang, whitespace-normalized text)).
    merged = 0
    by_survivor_file: dict[str, dict[str, list]] = defaultdict(dict)
    for (keep_f, keep_sid), transls in pending.items():
        by_survivor_file[keep_f].setdefault(keep_sid, []).extend(transls)
    for f, per_sid in by_survivor_file.items():
        try:
            tree = etree.parse(f)
        except etree.XMLSyntaxError as e:
            print(f"  WARNING: could not parse survivor file {f}: {e}",
                  file=sys.stderr)
            continue
        root = tree.getroot()
        changed = False
        for s in root.iter("S"):
            transls = per_sid.get(s.get("id"))
            if not transls:
                continue
            have = {_transl_key(t) for t in s.findall("TRANSL")}
            for t in transls:
                key = _transl_key(t)
                if not key[1] or key in have:
                    continue
                t.set("ver", "alt")
                s.append(t)
                have.add(key)
                merged += 1
                changed = True
        if changed:
            tree.write(f, pretty_print=False, encoding="utf-8",
                       xml_declaration=True)
    return merged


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
    if not args.language:
        parser.error("For 'by_language', --language is required.")
    return args.corpora_path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Remove duplicate <S> elements from XML files. "
                    "Defaults to --dry-run; pass --apply to mutate files.",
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
    parser.add_argument("--scope", choices=["file", "corpus"], default="file",
                        help="Duplicate scope (default: file).  'file' removes only "
                             "within-file duplicates (HARD); 'corpus' also removes "
                             "cross-file duplicates within the corpus root.")
    parser.add_argument("--tier", default="standard",
                        choices=["standard", "original"],
                        help='Value of FORM @kindOf to compare (default: standard).')
    parser.add_argument("--apply", action="store_true",
                        help="Actually modify files.  Default behavior is "
                             "--dry-run (print plan only).")

    args = parser.parse_args(argv)
    scan_root = _resolve_scan_root(args, parser)

    if args.search_by == "by_language":
        corpora_root = Path(scan_root).resolve()
        plan = []
        for corpus_dir in sorted(corpora_root.iterdir()):
            if not corpus_dir.is_dir():
                continue
            xml_dir = corpus_dir / "XML" / args.language
            if not xml_dir.is_dir():
                continue
            plan.extend(plan_removals(str(xml_dir), scope=args.scope, tier=args.tier))
    else:
        plan = plan_removals(scan_root, scope=args.scope, tier=args.tier)

    if not plan:
        print("No duplicate <S> elements found to remove.")
        return 0

    if not args.apply:
        print(f"[dry-run] Would remove {len(plan)} duplicate <S> element(s):")
        for f, sid, keep_f, keep_sid in plan:
            where = keep_sid if keep_f == f else f"{keep_f}#{keep_sid}"
            print(f"  - {f}#{sid}  (duplicate of {where})")
        print("[dry-run] Re-run with --apply to actually modify files.")
        return 0

    print(f"Removing {len(plan)} duplicate <S> element(s)...")
    merged = apply_removals(plan)
    print(f"Done. Merged {merged} distinct TRANSL(s) into survivors as ver=\"alt\" (POL-025).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
