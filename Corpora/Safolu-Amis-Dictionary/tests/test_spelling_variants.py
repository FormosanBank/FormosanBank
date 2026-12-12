"""Records the duplicate remover would delete although their original spelling differs become alternative FORMs."""
from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
BANK = Path(os.environ["FORMOSANBANK_ROOT"])
sys.path.insert(0, str(ROOT / "CodeAndDocs"))
step = importlib.import_module("spelling_variants")

HEAD = '<TEXT id="h" xml:lang="ami" citation="x" BibTeX_citation="x" copyright="x" dictionary="yes">{body}</TEXT>'


def record(sid, original, standard, transl, transl_notes=None, roots=""):
    notes = f' notes="{transl_notes}"' if transl_notes else ""
    return (f'<S id="{sid}"{roots}><FORM kindOf="original">{original}</FORM><PHON kindOf="original">x</PHON>'
            f'<FORM kindOf="standard">{standard}</FORM><PHON kindOf="standard">x</PHON>'
            f'<TRANSL xml:lang="zho"{notes}>{transl}</TRANSL></S>')


def build(tmp_path, body):
    folder = tmp_path / "XML"
    folder.mkdir()
    path = folder / "h.xml"
    path.write_text(HEAD.format(body=body), encoding="utf-8")
    step.run(folder, BANK)
    return {s.get("id"): s for s in etree.parse(str(path)).getroot().iter("S")}


def forms(s):
    return [(f.get("kindOf"), f.get("ver"), f.text) for f in s.findall("FORM")]


def test_a_spelling_that_standardization_erases_becomes_an_alternative_form(tmp_path):
    s = build(tmp_path, record("H1", "cinco", "cinco", "珍珠。", "閩南語借詞")
              + record("H2", "cincu", "cinco", "珍珠。", "國語借詞"))
    assert "H2" not in s
    assert forms(s["H1"]) == [("original", None, "cinco"), ("original", "alt", "cincu"),
                              ("standard", None, "cinco"), ("standard", "alt", "cinco")]
    assert s["H1"].find("TRANSL").get("notes") == "閩南語借詞 | 國語借詞"


def test_a_true_duplicate_is_left_for_the_duplicate_remover(tmp_path):
    s = build(tmp_path, record("H1", "'edox", "'edox", "穀子。") + record("H2", "'edox", "'edox", "穀子。"))
    assert set(s) == {"H1", "H2"}
    assert forms(s["H1"]) == [("original", None, "'edox"), ("standard", None, "'edox")]


def test_a_note_the_kept_record_already_has_is_not_repeated(tmp_path):
    kept = record("H1", "kaso", "kaso", "瓦斯。").replace('<FORM kindOf="original">', '<FORM kindOf="original" notes="〔日語借詞〕。">')
    s = build(tmp_path, kept + record("H2", "kasu", "kaso", "瓦斯。", "日語借詞"))
    assert s["H1"].find("TRANSL").get("notes") is None


def test_a_root_naming_the_folded_record_points_at_the_kept_one(tmp_path):
    root = ' original_root="{0}" root_id="{1}" standard_root="posi"'
    s = build(tmp_path, record("H1", "posi", "posi", "貓。", roots=root.format("posi", "H1"))
              + record("H2", "pusi", "posi", "貓。", roots=root.format("pusi", "H2"))
              + record("H3", "mipusi", "miposi", "養貓。", roots=root.format("pusi", "H2")))
    assert "H2" not in s
    assert (s["H3"].get("original_root"), s["H3"].get("root_id")) == ("pusi", "H1")
