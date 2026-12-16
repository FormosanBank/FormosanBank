"""The built XML carries the round-19 rulings (2026-12-16 decision page, round 19): the "=" lines read one
by one (eq-lines), the trailing "=" (eq-tail), headwords ending in "." (hw-dot), odd headwords (hw-odd),
headwords cut one letter short (hw-letter), the 「(」 meanings recovered (paren-recover), the chain rule on
demak's line (demak-chain), kaeka', katama, kalolo, po, fafahiyan, mihamot, the formula pieces
(formula-left), the quoted words (q-word), the affix entries that come back (affix-roots), the two "="
affix copies (affix-eq) and the Amis-first meanings dropped (defs-amisfirst).

These read the committed XML/, so they check what is published, not the build's code.
"""
import glob
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

CORPUS = Path(__file__).resolve().parent.parent.parent


def load(kind):
    """dialect -> {FORM original: [(S id, [TRANSL texts], S element)]}"""
    out = {}
    for f in glob.glob(str(CORPUS / "XML" / "Amis" / f"*_{kind}.xml")):
        root = ET.parse(f).getroot()
        d = out.setdefault(root.get("dialect"), {})
        for S in root.iter("S"):
            fo = S.find("FORM[@kindOf='original']")
            d.setdefault(fo.text, []).append((S.get("id"), [t.text for t in S.findall("TRANSL")], S))
    return out


@pytest.fixture(scope="module")
def heads():
    return load("headwords")


@pytest.fixture(scope="module")
def exs():
    return load("examples")


def meanings(tbl, dialect, form):
    return [t for _, ts, _ in tbl.get(dialect, {}).get(form, []) for t in ts]


def by_id(tbl, sid):
    for d in tbl.values():
        for v in d.values():
            for i, ts, S in v:
                if i == sid:
                    return ts
    return None


def all_s(*tbls):
    for tbl in tbls:
        for d in tbl.values():
            for form, v in d.items():
                for sid, ts, S in v:
                    yield sid, form, ts, S


def test_eq_lines_no_equals_left_in_a_form(heads, exs):
    # every "=" line was read; the one "=" left is arithmetic: 「Tosa teki' tolo = enem | 二乘三等於六。」
    left = sorted({form for _, form, _, _ in all_s(heads, exs) if "=" in (form or "")})
    assert left == ["Tosa teki' tolo = enem"]


def test_eq_lines_examples_and_phrases(heads, exs):
    # e578/e577 (source 「Mitangtang(= micakcak) to hemay = misahemay | 煮飯。」): the list had 煮菜 / no Chinese;
    # the line's own Chinese is used
    # (round 20, caps "A. Lower-case the first letter (all of them)": the phrases are lower-case)
    assert "煮飯。" in meanings(heads, "Xiuguluan", "mitangtang to hemay")
    assert "煮飯。" in meanings(heads, "Xiuguluan", "micakcak to hemay")
    # e581/e582 (「Toepen ko ngapa (=ngoyos) no miso = aka kasomowal kiso」): sentences, each written out
    for s in ("Toepen ko ngapa no miso", "Toepen ko ngoyos no miso", "aka kasomowal kiso"):
        assert "閉上你的嘴巴不要說話。" in meanings(exs, "Xiuguluan", s), s
    # e391: codes leave the text and file the record (Liyot(N) -> Southern, Liyok(Sn) -> Xiuguluan)
    assert "湖邊。" in meanings(heads, "Southern", "liyot no fanaw")     # lower-case: round 20 caps A
    assert "湖邊。" in meanings(heads, "Xiuguluan", "liyok no fanaw")


def test_eq_tail_no_translation_ends_in_equals(heads, exs):
    bad = [(sid, t) for sid, _, ts, _ in all_s(heads, exs) for t in ts if re.search(r"[=＝]\s*$", t or "")]
    assert not bad, bad[:10]


def test_hw_dot(heads):
    forms = {form for _, form, _, _ in all_s(heads)}
    assert not [f for f in forms if f.endswith(".") and not f.endswith("...")]
    for f in ("hina'orad", "holam", "mitangtang to foting", "tano papah saan"):
        assert f in forms, f
    for f in ("deng ni ...", "kafafalic...", "nano..."):      # "..." stands for a word: kept
        assert f in forms, f


