"""Language-agnostic tokenisation for the two n-gram views.

Words: casefolded runs of word characters plus the punctuation marks that are
letters in at least one Ortho113 orthography (``'`` glottal stop in most
languages, ``^`` and ``:`` in Amis/Saisiyat, ``_`` in Atayal/Rukai, ``-`` in
Bunun/Thao). One regex for every language, because the language detector does
not know the language of the text it is given.

Characters: the casefolded characters of the words, with a single space between
words, so character n-grams see word boundaries (a word-initial ``ng`` and a
word-final ``ng`` are different evidence).
"""
from __future__ import annotations

import re

_WORD_RE = re.compile(r"[\w'^:_\-]+", re.UNICODE)
WORD_SEP = "\x1f"   # joins the tokens of a word n-gram type; never appears in text
BOUNDARY = " "


def word_tokens(text: str) -> list[str]:
    return _WORD_RE.findall(text.casefold())


def char_tokens(words: list[str]) -> list[str]:
    """Characters of the words with one BOUNDARY between words."""
    return list(BOUNDARY.join(words))
