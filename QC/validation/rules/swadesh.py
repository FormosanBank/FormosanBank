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

LANGUAGE_ALIASES = {"cmn": "zho", "zh": "zho", "en": "eng"}
THRESHOLD = 0.8  # maintainer, 2026-12-13: "highly similar (>80% overlap)"
# Maintainer, ePark decision page round 10, 2026-12-15: card r10-v176 chose "B. Divide by the
# shorter translation", note "But drop to/a/an/the/be/of and parentheses from English."; card
# r10-v176-lang chose "Every translation language, each compared with itself".
ENGLISH_STOPWORDS = {"to", "a", "an", "the", "be", "of"}

_ID = re.compile(r"^([a-z0-9]+(?:-[a-z0-9]+)*):(\S+)$")
_PARENS = re.compile(r"\([^()]*\)|（[^（）]*）")


@dataclass(frozen=True)
class Item:
    """One S or W that carries a swadesh_id, with its translations by language.

    translations maps a language code (cmn/zh folded into zho, en into eng)
    to that language's translations, the plain one first.
    """
    swadesh_id: str
    path: Path
    location: str
    translations: tuple[tuple[str, tuple[str, ...]], ...]
    several: bool = False   # the S or W carries other ids too: its first translation may be another meaning's


def language(code: str) -> str:
    """The language a TRANSL xml:lang names, with cmn/zh read as zho and en as eng."""
    return LANGUAGE_ALIASES.get(code, code)


def _is_character_script(c: str) -> bool:
    name = unicodedata.name(c, "")
    return name.startswith(("CJK", "HIRAGANA", "KATAKANA", "HANGUL"))


def units(text: str, lang: str) -> list[str]:
    """What overlap counts in one translation.

    Text written in Chinese, Japanese or Korean script: one unit per letter or
    digit. Anything else: one unit per lower-cased word. English drops
    to/a/an/the/be/of and anything in parentheses first.
    """
    if lang == "eng":
        text = _PARENS.sub(" ", text)
    if any(_is_character_script(c) for c in text):
        return [c for c in text if unicodedata.category(c)[0] in "LN"]
    words = re.findall(r"[^\W_]+(?:'[^\W_]+)?", text.lower())
    if lang == "eng":
        words = [w for w in words if w not in ENGLISH_STOPWORDS]
    return words


def overlap(a: list[str], b: list[str]) -> float | None:
    """Shared units (counted with repeats) over the shorter side; None if either is empty."""
    if not a or not b:
        return None
    shared = sum((Counter(a) & Counter(b)).values())
    return shared / min(len(a), len(b))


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
    """V176 SOFT: in at least one language, an item's translation overlaps at least 80% with that language's most common translation among the items sharing its swadesh_id (POL-069).

    Each language is compared only with itself. The score is the shared units
    over the shorter of the two (see units()). An item is flagged when it has a
    translation in a language that other items of its id also have, and no
    such language reaches 80%. Items with no such language, and ids carried by
    one item only, are not checked. An item whose S or W carries several ids
    (one per meaning) counts each of its translations towards the most common
    one, since its first translation may belong to another of its ids.
    """
    by_id: dict[str, list[Item]] = {}
    for item in items:
        by_id.setdefault(item.swadesh_id, []).append(item)
    findings: list[Finding] = []
    for sid, group in sorted(by_id.items()):
        if len(group) < 2:
            continue
        texts: dict[str, Counter] = {}
        for item in group:
            for lang, ts in item.translations:
                # an item with several ids offers every translation: its first may belong to another id
                for t in (ts if item.several else ts[:1]):
                    key = " ".join(units(t, lang))
                    if key:
                        texts.setdefault(lang, Counter())[key] += 1
        modes = {lang: (c.most_common(1)[0][0].split(" ")) for lang, c in texts.items()}
        for item in group:
            scores, shown = {}, {}
            for lang, ts in item.translations:
                if lang not in modes:
                    continue
                values = [v for v in (overlap(units(t, lang), modes[lang]) for t in ts) if v is not None]
                if values:
                    scores[lang] = max(values)
                    shown[lang] = ts[0]
            if not scores or max(scores.values()) >= THRESHOLD:
                continue
            sep = lambda lang: "" if all(len(u) == 1 for u in modes[lang]) and any(
                _is_character_script(c) for c in "".join(modes[lang])) else " "
            detail = "; ".join(f"{lang} {shown[lang]!r} vs most common "
                               f"{sep(lang).join(modes[lang])!r} = {scores[lang]:.0%}"
                               for lang in sorted(scores))
            findings.append(Finding(
                rule_id="V176", severity=Severity.SOFT,
                message=f"swadesh_id={sid!r}: translation below 80% overlap ({detail}) (POL-069)",
                path=item.path, location=item.location))
    return findings


CROSS_FILE_RULES: list = [v175_swadesh_registry_valid, v176_swadesh_translations_agree]