def test_hw_odd(heads):
    forms = {form for _, form, _, _ in all_s(heads)}
    for gone in ("aka ah pi+", "aka ka+", "aka pipa +", "pi ... an", "ta- ... -an", "hakiya, hokiya",
                 "cacikcikan ＝ manaita", "hali ハリ", "likot(S", "mahoyayaw jh", "supaniw 4 × 8", "ana;ko ina!"):
        assert gone not in forms, gone
    # hakiya, hokiya: two S with the same meaning
    assert by_id(heads, "Xiuguluan-05058-h1") is not None
    assert [f for f, v in heads["Xiuguluan"].items() for i, _, _ in v if i == "Xiuguluan-05058-h1"] == ["hokiya"]
    # likot(S: S is 南部阿美語, filed in unknown; the 同 link "likot(S" on kilomot carries the same code
    assert "包圍，圍攻，圍剿，包圍。" in meanings(heads, "unknown", "likot")
    assert "包圍，圍攻，圍剿，包圍。" not in meanings(heads, "Xiuguluan", "likot")
    assert "4 × 8 尺的板子。（問工地台籍朋友，確有用到規格板子，屬木心板。）" in meanings(heads, "Xiuguluan", "supaniw")
    assert "媽媽！痛呀！" in meanings(heads, "Xiuguluan", "ana; ko ina!")
    hali = [S for _, ts, S in heads["Xiuguluan"]["hali"] if "本指柱子，不是樑，但台語樑都講hali。" in ts]
    assert hali and any(t.get("notes") == "ハリ" for t in hali[0].findall("TRANSL"))


def test_hw_letter(heads):
    forms = {form for _, form, _, _ in all_s(heads)}
    for old, new, m in [("misasolosolo", "misasolosolot", "從兩邊互拉著。"), ("mitela", "mitelac", "精煉白米。"),
                        ("miwikwi", "miwikwik", "編竹籃或藤器。"), ("mako'e", "mako'ec", "咳嗽。"),
                        ("marocek t", "marocek to", "滿期，足夠，屆滿，都獲得自己的份。"), ("lihaho", "lihahoy", "剪歪（紙或布）。"),
                        ("karawkawa", "karawkaway", "強健的，健壯的。"), ("pa'adinge", "pa'adingen", "要保護，袒護。"),
                        ("mafelecay", "mafelecay", "死者，仙逝者。"), ("'apiden", "'apiden", "要保護，袒護。"),
                        ("silaw", "silaw", "剪歪（紙或布）。")]:
        if old != new:
            assert old not in forms, old
        assert m in meanings(heads, "Xiuguluan", new), new
    bad = [(sid, t) for sid, _, ts, _ in all_s(heads) for t in ts
           if t in ("t從兩邊互拉著。", "c精煉白米。", "to死者，仙逝者。", "n要保護，袒護。", "y剪歪（紙或布）。")]
    assert not bad, bad


def test_paren_recover(heads, exs):
    assert not [(sid, t) for sid, _, ts, _ in all_s(heads, exs) for t in ts if (t or "").strip() == "("]
    assert by_id(heads, "Xiuguluan-21306")[-1] == "區，部落共有財產，曠野或原野。"
    assert "墊，用一塊木頭或石頭墊高或墊穩東西在其位置上；墊腳。" in by_id(heads, "Xiuguluan-27580")
    for gone in ("Xiuguluan-27581", "Xiuguluan-21306-e2", "Xiuguluan-27581-e1"):
        assert by_id(heads, gone) is None, gone


def test_demak_chain(heads):
    assert "工作" not in meanings(heads, "Xiuguluan", "dademak")
    assert by_id(heads, "Southern-02896-e1") == ["工作。"]
    assert "工作" not in meanings(heads, "Southern", "nanowang")
    assert not [d for d in heads if "工作" in meanings(heads, d, "tatemik")]


