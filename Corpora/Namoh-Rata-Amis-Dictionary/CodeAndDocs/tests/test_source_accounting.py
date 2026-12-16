"""Every source unit is accounted for: emitted, or rejected with a reason.

A "complete" inventory that is complete only of itself is the defect this
test exists for (Seediq-Chang: 353 of 353 blocks "reviewed" while chapters 5
and 6 were never extracted). The test enumerates the SOURCE's own units and
checks that each is either in the published XML or in the rejected list, that
the two sets are disjoint, and that every rejection carries a reason. It skips
when the source is not on disk (a private PDF does not ship with the corpus).

Fill in the two functions marked TODO for this corpus's notion of a unit:
numbered examples, dictionary rows, verses, pages, spreadsheet rows.
"""
from pathlib import Path
import csv
import re

import pytest
from lxml import etree

HERE = Path(__file__).resolve().parent
CODE = HERE.parent                      # CodeAndDocs/
CORPUS = CODE.parent
SOURCE = CODE / "source" / "namoh_entries.jsonl"   # the committed page extract (tests/test_extract_pages.py checks it against the pages)
REJECTED = CODE / "rejected.tsv"        # unit<TAB>reason, written by generate_xml.py (unit = entry number, 1-based)
XML_DIR = CORPUS / "XML"


def source_units() -> set[str]:
    """Every entry of the extract, by its 1-based line number: the number generate_xml.py puts in
    each headword S id ("<file>-<number>")."""
    with SOURCE.open(encoding="utf-8") as f:
        return {str(n) for n, line in enumerate(f, 1) if line.strip()}


ENTRY_ID = re.compile(r"^[A-Za-z]+-(\d{5})$")


def emitted_units() -> set[str]:
    """Entry numbers of the headword S elements in XML/ (an entry written to two variety files
    counts once; placeholder roots "-R0001" and example sentences "-x1" are not entries)."""
    ids = set()
    for path in XML_DIR.rglob("*_headwords.xml"):
        for s in etree.parse(str(path)).iter("S"):
            m = ENTRY_ID.match(s.get("id"))
            if m:
                ids.add(str(int(m.group(1))))
    return ids


def rejected_units() -> dict[str, str]:
    if not REJECTED.exists():
        return {}
    with REJECTED.open(encoding="utf-8", newline="") as handle:
        return {row["unit"]: row["reason"] for row in csv.DictReader(handle, delimiter="\t")}


needs_source = pytest.mark.skipif(not SOURCE.exists(), reason="source not on disk (private)")


@needs_source
def test_every_source_unit_is_emitted_or_rejected():
    units = source_units()
    emitted, rejected = emitted_units(), rejected_units()
    # a sense the build split off as its own S (generate_xml.py step 0c) is "<entry>-v<m>", a derived word
    # with no entry of its own (step 0d) "<root entry>-d<m>", an "=" or 同 equivalent given its own entry
    # (step 0e) "<entry>-e<m>"; when it is
    # joined into another entry it is listed under that name. Its entry must be a source unit, and the
    # entry itself is still accounted for under its own number.
    split = {u for u in rejected if re.search(r"-[vdeo]\d+$", u)}
    bad_split = sorted(u for u in split if re.sub(r"-[vdeo]\d+$", "", u) not in units)
    assert not bad_split, f"split-off senses of entries not in the source: {bad_split[:10]}"
    rejected = {u: r for u, r in rejected.items() if u not in split}
    missing = sorted(units - emitted - set(rejected))
    assert not missing, f"{len(missing)} source units neither emitted nor rejected: {missing[:10]}"
    both = sorted(emitted & set(rejected))
    assert not both, f"emitted AND rejected: {both[:10]}"
    unknown = sorted((emitted | set(rejected)) - units)
    assert not unknown, f"not in the source at all: {unknown[:10]}"


def test_every_rejection_has_a_reason():
    empty = sorted(u for u, reason in rejected_units().items() if not reason.strip())
    assert not empty, f"rejected without a reason: {empty[:10]}"


@needs_source
def test_source_declares_the_same_extent():
    """The site's /statistics page (saved 2026-12-14 in Private/download/statistics.html) says the
    dictionary has 30,431 entries; the saved pages hold 30,420 (11 fewer; README says so). The 凡例
    says "約32,000個詞項" for the printed book."""
    n = len(source_units())
    print(f"extract: {n} entries; site statistics: 30431")
    assert n == 30420
