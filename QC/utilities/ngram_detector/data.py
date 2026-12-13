"""Documents for the three tasks.

* ``dialect``: the labelled documents of one in-scope language, exactly as the
  existing dialect detector sees them (same loader, same training exclusions,
  same label reconciliation), so the two classifiers are compared on identical
  documents and folds.
* ``language``: every TEXT with a standard tier whose ``xml:lang`` is in
  languages.csv, labelled with its language; ``trv`` + ``dialect="Truku"`` is
  Truku and any other ``trv`` is Seediq (the bank-wide rule).
* ``fine``: the same documents, labelled ``<Language>/<Dialect>``; documents with
  no dialect or ``dialect="unknown"`` have no fine label and are left out.
"""
from __future__ import annotations

import fnmatch
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from QC.corpus_counts import LANG_CODE_TO_NAME, is_reproduction_path, resolve_language
from QC.utilities.dialect_detector import candidates
from QC.utilities.dialect_detector.data import (
    extract_standard_text, iter_labeled_documents, load_training_exclusions, xml_lang,
)

UNLABELED = {"", "unknown"}


@dataclass(frozen=True)
class Doc:
    path: Path
    language: str          # resolved language name (Truku split out of trv)
    dialect: str | None    # reconciled dialect, or None when missing/unknown
    text: str

    @property
    def fine_label(self) -> str | None:
        return None if self.dialect is None else f"{self.language}/{self.dialect}"


def dialect_docs(corpora_path: Path, lang_code: str):
    """The existing detector's (kept, dropped) LabeledDoc lists for one language."""
    return iter_labeled_documents(Path(corpora_path), lang_code)


def all_docs(corpora_path: Path, exclusions: list[str] | None = None) -> list[Doc]:
    corpora_path = Path(corpora_path)
    if exclusions is None:
        exclusions = load_training_exclusions()
    out: list[Doc] = []
    for p in sorted(corpora_path.rglob("*.xml")):
        if is_reproduction_path(p, root=corpora_path):
            continue
        try:
            root = ET.parse(p).getroot()
        except ET.ParseError:
            continue
        if root.tag != "TEXT":
            continue
        lc = xml_lang(root)
        if lc not in LANG_CODE_TO_NAME:
            continue
        rel = p.relative_to(corpora_path).as_posix()
        if any(fnmatch.fnmatchcase(rel, pat) for pat in exclusions):
            continue
        text = extract_standard_text(root)
        if not text:
            continue
        raw = (root.get("dialect") or "").strip()
        language = resolve_language(lc, raw) or LANG_CODE_TO_NAME[lc]
        dialect: str | None
        if raw in UNLABELED:
            dialect = None
        else:
            cands = candidates.candidate_dialects(lc)
            dialect = candidates.reconcile_label(raw, cands) if cands else raw
            if dialect is None:
                dialect = raw
        out.append(Doc(p, language, dialect, text))
    return out