def test_kaeka_katama_kalolo_po_fafahiyan(heads, exs):
    assert by_id(exs, "Xiuguluan-06656-x1") == ["豐濱東邊的岩石形成一高一低的模樣，於是以＂capa' no wali＂來比喻絶配的一對男女青年（豐年祭歌詞）。"]
    assert by_id(exs, "Xiuguluan-06656-x2") is None
    caay = meanings(heads, "Xiuguluan", "caay")
    assert "表示沒有找到的意思。如" not in caay and "表示不對的意思。如" not in caay
    assert meanings(heads, "Xiuguluan", "kalolo") == ["樹名。"]
    assert "用kalolo樹皮汁液清洗頭髮。" in meanings(heads, "Xiuguluan", "mikalolo")
    assert "十或拾的正讀法。po為polo'的簡讀法。" in meanings(heads, "Xiuguluan", "polo'")
    assert "十或拾的正讀法。" not in meanings(heads, "Xiuguluan", "po")
    # the 同 links of polo's sense keep its meaning without the po statement
    assert "十或拾的正讀法。" in meanings(heads, "Xiuguluan", "mo^tep")
    assert not [t for d in heads for w in ("mo^tep", "cacay bata'an") for t in meanings(heads, d, w) if "po為" in t]
    assert by_id(heads, "Southern-03581") is None


def test_mihamot(heads):
    for w in ("mihamot", "mucah"):
        assert "要大口大口地吃菜" in meanings(heads, "Xiuguluan", w), w
    for w in ("hahamoten", "mamucahen"):
        assert "要大口大口吃的對象（菜餚）" in meanings(heads, "Xiuguluan", w), w
    assert not [t for d in heads for t in meanings(heads, d, "mamucahen") if "吃菜，" in t]


def test_formula_left(heads, exs):
    assert by_id(heads, "Xiuguluan-20105")[0] == "pa + 動詞 + en表示為該動詞的命令語。"
    sa = by_id(heads, "Xiuguluan-24711")
    for m in ("sa + 動詞 =工具（工具焦點）。", "sa + 專用物品表示專用於某種事務。", "sa + 動詞的重疊詞表示佯裝成該動詞所表達的樣子。",
              "sa + 現象詞 + saan表示現象如此般。"):
        assert m in sa, m
    assert "saka + 數目字（即成為數字的前綴）表示為序數。" in by_id(heads, "Xiuguluan-25122")
    assert by_id(heads, "Xiuguluan-15001") == ["– 動詞前綴（表示主動語態動詞現在式）。"]
    assert any(t.startswith("mi開頭的現在式動詞，用ma取代mi") for t in by_id(heads, "Xiuguluan-10125"))
    assert "mi動詞的＂否定詞＂、＂命令詞＂和＂禁止詞＂形式時之前綴。" in by_id(heads, "Xiuguluan-23118")
    for gone in ("Xiuguluan-19564", "Xiuguluan-25122-o1"):
        assert by_id(heads, gone) is None, gone
    for gone in ("Xiuguluan-19564-x2", "Xiuguluan-19564-x3"):
        assert by_id(exs, gone) is None, gone
    assert not [t for sid, _, ts, _ in all_s(heads) for t in ts if (t or "").startswith("+ ")]


def test_q_word(exs):
    assert by_id(exs, "unknown-00181-x1") == ["那位禿頭者的綽號就叫做＂'akonal＂。"]
    assert "Mahapi nang ko 'akonal naira a malekaka" in exs["unknown"]
    for f in exs.get("Xiuguluan", {}):
        assert not re.match(r"^(tenga'an|kafitelok|kangawi')\"", f), f


def test_affix_roots_and_affix_eq(heads):
    forms = {form for _, form, _, _ in all_s(heads)}
    assert "sali" in forms
    # round 20, affix-roots2 "A. Drop the 6 (your round-15 rule)": the affix entries brought back in round 19 go
    for f in ("malo + ...", "mi + N", "mi -", "pa -", "nipa", "nisa"):
        assert f not in forms, f
    assert by_id(heads, "Xiuguluan-05560-e1") is None
    assert by_id(heads, "Xiuguluan-05485-e1") is None


def test_defs_amisfirst(heads):
    assert by_id(heads, "Xiuguluan-13641") == ["數過。", "讀過。"]
    nika = by_id(heads, "Xiuguluan-19628")
    assert not [t for t in nika if re.match(r"^(o|ko|to|i) nika（", t)]
    assert "在ma動詞的詞根前面，nika為不定式。" in nika
