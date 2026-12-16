"""The built XML carries the round-20 rulings (2026-12-16 decision page, round 20): the headword phrases of "="
lines lower-cased (caps), the held equivalents written as ruled (held), the contentless translations (contentless),
the S of one spelling joined (dup-join), one W per word of a "+" phrase, and swadesh_id (swadesh B with its note,
sw-copies A, sw-ties A). The affix entries dropped (affix-roots2) are checked in test_round19_rulings.py and
test_rejected_entries.py.

These read the committed XML/, so they check what is published, not the build's code.
"""
import collections
import csv
import glob
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

CORPUS = Path(__file__).resolve().parent.parent.parent
HERE = CORPUS / "CodeAndDocs"


@pytest.fixture(scope="module")
def S():
    """S id -> (dialect, S element), headwords files only"""
    out = {}
    for f in glob.glob(str(CORPUS / "XML" / "Amis" / "*_headwords.xml")):
        root = ET.parse(f).getroot()
        for s in root.iter("S"):
            out[s.get("id")] = (root.get("dialect"), s)
    return out


def forms(s):
    return [f.text for f in s.findall("FORM[@kindOf='original']")]


def tr(s):
    return [t.text for t in s.findall("TRANSL")]


def by_form(S, form):
    return [(i, s) for i, (_, s) in S.items() if forms(s)[0] == form]


def test_caps_headword_phrases_lower_case(S):
    # caps "A. Lower-case the first letter (all of them)": the pieces of "=" lines that are headword phrases
    assert by_form(S, "mitangtang to hemay") and not by_form(S, "Mitangtang to hemay")
    assert by_form(S, "liyot no fanaw") and not by_form(S, "Liyot no fanaw")


def test_held_equivalents(S):
    # held "A. As I marked; unmarked rows: as proposed" (tables/equivalent_fixes.tsv)
    for f in ("cecay melet", "cecay melet no mata"):
        assert any("一剎那，一瞬間。" in tr(s) for _, s in by_form(S, f)), f
    assert not by_form(S, "cecay melet (no mata)")
    assert any(tr(s) == ["一直撕。"] for _, s in by_form(S, "micicih to"))
    for f in ("ca ka tama", "caay ka tama"):
        assert by_form(S, f), f
    assert by_form(S, "ro'ro'") and not by_form(S, "ro’ro'")
    assert not [i for i, (_, s) in S.items() if "mitaliyok (to ) a romakt" in forms(s)]


def test_contentless_translations(S):
    # contentless "A": 「~ =」 / 「。」 / 「否定詞，參閱」 are gone or repaired
    ca = S["Xiuguluan-01415"][1]
    t = [x for x in ca.findall("TRANSL") if x.text == "否定詞。"]
    assert t and t[0].get("notes") == "參閱 caay"
    for i, (_, s) in S.items():
        for x in tr(s):
            assert x not in ("。", "~ =", "否定詞，參閱"), i


def test_dup_join_cecacecay(S):
    # cacay / cecay are one letter apart with similar meanings: cacay becomes a spelling of cecay,
    # the two cecacecay S are one, pointing to cecay
    assert "Xiuguluan-01876" not in S and "Xiuguluan-01511" not in S
    cecay = S["Xiuguluan-01879"][1]
    assert forms(cecay) == ["cecay", "cacay"]
    assert [f.get("ver") for f in cecay.findall("FORM[@kindOf='original']")] == [None, "alt"]
    s = S["Xiuguluan-01875"][1]
    assert (s.get("original_root"), s.get("root_id")) == ("cecay", "Xiuguluan-01879")


def test_dup_join_steps(S):
    def root(i):
        s = S[i][1]
        return s.get("original_root"), s.get("root_id")
    # roots differing only in a capital are already one S: the S joined, pointing to it
    assert "Xiuguluan-08971" not in S and root("Xiuguluan-08970") == ("Lamit", "Xiuguluan-09119")
    # the longer root's own root is the shorter: point to the shorter
    assert "Xiuguluan-20388" not in S and root("Xiuguluan-20386") == ("'orong", "Xiuguluan-00907")
    # a copy naming itself counts as no root: the other copy's root
    assert "Xiuguluan-08573" not in S and root("Xiuguluan-08572") == ("kaen", "Xiuguluan-06670")
    # plan A: one S naming both roots
    assert "Xiuguluan-00258" not in S
    assert root("Xiuguluan-00257") == ("'aloman,'aloloman", "Xiuguluan-00256,Xiuguluan-R0002")
    # a root record made only to be pointed at becomes a spelling of the real root
    assert "Xiuguluan-R0033" not in S and "puliti" in forms(S["Xiuguluan-24145"][1])


def test_dup_join_rows_all_applied(S):
    # every pair of tables/dup_joins.tsv is one S now
    with open(HERE / "tables" / "dup_joins.tsv", encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f, delimiter="\t") if r["kind"] == "s_merge"]
    assert len(rows) == 125
    for r in rows:
        hit = [i for i, (d, s) in S.items() if d == r["file"] and forms(s)[0] == r["form"] and r["transl"] in tr(s)
               and s.get("original_root") in (r["root_a"], r["root_b"])]
        assert len(hit) <= 1, (r["form"], hit)


def test_rejected_lists_the_joined_s():
    rows = (HERE / "rejected.tsv").read_text(encoding="utf-8").splitlines()
    joined = [r for r in rows if "round 20, dup-join" in r]
    assert len(joined) == 130   # 131 in round 20; round 21 undid the cidem root merge
    assert any(r.startswith("1876\tcecacecay: joined into Xiuguluan-01875") for r in joined)


def test_one_w_per_word(S):
    s = S["Xiuguluan-27649-e8"][1]
    assert forms(s)[0] == "tada-maan ko faloco'"
    ws = s.findall("W")
    assert [w.find("FORM").text for w in ws] == ["tada-maan", "ko", "faloco'"]
    assert [m.find("FORM").text for m in ws[0].findall("M")] == ["tada", "maan"]
    assert not ws[1].findall("M") and not ws[2].findall("M")


def test_swadesh_ids(S):
    with open(HERE / "swadesh_rows.tsv", encoding="utf-8", newline="") as f:
        reg = {r["swadesh_id"]: r for r in csv.DictReader(f, delimiter="\t")}
    groups = collections.defaultdict(list)
    for i, (d, s) in S.items():
        for v in (s.get("swadesh_id") or "").split(","):
            if v:
                groups[v].append((d, s))
    assert set(groups) == set(reg)
    for v, g in groups.items():
        assert v.startswith("namoh-rata:") and reg[v]["set"] == "namoh-rata"
        assert len(g) >= 2, v
        # two dialect files, or two S of one file whose subdialect lists differ (round 21, sw-subdialect C)
        def subs(s):
            return {x for f in s.findall("FORM[@kindOf='original']") for x in (f.get("subdialect") or "").split(",") if x}
        if len({d for d, _ in g}) == 1:
            ss = [subs(s) for _, s in g]
            assert any(a != b for a in ss for b in ss), v
    # one id per meaning: malataw is 「神靈」 with 'anafoyaw and 「照護之神」 with mantok
    mal = S["Xiuguluan-11935"][1].get("swadesh_id").split(",")
    assert len(mal) == 2
    assert {"Xiuguluan-00298"} == {s.get("id") for _, s in groups[mal[0]]} - {"Xiuguluan-11935"}
    assert {"Xiuguluan-12869"} == {s.get("id") for _, s in groups[mal[1]]} - {"Xiuguluan-11935"}
