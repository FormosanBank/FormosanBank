"""Pronoun person-number labels in the standard gloss tier (maintainer 2026-11-27, pronoun glosses page
NSfDfqWnj1j6R3vhD2ei3x: "I prefer 2SG and 2PL to you.SG and you.PL. Same for 1SG and 1PL and 3SG and 3PL. Can we apply
anywhere we've standardized differently so far?"; round 2: "Periods: 1PL.INCL / 1PL.EXCL").

Two kinds of check, per corpus, on the published XML:
  converted  -- no old spelling the rulings convert is left, outside glosses the tool copies whole (residue: a
                parenthesis it does not handle, e.g. "(spend.the.night)-we", "=一下(客氣)=你.主格");
  kept       -- what was ruled to stay is still there: possessives (card p5 "These all go on undecided list, keep their
                original forms."), bare "you" (card p4 "you (number not stated) -> undecided"), self-glosses that only
                look like English pronouns (NTU "HE" = Tsou -he, "ME" = Kanakanavu me-, "US" = 美國; "I" glossing a
                morpheme i), and 其他 'other'.
One Hundred Paiwan Texts changed on 2026-12-12 (HPS bound-pronoun page WCePgX2z1LgZfq84wZh9d6): its possessives are
person-number + POSS in every dialect (round 1 "apply"; chat: "I'd like to use the Leipzig code for possessive, if any";
round 3 "Every dialect, 377"), and person-number comes before case (round 3: "Person-number first, and also flip HPS's
existing 737 nominatives (NOM.1SG → 1SG.NOM)"); so possessive words and case-first codes are now old spellings there.
Written before the conversion was applied (the maintainer: "When applying to things already standardized (if any),
please write some tests first to make sure the splash radius is exactly as expected.").
"""
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
XL = "{http://www.w3.org/XML/1998/namespace}lang"
SEP = r"(?:^|(?<=[.\-=<>~\s]))"          # start of an atom
END = r"(?=$|[.\-=<>~\s])"               # end of an atom


def atom(*xs):
    return re.compile(SEP + "(?:" + "|".join(re.escape(x) for x in xs) + ")" + END)


ZH_OLD = atom("我", "你", "他", "她", "我們", "你們", "他們", "她們", "咱們")
OLD = {
    "NTUFormosanCorpus": [atom("1S", "2S", "3S", "1P", "2P", "3P", "1PI"), re.compile(r"\b1P\((?:IN|EX|INCL|EXCL)\)"), ZH_OLD],
    "Amis-Pa-Verbs": [atom("1S", "2S", "3S", "1P", "2P", "3P")],
    "Huteson-Rukai-Survey": [atom("1S", "2S", "3S", "1P", "2P", "3P")],
    "RauDong": [re.compile(SEP + r"[123]\.[SP]" + END), ZH_OLD, atom("含", "除")],
    "ILCAA-Kanakanavu-Texts": [atom("1INCL", "1EXCL", "1.EXCL")],
    "Wild-Lehmann-Kanakanavu": [atom("1PI", "1PE")],
    "Naomi-Tsukida-Correlative-Clauses-Seediq": [atom("1PLIN", "1PLEX")],
    "HundredPaiwanStories": [atom("I", "3rd.pers", "my"), re.compile(r"\bwe\((?:INCL|EXCL|inc|exc)\)|\byou\((?:s|p)\)"),
                             re.compile(r"\byour\((?:s|p)\)|\bour\((?:INCL|EXCL|inc|exc)\)"),   # possessives, 2026-12-12
                             re.compile(SEP + r"(?:NOM|GEN|OBL|POSS)\.[123]")],                  # case first, 2026-12-12
    "WakelinTexts": [atom("I", "i", "me", "he", "him", "she", "they", "them", "we", "us")],
    "Li-Conjunction-Thao": [atom("I", "we", "you.pl")],
    "Song-Kanakanavu-Grammar": [ZH_OLD, atom("排除", "排除式", "包含式")],
    "Kavalan-Chang-Reference-Grammar": [ZH_OLD],
    "Seediq-Chang-Reference-Grammar": [ZH_OLD],
    "Nowbucyang-Truku-Thesis": [ZH_OLD],
    "Sakizaya-Affixes": [ZH_OLD, atom("包含式")],
}
KEPT = {   # (pattern, why) -- each must still occur in the standard tier
    "HundredPaiwanStories": [(atom("you"), "bare you (p4)")],
    # his / my / their / her on the clitics became 3SG.POSS, 1SG.POSS … on 2026-12-21 (possessive-vs-genitive page,
    # card tao-wak: "Convert all possessive pronouns in usual way (e.g., our -> 1PL.POSS)"); all 15 her were on those clitics
    "WakelinTexts": [(atom("you"), "bare you (p4)")],
    "NTUFormosanCorpus": [(atom("HE", "ME", "US"), "self-glosses, not pronouns"), (atom("I"), "I glossing a morpheme i"),
                          (re.compile("其他"), "其他 'other'"), (re.compile("我的|他的"), "possessive (p5)")],
    "ILCAA-Kanakanavu-Texts": [(atom("I"), "I glossing a morpheme i")],
}


