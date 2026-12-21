"""QC/glossing/apply_gloss_items.py: the per-item gloss registry (maintainer, 2026-12-21).

A row changes one standard gloss of one element in one language and nothing else; a row that does not match
stops the whole run with nothing written.
"""
import importlib.util
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("apply_gloss_items", REPO / "QC/glossing/apply_gloss_items.py")
items = importlib.util.module_from_spec(spec)
spec.loader.exec_module(items)

XML = """<?xml version='1.0' encoding='UTF-8'?>
<TEXT xml:lang="tsu"><S id="S1"><FORM kindOf="original">fnguu-si fnguu-si</FORM>
<W id="S1W1"><FORM kindOf="original">fnguu-si</FORM>
<TRANSL xml:lang="eng" kindOf="original">head-3SG.GEN</TRANSL><TRANSL xml:lang="eng" kindOf="standard">head-3SG.GEN</TRANSL>
<TRANSL xml:lang="zho" kindOf="original">頭-3SG.屬格</TRANSL><TRANSL xml:lang="zho" kindOf="standard">頭-3SG.GEN</TRANSL>
<M id="S1W1M1"><FORM kindOf="original">si</FORM>
<TRANSL xml:lang="eng" kindOf="original">3SG.GEN</TRANSL><TRANSL xml:lang="eng" kindOf="standard">3SG.GEN</TRANSL></M></W>
<W id="S1W2"><FORM kindOf="original">fnguu-si</FORM>
<TRANSL xml:lang="eng" kindOf="original">head-3SG.GEN</TRANSL><TRANSL xml:lang="eng" kindOf="standard">head-3SG.GEN</TRANSL>
<M id="S1W2M1"><FORM kindOf="original">si</FORM>
<TRANSL xml:lang="eng" kindOf="original">3SG.GEN</TRANSL><TRANSL xml:lang="eng" kindOf="standard">3SG.GEN</TRANSL></M></W>
</S></TEXT>
"""
HEADER = "\t".join(items.COLUMNS) + "\n"


def setup(tmp_path, rows):
    xml = tmp_path / "XML"
    xml.mkdir()
    (xml / "a.xml").write_text(XML, encoding="utf-8")
    registry = tmp_path / "registry.tsv"
    registry.write_text(HEADER + "".join("\t".join(r) + "\n" for r in rows), encoding="utf-8")
    return xml, registry


def glosses(xml):
    import xml.etree.ElementTree as ET
    out = {}
    for el in ET.parse(xml / "a.xml").iter():
        for t in el.findall("TRANSL") if el.tag in ("W", "M") else []:
            out[(el.get("id"), t.get(items.XMLLANG), t.get("kindOf"))] = t.text
    return out


ROW_W = ("a.xml", "S1W1", "eng", "3SG.GEN", "3SG.POSS", "free-translation", "ruling")
ROW_M = ("a.xml", "S1W1M1", "eng", "GEN", "POSS", "free-translation", "ruling")


def test_changes_only_the_named_gloss(tmp_path, capsys):
    xml, registry = setup(tmp_path, [ROW_W, ROW_M])
    before = glosses(xml)
    assert items.main(["--path", str(xml), "--registry", str(registry), "--write"]) == 0
    after = glosses(xml)
    changed = {k: (before[k], after[k]) for k in before if before[k] != after[k]}
    assert changed == {("S1W1", "eng", "standard"): ("head-3SG.GEN", "head-3SG.POSS"),
                       ("S1W1M1", "eng", "standard"): ("3SG.GEN", "3SG.POSS")}
    # the same word elsewhere, the other language and the original tier are untouched
    assert after[("S1W2", "eng", "standard")] == "head-3SG.GEN"
    assert after[("S1W1", "zho", "standard")] == "頭-3SG.GEN"
    assert after[("S1W1", "eng", "original")] == "head-3SG.GEN"
    assert "free-translation 2" in capsys.readouterr().out


def test_without_write_nothing_changes(tmp_path):
    xml, registry = setup(tmp_path, [ROW_W])
    before = (xml / "a.xml").read_bytes()
    assert items.main(["--path", str(xml), "--registry", str(registry)]) == 0
    assert (xml / "a.xml").read_bytes() == before


@pytest.mark.parametrize("bad", [
    ("a.xml", "S1W9", "eng", "GEN", "POSS", "k", "b"),            # no such element
    ("b.xml", "S1W1", "eng", "GEN", "POSS", "k", "b"),            # no such file
    ("a.xml", "S1W1M1", "zho", "GEN", "POSS", "k", "b"),          # no standard gloss in that language
    ("a.xml", "S1W1", "eng", "NOM", "POSS", "k", "b"),            # find does not occur
    ("a.xml", "S1W2", "eng", "G", "P", "k", "b"),                 # find occurs three times (head-3SG.GEN)
])
def test_a_row_that_does_not_match_stops_everything(tmp_path, bad, capsys):
    xml, registry = setup(tmp_path, [ROW_W, bad])
    before = (xml / "a.xml").read_bytes()
    assert items.main(["--path", str(xml), "--registry", str(registry), "--write"]) == 1
    assert (xml / "a.xml").read_bytes() == before          # not even the good row was written
    assert "nothing written" in capsys.readouterr().err


def test_registry_shape_is_checked(tmp_path):
    xml, registry = setup(tmp_path, [ROW_W, ROW_W])          # the same row twice
    with pytest.raises(SystemExit):
        items.main(["--path", str(xml), "--registry", str(registry)])
    registry.write_text("file\telement\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        items.main(["--path", str(xml), "--registry", str(registry)])
    registry.write_text(HEADER + "a.xml\tS1W1\teng\tGEN\tPOSS\t\truling\n", encoding="utf-8")   # no kind
    with pytest.raises(SystemExit):
        items.main(["--path", str(xml), "--registry", str(registry)])
