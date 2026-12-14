"""swadesh_id rules (POL-069), run by QC/validation/validate_swadesh.py.

These rules look at the registry and at every item in the bank that carries
a swadesh_id, not at one file, so they live apart from validate_xml's
per-file rules. V174 (every id used is registered) is per-file and lives in
rules/hard.py.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from QC.validation._finding import Finding, Severity

MANDARIN = {"zho", "cmn", "zh"}
ENGLISH = {"eng", "en"}
THRESHOLD = 0.8  # maintainer, 2026-12-13: "highly similar (>80% overlap)"

_ID = re.compile(r"^([a-z0-9]+(?:-[a-z0-9]+)*):(\S+)$")


@dataclass(frozen=True)
class Item:
    """One S or W that carries a swadesh_id."""
    swadesh_id: str
    path: Path
    location: str
    mandarin: tuple[str, ...]
    english: tuple[str, ...]


def mandarin_units(text: str) -> list[str]:
    """The letters and digits of a Mandarin translation, one unit per character."""
    return [c for c in text if unicodedata.category(c)[0] in "LN"]


def english_units(text: str) -> list[str]:
    """The lower-cased words of an English translation."""
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", text.lower())


def overlap(a: list[str], b: list[str]) -> float | None:
    """Shared units (counted with repeats) over the longer side; None if either is empty."""
    if not a or not b:
        return None
    shared = sum((Counter(a) & Counter(b)).values())
    return shared / max(len(a), len(b))


def v175_swadesh_registry_valid(
    registry_rows: list[dict[str, str]],
    set_rows: list[dict[str, str]],
) -> list[Finding]:
    """V175 HARD: the registry lists each swadesh_id once, as `<set>:<key>`, with its set in swadesh_sets.tsv (POL-069)."""
    findings: list[Finding] = []
    sets = {r["set"] for r in set_rows}
    seen: dict[str, str] = {}
    for r in registry_rows:
        sid, line = r["swadesh_id"], r["_line"]
        where = f"swadesh_registry.tsv line {line}"
        problem = None
        match = _ID.match(sid)
        if sid in seen:
            problem = f"{sid!r} is listed again (first at line {seen[sid]})"
        elif match is None:
            problem = f"{sid!r} is not of the form <set>:<key>"
        elif match.group(1) != r["set"]:
            problem = f"{sid!r} begins with a set other than its set column {r['set']!r}"
        elif r["set"] not in sets:
            problem = f"set {r['set']!r} is not in swadesh_sets.tsv"
        elif not r["label"]:
            problem = f"{sid!r} has no label"
        seen.setdefault(sid, line)
        if problem:
            findings.append(Finding(rule_id="V175", severity=Severity.HARD,
                                    message=problem + " (POL-069)",
                                    path=Path("QC/validation/swadesh_registry.tsv"),
                                    location=where))
    return findings


def v176_swadesh_translations_agree(items: list[Item]) -> list[Finding]:
    """V176 SOFT: an item's Mandarin or English translation overlaps at least 80% with the most common one among the items sharing its swadesh_id (POL-069).

    Mandarin is compared character by character, English word by word; the
    score is the shared units over the longer of the two. An item is flagged
    when it has a translation in at least one of the two languages and none
    of them reaches 80%. Items with neither language, and ids carried by one
    item only, are not checked.
    """
    by_id: dict[str, list[Item]] = {}
    for item in items:
        by_id.setdefault(item.swadesh_id, []).append(item)
    findings: list[Finding] = []
    for sid, group in sorted(by_id.items()):
        if len(group) < 2:
            continue
        modes = {}
        for name, attr, units in (("Mandarin", "mandarin", mandarin_units),
                                  ("English", "english", english_units)):
            counts = Counter(" ".join(units(getattr(i, attr)[0]))
                             for i in group if getattr(i, attr))
            counts.pop("", None)
            if counts:
                modes[name] = (attr, units, counts.most_common(1)[0][0].split(" "))
        for item in group:
            scores = {}
            for name, (attr, units, mode) in modes.items():
                values = [overlap(units(t), mode) for t in getattr(item, attr)]
                values = [v for v in values if v is not None]
                if values:
                    scores[name] = max(values)
            if not scores or max(scores.values()) >= THRESHOLD:
                continue
            detail = "; ".join(
                f"{name} {getattr(item, modes[name][0])[0]!r} vs most common "
                f"{''.join(modes[name][2]) if name == 'Mandarin' else ' '.join(modes[name][2])!r}"
                f" = {scores[name]:.0%}" for name in scores)
            findings.append(Finding(
                rule_id="V176", severity=Severity.SOFT,
                message=f"swadesh_id={sid!r}: translation below 80% overlap ({detail}) (POL-069)",
                path=item.path, location=item.location))
    return findings


CROSS_FILE_RULES: list = [v175_swadesh_registry_valid, v176_swadesh_translations_agree]
