"""QC/glossing/apply_parse_register.py: the parse register (maintainer, 2026-12-30).

A row changes how one word is cut, in the original tier, before standardization; a row that does not match stops
the whole run with nothing written.
"""
import importlib.util
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("apply_parse_register", REPO / "QC/glossing/apply_parse_register.py")
reg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reg)

XML = """<?xml version='1.0' encoding='UTF-8'?>
<TEXT xml:lang="xnb"><S id="S1"><FORM kindOf="original">umara, keman mara</FORM>
<W id="S1W0"><FORM kindOf="original">umara,</FORM>
<TRANSL xml:lang="eng" kindOf="original">take.AF</TRANSL><TRANSL xml:lang="zho" kindOf="original">拿.主焦</TRANSL>
<M id="S1W0M0"><FORM kindOf="original">umara</FORM><TRANSL xml:lang="eng" kindOf="original">take.AF</TRANSL></M></W>
<W id="S1W1"><FORM>keman</FORM><TRANSL xml:lang="eng">eat, AV</TRANSL></W>
<W id="S1W2"><FORM kindOf="original">mara</FORM><FORM kindOf="standard">mara</FORM>
<TRANSL xml:lang="eng" kindOf="original">take.AF</TRANSL></W>
</S></TEXT>
"""
HEADER = "\t".join(reg.COLUMNS) + "\n"
UMARA = ("a.xml", "S1W0", "umara", "um-ara", "take.AF", "AF-take", "拿.主焦", "主焦-拿", "twins 16")


def setup(tmp_path, rows):
    xml = tmp_path / "XML"
    xml.mkdir()
    (xml / "a.xml").write_text(XML, encoding="utf-8")
    registry = tmp_path / "registry.tsv"
    registry.write_text(HEADER + "".join("\t".join(r) + "\n" for r in rows), encoding="utf-8")
    return xml, registry


def word(xml, wid):
    return next(w for w in ET.parse(xml / "a.xml").iter("W") if w.get("id") == wid)


def test_pieces_infix_and_clitic():
    assert reg.pieces("k<em>an") == [("infix", "em"), ("plain", "kan")]
    assert reg.pieces("<AV>eat") == [("infix", "AV"), ("plain", "eat")]
    assert reg.pieces("um-ara=ku") == [("plain", "um"), ("plain", "ara"), ("clitic", "ku")]
    assert reg.pieces("ma-ka-'ʉna") == [("plain", "ma"), ("plain", "ka"), ("plain", "'ʉna")]


def test_row_cuts_word_glosses_and_morphemes(tmp_path):
    xml, registry = setup(tmp_path, [UMARA])
    assert reg.main(["--path", str(xml), "--registry", str(registry), "--write"]) == 0
    w = word(xml, "S1W0")
    form = w.find("FORM")
    assert form.text == "um-ara,"                      # the comma the build has not yet removed is kept
    assert form.get("notes") == "source writes this word umara; eng take.AF; zho 拿.主焦"
    assert [t.text for t in w.findall("TRANSL")] == ["AF-take", "主焦-拿"]
    ms = w.findall("M")
    assert [m.get("id") for m in ms] == ["S1W0M0", "S1W0M1"]
    assert [m.find("FORM").text for m in ms] == ["um", "ara"]
    assert [[t.text for t in m.findall("TRANSL")] for m in ms] == [["AF", "主焦"], ["take", "拿"]]
    assert all(m.find("FORM").get("kindOf") == "original" for m in ms)


def test_infix_row_without_kindof_and_without_morphemes(tmp_path):
    row = ("a.xml", "S1W1", "keman", "k<em>an", "eat, AV", "<AV>eat", "", "", "twins 24")
    xml, registry = setup(tmp_path, [row])
    assert reg.main(["--path", str(xml), "--registry", str(registry), "--write"]) == 0
    w = word(xml, "S1W1")
    assert w.find("FORM").text == "k<em>an"
    assert [(m.get("id"), m.find("FORM").text, m.find("TRANSL").text) for m in w.findall("M")] == \
        [("S1W1M0", "-em-", "AV"), ("S1W1M1", "kan", "eat")]
    assert w.find("M").find("FORM").get("kindOf") is None
    xml2, registry2 = setup(tmp_path / "b", [row]) if (tmp_path / "b").mkdir() is None else None
    assert reg.main(["--path", str(xml2), "--registry", str(registry2), "--no-morphemes", "--write"]) == 0
    assert word(xml2, "S1W1").findall("M") == []


def test_mismatch_writes_nothing(tmp_path, capsys):
    bad = ("a.xml", "S1W0", "umara", "um-ara", "take.AV", "AV-take", "拿.主焦", "主焦-拿", "x")
    xml, registry = setup(tmp_path, [bad])
    before = (xml / "a.xml").read_text(encoding="utf-8")
    assert reg.main(["--path", str(xml), "--registry", str(registry), "--write"]) == 1
    assert (xml / "a.xml").read_text(encoding="utf-8") == before
    assert "the eng gloss is" in capsys.readouterr().err


def test_refuses_word_with_standard_tier_and_uneven_cut(tmp_path, capsys):
    rows = [("a.xml", "S1W2", "mara", "m-ara", "take.AF", "AF-take", "", "", "x"),
            ("a.xml", "S1W0", "umara", "um-ara", "take.AF", "AF.take", "拿.主焦", "主焦-拿", "x")]
    xml, registry = setup(tmp_path, rows)
    assert reg.main(["--path", str(xml), "--registry", str(registry), "--write"]) == 1
    err = capsys.readouterr().err
    assert "already has a standard tier" in err and "not cut the same way" in err


def test_prefix_selects_rows(tmp_path):
    other = ("Stories/zzz.xml", "S9W9", "a", "a-b", "", "", "", "", "x")
    mine = ("Grammar/a.xml",) + UMARA[1:]
    xml, registry = setup(tmp_path, [other, mine])
    assert reg.main(["--path", str(xml), "--registry", str(registry), "--prefix", "Grammar/", "--write"]) == 0
    assert word(xml, "S1W0").find("FORM").text == "um-ara,"
