"""Tokenisation for the two n-gram views.

Words: casefolded runs of word characters plus the punctuation marks that are
letters, or parts of letters, in the orthography table of the language being
classified: the apostrophe (glottal stop) in most languages, ``^`` and ``:`` in
Amis, ``:`` in Saisiyat, ``-`` in Bunun and Thao, ``.`` in Thao (``l.h``,
``t.h``). Atayal's and Rukai's ``_`` needs no rule: it is a word character
already. Marks that can also end a sentence (``- .``) are accepted only between
word characters, so ``kmala.`` is still the word ``kmala``. When the language
is known (dialect task) only its own marks count; the language detector, which
does not know the language, uses the union over all tables.

Characters: the casefolded characters of the words, with a single space between
words, so character n-grams see word boundaries.
"""
from __future__ import annotations

import csv
import re
import string
from pathlib import Path

WORD_SEP = "\x1f"   # joins the tokens of a word n-gram type; never appears in text
BOUNDARY = " "

# Marks that may sit at a word's edge, and marks allowed only inside a word.
EDGE_MARKS = "'^:"
INNER_MARKS = "_-."


def letter_marks(tsv_path: Path) -> str:
    """Punctuation characters that occur inside the letters of one Ortho113
    table ('' if the table is missing)."""
    tsv_path = Path(tsv_path)
    if not tsv_path.exists():
        return ""
    marks: set[str] = set()
    with open(tsv_path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        col = next((c for c in (reader.fieldnames or []) if c in ("letter", "letters")), None)
        if col is None:
            return ""
        for row in reader:
            for ch in row.get(col) or "":
                if ch in string.punctuation:
                    marks.add(ch)
    return "".join(sorted(marks))


def all_letter_marks(orthographies_path: Path) -> str:
    """Union of letter_marks over every <Language>.tsv in the folder."""
    marks: set[str] = set()
    for p in sorted(Path(orthographies_path).glob("*.tsv")):
        if ".rules." in p.name:
            continue
        marks.update(letter_marks(p))
    return "".join(sorted(marks))


def word_regex(marks: str | None) -> re.Pattern:
    """Regex for one word given the marks that count as letters. `None` means
    the union of every known mark."""
    if marks is None:
        marks = EDGE_MARKS + INNER_MARKS
    edge = re.escape("".join(m for m in EDGE_MARKS if m in marks))
    inner = re.escape("".join(m for m in INNER_MARKS if m in marks))
    core = rf"[\w{edge}]+"
    if inner:
        return re.compile(rf"{core}(?:[{inner}]{core})*", re.UNICODE)
    return re.compile(core, re.UNICODE)


_DEFAULT_RE = word_regex(None)


def word_tokens(text: str, pattern: re.Pattern | None = None) -> list[str]:
    return (pattern or _DEFAULT_RE).findall(text.casefold())


def char_tokens(words: list[str]) -> list[str]:
    """Characters of the words with one BOUNDARY between words."""
    return list(BOUNDARY.join(words))
