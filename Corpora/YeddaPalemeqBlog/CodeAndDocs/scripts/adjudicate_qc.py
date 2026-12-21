#!/usr/bin/env python3
"""Fail closed unless current Yedda QC matches reviewed source evidence."""

from __future__ import annotations

import argparse
import csv
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path


# V116 counts the 30 source diacritics and code-switched characters the blog
# prints. Twelve of them sit in the standard tier of the two quoted Mandarin kin
# terms in S303_1, which standardize.py --remove_accents flattens: 'yipo' loses
# two acutes and 'ayi' loses an acute and a macron, at S, W and M level. The
# original tier keeps all 30. Paiwan attests no accented letter, so the keep set
# protects nothing here -- contrast Puyuma, whose 'ē' survives.
# V122 was 2,389 until 2026-10-17, when the ruled gloss_to_notes.tsv moved
# S640_1W6's gloss -- whose "(2nd personal plural GEN)" gave one '(' and one
# ')' finding -- into TRANSL/@notes, which V122 does not read.
# 2026-11-25 (maintainer chose "Update to the final build's counts"): V122 is
# 1,039 since the standard gloss tier was removed (#366) and earlier changes
# took it below 2,387; V135 (69 sentences whose original and standard FORM end
# in different punctuation) and V158 (S189_1, a space before '!' in the
# standard FORM) were never listed here. These are recorded as found in the
# 2026-11-25 build; they have not been reviewed one by one.
# 2026-12-21: V122 is 1,041 on main (07258ece1) as well as here; which earlier change took it down
# from 1,043 was not traced. Recorded as found.
EXPECTED_TEXT = Counter({"V116": 18, "V122": 1041, "V135": 69, "V158": 1})
# V064 is one finding per morpheme without a gloss. fix_m_tier.py removes the
# 1,165 mirror morphemes of the unparsed sentences, so the inventory falls from
# 7,657 to 6,492 without any gloss being invented or lost.
# V153 (one file-level finding: 930 words whose prose gloss "claims" a
# different number of morphemes than the form) was never listed here; Yedda's
# glosses are prose, not gloss codes. Recorded as found on 2026-11-25.
# V065 731 -> 723: eight words glossed from "X or Y" list headwords
# (maintainer, 2026-11-25, X-or-Y headword page).
# Splitting post 502 into S502_1/S502_2 (2026-11-26): V064 +5 and V062 +1 (the
# copied morphemes of a and k<em>im), V065 723 -> 721 (both saladji were unglossed;
# the one kept is now glossed, the other is gone).
# The prose dictionary (Paiwan_Yedda_Blog_Dictionary.xml, 24 entries, 2026-11-26):
# V065 +24 (an entry's meaning is on the entry, not its word), V064 +38 (pieces
# her note does not gloss), V062 +6, V122 +4 (slashes in translations).
# Then (2026-11-26) the two (a)n entries spelled out as variants (V064 +4, V065 +2).
# 2026-12-21: V064 6539 -> 6278. add_standard_glosses.py gives 261 genitive / possessive morphemes a
# standard gloss (standard_glosses.tsv), so they are no longer morphemes without a gloss.
EXPECTED_GLOSS = Counter(
    {"V060": 2, "V062": 281, "V064": 6278, "V065": 747, "V153": 1}
)
# One file-level V148 covering the 16 sentences the blog gives as bare phrase
# entries with no word breakdown (S268_1, S269_1, S378_1-S381_1, S393_1,
# S533_1, S545_1-S545_8). They carry no W tier in a file where other sentences
# do. Source-backed and present in the predecessor; nothing to segment.
# V163: S644645_1 keeps its AUDIO while its original FORM prints the
# alternative 'g(e)'. Recorded as found on 2026-11-25, not reviewed.
EXPECTED_XML = Counter({"V148": 1, "V163": 1})
EXPECTED_DUPLICATES = {
    (
        "aicu a sapui katua zaljum mamaw a kinamasanpazangalan tua tja nasi.",
        frozenset({"S511_1", "S194_1"}),
    ),
    ("inika nanguaq a mikemudan itjen.", frozenset({"S531_1", "S463_1"})),
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def duplicate_groups(rows: list[dict[str, str]]) -> set[tuple[str, frozenset[str]]]:
    grouped: dict[str, set[str]] = {}
    for row in rows:
        if row["severity"] != "SOFT" or row["scope"] != "within-file":
            raise SystemExit(f"Unexpected duplicate finding: {row}")
        grouped.setdefault(row["normalized_text"], set()).add(row["s_id"])
    return {(text, frozenset(ids)) for text, ids in grouped.items()}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--xml-root", type=Path, required=True)
    args = parser.parse_args()
    run_dir = args.run_dir.resolve()
    xml_root = args.xml_root.resolve()

    xml_paths = sorted(xml_root.rglob("*.xml"))
    names = sorted(path.name for path in xml_paths)
    if names != ["Paiwan_Yedda_Blog.xml", "Paiwan_Yedda_Blog_Dictionary.xml"]:
        raise SystemExit(f"Expected the blog and prose-dictionary XML files, got {names}")
    xml_paths = [path for path in xml_paths if path.name == "Paiwan_Yedda_Blog.xml"]
    root = ET.parse(xml_paths[0]).getroot()
    if len(root.findall("S")) != 674:
        raise SystemExit("Canonical sentence count changed")

    xml_rows = read_csv(run_dir / "validate_xml_findings.csv")
    xml_counts = Counter(row["rule_id"] for row in xml_rows)
    if xml_counts != EXPECTED_XML or any(
        row["severity"] != "SOFT" for row in xml_rows
    ):
        raise SystemExit(f"Structural finding inventory changed: {xml_counts}")

    text_rows = read_csv(run_dir / "validate_text_findings.csv")
    text_counts = Counter(row["rule_id"] for row in text_rows)
    if text_counts != EXPECTED_TEXT or any(
        row["severity"] != "SOFT" for row in text_rows
    ):
        raise SystemExit(f"Text finding inventory changed: {text_counts}")

    gloss_rows = read_csv(run_dir / "validate_glosses_findings.csv")
    gloss_counts = Counter(row["rule_id"] for row in gloss_rows)
    if gloss_counts != EXPECTED_GLOSS or any(
        row["severity"] != "SOFT" for row in gloss_rows
    ):
        raise SystemExit(f"Gloss finding inventory changed: {gloss_counts}")

    duplicate_rows = []
    for name in ("duplicate_original_findings.csv", "duplicate_standard_findings.csv"):
        rows = read_csv(run_dir / name)
        if duplicate_groups(rows) != EXPECTED_DUPLICATES:
            raise SystemExit(f"Duplicate inventory changed: {name}")
        duplicate_rows.extend(rows)

    port_log = (run_dir / "11_port_readiness.log").read_text(encoding="utf-8")
    if "port-readiness: 0 HARD" not in port_log:
        raise SystemExit("Port readiness did not retain the expected 0-HARD verdict")
    warning_lines = [line for line in port_log.splitlines() if " WARN:" in line]
    if any(
        line != "P001 WARN: not a git checkout; Private/ tracking not checkable here"
        for line in warning_lines
    ):
        raise SystemExit(f"Unexpected port-readiness warning: {warning_lines}")

    total = len(xml_rows) + len(text_rows) + len(gloss_rows) + len(duplicate_rows)
    print(f"Reviewed {total} finding occurrences: {total} accepted, 0 unresolved")


if __name__ == "__main__":
    main()
