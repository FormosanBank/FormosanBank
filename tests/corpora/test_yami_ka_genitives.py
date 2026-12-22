"""Yami ka- verb forms keep their genitive.

Maintainer, 2026-12-22: "For Yami ka- forms ... For the genitive/possessive test, we should take care that these
genitives aren't ever accidentally turned into possessives." In the ka- paradigm the doer is genitive whatever the
voice (Rau 2024 pp. 16-17; 何德華、董瑪女 2018, table 16.2), so the pronoun after a ka- verb form is an argument, never a
possessor. RauDong glosses the verbal ka- as VF (verb formative) or CONJ; ka- glossed NF or Co forms nouns
(ka-raray 'classmate'), where a possessive pronoun is right, so those are not checked.
"""
import re
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parents[2]
XML = ROOT / "Corpora" / "RauDong" / "XML"
XMLLANG = "{http://www.w3.org/XML/1998/namespace}lang"
VERBAL_KA = {"VF", "CONJ"}


def _standard(el):
    return [(t.get(XMLLANG), "".join(t.itertext()).strip()) for t in el.findall("TRANSL") if t.get("kindOf") == "standard"]


def _form(el):
    for kind in ("standard", "original"):
        for f in el.findall("FORM"):
            if f.get("kindOf") == kind:
                return (f.text or "").strip()
    return ""


def test_no_possessive_pronoun_after_a_verbal_ka_form():
    files = sorted(XML.rglob("*.xml"))
    assert files, "RauDong XML not found"
    checked, bad = 0, []
    for path in files:
        for s in etree.parse(str(path)).iter("S"):
            words = s.findall("W")
            for i, w in enumerate(words[:-1]):
                ms = w.findall("M")
                if len(ms) < 2 or re.sub(r"[-=<>~]", "", _form(ms[0])).lower() != "ka":
                    continue
                if not any(g in VERBAL_KA for _, g in _standard(ms[0])):
                    continue
                checked += 1
                for lang, gloss in _standard(words[i + 1]):
                    if re.search(r"[123]", gloss) and "POSS" in gloss:
                        bad.append(f"{path.name} {s.get('id')}: {_form(w)} + {_form(words[i + 1])} [{gloss}]")
    assert checked > 50, f"only {checked} verbal ka- forms found: the check would be empty"
    assert not bad, "possessive pronoun after a Yami ka- verb form:\n" + "\n".join(bad)
