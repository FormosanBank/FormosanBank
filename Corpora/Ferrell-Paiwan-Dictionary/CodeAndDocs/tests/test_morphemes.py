"""The W and M tiers come from Ferrell's own marks: checks of the splitting and of the built XML."""
from pathlib import Path
import importlib.util
import re

import pytest
from lxml import etree

CODE = Path(__file__).resolve().parent.parent
XML_DIR = CODE.parent / "XML"
spec = importlib.util.spec_from_file_location("ferrell_generate", CODE / "generate_xml.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)


@pytest.mark.parametrize("word, expected", [
    ("ri-adam-an", ["ri", "adam", "an"]),
    ("lu-adju-adjum", ["lu", "adju", "adjum"]),
    ("s<m>an-adam", ["s-an", "-m-", "adam"]),               # POL-014: host with `-`, then the infix
    ("k<m><in>a-m-aɫi", ["k-a", "-m-", "-in-", "m", "aɫi"]),
    ("tju?i", []),                                          # no marks: segmentation unknown (POL-057)
    ("adam", []),
    ("-anan", []),                                          # one morpheme: no single M (POL-057)
    ("ki-", []),
    ("<ar>", []),
    ("mare-aɫ(a)-aɫak", []),                                # optional material: not split
])
def test_morphemes(word, expected):
    assert gen.morphemes(word) == expected


def test_word_forms_drop_punctuation_only_tokens():
    assert gen.word_forms("(. . .) ma-nu vatu") == ["ma-nu", "vatu"]
    assert gen.word_forms("uza-tsu a nu-sudju ɫa, muakai") == ["uza-tsu", "a", "nu-sudju", "ɫa", "muakai"]


def _files():
    return sorted(XML_DIR.rglob("*.xml"))


@pytest.mark.skipif(not any(XML_DIR.rglob("*.xml")), reason="no built XML")
def test_every_marked_word_with_two_or_more_morphemes_has_an_M_tier():
    missing = []
    for f in _files():
        for w in etree.parse(str(f)).getroot().iter("W"):
            form = w.findtext("FORM[@kindOf='original']")
            if gen.morphemes(form) and not w.findall("M"):
                missing.append(w.get("id"))
    assert missing == []


@pytest.mark.skipif(not any(XML_DIR.rglob("*.xml")), reason="no built XML")
def test_no_file_is_partly_word_segmented_except_the_listed_records():
    # the only records without a W tier are those whose words hold `(` `)` or `/`
    for f in _files():
        for s in etree.parse(str(f)).getroot().iter("S"):
            if s.find("W") is None:
                assert re.search(r"[()/]", s.findtext("FORM[@kindOf='original']")), s.get("id")


@pytest.mark.skipif(not any(XML_DIR.rglob("*.xml")), reason="no built XML")
def test_voice_is_on_the_W_FORM_when_there_is_a_W_tier():
    for f in _files():
        for s in etree.parse(str(f)).getroot().iter("S"):
            if s.find("W") is not None:
                assert all(fm.get("voice") is None for fm in s.findall("FORM")), s.get("id")