@lru_cache(maxsize=None)
def standard_glosses(corpus):
    """(standard text, is residue) for every W/M standard gloss; residue = copied verbatim from the original and
    holding a parenthesis (the tool converts nothing in such a gloss)."""
    out = []
    for f in sorted((REPO / "Corpora" / corpus / "XML").rglob("*.xml")):
        for el in ET.parse(f).getroot().iter():
            if el.tag not in ("W", "M"):
                continue
            for t in el.findall("TRANSL"):
                if t.get("kindOf") != "standard":
                    continue
                s = "".join(t.itertext())
                orig = next(("".join(o.itertext()) for o in el.findall("TRANSL") if o.get("kindOf") == "original"
                             and o.get(XL) == t.get(XL) and o.get("ver") == t.get("ver")), None)
                out.append((s, s == orig and bool(re.search(r"[()（）]", s))))
    return out


@pytest.mark.parametrize("corpus", sorted(OLD))
def test_no_old_pronoun_spelling_is_left(corpus):
    left = [s for s, residue in standard_glosses(corpus) if not residue and any(p.search(s) for p in OLD[corpus])]
    assert left == [], f"{corpus}: {len(left)} standard glosses keep an old pronoun spelling, e.g. {left[:5]}"


@pytest.mark.parametrize("corpus", sorted(KEPT))
def test_ruled_exceptions_are_still_there(corpus):
    gl = [s for s, _ in standard_glosses(corpus)]
    for pat, why in KEPT[corpus]:
        assert any(pat.search(s) for s in gl), f"{corpus}: nothing left matching {pat.pattern} ({why})"


# One Hundred Paiwan Texts, 2026-12-12: exactly these word-level standard glosses, and the genitive labels only in
# Central and Northern texts (maintainer: "please apply these rules ONLY to dialects where we have a grammar for that
# dialect that justifies them"). Counts from the rebuild on 2026-12-12.
# 2026-12-20: ku "I" is 1SG.GEN in every text (maintainer, possessive-vs-genitive page, the five pwn-*-pron cards:
# "ku I->1SG should be I->1SG.GEN"); the dialect limit still holds for tja and nia.
HPS_EXPECTED = {
    "1SG.POSS": 95, "2SG.POSS": 84, "2PL.POSS": 48, "1PL.INCL.POSS": 104, "1PL.EXCL.POSS": 46,
    "1SG.GEN": 108, "1PL.INCL.GEN": 62, "1PL.EXCL.GEN": 15,
}


def test_hps_bound_pronoun_labels_counts_and_dialects():
    found, bad = {k: 0 for k in HPS_EXPECTED}, []
    for f in sorted((REPO / "Corpora" / "HundredPaiwanStories" / "XML").rglob("*.xml")):
        root = ET.parse(f).getroot()
        for s in root.iter("S"):
            dialect = s.get("dialect") or root.get("dialect")
            for w in s.iter("W"):
                for t in w.findall("TRANSL"):
                    text = "".join(t.itertext())
                    if t.get("kindOf") == "standard" and text in found:
                        found[text] += 1
                        if text.endswith(".GEN") and text != "1SG.GEN" and dialect not in ("Central", "Northern"):
                            bad.append((f.name, w.get("id"), text, dialect))
    assert found == HPS_EXPECTED
    assert bad == []


def test_hps_short_nominatives_ke_tje():
    """Round 4 (2026-12-12): "Yes: label these 7 as 1SG.NOM / 1PL.INCL.NOM" -- ke x5 in 079, tje x2 in 092S52; every
    other ke / tje keeps person-number only."""
    nom, other = [], []
    for f in sorted((REPO / "Corpora" / "HundredPaiwanStories" / "XML").rglob("*.xml")):
        for s in ET.parse(f).getroot().iter("S"):
            for w in s.iter("W"):
                form = (w.findtext("FORM") or "").lower()
                orig = [t.text for t in w.findall("TRANSL") if t.get("kindOf") == "original"]
                if form not in ("ke", "tje") or not orig or orig[0] not in ("I", "we(inc)"):
                    continue          # e.g. 092S52's other tje, glossed "do.at", is not the pronoun
                std = [t.text for t in w.findall("TRANSL") if t.get("kindOf") == "standard"]
                (nom if std and std[0].endswith(".NOM") else other).append((s.get("id"), form, std[0] if std else None))
    assert sorted(nom) == [("079S67", "ke", "1SG.NOM"), ("079S69", "ke", "1SG.NOM"), ("079S72", "ke", "1SG.NOM"),
                           ("079S75", "ke", "1SG.NOM"), ("079S78", "ke", "1SG.NOM"),
                           ("092S52", "tje", "1PL.INCL.NOM"), ("092S52", "tje", "1PL.INCL.NOM")]
    assert all(std in ("1SG", "1PL.INCL") for _, _, std in other), other
