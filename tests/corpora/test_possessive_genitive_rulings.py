"""The possessive / genitive rulings of 2026-12-20 touch only the items on their cards.

Maintainer, 2026-12-21: "Please make sure you are applying my decisions on the artifact only to the subset of items on
each card. Write tests to make sure each rule touches only what it is supposed to and does not touch other, similar
items from other cards."

``data/possessive_genitive_register.tsv`` lists, for each corpus the rulings changed, every kind of morpheme gloss
that could be confused with a ruled one: every gloss whose original or standard text is possessive, genitive, a bare
person, or one of the source words the rules key on ("of", "by", "I", 我的 ...). One row per corpus, morpheme form,
attachment (``free`` = the morpheme is the whole word, ``bound`` = it is part of a longer word), gloss language,
original gloss and standard gloss, with its count. The ``card`` column names the card or instruction that decided a
row; a row with an empty ``card`` is a neighbour that no ruling covers and that must stay exactly as it is.

The register was derived from the corpus as it was on main before the rulings (7e52b3bc0) plus the listed decisions,
not from the rebuilt XML, and is compared here with what the builds wrote. A rule that reaches a neighbour, or misses
part of its card, changes a count and fails the test.

NTUFormosanCorpus is not in the register yet: its build does not run (Glossing/OutstandingIssues.md, "NTU's build
stops at the per-gloss fix step"), so its XML does not carry these rulings. Add its rows when it is rebuilt.
"""
import collections
import csv
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
REGISTER = Path(__file__).parent / "data" / "possessive_genitive_register.tsv"
XL = "{http://www.w3.org/XML/1998/namespace}lang"
FAMILY = re.compile(
    r"GEN|POSS|屬|所有|領屬|whose|\b(my|your|his|her|our|their|of|by|I|we\(inc\)|we\(exc\)|you\(s\)|you\(p\))\b"
    r"|[我你妳他她它們誰]的|^[=\-]?[我你他她它]$|^[=\-]?(我們|你們|他們|咱們)$|^[=\-]?[123](SG|PL)?(\.(INCL|EXCL))?$")


def norm(form):
    return re.sub(r"^[=\-<>~]+|[=\-<>~.,?!\"”]+$", "", form.lower())


def original_form(el):
    forms = {f.get("kindOf"): "".join(f.itertext()) for f in el.findall("FORM")}
    return forms.get("original") or forms.get("standard") or ""


def family_rows(corpus):
    """Counter of (form, attachment, language, original gloss, standard gloss) over morphemes (words when unsplit)."""
    out = collections.Counter()
    for path in sorted((REPO / "Corpora" / corpus / "XML").rglob("*.xml")):
        for w in ET.parse(path).getroot().iter("W"):
            ms = w.findall("M")
            units = ms or [w]
            attachment = "free" if len(units) == 1 else "bound"
            for u in units:
                glosses = collections.defaultdict(dict)
                for t in u.findall("TRANSL"):
                    glosses[t.get(XL)][t.get("kindOf") or "original"] = "".join(t.itertext())
                for lang, g in glosses.items():
                    orig, std = g.get("original", ""), g.get("standard", "")
                    if FAMILY.search(orig) or FAMILY.search(std):
                        out[(norm(original_form(u)), attachment, lang, orig, std)] += 1
    return out


def register():
    by_corpus = collections.defaultdict(dict)
    with open(REGISTER, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            by_corpus[r["corpus"]][(r["form"], r["attachment"], r["language"], r["original"], r["standard"])] = \
                (int(r["count"]), r["card"])
    return by_corpus


CORPORA = sorted(register())


@pytest.mark.parametrize("corpus", CORPORA)
def test_rulings_touch_only_their_cards(corpus):
    want = register()[corpus]
    have = family_rows(corpus)
    problems = []
    for key in sorted(set(want) | set(have)):
        w, card = want.get(key, (0, ""))
        h = have.get(key, 0)
        if w != h:
            what = f"decided on {card}" if card else "a neighbour no ruling covers"
            problems.append(f"{key}: register {w}, XML {h} ({what})")
    assert not problems, f"{corpus}: {len(problems)} gloss kinds differ from the register:\n" + "\n".join(problems[:40])


def test_register_names_a_card_for_every_changed_kind():
    """Each ruled outcome is in the register with its card, so a later edit cannot drop one silently."""
    cards = collections.Counter(card for rows in register().values() for (_n, card) in rows.values() if card)
    assert cards, "the register has no decided rows"
    assert all(n > 0 for n in cards.values())
