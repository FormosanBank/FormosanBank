"""The built XML carries the round-18 rulings (2026-12-16): codes inside definitions filed in their
dialect (Type 3, with the chain rule), cut brackets repaired, the "=" phrase rewrites, the -o records
that are roots, and the README note on words without a dialect code.

These read the committed XML/ and README.md, so they check what is published, not the build's code.
"""
import glob
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

CORPUS = Path(__file__).resolve().parent.parent.parent


@pytest.fixture(scope="module")
def heads():
    """dialect -> {FORM original: [(S id, [TRANSL texts], S element)]} for the headword files"""
    out = {}
    for f in glob.glob(str(CORPUS / "XML" / "Amis" / "*_headwords.xml")):
        root = ET.parse(f).getroot()
        d = out.setdefault(root.get("dialect"), {})
        for S in root.iter("S"):
            fo = S.find("FORM[@kindOf='original']")
            d.setdefault(fo.text, []).append((S.get("id"), [t.text for t in S.findall("TRANSL")], S))
    return out


def meanings(heads, dialect, form):
    return [t for _, ts, _ in heads.get(dialect, {}).get(form, []) for t in ts]


def test_type3_code_files_the_meaning_in_its_dialect(heads):
    # dademak: "N should have dademak with 工作. Sn should have dademak with 動，在動."
    assert "工作。" in meanings(heads, "Southern", "dademak")
    assert "動，在動。" in meanings(heads, "Xiuguluan", "dademak")
    assert "工作(N)。" not in meanings(heads, "Xiuguluan", "dademak")
    # added to the existing entry of that spelling: kahecid 鹹 joins unknown kahecid 「鹹（味濃）。」
    kah = heads["unknown"]["kahecid"]
    assert any("鹹（味濃）。" in ts and "鹹。" in ts for _, ts, _ in kah)


def test_chain_rule_kuaisu_goes_with_kalikin_only(heads):
    assert "快速，立刻，立即…，容易…，很快。" in meanings(heads, "unknown", "kalikin")
    for w in ("kalamkam", "kalieki"):
        assert not any("快速" in t and "很快" in t for t in meanings(heads, "unknown", w)), w
        assert "立刻，立即…，容易…，很快。" in meanings(heads, "Xiuguluan", w), w


def test_no_dialect_code_left_in_a_translation(heads):
    code = re.compile(r"[(（]\s*(?:Sn|S|N|T|F|E|Z)(?:[\s.,]+(?:Sn|S|N|T|F|E|Z))*\s*[)）]")
    bad = [(sid, t) for d in heads.values() for v in d.values() for sid, ts, _ in v for t in ts if t and code.search(t)]
    assert not bad, bad[:10]


def test_cut_brackets_repaired_except_the_held_row():
    # cut-bracket r006 (pala, ta'ed: a meaning that is only 「(」) was held for the maintainer's question;
    # round 19 paren-recover "A. Recover the definitions" repaired it, so nothing is held now
    held = set()
    bad = []
    for f in glob.glob(str(CORPUS / "XML" / "Amis" / "*.xml")):
        for S in ET.parse(f).getroot().iter("S"):
            for t in S.findall("TRANSL"):
                x = t.text or ""
                if x.count("(") + x.count("（") != x.count(")") + x.count("）") and S.get("id") not in held:
                    bad.append((S.get("id"), x))
    assert not bad, bad


def test_eq_phrase_rows(heads):
    # r007: salang no coco is a headword phrase; hacol gains 「奶水，乳汁。」
    assert "奶水，乳汁。" in meanings(heads, "Xiuguluan", "salang no coco")
    assert "奶水，乳汁。" in meanings(heads, "Xiuguluan", "hacol")
    # r011: Tosa hawang is one headword phrase with both readings; hawang and 'awas gain three
    tosa = heads["Xiuguluan"]["Tosa hawang"]
    assert len(tosa) == 1 and tosa[0][1][:2] == ["兩跨步（寬）。", "跨，跨越。"]
    for w in ("hawang", "'awas"):
        for m in ("（量詞）往前一跨步。", "大開雙腳而立。", "尺度。"):
            assert m in meanings(heads, "Xiuguluan", w), (w, m)
    # r026: misawsaw to tangal is a headword phrase
    assert "洗頭。" in meanings(heads, "Xiuguluan", "misawsaw to tangal")


def test_cut_bracket_r024_itira_iti_raw(heads):
    assert "指在那邊不遠處。" in meanings(heads, "Xiuguluan", "itira")
    assert "指在那邊不遠處。" in meanings(heads, "Xiuguluan", "iti raw")


def test_one_word_records_that_are_roots_are_their_own_root(heads):
    for d in heads.values():
        for v in d.values():
            for sid, _, S in v:
                if re.search(r"-o\d+$", sid) and S.get("root_id"):
                    assert S.get("root_id") == sid, sid


def test_readme_note_on_words_without_a_code():
    t = (CORPUS / "README.md").read_text(encoding="utf-8")
    assert "**A word without a dialect code takes the dialect of the headword it is listed under.**" in t


def test_inherited_dialect_carries_no_ritual_note(heads):
    # A word that takes a ritual term's dialect (an uncoded 同/= word, or the site's copy of the link) is
    # the everyday word: it is filed in that dialect but not marked as a ritual term.
    def notes(dialect, form):
        return [S.find("FORM[@kindOf='original']").get("notes") or "" for _, _, S in heads[dialect][form]]
    assert not any("祭詞" in n for n in notes("Xiuguluan", "siri"))        # 山羊, 同 of an R-G term
    assert not any("祭詞" in n for n in notes("Coastal", "siri"))
    assert not any("祭詞" in n for n in notes("Southern", "kamay"))        # 手, site copy of an R-N term
    assert not any("祭詞" in n for n in notes("Southern", "epah"))         # 酒
    # the ritual terms themselves keep the note: 183 in round 18, plus one in round 19: the eq-lines reading
    # of 「Wihawih no cidal(R T) = looh | 香蕉。」 makes the phrase, which the source codes R-T, a headword
    n = sum("祭詞" in (S.find("FORM[@kindOf='original']").get("notes") or "")
            for d in heads.values() for v in d.values() for _, _, S in v)
    assert n == 184
    assert any("祭詞" in n for n in notes("Xiuguluan", "wihawih no cidal"))
