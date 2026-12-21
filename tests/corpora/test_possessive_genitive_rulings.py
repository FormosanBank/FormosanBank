"""The possessive / genitive rulings of 2026-12-20 and 2026-12-21 touch only the items on their cards.

Maintainer, 2026-12-21: "Please make sure you are applying my decisions on the artifact only to the subset of items on
each card. Write tests to make sure each rule touches only what it is supposed to and does not touch other, similar
items from other cards."

``data/possessive_genitive_register.tsv`` lists, for each corpus the rulings changed, every kind of morpheme gloss
that could be confused with a ruled one: every gloss whose original or standard text carries a case (possessive,
genitive, nominative, oblique, accusative, locative, dative, neutral, ergative, agent, or a Chinese 格 label), is a bare
person, one of the source words the rules key on ("of", "by", "I", 我的 ...), a modal (MOD / 情態) or a pronoun
labelled actor / undergoer (1SG.A, 3.U). One row per corpus, language of the
text (the file's ``xml:lang``), morpheme form,
attachment (see ``attachment`` below: ``free``, ``aux``, ``voice`` or ``other``), gloss language,
original gloss and standard gloss, with its count. The ``card`` column names the card or instruction that decided a
row; a row with an empty ``card`` is a neighbour that no ruling covers and that must stay exactly as it is.

The register was derived from the corpus as it was on main before the rulings (7e52b3bc0) plus the listed decisions,
not from the rebuilt XML, and is compared here with what the builds wrote. A rule that reaches a neighbour, or misses
part of its card, changes a count and fails the test.

For NTUFormosanCorpus the register holds the eight languages the rulings touched (Tsou, Kanakanavu, Rukai, Sakizaya,
Saisiyat, Seediq, Bunun, Kavalan); a corpus is compared only in the text languages its register rows name.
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
    r"GEN|POSS|CLIT|(?<![A-Za-z])(NOM|OBL|ACC|LOC|DAT|NEU|ERG|AGT)(?![A-Za-z])|格|屬|所有|領屬|whose|belong|\b(my|your|his|her|our|their|of|by|I|we\(inc\)|we\(exc\)|you\(s\)|you\(p\))\b"
    r"|[我你妳他她它們誰]的|^[=\-]?[我你他她它]$|^[=\-]?(我們|你們|他們|咱們)$|^[=\-]?[123](SG|PL)?(\.(INCL|EXCL))?$"
    # round 6 (2026-12-21): the modal glosses (POSS.MOD is "possible") and Wild & Lehmann's actor / undergoer pronouns
    r"|(?<![A-Za-z])MOD(?![A-Za-z])|情態|(?<![A-Za-z])[123](SG|PL|PI|PE)?\.[AU](?![A-Za-z])")


def norm(form):
    return re.sub(r"^[=\-<>~]+|[=\-<>~.,?!\"”]+$", "", form.lower())


def original_form(el):
    forms = {f.get("kindOf"): "".join(f.itertext()) for f in el.findall("FORM")}
    return forms.get("original") or forms.get("standard") or ""


AUX = re.compile(r"AUX|助動")
TSOU_AUX = re.compile(r"HAB|FUT|Fut|CFACT|NFAC|N-FUT|NAF")          # Tsou auxiliaries NTU glosses without AUX
VOICE = re.compile(r"(?<![A-Za-z])(AV|PV|LV|OV|NAF|UV|AF|PF|LF|IF|BF|RF)(?![A-Za-z])|焦")


def gloss_texts(el):
    return ["".join(t.itertext()) for t in el.findall("TRANSL")]


def attachment(units, unit, language):
    """What a morpheme is attached to, read from the glosses of the other morphemes of its word (the classes the
    decision cards use; a rule limited to one class must not reach another):

    free   the morpheme is the whole word
    aux    another morpheme of the word is glossed as an auxiliary: AUX / 助動 in any gloss; in Tsou (``tsu``) also a
           morpheme whose whole gloss is HAB, FUT, CFACT, NFAC, N-FUT or NAF
    voice  no auxiliary, and another morpheme carries a voice code (AV PV LV OV NAF UV, the sources' AF PF LF IF BF
           RF, or a Chinese label with 焦)
    other  attached to a word with neither
    """
    if len(units) == 1:
        return "free"
    others = [g for u in units if u is not unit for g in gloss_texts(u)]
    if any(AUX.search(g) for g in others) or (language == "tsu" and any(TSOU_AUX.fullmatch(g) for g in others)):
        return "aux"
    if any(VOICE.search(g) for g in others):
        return "voice"
    return "other"


def family_rows(corpus):
    """Counter of (text language, form, attachment, gloss language, original gloss, standard gloss) over morphemes
    (words when unsplit)."""
    out = collections.Counter()
    for path in sorted((REPO / "Corpora" / corpus / "XML").rglob("*.xml")):
        root = ET.parse(path).getroot()
        language = root.get(XL)
        for w in root.iter("W"):
            ms = w.findall("M")
            units = ms or [w]
            for u in units:
                where = attachment(units, u, language)
                glosses = collections.defaultdict(dict)
                for t in u.findall("TRANSL"):
                    glosses[t.get(XL)][t.get("kindOf") or "original"] = "".join(t.itertext())
                for lang, g in glosses.items():
                    orig, std = g.get("original", ""), g.get("standard", "")
                    if FAMILY.search(orig) or FAMILY.search(std):
                        out[(language, norm(original_form(u)), where, lang, orig, std)] += 1
    return out


def register():
    by_corpus = collections.defaultdict(dict)
    with open(REGISTER, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            by_corpus[r["corpus"]][(r["text"], r["form"], r["attachment"], r["language"], r["original"], r["standard"])] = \
                (int(r["count"]), r["card"])
    return by_corpus


CORPORA = sorted(register())


@pytest.mark.parametrize("corpus", CORPORA)
def test_rulings_touch_only_their_cards(corpus):
    want = register()[corpus]
    texts = {key[0] for key in want}
    have = {key: n for key, n in family_rows(corpus).items() if key[0] in texts}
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


def _word(*morphemes):
    """A W element with one M per (form, {language: gloss}) pair, standard glosses only."""
    w = ET.Element("W")
    for form, glosses in morphemes:
        m = ET.SubElement(w, "M")
        ET.SubElement(m, "FORM", {"kindOf": "original"}).text = form
        for lang, text in glosses.items():
            ET.SubElement(m, "TRANSL", {XL: lang, "kindOf": "standard"}).text = text
    return w.findall("M")


@pytest.mark.parametrize("language, morphemes, index, expected", [
    ("tsu", [("su", {"eng": "2SG"})], 0, "free"),
    ("tsu", [("o", {"eng": "AUX.NAF", "zho": "AUX.NAF"}), ("su", {"eng": "2SG.GEN"})], 1, "aux"),
    ("trv", [("wada", {"zho": "助動詞"}), ("na", {"zho": "3SG.GEN"})], 1, "aux"),
    ("tsu", [("mo", {"eng": "HAB"}), ("si", {"eng": "3SG.GEN"})], 1, "aux"),            # Tsou: bare HAB is an auxiliary
    ("xnb", [("mo", {"eng": "HAB"}), ("si", {"eng": "3SG.GEN"})], 1, "other"),          # ... but only in Tsou
    ("tsu", [("te", {"eng": "HAB.go"}), ("si", {"eng": "3SG.GEN"})], 1, "other"),       # whole gloss must be the code
    ("xnb", [("ala", {"eng": "take"}), ("ən", {"eng": "PV"}), ("kiai", {"eng": "3.GEN"})], 2, "voice"),
    ("ckv", [("pukun", {"zho": "打"}), ("an", {"zho": "PF"}), ("na", {"zho": "他"})], 2, "voice"),
    ("xsy", [("kita'", {"zho": "看"}), ("en", {"zho": "受事焦點"}), ("nisia", {"zho": "3SG.GEN"})], 2, "voice"),
    ("tsu", [("o", {"eng": "AUX.NAF"}), ("su", {"eng": "2SG.GEN"})], 0, "other"),       # the auxiliary itself
    ("tsu", [("i", {"eng": "AUX.NAF"}), ("a", {"eng": "PV"}), ("si", {"eng": "3SG.GEN"})], 2, "aux"),  # aux wins
    ("xnb", [("manu", {"eng": "child"}), ("maku", {"eng": "1SG.GEN"})], 1, "other"),
    ("xnb", [("PAVE", {"eng": "pave"}), ("in", {"eng": "3.GEN"})], 1, "other"),         # AV inside a word is no code
])
def test_attachment_classes(language, morphemes, index, expected):
    units = _word(*morphemes)
    assert attachment(units, units[index], language) == expected
