"""Build-time staleness check for the hand-written double-duty glosses page.

The page (docs/site/en-us/standardization/double-duty-glosses.md) documents every
conversion that expands a gloss into a compound code (an X -> X.Y rule, e.g.
PFV -> PFV.PV). The conversion rules are the source of truth, so this check scans
every Glossing/ConversionTables/*.rules.tsv for CONTEXT-CONVERT targets containing
a "." and fails the site build when a (corpus, expanded code) pair has no mention
in the page section that covers that code. It checks presence only — the page's
counts are hand-measured and are NOT validated (the page's own banner covers that).
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

PAGE = Path("docs/site/en-us/standardization/double-duty-glosses.md")
CONVERSION_TABLES = Path("Glossing/ConversionTables")
TARGET_PREFIX = "CONTEXT-CONVERT→"


def expansion_pairs(repository_root: Path) -> set[tuple[str, str]]:
    """(corpus, expanded code) for every X -> X.Y rule in the conversion tables."""
    pairs: set[tuple[str, str]] = set()
    for path in sorted((repository_root / CONVERSION_TABLES).glob("*.rules.tsv")):
        corpus = path.name.removesuffix(".rules.tsv")
        with path.open(encoding="utf-8") as handle:
            for row in csv.DictReader(handle, delimiter="\t"):
                target = (row.get("replacement") or "").strip()
                if target.startswith(TARGET_PREFIX) and "." in target:
                    pairs.add((corpus, target.removeprefix(TARGET_PREFIX)))
    return pairs


def check_double_duty_page(repository_root: Path) -> None:
    """Raise if any expansion family in the rules files is missing from the page."""
    page = (repository_root / PAGE).read_text(encoding="utf-8")
    sections = re.split(r"^#{2,3} ", page, flags=re.MULTILINE)
    missing = sorted(
        (corpus, code)
        for corpus, code in expansion_pairs(repository_root)
        if not any(code in section and corpus in section for section in sections)
    )
    if missing:
        listing = "\n".join(f"  {corpus}: -> {code}" for corpus, code in missing)
        raise ValueError(
            "Expansion rules exist that the double-duty glosses page does not mention.\n"
            f"Add each to the matching section of {PAGE}\n"
            "(corpus name and expanded code in the same section), with its word count,\n"
            "and refresh the page's 'Last updated' date:\n" + listing
        )
