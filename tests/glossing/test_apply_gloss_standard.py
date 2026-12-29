"""apply_gloss_standard: writes TRANSL[@kindOf="standard"] beside original
glosses per a conversion table + rules file. POL-036: originals untouched."""
import subprocess, sys, csv
from pathlib import Path
import xml.etree.ElementTree as ET

import pytest

REPO = Path(__file__).resolve().parents[2]
TOOL = REPO / "QC" / "glossing" / "apply_gloss_standard.py"

TABLE = [
    ("AF", "100", "CONVERT", "AV", "voice ruling", "", ""),
    ("LF", "50", "CONVERT", "LV", "voice ruling", "", "Kavalan→PV (ruling)"),
    ("NOM", "80", "KEEP", "NOM", "Leipzig", "", ""),
    ("FIL", "10", "UNDECIDED", "", "", "", ""),
]
RULES = [
    (r"\.", "KEEP-SEPARATOR", "period"),
    ("-", "KEEP-SEPARATOR", "hyphen"),
    ("=", "KEEP-SEPARATOR", "clitic"),
    ("<([^<>]+)>", "KEEP-BRACKETS", "infix"),
    (r"[()\[\]（）]", "INVESTIGATE", "parens flagged"),
]

XML = """<TEXT xml:lang="{lang}"{dialect} id="t1">
<S id="s1">
  <FORM kindOf="original">kmen nom-x</FORM>
  <TRANSL xml:lang="eng">He eats.</TRANSL>
  <W id="w1">
    <FORM kindOf="original">kmen</FORM>
    <TRANSL xml:lang="eng">eat-AF</TRANSL>
    <M id="m1"><FORM kindOf="original">kmen</FORM>
      <TRANSL xml:lang="eng" kindOf="original">&lt;AF&gt;eat</TRANSL></M>
  </W>
  <W id="w2">
    <FORM kindOf="original">nia</FORM>
    <TRANSL xml:lang="eng" kindOf="original">LF-NOM.FIL</TRANSL>
  </W>
  <W id="w3">
    <FORM kindOf="original">pa</FORM>
    <TRANSL xml:lang="eng" kindOf="original">1P(IN)</TRANSL>
  </W>
  <W id="w4">
    <FORM kindOf="original">zz</FORM>
    <TRANSL xml:lang="eng" kindOf="original">old-AF</TRANSL>
    <TRANSL xml:lang="eng" kindOf="standard">HAND.MADE</TRANSL>
  </W>
</S>
</TEXT>"""


def make_corpus(tmp_path, lang="tay", dialect=""):
    d = tmp_path / "XML"
    d.mkdir(parents=True, exist_ok=True)
    da = f' dialect="{dialect}"' if dialect else ""
    (d / "a.xml").write_text(XML.format(lang=lang, dialect=da), encoding="utf-8")
    t = tmp_path / "table.tsv"
    with open(t, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["source_code", "count", "status", "standard", "basis",
                    "notes", "language_overrides"])
        w.writerows(TABLE)
    r = tmp_path / "rules.tsv"
    with open(r, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["pattern", "replacement", "description"])
        w.writerows(RULES)
    return d, t, r


def run(d, t, r, write=True):
    cmd = [sys.executable, str(TOOL), "--path", str(d), "--table", str(t),
           "--rules", str(r)] + (["--write"] if write else [])
    return subprocess.run(cmd, capture_output=True, text=True)


def glosses(d):
    root = ET.parse(d / "a.xml").getroot()
    out = {}
    for w in root.iter("W"):
        out[w.get("id")] = {(tr.get("kindOf"), ): tr.text for tr in
                            w.findall("TRANSL")}
        for m in w.findall("M"):
            out[m.get("id")] = {(tr.get("kindOf"), ): tr.text for tr in
                                m.findall("TRANSL")}
    return root, out


def test_converts_and_adds_standard_tier(tmp_path):
    d, t, r = make_corpus(tmp_path)
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    root, g = glosses(d)
    assert g["w1"][("original",)] == "eat-AF"          # original untouched
    assert g["w1"][("standard",)] == "eat-AV"          # converted
    assert g["m1"][("standard",)] == "<AV>eat"         # infix bracket kept


def test_undecided_copies_verbatim_and_keep_keeps(tmp_path):
    d, t, r = make_corpus(tmp_path)
    run(d, t, r)
    _, g = glosses(d)
    assert g["w2"][("standard",)] == "LV-NOM.FIL"      # LF→LV, NOM kept, FIL copied


def test_language_override(tmp_path):
    d, t, r = make_corpus(tmp_path, lang="ckv")        # Kavalan
    run(d, t, r)
    _, g = glosses(d)
    assert g["w2"][("standard",)] == "PV-NOM.FIL"      # LF→PV for Kavalan


def test_bare_original_gets_stamped(tmp_path):
    d, t, r = make_corpus(tmp_path)
    run(d, t, r)
    _, g = glosses(d)
    assert ("original",) in g["w1"]                    # was bare, now stamped


def test_residue_copied_verbatim_and_reported(tmp_path):
    d, t, r = make_corpus(tmp_path)
    p = run(d, t, r)
    _, g = glosses(d)
    assert g["w3"][("standard",)] == "1P(IN)"          # no code of the table in it: unchanged
    assert "parentheses kept" in p.stdout and "'1P(IN)'" in p.stdout   # still reported


def test_preexisting_standard_untouched(tmp_path):
    d, t, r = make_corpus(tmp_path)
    run(d, t, r)
    _, g = glosses(d)
    assert g["w4"][("standard",)] == "HAND.MADE"


def test_sentence_transl_untouched(tmp_path):
    d, t, r = make_corpus(tmp_path)
    run(d, t, r)
    root, _ = glosses(d)
    s = root.find("S")
    stl = [tr for tr in s.findall("TRANSL")]
    assert len(stl) == 1 and stl[0].get("kindOf") is None


def test_dry_run_changes_nothing(tmp_path):
    d, t, r = make_corpus(tmp_path)
    before = (d / "a.xml").read_text(encoding="utf-8")
    p = run(d, t, r, write=False)
    assert p.returncode == 0
    assert (d / "a.xml").read_text(encoding="utf-8") == before


# ---- context rules (r2 Yedda UV split; maintainer 2026-11-12: "Conversion
# tool is going to need to implement context rules.") ----

CTX_TABLE = [
    ("UV", "82", "CONVERT", "", "r2: split by diagnostic affix", "", ""),
    ("AF", "10", "CONVERT", "AV", "voice ruling", "", ""),
]
CTX_RULES = RULES + [
    ("UV&-an", "CONTEXT-CONVERT→LV", "UV word whose morphemes include -an"),
    ("UV&si-", "CONTEXT-CONVERT→OV", "UV word with si-"),
    ("UV&-en", "CONTEXT-CONVERT→PV", "UV word with -en"),
    ("UV&⟨in⟩-only", "KEEP-UV", "no diagnostic affix: stays UV"),
]
CTX_XML = """<TEXT xml:lang="pwn" id="t2">
<S id="s1">
  <FORM kindOf="original">x</FORM>
  <W id="w1"><FORM>tjaljan</FORM>
    <TRANSL xml:lang="eng" kindOf="original">plant-UV</TRANSL>
    <M id="m11"><FORM>tjalj</FORM><TRANSL xml:lang="eng" kindOf="original">plant</TRANSL></M>
    <M id="m12"><FORM>-an</FORM><TRANSL xml:lang="eng" kindOf="original">UV</TRANSL></M>
  </W>
  <W id="w2"><FORM>sikan</FORM>
    <TRANSL xml:lang="eng" kindOf="original">UV-eat</TRANSL>
    <M id="m21"><FORM>si-</FORM><TRANSL xml:lang="eng" kindOf="original">UV</TRANSL></M>
    <M id="m22"><FORM>kan</FORM><TRANSL xml:lang="eng" kindOf="original">eat</TRANSL></M>
  </W>
  <W id="w3"><FORM>kanen</FORM>
    <TRANSL xml:lang="eng" kindOf="original">eat-UV</TRANSL>
    <M id="m31"><FORM>kan</FORM><TRANSL xml:lang="eng" kindOf="original">eat</TRANSL></M>
    <M id="m32"><FORM>-en</FORM><TRANSL xml:lang="eng" kindOf="original">UV</TRANSL></M>
  </W>
  <W id="w4"><FORM>kinum</FORM>
    <TRANSL xml:lang="eng" kindOf="original">eat&lt;UV&gt;</TRANSL>
    <M id="m41"><FORM>kinum</FORM><TRANSL xml:lang="eng" kindOf="original">eat.UV</TRANSL></M>
  </W>
  <W id="w5"><FORM>sibuy</FORM>
    <TRANSL xml:lang="eng" kindOf="original">UV.give</TRANSL>
  </W>
</S>
</TEXT>"""


def make_ctx_corpus(tmp_path):
    d = tmp_path / "XML"
    d.mkdir(parents=True, exist_ok=True)
    (d / "a.xml").write_text(CTX_XML, encoding="utf-8")
    t = tmp_path / "table.tsv"
    with open(t, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["source_code", "count", "status", "standard", "basis",
                    "notes", "language_overrides"])
        w.writerows(CTX_TABLE)
    r = tmp_path / "rules.tsv"
    with open(r, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["pattern", "replacement", "description"])
        w.writerows(CTX_RULES)
    return d, t, r


def test_context_rules_split_by_word_morphology(tmp_path):
    d, t, r = make_ctx_corpus(tmp_path)
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    _, g = glosses(d)
    assert g["w1"][("standard",)] == "plant-LV"   # word has -an
    assert g["w2"][("standard",)] == "OV-eat"     # word has si-
    assert g["w3"][("standard",)] == "eat-PV"     # word has -en
    assert g["w4"][("standard",)] == "eat<UV>"    # no diagnostic affix: kept
    # M-level glosses inherit the WORD's morpheme context
    assert g["m12"][("standard",)] == "LV"
    assert g["m21"][("standard",)] == "OV"
    assert g["m41"][("standard",)] == "eat.UV"
    # unsegmented word: the word's own shape satisfies an affix pattern; voice fused with a lexical
    # gloss is written Leipzig Rule 7 (maintainer, 2026-11-15), so OV.give -> give(OV)
    assert g["w5"][("standard",)] == "give(OV)"


# ---- POL-021 UNCLEAR children: mixed-content glosses must convert without
# losing the element or any text segment ----

UNCLEAR_XML = """<TEXT xml:lang="tay" id="t3">
<S id="s1">
  <FORM kindOf="original">x</FORM>
  <W id="w1"><FORM>abc</FORM>
    <TRANSL xml:lang="eng" kindOf="original"><UNCLEAR />-eat-AF</TRANSL>
  </W>
  <W id="w2"><FORM>def</FORM>
    <TRANSL xml:lang="eng" kindOf="original">LF-<UNCLEAR />=go-AF</TRANSL>
  </W>
  <W id="w3"><FORM>ghi</FORM>
    <TRANSL xml:lang="eng" kindOf="original"><UNCLEAR /></TRANSL>
  </W>
</S>
</TEXT>"""


def test_unclear_children_preserved_and_segments_converted(tmp_path):
    d = tmp_path / "XML"
    d.mkdir(parents=True, exist_ok=True)
    (d / "a.xml").write_text(UNCLEAR_XML, encoding="utf-8")
    t = tmp_path / "table.tsv"
    with open(t, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["source_code", "count", "status", "standard", "basis",
                    "notes", "language_overrides"])
        w.writerows(TABLE)
    r = tmp_path / "rules.tsv"
    with open(r, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["pattern", "replacement", "description"])
        w.writerows(RULES)
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    root = ET.parse(d / "a.xml").getroot()
    std = {}
    for w in root.iter("W"):
        for tr in w.findall("TRANSL"):
            if tr.get("kindOf") == "standard":
                std[w.get("id")] = ET.tostring(tr, encoding="unicode")
    # leading UNCLEAR kept, following atoms converted
    assert "<UNCLEAR />-eat-AV" in std["w1"].replace("<UNCLEAR/>", "<UNCLEAR />")
    # interior UNCLEAR kept, atoms on BOTH sides converted (LF→LV before it)
    assert "LV-" in std["w2"] and "=go-AV" in std["w2"] and "UNCLEAR" in std["w2"]
    # pure-UNCLEAR gloss: the standard tier copies it (maintainer 2026-11-27, Paiwan plan page card r7b, "Yes, fix it,
    # tests first": the standard tier is always complete)
    assert std["w3"].replace("<UNCLEAR/>", "<UNCLEAR />").split(">", 1)[1].startswith("<UNCLEAR />")
    assert "".join(ET.fromstring(std["w3"]).itertext()).strip() == ""


def test_pure_unclear_morpheme_gloss_gets_a_standard_copy(tmp_path):
    # HPS shape: ka-ka-si-uljay-an, the first two morphemes glossed only "?" (<UNCLEAR/>) in the source
    d, t, r = make_r7_corpus(tmp_path, [
        '<W id="w1"><FORM kindOf="original">ka-si</FORM>'
        '<M id="w1m1"><FORM kindOf="original">ka</FORM><TRANSL xml:lang="eng" kindOf="original"><UNCLEAR/></TRANSL></M>'
        '<M id="w1m2"><FORM kindOf="original">si</FORM><TRANSL xml:lang="eng" kindOf="original">AF</TRANSL></M></W>'])
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    root = ET.parse(d / "a.xml").getroot()
    m = {mm.get("id"): {tr.get("kindOf"): tr for tr in mm.findall("TRANSL")} for mm in root.iter("M")}
    assert "standard" in m["w1m1"], "a morpheme glossed only <UNCLEAR/> gets a standard gloss"
    assert [c.tag for c in m["w1m1"]["standard"]] == ["UNCLEAR"] and not (m["w1m1"]["standard"].text or "").strip()
    assert m["w1m2"]["standard"].text == "AV"


def test_variant_ver_transl_standardized_with_ver(tmp_path):
    """A TRANSL with ver= is a variant reading: it gets no kindOf stamp (V022
    forbids two same-lang originals), but it IS standardized — its standard
    TRANSL carries the same ver value (V085 discriminates same-lang standards
    by ver). Multiple gloss languages coexist; dedup is per (lang, ver)."""
    xml = """<TEXT xml:lang="tay" id="t4">
<S id="s1"><FORM kindOf="original">x</FORM>
  <W id="w1"><FORM>abc</FORM>
    <M id="m1"><FORM>s</FORM>
      <TRANSL xml:lang="eng">AF</TRANSL>
      <TRANSL xml:lang="eng" ver="alt" notes="source reading">LF-AF</TRANSL>
      <TRANSL xml:lang="zho">主事焦點</TRANSL>
    </M>
  </W>
</S></TEXT>"""
    d = tmp_path / "XML"; d.mkdir(parents=True)
    (d / "a.xml").write_text(xml, encoding="utf-8")
    t = tmp_path / "table.tsv"
    with open(t, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["source_code", "count", "status", "standard", "basis",
                    "notes", "language_overrides"])
        w.writerows(TABLE)
    r = tmp_path / "rules.tsv"
    with open(r, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["pattern", "replacement", "description"])
        w.writerows(RULES)
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    root = ET.parse(d / "a.xml").getroot()
    m = root.find(".//M")
    trs = m.findall("TRANSL")
    # The variant original keeps its ver, stays unstamped, text unchanged
    variant_originals = [tr for tr in trs
                         if tr.get("ver") and tr.get("kindOf") != "standard"]
    assert len(variant_originals) == 1
    assert variant_originals[0].get("kindOf") is None
    assert variant_originals[0].text == "LF-AF"
    originals = [tr for tr in trs if tr.get("kindOf") == "original"]
    assert len(originals) == 2   # eng AF + zho, both stamped
    # Every gloss, variant included, gets a standard carrying its ver
    standards = {(tr.get("{http://www.w3.org/XML/1998/namespace}lang"),
                  tr.get("ver")): tr.text
                 for tr in trs if tr.get("kindOf") == "standard"}
    assert standards == {("eng", None): "AV",
                         ("eng", "alt"): "LV-AV",
                         ("zho", None): "主事焦點"}
    # Idempotent: a second run adds nothing (dedup keyed on (lang, ver))
    p2 = run(d, t, r)
    assert p2.returncode == 0, p2.stderr
    root2 = ET.parse(d / "a.xml").getroot()
    assert len(root2.find(".//M").findall("TRANSL")) == len(trs)


# ---------------------------------------------------------------------------
# Leipzig Rule 7 for voice, RULE7-PARENS, CONTEXT-ADD, --redo-changed (maintainer, 2026-11-15, unvoiced-verbs
# audit: Rule 7 "see(AV)"; "All 12,001 with a lexical gloss; the 3,684 on affixes/auxiliaries stay as they are";
# tests 2026-11-16: "Yes, add them to the same PR"). Gloss shapes are real published ones.
# ---------------------------------------------------------------------------

R7_TABLE = [
    ("AF", "100", "CONVERT", "AV", "voice ruling", "", ""),
    ("PF", "100", "CONVERT", "PV", "voice ruling", "", ""),
    ("AUX", "10", "KEEP", "AUX", "Leipzig", "", ""),
    # NTU's shape: a lexical gloss with a row only for a per-language override (KEEP, empty standard)
    ("become", "170", "KEEP", "", "lexical gloss elsewhere", "", "Bunun→COS"),
]
R7_RULES = [
    (r"\.", "KEEP-SEPARATOR", "period"),
    ("-", "KEEP-SEPARATOR", "hyphen"),
    ("=", "KEEP-SEPARATOR", "clitic"),
    ("x(CODE)", "RULE7-PARENS", "Rule 7 parentheses"),
    (r"[()\[\]（）]", "INVESTIGATE", "other parentheses are residue"),
    ("say&=aya", "CONTEXT-ADD→AV", "bare aya 'say' is AV"),
]


def _w(wid, form, *glosses, standard=None):
    ms = "".join(f'<M id="{wid}m{i}"><FORM kindOf="original">{form}</FORM>'
                 f'<TRANSL xml:lang="eng" kindOf="original">{g}</TRANSL>'
                 + (f'<TRANSL xml:lang="eng" kindOf="standard">{standard}</TRANSL>' if standard else "")
                 + "</M>" for i, g in enumerate(glosses, 1))
    return f'<W id="{wid}"><FORM kindOf="original">{form}</FORM>{ms}</W>'


def make_r7_corpus(tmp_path, words, extra_rules=()):
    d = tmp_path / "XML"
    d.mkdir(parents=True, exist_ok=True)
    (d / "a.xml").write_text(
        '<TEXT xml:lang="pwn" id="t1"><S id="s1"><FORM kindOf="original">x</FORM>'
        + "".join(words) + "</S></TEXT>", encoding="utf-8")
    t, r = tmp_path / "table.tsv", tmp_path / "rules.tsv"
    for path, head, rows in ((t, ["source_code", "count", "status", "standard", "basis", "notes",
                                  "language_overrides"], R7_TABLE),
                             (r, ["pattern", "replacement", "description"],
                              list(R7_RULES) + [list(x) + [""] for x in extra_rules])):
        with open(path, "w", newline="", encoding="utf-8") as h:
            w = csv.writer(h, delimiter="\t", lineterminator="\n")
            w.writerow(head)
            w.writerows(rows)
    return d, t, r


def m_standards(d):
    root = ET.parse(d / "a.xml").getroot()
    return {m.get("id"): [tr.text for tr in m.findall("TRANSL") if tr.get("kindOf") == "standard"]
            for m in root.iter("M")}


def test_rule7_voice_fused_with_a_lexical_gloss_moves_into_parentheses(tmp_path):
    d, t, r = make_r7_corpus(tmp_path, [
        _w("w1", "kmen", "AF.eat"),        # Rule 4 voice + lexical gloss -> Rule 7
        _w("w2", "na", "AUX.AF"),          # voice on an auxiliary: no lexical piece, stays Rule 4
        _w("w3", "ki", "PF.FUT.go"),       # other codes stay in the group
        _w("w4", "ma", "AF.become"),       # lexical despite its override-only table row (NTU, merge with #355)
    ])
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    assert m_standards(d) == {"w1m1": ["eat(AV)"], "w2m1": ["AUX.AV"], "w3m1": ["FUT.go(PV)"],
                              "w4m1": ["become(AV)"]}


def test_rule7_parens_converts_code_parens_and_leaves_others_as_residue(tmp_path):
    d, t, r = make_r7_corpus(tmp_path, [
        _w("w1", "matsai", "die(AF)"),     # codes only in the parentheses: converted, kept as Rule 7
        _w("w2", "kui", "(name)"),         # anything else in parentheses: kept as written, and reported
    ])
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    assert m_standards(d) == {"w1m1": ["die(AV)"], "w2m1": ["(name)"]}
    assert "parentheses kept" in p.stdout and "'(name)'" in p.stdout


def test_context_add_gives_voice_only_to_the_bare_word(tmp_path):
    d, t, r = make_r7_corpus(tmp_path, [
        _w("w1", "aya", "say"),            # bare aya: gets AV
        _w("w2", "aya", "say", "AF"),      # already voiced: untouched
        _w("w3", "vaik", "say"),           # same gloss, other stem: untouched
    ])
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    assert m_standards(d) == {"w1m1": ["say(AV)"], "w2m1": ["say"], "w2m2": ["AV"], "w3m1": ["say"]}
    root = ET.parse(d / "a.xml").getroot()
    originals = [tr.text for tr in root.iter("TRANSL") if tr.get("kindOf") == "original"]
    assert originals == ["say", "say", "AF", "say"]          # POL-036: originals untouched


def _ww(wid, form, wgloss, pieces):
    """A word with its own word-level gloss and one M per (form, gloss) piece."""
    ms = "".join(f'<M id="{wid}m{i}"><FORM kindOf="original">{f}</FORM>'
                 f'<TRANSL xml:lang="eng" kindOf="original">{g}</TRANSL></M>' for i, (f, g) in enumerate(pieces, 1))
    return (f'<W id="{wid}"><FORM kindOf="original">{form}</FORM>'
            f'<TRANSL xml:lang="eng" kindOf="original">{wgloss}</TRANSL>{ms}</W>')


def test_context_add_writes_the_voice_on_the_word_gloss_too(tmp_path):
    # maintainer 2026-12-24, "Case or Voice Label: Decisions" page, card wm-av ("Cause 1: the bare-verb rule writes
    # (AV) on the morpheme gloss only"): chose "Also write (AV) on the word-level gloss (a change to a shared tool)".
    d, t, r = make_r7_corpus(tmp_path, [
        _ww("w1", "aya", "say", [("aya", "say")]),                        # one morpheme: word and morpheme alike
        _ww("w2", "aya=anga", "say=COS", [("aya", "say"), ("=anga", "COS")]),   # the stem's piece of the word gloss
        _ww("w3", "aya", "say", [("aya", "say"), ("", "AF")]),            # already voiced: neither level changes
        _ww("w4", "aya=aya", "say=say", [("aya", "say"), ("=aya", "say")]),     # two pieces alike: each morpheme's own
    ])
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    root = ET.parse(d / "a.xml").getroot()
    words = {w.get("id"): [tr.text for tr in w.findall("TRANSL") if tr.get("kindOf") == "standard"]
             for w in root.iter("W")}
    assert words == {"w1": ["say(AV)"], "w2": ["say(AV)=COS"], "w3": ["say"], "w4": ["say(AV)=say(AV)"]}
    assert m_standards(d)["w4m1"] == m_standards(d)["w4m2"] == ["say(AV)"]
    assert m_standards(d)["w1m1"] == ["say(AV)"] and m_standards(d)["w2m1"] == ["say(AV)"]
    originals = [tr.text for w in root.iter("W") for tr in w.findall("TRANSL") if tr.get("kindOf") == "original"]
    assert originals == ["say", "say=COS", "say", "say=say"]              # POL-036: originals untouched


def test_context_add_finds_a_word_whose_morphemes_carry_no_gloss(tmp_path):
    # maintainer 2026-12-25, "Case or Voice Label: Decisions" page, card "28 Saisiyat words lost “(AV)” on their
    # word-level standard gloss": chose "Make the rule also find a word that has no morpheme elements (a change to
    # the shared tool apply_gloss_standard.py)". The rule's gloss is then looked for among the pieces of the word's
    # own gloss, and the other gloss languages get the voice on the piece at the same position.
    def word(wid, form, eng, zho, ms=""):
        return (f'<W id="{wid}"><FORM kindOf="original">{form}</FORM>'
                f'<TRANSL xml:lang="eng" kindOf="original">{eng}</TRANSL>'
                f'<TRANSL xml:lang="zho" kindOf="original">{zho}</TRANSL>{ms}</W>')
    bare = '<M id="{0}m{1}"><FORM kindOf="original">{2}</FORM></M>'
    d, t, r = make_r7_corpus(tmp_path, [
        word("w1", "aya", "say", "&lt;x&gt;說"),                              # no morpheme elements
        word("w2", "ay-aya", "RED-say", "&lt;x&gt;重疊-說",                    # morphemes without glosses
             bare.format("w2", 1, "ay") + bare.format("w2", 2, "aya")),
        word("w3", "aya", "AF.say", "說"),                                    # already voiced: untouched
        word("w4", "vaik", "say", "說"),                                      # other stem: untouched
        word("w5", "aya", "say-say", "說-說"),                                # two pieces alike: left alone
    ], extra_rules=[("say&=ay-aya", "CONTEXT-ADD→AV")])
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    root = ET.parse(d / "a.xml").getroot()
    words = {w.get("id"): {tr.get("{http://www.w3.org/XML/1998/namespace}lang"): tr.text
                           for tr in w.findall("TRANSL") if tr.get("kindOf") == "standard"}
             for w in root.iter("W")}
    assert words["w1"] == {"eng": "say(AV)", "zho": "<x>說(AV)"}
    assert words["w2"] == {"eng": "RED-say(AV)", "zho": "<x>重疊-說(AV)"}
    assert words["w3"] == {"eng": "say(AV)", "zho": "說"}     # the source's own AF, converted; nothing added to 說
    assert words["w4"] == {"eng": "say", "zho": "說"}
    assert words["w5"] == {"eng": "say-say", "zho": "說-說"}


def test_redo_changed_replaces_tool_made_and_keeps_hand_made_standards(tmp_path):
    d, t, r = make_r7_corpus(tmp_path, [
        _w("w1", "kmen", "AF.eat", standard="AV.eat"),     # what the tool made before Rule 7: re-derived
        _w("w2", "kmen", "AF.eat", standard="AV.eat.it"),  # not the tool's output (hand-made): kept
        _w("w3", "aya", "say", standard="say"),            # tool-made, and a CONTEXT-ADD word: re-derived
    ])
    p = run(d, t, r)                                         # without the flag: existing standards kept
    assert p.returncode == 0, p.stderr
    assert m_standards(d) == {"w1m1": ["AV.eat"], "w2m1": ["AV.eat.it"], "w3m1": ["say"]}
    p = subprocess.run([sys.executable, str(TOOL), "--path", str(d), "--table", str(t), "--rules", str(r),
                        "--redo-changed", "--write"], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    assert m_standards(d) == {"w1m1": ["eat(AV)"], "w2m1": ["AV.eat.it"], "w3m1": ["say(AV)"]}
    assert "redone=2" in p.stdout and "handmade_standard_kept=1" in p.stdout


def test_whole_gloss_rule_converts_only_an_exact_whole_gloss(tmp_path):
    # maintainer 2026-11-16 (unvoiced-verbs audit, whole_gloss_rule_r8): "Yes" to a rule that replaces one exact
    # whole gloss. Shapes are real: HPS "(name)", "(name)-(name)", "go<perf>-(place)-nom"; Yedda "ligature (LIG)".
    # Since 2026-11-28 it also replaces one exact piece between separators (maintainer, PERF/NMLZ page card
    # hps_pieces: "Approve the shared-tool change; rebuild HPS (2 word glosses change)").
    d, t, r = make_r7_corpus(tmp_path, [
        _w("w1", "Tjukutjuku", "(name)"),                 # exact match: -> PN
        _w("w2", "Kuɫe-Pulelelelengan", "(name)-(name)"),  # each piece exactly (name): -> PN-PN
        _w("w3", "a", "ligature (LIG)"),                  # exact match, with a space inside: -> LNK
        _w("w4", "a", "ligature (LIG)?"),                 # one character more: residue, copied as is
        _w("w5", "kui", "(place)"),                       # no rule for it: residue, copied as is
        _w("w6", "s&lt;in&gt;a-Takaw-an", "go&lt;x&gt;-(name)-y"),   # one piece between hyphens, beside an infix: -> go<x>-PN-y
        _w("w7", "Takaw-an", "x(name)-y"),                # (name) inside a piece, not the whole piece: residue
    ])
    with open(r, "a", encoding="utf-8") as h:
        h.write("(name)\tWHOLE-GLOSS→PN\tHPS names\nligature (LIG)\tWHOLE-GLOSS→LNK\tYedda prose gloss\n")
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    assert m_standards(d) == {"w1m1": ["PN"], "w2m1": ["PN-PN"], "w3m1": ["LNK"],
                              "w4m1": ["ligature (LIG)?"], "w5m1": ["(place)"],
                              "w6m1": ["go<x>-PN-y"], "w7m1": ["x(name)-y"]}
    root = ET.parse(d / "a.xml").getroot()
    assert [tr.text for tr in root.iter("TRANSL") if tr.get("kindOf") == "original"] == \
        ["(name)", "(name)-(name)", "ligature (LIG)", "ligature (LIG)?", "(place)",
         "go<x>-(name)-y", "x(name)-y"]   # POL-036: originals untouched
# ---- LGR Rule 7 parens + notes-attribute parens (maintainer 2026-11-15:
# "these should remain Rule 7. But that also means our gloss standardizer
# needs to handle such cases appropriately."; card P3 "drop") ----

PAREN_RULES = RULES + [
    ("x (CODE)", "RULE7-PARENS-SPACED",
     "LGR Rule 7 code-only parens after a gloss, also after a space (dropped); replaces KEEP-PARENS "
     "(maintainer 2026-11-17: 'Bracket fold: Approved.')"),
    (r"\(ritual\)", "NOTE-PARENS",
     "clarifier moves to the standard TRANSL's notes attribute"),
]
PAREN_XML = """<TEXT xml:lang="tay" id="t5">
<S id="s1">
  <FORM kindOf="original">x</FORM>
  <W id="w1"><FORM>a</FORM>
    <TRANSL xml:lang="eng" kindOf="original">go (AF)</TRANSL>
  </W>
  <W id="w2"><FORM>b</FORM>
    <TRANSL xml:lang="eng" kindOf="original">LF-ring(AF)</TRANSL>
  </W>
  <W id="w3"><FORM>c</FORM>
    <TRANSL xml:lang="eng" kindOf="original">one(person)</TRANSL>
  </W>
  <W id="w4"><FORM>d</FORM>
    <TRANSL xml:lang="eng" kindOf="original">sikaisiisi (ritual)</TRANSL>
  </W>
</S>
</TEXT>"""


def make_paren_corpus(tmp_path):
    d = tmp_path / "XML"
    d.mkdir(parents=True, exist_ok=True)
    (d / "a.xml").write_text(PAREN_XML, encoding="utf-8")
    t = tmp_path / "table.tsv"
    with open(t, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["source_code", "count", "status", "standard", "basis",
                    "notes", "language_overrides"])
        w.writerows(TABLE)
    r = tmp_path / "rules.tsv"
    with open(r, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["pattern", "replacement", "description"])
        w.writerows(PAREN_RULES)
    return d, t, r


def test_rule7_parens_spaced_kept_converted_space_stripped(tmp_path):
    d, t, r = make_paren_corpus(tmp_path)
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    _, g = glosses(d)
    assert g["w1"][("standard",)] == "go(AV)"       # space stripped, AF->AV inside
    assert g["w2"][("standard",)] == "LV-ring(AV)"  # outside and inside both convert
    assert g["w1"][("original",)] == "go (AF)"      # original untouched


def test_unmatched_parens_still_residue(tmp_path):
    d, t, r = make_paren_corpus(tmp_path)
    p = run(d, t, r)
    _, g = glosses(d)
    assert g["w3"][("standard",)] == "one(person)"  # verbatim, still flagged
    assert "one(person)" in p.stdout


def test_note_parens_moved_to_notes_attribute(tmp_path):
    d, t, r = make_paren_corpus(tmp_path)
    run(d, t, r)
    root = ET.parse(d / "XML" / "a.xml" if (d / "XML").exists() else d / "a.xml").getroot()
    w4 = [w for w in root.iter("W") if w.get("id") == "w4"][0]
    std = [tr for tr in w4.findall("TRANSL") if tr.get("kindOf") == "standard"]
    assert len(std) == 1
    assert std[0].text == "sikaisiisi"
    assert std[0].get("notes") == "(ritual)"


# ---- context-rule fallback falls through to the table (maintainer card Q5
# 2026-11-15, choice "yes": the 'arup exception needs REC&'arup-, and atoms
# with context rules in OTHER words must still convert by the table) ----

FALLBACK_RULES = RULES + [
    ("AF&zz-", "CONTEXT-CONVERT→XX", "AF on a zz- word becomes XX"),
]
FALLBACK_XML = """<TEXT xml:lang="tay" id="t6">
<S id="s1">
  <FORM kindOf="original">x</FORM>
  <W id="w1"><FORM>zzat</FORM>
    <M id="m1"><FORM>zz-</FORM><TRANSL xml:lang="eng" kindOf="original">AF</TRANSL></M>
    <M id="m2"><FORM>at</FORM><TRANSL xml:lang="eng" kindOf="original">eat</TRANSL></M>
  </W>
  <W id="w2"><FORM>kmen</FORM>
    <M id="m3"><FORM>kmen</FORM><TRANSL xml:lang="eng" kindOf="original">AF-eat</TRANSL></M>
  </W>
</S>
</TEXT>"""


def test_context_fallback_goes_to_table(tmp_path):
    d = tmp_path / "XML"
    d.mkdir(parents=True, exist_ok=True)
    (d / "a.xml").write_text(FALLBACK_XML, encoding="utf-8")
    t = tmp_path / "table.tsv"
    with open(t, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["source_code", "count", "status", "standard", "basis",
                    "notes", "language_overrides"])
        w.writerows(TABLE)
    r = tmp_path / "rules.tsv"
    with open(r, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["pattern", "replacement", "description"])
        w.writerows(FALLBACK_RULES)
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    _, g = glosses(d)
    assert g["m1"][("standard",)] == "XX"       # context rule fires on the zz- word
    assert g["m3"][("standard",)] == "AF-eat"[:0] + "AV-eat"  # no zz-: falls through to the table (AF->AV), not kept


# ---- +bound context pattern (maintainer q_cmpr 2026-11-16: "convert only
# more/tja- -> CMPR, and only when tja is bound (not when free-standing)") ----

BOUND_RULES = RULES + [
    ("AF&+bound", "CONTEXT-CONVERT→BB", "AF only in multi-morpheme words"),
]
BOUND_XML = """<TEXT xml:lang="tay" id="t7">
<S id="s1">
  <FORM kindOf="original">x</FORM>
  <W id="w1"><FORM>tja-vulung</FORM>
    <M id="m1"><FORM>tja</FORM><TRANSL xml:lang="eng" kindOf="original">AF</TRANSL></M>
    <M id="m2"><FORM>vulung</FORM><TRANSL xml:lang="eng" kindOf="original">old</TRANSL></M>
  </W>
  <W id="w2"><FORM>tja</FORM>
    <M id="m3"><FORM>tja</FORM><TRANSL xml:lang="eng" kindOf="original">AF</TRANSL></M>
  </W>
</S>
</TEXT>"""


def test_bound_context_pattern(tmp_path):
    d = tmp_path / "XML"
    d.mkdir(parents=True, exist_ok=True)
    (d / "a.xml").write_text(BOUND_XML, encoding="utf-8")
    t = tmp_path / "table.tsv"
    with open(t, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["source_code", "count", "status", "standard", "basis",
                    "notes", "language_overrides"])
        w.writerows([("NOM", "80", "KEEP", "NOM", "Leipzig", "", "")])
    r = tmp_path / "rules.tsv"
    with open(r, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["pattern", "replacement", "description"])
        w.writerows(BOUND_RULES)
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    _, g = glosses(d)
    assert g["m1"][("standard",)] == "BB"   # bound: rule fires
    assert g["m3"][("standard",)] == "AF"   # free-standing: falls to table, kept


def test_rule7_parens_without_spaced_needs_the_parens_attached(tmp_path):
    # Without RULE7-PARENS-SPACED a space before the parens is not a Rule 7 group: the space stays, and the code in
    # the parentheses converts as in any gloss with parentheses (maintainer 2026-12-16, infix-gloss page round 4,
    # card 1). PARENS-RESIDUE-WHOLE (Yedda, whose prose defines codes that way: "conjunction (CONJ)") copies it whole.
    d, t, r = make_r7_corpus(tmp_path, [_w("w1", "a", "go (AF)"), _w("w2", "b", "go(AF)")])
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    assert m_standards(d) == {"w1m1": ["go (AV)"], "w2m1": ["go(AV)"]}


def test_parens_residue_whole_keeps_the_earlier_behavior(tmp_path):
    d, t, r = make_r7_corpus(tmp_path, [_w("w1", "a", "go (AF)"), _w("w2", "b", "go(AF)")])
    with open(r, "a", newline="") as h:
        csv.writer(h, delimiter="\t", lineterminator="\n").writerow(
            ["x", "PARENS-RESIDUE-WHOLE", "parenthesised glosses are prose: copy them whole"])
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    assert m_standards(d) == {"w1m1": ["go (AF)"], "w2m1": ["go(AV)"]}   # Rule 7 still applies
    assert "residue" in p.stdout and "'go (AF)'" in p.stdout


INFIX_XML = """<TEXT xml:lang="trv" id="t6">
<S id="s1">
  <FORM kindOf="original">x</FORM>
  <W id="w1"><FORM kindOf="original">r&lt;em&gt;eŋaw</FORM>
    <TRANSL xml:lang="eng" kindOf="original">AF-talk</TRANSL>
    <M id="w1m1"><FORM kindOf="original">r-eŋaw</FORM><TRANSL xml:lang="eng" kindOf="original">talk</TRANSL></M>
    <M id="w1m2"><FORM kindOf="original">-em-</FORM><TRANSL xml:lang="eng" kindOf="original">AF</TRANSL></M>
  </W>
  <W id="w2"><FORM kindOf="original">S&lt;em&gt;&lt;en&gt;teruŋ=ku</FORM>
    <TRANSL xml:lang="eng" kindOf="original">AF-PRF-meet=1SG.NOM</TRANSL>
    <M id="w2m1"><FORM kindOf="original">S-teruŋ</FORM><TRANSL xml:lang="eng" kindOf="original">meet</TRANSL></M>
    <M id="w2m2"><FORM kindOf="original">-em-</FORM><TRANSL xml:lang="eng" kindOf="original">AF</TRANSL></M>
    <M id="w2m3"><FORM kindOf="original">-en-</FORM><TRANSL xml:lang="eng" kindOf="original">PRF</TRANSL></M>
    <M id="w2m4"><FORM kindOf="original">=ku</FORM><TRANSL xml:lang="eng" kindOf="original">1SG.NOM</TRANSL></M>
  </W>
  <W id="w3"><FORM kindOf="original">m-ita</FORM>
    <TRANSL xml:lang="eng" kindOf="original">AF-see</TRANSL>
    <M id="w3m1"><FORM kindOf="original">m-</FORM><TRANSL xml:lang="eng" kindOf="original">AF</TRANSL></M>
    <M id="w3m2"><FORM kindOf="original">ita</FORM><TRANSL xml:lang="eng" kindOf="original">see</TRANSL></M>
  </W>
</S>
</TEXT>"""


def test_infix_gloss_brackets_on_words_with_an_infix_morpheme(tmp_path):
    # Naomi-Tsukida shapes (maintainer 2026-11-17: "All this should go into our pending PR"): the gloss of a
    # morpheme written -X- (POL-014) goes in angle brackets in the word gloss, LGR Rule 9; a prefix does not.
    d = tmp_path / "XML"
    d.mkdir(parents=True, exist_ok=True)
    (d / "a.xml").write_text(INFIX_XML, encoding="utf-8")
    _d, t, r = make_r7_corpus(tmp_path / "tables", [])
    with open(r, "a", encoding="utf-8") as h:
        h.write("-X-\tINFIX-GLOSS-BRACKETS\tLGR Rule 9\n")
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    root = ET.parse(d / "a.xml").getroot()
    std = {w.get("id"): [x.text for x in w.findall("TRANSL") if x.get("kindOf") == "standard"] for w in root.iter("W")}
    assert std == {"w1": ["<AV>talk"], "w2": ["<AV><PRF>meet=1SG.NOM"], "w3": ["AV-see"]}


TWIN_XML = """<TEXT xml:lang="trv" id="t7">
<S id="s1">
  <FORM kindOf="original">x</FORM>
  <W id="w1"><FORM kindOf="original">k&lt;m&gt;barux</FORM>
    <M id="m1"><FORM kindOf="original">-m-</FORM>
      <TRANSL xml:lang="zho" kindOf="original">&lt;AF&gt;</TRANSL><TRANSL xml:lang="eng" kindOf="original">&lt;m&gt;</TRANSL></M>
    <M id="m2"><FORM kindOf="original">-n-</FORM>
      <TRANSL xml:lang="zho" kindOf="original">&lt;AF&gt;</TRANSL><TRANSL xml:lang="eng" kindOf="original">&lt;n&gt;</TRANSL></M>
  </W>
  <W id="w2"><FORM kindOf="original">s&lt;m&gt;ari</FORM>
    <M id="m3"><FORM kindOf="original">-m-</FORM>
      <TRANSL xml:lang="zho" kindOf="original">&lt;PFV&gt;</TRANSL><TRANSL xml:lang="eng" kindOf="original">&lt;m&gt;</TRANSL></M>
  </W>
</S>
</TEXT>"""


def test_twin_voice_replaces_a_self_gloss_with_the_other_tiers_voice(tmp_path):
    # maintainer 2026-11-17: "If a verb has an affix that is self-glossed in one language but glossed as a voice
    # marker in the other language AND its form is one that often appears voice-glossed, replace the self-gloss
    # with the voice gloss." Shape: NTU Seediq grammar k<m>barux, -m- glossed zho <主事焦點> / eng <m>.
    d = tmp_path / "XML"
    d.mkdir(parents=True, exist_ok=True)
    (d / "a.xml").write_text(TWIN_XML, encoding="utf-8")
    _d, t, r = make_r7_corpus(tmp_path / "tables", [])
    with open(r, "a", encoding="utf-8") as h:
        h.write("<([^<>]+)>\tKEEP-BRACKETS\tinfix\nm@Seediq\tTWIN-VOICE\tform m, Seediq\n")
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    root = ET.parse(d / "a.xml").getroot()
    std = {m.get("id"): {x.get("{http://www.w3.org/XML/1998/namespace}lang"): x.text for x in m.findall("TRANSL")
                         if x.get("kindOf") == "standard"} for m in root.iter("M")}
    assert std["m1"] == {"zho": "<AV>", "eng": "<AV>"}    # listed form, other tier a voice code: replaced
    assert std["m2"] == {"zho": "<AV>", "eng": "<n>"}     # form n not listed: kept
    assert std["m3"] == {"zho": "<PFV>", "eng": "<m>"}    # other tier is not a voice code: kept
    assert [x.text for x in root.iter("TRANSL") if x.get("kindOf") == "original"] == \
        ["<AF>", "<m>", "<AF>", "<n>", "<PFV>", "<m>"]    # POL-036: originals untouched


# ---- language-scoped context rules (maintainer, case page Bunun note
# 2026-11-17: "We need to fix the zho side specifically for those items.
# This probably requires some new functionality." — 處格 on Bunun -an words
# must become LV while Kavalan's genuine locative marker an stays LOC) ----

SCOPED_RULES = RULES + [
    ("AF@Kavalan&-an", "CONTEXT-CONVERT→KK", "AF on -an words, Kavalan only"),
]
SCOPED_XML = """<TEXT xml:lang="{lang}" id="t8">
<S id="s1">
  <FORM kindOf="original">x</FORM>
  <W id="w1"><FORM>tayan</FORM>
    <M id="m1"><FORM>tay</FORM><TRANSL xml:lang="eng" kindOf="original">see</TRANSL></M>
    <M id="m2"><FORM>-an</FORM><TRANSL xml:lang="eng" kindOf="original">AF</TRANSL></M>
  </W>
</S>
</TEXT>"""


def _scoped(tmp_path, lang):
    d = tmp_path / "XML"
    d.mkdir(parents=True, exist_ok=True)
    (d / "a.xml").write_text(SCOPED_XML.format(lang=lang), encoding="utf-8")
    t = tmp_path / "table.tsv"
    with open(t, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["source_code", "count", "status", "standard", "basis",
                    "notes", "language_overrides"])
        w.writerows(TABLE)
    r = tmp_path / "rules.tsv"
    with open(r, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["pattern", "replacement", "description"])
        w.writerows(SCOPED_RULES)
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    return glosses(d)[1]


def test_language_scoped_context_rule(tmp_path):
    g = _scoped(tmp_path, "ckv")               # Kavalan: rule fires
    assert g["m2"][("standard",)] == "KK"
    g = _scoped(tmp_path / "b", "tay")         # Atayal: rule skipped, table applies
    assert g["m2"][("standard",)] == "AV"


# ---- positional context patterns: "-an" must mean a NON-INITIAL morpheme,
# "an-" an INITIAL one (Bunun an-sain-un false positive, 2026-11-17: the
# prefix an- must not satisfy the suffix pattern -an) ----

POS_XML = """<TEXT xml:lang="tay" id="t9">
<S id="s1">
  <FORM kindOf="original">x</FORM>
  <W id="w1"><FORM>an-sain</FORM>
    <M id="m1"><FORM>an</FORM><TRANSL xml:lang="eng" kindOf="original">carry</TRANSL></M>
    <M id="m2"><FORM>sain</FORM><TRANSL xml:lang="eng" kindOf="original">AF</TRANSL></M>
  </W>
  <W id="w2"><FORM>tay-an</FORM>
    <M id="m3"><FORM>tay</FORM><TRANSL xml:lang="eng" kindOf="original">see</TRANSL></M>
    <M id="m4"><FORM>an</FORM><TRANSL xml:lang="eng" kindOf="original">AF</TRANSL></M>
  </W>
</S>
</TEXT>"""


def test_suffix_pattern_requires_non_initial_morpheme(tmp_path):
    d = tmp_path / "XML"
    d.mkdir(parents=True, exist_ok=True)
    (d / "a.xml").write_text(POS_XML, encoding="utf-8")
    t = tmp_path / "table.tsv"
    with open(t, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["source_code", "count", "status", "standard", "basis",
                    "notes", "language_overrides"])
        w.writerows(TABLE)
    r = tmp_path / "rules.tsv"
    with open(r, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["pattern", "replacement", "description"])
        w.writerows(RULES + [("AF&an$", "CONTEXT-CONVERT→SS", "AF on words whose an is non-initial")])
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    _, g = glosses(d)
    assert g["m2"][("standard",)] == "AV"   # word's an is INITIAL (prefix): rule must NOT fire; table applies
    assert g["m4"][("standard",)] == "SS"   # word's an is non-initial (suffix): rule fires


# ---- EMBEDDED-CODE: a fullwidth-paren code attached to a lexical gloss is
# rewritten period-joined (LGR Rule 4), the inner atom converted by the table
# (maintainer 2026-11-17, Chang 他（屬格）: "We will need our standardization
# to convert to use period notation (他.GEN) during standardization, but
# leaving the original tier alone.") ----

EMB_TABLE = TABLE + [
    ("屬格", "9", "CONVERT", "GEN", "ruling", "", ""),
]
EMB_RULES = RULES + [
    ("（([^（）]+)）", "EMBEDDED-CODE",
     "fullwidth parens attach a code — rewrite period-joined, look up inner"),
]
EMB_XML = """<TEXT xml:lang="trv" id="t9">
<S id="s1">
  <FORM kindOf="original">x</FORM>
  <W id="w1"><FORM>a</FORM>
    <TRANSL xml:lang="zho" kindOf="original">他（屬格）</TRANSL>
  </W>
  <W id="w2"><FORM>b</FORM>
    <TRANSL xml:lang="zho" kindOf="original">LF-吃-他（屬格）</TRANSL>
  </W>
  <W id="w3"><FORM>c</FORM>
    <TRANSL xml:lang="zho" kindOf="original">他（FIL）</TRANSL>
  </W>
</S>
</TEXT>"""


def make_embedded_corpus(tmp_path):
    d = tmp_path / "XML"
    d.mkdir(parents=True, exist_ok=True)
    (d / "a.xml").write_text(EMB_XML, encoding="utf-8")
    t = tmp_path / "table.tsv"
    with open(t, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["source_code", "count", "status", "standard", "basis",
                    "notes", "language_overrides"])
        w.writerows(EMB_TABLE)
    r = tmp_path / "rules.tsv"
    with open(r, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["pattern", "replacement", "description"])
        w.writerows(EMB_RULES)
    return d, t, r


def test_embedded_code_rewritten_period_joined(tmp_path):
    d, t, r = make_embedded_corpus(tmp_path)
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    _, g = glosses(d)
    assert g["w1"][("standard",)] == "他.GEN"          # （屬格）→ .GEN
    assert g["w2"][("standard",)] == "LV-吃-他.GEN"    # composite: all atoms convert
    assert g["w1"][("original",)] == "他（屬格）"       # original untouched


def test_embedded_code_undecided_inner_copied_verbatim(tmp_path):
    d, t, r = make_embedded_corpus(tmp_path)
    run(d, t, r)
    _, g = glosses(d)
    # notation standardized even while the inner atom awaits a ruling;
    # the FIL row still reads UNDECIDED in the table (the to-do list)
    assert g["w3"][("standard",)] == "他.FIL"


# ---- next-word context (maintainer 2026-11-24, Paiwan a page q1: "NLK before a
# voice-marked word for sure.") — "+free" = the word is one morpheme;
# ">A|B" = the NEXT word in the same sentence has source-gloss atom A or B;
# "!>X" = it has none of X; conditions joined by "&" must all hold ----

NEXT_RULES = RULES + [
    ("c&+free&>af|pf&!>nom", "CONTEXT-CONVERT→LNK", "standalone c before a voice-marked word"),
]
NEXT_XML = """<TEXT xml:lang="pwn" id="t9">
<S id="s1">
  <FORM kindOf="original">x</FORM>
  <W id="w1"><FORM>a</FORM><TRANSL xml:lang="eng" kindOf="original">c</TRANSL>
    <M id="m1"><FORM>a</FORM><TRANSL xml:lang="eng" kindOf="original">c</TRANSL></M></W>
  <W id="w2"><FORM>s&lt;em&gt;a</FORM><TRANSL xml:lang="eng" kindOf="original">go&lt;af&gt;</TRANSL></W>
  <W id="w3"><FORM>a</FORM><TRANSL xml:lang="eng" kindOf="original">c</TRANSL></W>
  <W id="w4"><FORM>si-tsuay-an</FORM><TRANSL xml:lang="eng" kindOf="original">if-long.time-nom</TRANSL></W>
  <W id="w5"><FORM>a</FORM><TRANSL xml:lang="eng" kindOf="original">c</TRANSL></W>
  <W id="w6"><FORM>vavayan</FORM><TRANSL xml:lang="eng" kindOf="original">female</TRANSL></W>
  <W id="w7"><FORM>a-zua</FORM><TRANSL xml:lang="eng" kindOf="original">c-that</TRANSL>
    <M id="m7a"><FORM>a</FORM><TRANSL xml:lang="eng" kindOf="original">c</TRANSL></M>
    <M id="m7b"><FORM>zua</FORM><TRANSL xml:lang="eng" kindOf="original">that</TRANSL></M></W>
  <W id="w8"><FORM>k-pf</FORM><TRANSL xml:lang="eng" kindOf="original">eat-pf</TRANSL></W>
  <W id="w9"><FORM>a</FORM><TRANSL xml:lang="eng" kindOf="original">c</TRANSL></W>
</S>
<S id="s2">
  <FORM kindOf="original">y</FORM>
  <W id="w10"><FORM>s&lt;em&gt;a</FORM><TRANSL xml:lang="eng" kindOf="original">go&lt;af&gt;</TRANSL></W>
</S>
</TEXT>"""


def test_next_word_context_pattern(tmp_path):
    d = tmp_path / "XML"
    d.mkdir(parents=True, exist_ok=True)
    (d / "a.xml").write_text(NEXT_XML, encoding="utf-8")
    t = tmp_path / "table.tsv"
    with open(t, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["source_code", "count", "status", "standard", "basis",
                    "notes", "language_overrides"])
        w.writerows([("c", "9", "CONVERT", "NOM", "ruling", "", ""),
                     ("af", "2", "CONVERT", "AV", "ruling", "", ""),
                     ("pf", "1", "CONVERT", "PV", "ruling", "", "")])
    r = tmp_path / "rules.tsv"
    with open(r, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["pattern", "replacement", "description"])
        w.writerows(NEXT_RULES)
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    _, g = glosses(d)
    assert g["w1"][("standard",)] == "LNK"      # next word go<af>: fires, word level
    assert g["m1"][("standard",)] == "LNK"      # ... and morpheme level
    assert g["w3"][("standard",)] == "NOM"      # next word has nom: excluded
    assert g["w5"][("standard",)] == "NOM"      # next word has no voice code
    assert g["m7a"][("standard",)] == "NOM"     # a- inside a-zua: not +free
    assert g["w7"][("standard",)] == "NOM-that"
    assert g["w9"][("standard",)] == "NOM"      # sentence-final: s2's first word does not count
    assert g["w2"][("standard",)] == "go<AV>"   # other words unaffected


# ---- ATOMS→ / ATOMS-KEEP (maintainer 2026-11-27, pronoun glosses page round 2, card t1: "Yes, add it, tests
# first"): a run of period-joined atoms inside a gloss piece becomes one label, or is kept exactly as written ----

def test_atoms_rule_joins_period_joined_atoms_inside_any_piece(tmp_path):
    # RauDong shape: person and number as two atoms, inside a longer gloss (Leipzig Rule 5: 3SG, not 3.SG)
    d, t, r = make_r7_corpus(tmp_path, [
        _w("w1", "za", "3.S.GEN"),          # at the start of a piece -> 3SG.GEN
        _w("w2", "ku", "AF-1.P.NOM"),       # in the second piece -> AV-1PL.NOM
        _w("w3", "ta", "3.S"),              # the whole gloss -> 3SG
        _w("w4", "su", "13.S"),             # no partial-atom match: 13 is not 3
        _w("w5", "si", "3.SX"),             # no partial-atom match: SX is not S
        _w("w6", "ni", "3-S"),              # not period-joined: no match
    ])
    with open(r, "a", encoding="utf-8") as h:
        h.write("3.S\tATOMS→3SG\tperson-number\n1.P\tATOMS→1PL\tperson-number\n")
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    assert m_standards(d) == {"w1m1": ["3SG.GEN"], "w2m1": ["AV-1PL.NOM"], "w3m1": ["3SG"],
                              "w4m1": ["13.S"], "w5m1": ["3.SX"], "w6m1": ["3-S"]}


def test_atoms_keep_leaves_the_matched_atoms_unconverted(tmp_path):
    # NTU shape: "I" converts on its own, but not inside the fixed expression I.wonder (card p7)
    d, t, r = make_r7_corpus(tmp_path, [
        _w("w1", "aku", "I"),
        _w("w2", "aku", "AF-I.wonder"),
        _w("w3", "aku", "I-AF"),
    ])
    with open(t, "a", encoding="utf-8") as h:
        h.write("I\t3\tCONVERT\t1SG\ttest\t\t\n")
    with open(r, "a", encoding="utf-8") as h:
        h.write("I.wonder\tATOMS-KEEP\tfixed expression\n")
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    assert m_standards(d) == {"w1m1": ["1SG"], "w2m1": ["AV-I.wonder"], "w3m1": ["1SG-AV"]}


def test_atoms_replacement_is_not_converted_again(tmp_path):
    # the label is final: a table row for one of its atoms does not touch it
    d, t, r = make_r7_corpus(tmp_path, [_w("w1", "madju", "f-pl-3rd.pers")])
    with open(t, "a", encoding="utf-8") as h:
        h.write("f\t1\tCONVERT\tNOM\ttest\t\t\npl\t1\tCONVERT\tPL\ttest\t\t\n3\t1\tCONVERT\tWRONG\ttest\t\t\n")
    with open(r, "a", encoding="utf-8") as h:
        h.write("3rd.pers\tATOMS→3\tHPS third person\n")
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    assert m_standards(d) == {"w1m1": ["NOM-PL-3"]}


def test_atoms_rule_after_embedded_code_handles_a_pronoun_parenthesis(tmp_path):
    # HPS shape: you(s) / f.you(p) -> 2SG / NOM.2PL; your(s) (possessive, card p5: keep) is untouched
    d, t, r = make_r7_corpus(tmp_path, [
        _w("w1", "sun", "you(s)"), _w("w2", "mun", "f.you(p)"), _w("w3", "su", "your(s)"),
        _w("w4", "su", "obl-you(s)")])
    with open(t, "a", encoding="utf-8") as h:
        h.write("f\t1\tCONVERT\tNOM\ttest\t\t\nobl\t1\tCONVERT\tOBL\ttest\t\t\n")
    with open(r, "a", encoding="utf-8") as h:
        h.write("(?<=\\byou)\\((s|p)\\)\tEMBEDDED-CODE\tpronoun number\n"
                "you.s\tATOMS→2SG\t\nyou.p\tATOMS→2PL\t\n")
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    assert m_standards(d) == {"w1m1": ["2SG"], "w2m1": ["NOM.2PL"], "w3m1": ["your(s)"], "w4m1": ["OBL-2SG"]}


def test_rules_without_atoms_lines_convert_exactly_as_before(tmp_path):
    # the keyword is opt-in: a corpus whose rules file has no ATOMS line is unaffected (the bank-wide byte-identity
    # check of every corpus was run on 2026-11-27 and is reported in the commit)
    words = [_w("w1", "za", "3.S.GEN"), _w("w2", "aku", "AF-I.wonder"), _w("w3", "x", "AF.eat")]
    d, t, r = make_r7_corpus(tmp_path, words)
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    assert m_standards(d) == {"w1m1": ["3.S.GEN"], "w2m1": ["AV-I.wonder"], "w3m1": ["eat(AV)"]}


# ---- +novoice context condition (maintainer 2026-11-30, double-duty batch
# stage-2 gate: "Approved — add +novoice and run stage 2."): a CONTEXT-CONVERT
# fires only when the word carries no voice code at all — including voice
# fused into a lexical gloss (eat(AV)), which no form condition can see ----

NOVOICE_TABLE = [
    ("CAUS", "10", "KEEP", "CAUS", "registry", "", ""),
    ("AF", "10", "CONVERT", "AV", "voice ruling", "", ""),
    ("PV", "5", "KEEP", "PV", "Leipzig", "", ""),
]
NOVOICE_RULES = RULES + [
    ("RULE7-PARENS", "RULE7-PARENS", "parens hold codes"),
    ("CAUS&pa&+novoice", "CONTEXT-CONVERT→CAUS.AV", "bare causative is the AV member"),
]
NOVOICE_XML = """<TEXT xml:lang="xnb" id="t9">
<S id="s1">
  <FORM kindOf="original">x</FORM>
  <W id="w1"><FORM>pakan</FORM>
    <TRANSL xml:lang="eng" kindOf="original">CAUS-eat</TRANSL>
    <M id="m11"><FORM>pa</FORM><TRANSL xml:lang="eng" kindOf="original">CAUS</TRANSL></M>
    <M id="m12"><FORM>kan</FORM><TRANSL xml:lang="eng" kindOf="original">eat</TRANSL></M>
  </W>
  <W id="w2"><FORM>pakanen</FORM>
    <TRANSL xml:lang="eng" kindOf="original">CAUS-eat-PV</TRANSL>
    <M id="m21"><FORM>pa</FORM><TRANSL xml:lang="eng" kindOf="original">CAUS</TRANSL></M>
    <M id="m22"><FORM>kan</FORM><TRANSL xml:lang="eng" kindOf="original">eat</TRANSL></M>
    <M id="m23"><FORM>-en</FORM><TRANSL xml:lang="eng" kindOf="original">PV</TRANSL></M>
  </W>
  <W id="w3"><FORM>pakun</FORM>
    <TRANSL xml:lang="eng" kindOf="original">CAUS-eat(AF)</TRANSL>
    <M id="m31"><FORM>pa</FORM><TRANSL xml:lang="eng" kindOf="original">CAUS</TRANSL></M>
    <M id="m32"><FORM>kun</FORM><TRANSL xml:lang="eng" kindOf="original">eat(AF)</TRANSL></M>
  </W>
</S>
</TEXT>"""


def test_novoice_converts_only_the_bare_word(tmp_path):
    d = tmp_path / "XML"
    d.mkdir(parents=True, exist_ok=True)
    (d / "a.xml").write_text(NOVOICE_XML, encoding="utf-8")
    t = tmp_path / "table.tsv"
    with open(t, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["source_code", "count", "status", "standard", "basis",
                    "notes", "language_overrides"])
        w.writerows(NOVOICE_TABLE)
    r = tmp_path / "rules.tsv"
    with open(r, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["pattern", "replacement", "description"])
        w.writerows(NOVOICE_RULES)
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    _, g = glosses(d)
    # bare causative: CAUS -> CAUS.AV (word and morpheme tiers)
    assert g["m11"][("standard",)] == "CAUS.AV"
    assert g["w1"][("standard",)] == "CAUS.AV-eat"
    # voice on another morpheme (-en PV): the causal affix doesn't get .AV
    assert g["m21"][("standard",)] == "CAUS"
    # voice fused into the root's lexical gloss (eat(AF) -> eat(AV)): no form
    # condition can see it, +novoice must
    assert g["m31"][("standard",)] == "CAUS"


# ---- Two +novoice expansions in one word (maintainer 2026-12-12: "Do the engine fix, it's approved."): the
# first voice-bearing target in rules-file order that fires wins; the others see a voiced word. Kanakanavu
# ni-pa-ara-kuracʉ is 完成貌.受事焦點-使動-變-生氣 in the 語法概論 (9-3b, p.95): PFV.PV + plain CAUS ----

STACK_TABLE = [
    ("PFV", "10", "KEEP", "PFV", "Leipzig", "", ""),
    ("完成", "10", "CONVERT", "PFV", "zho", "", ""),
    ("CAUS", "10", "KEEP", "CAUS", "registry", "", ""),
    ("使役", "10", "CONVERT", "CAUS", "zho", "", ""),
]
STACK_RULES = RULES + [
    ("PFV&ni&+novoice", "CONTEXT-CONVERT→PFV.PV", "bare perfective is the PV member"),
    ("完成&ni&+novoice", "CONTEXT-CONVERT→PFV.PV", "bare perfective is the PV member"),
    ("CAUS&pa&+novoice", "CONTEXT-CONVERT→CAUS.AV", "bare causative is the AV member"),
    ("使役&pa&+novoice", "CONTEXT-CONVERT→CAUS.AV", "bare causative is the AV member"),
]


def _stack_m(word_id, forms_glosses):
    ms = "".join(
        f'<M id="{word_id}m{i}"><FORM>{form}</FORM>'
        f'<TRANSL xml:lang="eng" kindOf="original">{eng}</TRANSL>'
        f'<TRANSL xml:lang="zho" kindOf="original">{zho}</TRANSL></M>'
        for i, (form, eng, zho) in enumerate(forms_glosses, 1))
    return f'<W id="{word_id}"><FORM>{"".join(f for f, _e, _z in forms_glosses)}</FORM>{ms}</W>'


STACK_XML = """<TEXT xml:lang="xnb" id="t10">
<S id="s1">
  <FORM kindOf="original">x</FORM>
  {both}{caus}{pfv}{reversed}
</S>
</TEXT>""".format(
    both=_stack_m("both", [("ni", "PFV", "完成"), ("pa", "CAUS", "使役"), ("cvr", "grow", "生長")]),
    caus=_stack_m("caus", [("pa", "CAUS", "使役"), ("kn", "eat", "吃")]),
    pfv=_stack_m("pfv", [("ni", "PFV", "完成"), ("kn", "eat", "吃")]),
    # the causative morpheme first in the word: precedence comes from the rules file, not morpheme order
    reversed=_stack_m("rev", [("pa", "CAUS", "使役"), ("ni", "PFV", "完成"), ("kn", "eat", "吃")]),
)


XL = "{http://www.w3.org/XML/1998/namespace}lang"


def _std_by_lang(d):
    root = ET.parse(d / "a.xml").getroot()
    return {(el.get("id"), t.get(XL)): t.text for el in root.iter() if el.tag in ("W", "M")
            for t in el.findall("TRANSL") if t.get("kindOf") == "standard"}


def test_novoice_first_expansion_in_rules_order_wins(tmp_path):
    d = tmp_path / "XML"
    d.mkdir(parents=True, exist_ok=True)
    (d / "a.xml").write_text(STACK_XML, encoding="utf-8")
    t = tmp_path / "table.tsv"
    with open(t, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["source_code", "count", "status", "standard", "basis", "notes", "language_overrides"])
        w.writerows(STACK_TABLE)
    r = tmp_path / "rules.tsv"
    with open(r, "w", newline="") as h:
        w = csv.writer(h, delimiter="\t", lineterminator="\n")
        w.writerow(["pattern", "replacement", "description"])
        w.writerows(STACK_RULES)
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    s = _std_by_lang(d)
    for lang in ("eng", "zho"):
        # perfective + causative, both bare in the source: the perfective (listed first) gives the voice
        assert s[("bothm1", lang)] == "PFV.PV"
        assert s[("bothm2", lang)] == "CAUS"
        assert s[("revm1", lang)] == "CAUS"
        assert s[("revm2", lang)] == "PFV.PV"
        # each expansion alone is unchanged
        assert s[("causm1", lang)] == "CAUS.AV"
        assert s[("pfvm1", lang)] == "PFV.PV"


# --- POL-066: FORM/@voice is standardised from the conversion table ----------

VOICE_XML = """<TEXT xml:lang="{lang}" id="t1">
<S id="s1">
  <FORM kindOf="original">a b c d</FORM>
  <W id="w1"><FORM kindOf="original" voice="AF">a</FORM><FORM kindOf="standard">a</FORM>
    <TRANSL xml:lang="eng">eat-AF</TRANSL></W>
  <W id="w2"><FORM kindOf="original" voice="LF">b</FORM><FORM kindOf="standard" voice="OV">b</FORM></W>
  <W id="w3"><FORM kindOf="original" voice="FIL">c</FORM><FORM kindOf="standard">c</FORM></W>
  <W id="w4"><FORM kindOf="original">d</FORM><FORM kindOf="standard" voice="AV">d</FORM></W>
</S>
</TEXT>"""


def _voices(xml_dir):
    root = ET.parse(xml_dir / "a.xml").getroot()
    return {w.get("id"): w.find("FORM[@kindOf='standard']").get("voice") for w in root.iter("W")}


def _run_voice(d, t, r, *extra):
    cmd = [sys.executable, str(TOOL), "--path", str(d), "--table", str(t), "--rules", str(r), "--write", *extra]
    p = subprocess.run(cmd, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    return p.stdout


def _voice_corpus(tmp_path, lang="tay"):
    d, t, r = make_corpus(tmp_path, lang=lang)
    (d / "a.xml").write_text(VOICE_XML.format(lang=lang), encoding="utf-8")
    return d, t, r


def test_voice_attribute_is_converted_through_the_table(tmp_path):
    """AF→AV written; a wrong standard value is corrected (LF→LV); an unmapped code (FIL, UNDECIDED)
    leaves no standard voice; a standard voice with no original is removed."""
    d, t, r = _voice_corpus(tmp_path)
    out = _run_voice(d, t, r)
    assert _voices(d) == {"w1": "AV", "w2": "LV", "w3": None, "w4": None}
    assert "voice_attribute_standardized=2" in out and "voice_attribute_unmapped=1" in out


def test_voice_attribute_honours_language_overrides(tmp_path):
    d, t, r = _voice_corpus(tmp_path, lang="ckv")      # Kavalan: LF→PV
    _run_voice(d, t, r)
    assert _voices(d)["w2"] == "PV"


def test_voice_attribute_only_leaves_glosses_alone(tmp_path):
    d, t, r = _voice_corpus(tmp_path)
    _run_voice(d, t, r, "--voice-attribute-only")
    root = ET.parse(d / "a.xml").getroot()
    assert _voices(d)["w1"] == "AV"
    transl = root.find(".//W[@id='w1']").findall("TRANSL")
    assert len(transl) == 1 and transl[0].get("kindOf") is None       # not stamped, no standard twin


def test_original_voice_is_never_changed(tmp_path):
    d, t, r = _voice_corpus(tmp_path)
    _run_voice(d, t, r)
    root = ET.parse(d / "a.xml").getroot()
    assert [w.find("FORM[@kindOf='original']").get("voice") for w in root.iter("W")] == ["AF", "LF", "FIL", None]


def test_voice_attribute_on_a_single_word_entry_without_W(tmp_path):
    d, t, r = make_corpus(tmp_path)
    (d / "a.xml").write_text(
        '<TEXT xml:lang="tay" id="t1" dictionary="yes"><S id="s1">'
        '<FORM kindOf="original" voice="AF">kman</FORM><FORM kindOf="standard">kman</FORM>'
        '<TRANSL xml:lang="eng">to eat [AF]</TRANSL></S></TEXT>', encoding="utf-8")
    _run_voice(d, t, r, "--voice-attribute-only")
    s = ET.parse(d / "a.xml").getroot().find("S")
    assert s.find("FORM[@kindOf='standard']").get("voice") == "AV"
    assert s.find("TRANSL").get("kindOf") is None


def test_voice_attribute_cluster_is_converted_code_by_code(tmp_path):
    """Several voices on one word (maintainer, 2026-12-10: "Standardize and then write the whole voice cluster."):
    "/" = alternative readings, "." = all apply; each code goes through the table and the sign is kept. A label
    that is not a voice is kept as the source has it beside the voices; a cluster with no voice is unmapped."""
    d, t, r = make_corpus(tmp_path)
    (d / "a.xml").write_text(
        '<TEXT xml:lang="tay" id="t1"><S id="s1"><FORM kindOf="original">a b c</FORM>'
        '<W id="w1"><FORM kindOf="original" voice="AF/LF">a</FORM><FORM kindOf="standard">a</FORM></W>'
        '<W id="w2"><FORM kindOf="original" voice="AF.LF">b</FORM><FORM kindOf="standard">b</FORM></W>'
        '<W id="w3"><FORM kindOf="original" voice="AF/FIL">c</FORM><FORM kindOf="standard" voice="AV">c</FORM></W>'
        '<W id="w4"><FORM kindOf="original" voice="使役.LF">d</FORM><FORM kindOf="standard">d</FORM></W>'
        '<W id="w5"><FORM kindOf="original" voice="使役.FIL">e</FORM><FORM kindOf="standard" voice="AV">e</FORM></W>'
        '<W id="w6"><FORM kindOf="original" voice="AF.">f</FORM><FORM kindOf="standard">f</FORM></W>'
        '</S></TEXT>', encoding="utf-8")
    out = _run_voice(d, t, r, "--voice-attribute-only")
    assert _voices(d) == {"w1": "AV/LV", "w2": "AV.LV", "w3": "AV/FIL", "w4": "使役.LV", "w5": None, "w6": None}
    assert "voice_attribute_standardized=4" in out and "voice_attribute_unmapped=2" in out


# ---- +dialect=A|B (maintainer 2026-12-12, HPS bound-pronoun page card A: "Agreed." to a shared-tool change adding
# "a +dialect=Central|Northern condition on rule lines"): a rule fires only in text whose dialect is listed ----

DIALECT_TABLE = [
    ("I", "10", "CONVERT", "1SG", "ruling", "", ""),
]
DIALECT_RULES = [
    (r"\.", "KEEP-SEPARATOR", "period"),
    ("-", "KEEP-SEPARATOR", "hyphen"),
    (r"[()\[\]（）]", "INVESTIGATE", "parentheses are residue"),
    ("I&ku&+free&+dialect=Central|Northern", "CONTEXT-CONVERT→1SG.GEN", "dialect-limited context rule"),
    ("my&+dialect=Central|Northern", "WHOLE-GLOSS→1SG.POSS", "dialect-limited whole-gloss rule"),
    ("our(inc)", "WHOLE-GLOSS→1PL.INCL.POSS", "whole-gloss rule with no condition"),
]


def make_dialect_corpus(tmp_path, files, rules=DIALECT_RULES):
    """files: {name: (TEXT dialect or None, S dialect or None)}; each file holds ku 'I', ku 'my', tja 'our(inc)'."""
    d = tmp_path / "XML"
    d.mkdir(parents=True, exist_ok=True)
    for name, (text_dialect, s_dialect) in files.items():
        td = f' dialect="{text_dialect}"' if text_dialect else ""
        sd = f' dialect="{s_dialect}"' if s_dialect else ""
        (d / name).write_text(
            f'<TEXT xml:lang="pwn"{td} id="t1"><S id="s1"{sd}><FORM kindOf="original">x</FORM>'
            + _w("w1", "ku", "I") + _w("w2", "ku", "my") + _w("w3", "tja", "our(inc)")
            + "</S></TEXT>", encoding="utf-8")
    t, r = tmp_path / "table.tsv", tmp_path / "rules.tsv"
    for path, head, rows in ((t, ["source_code", "count", "status", "standard", "basis", "notes",
                                  "language_overrides"], DIALECT_TABLE),
                             (r, ["pattern", "replacement", "description"], rules)):
        with open(path, "w", newline="", encoding="utf-8") as h:
            w = csv.writer(h, delimiter="\t", lineterminator="\n")
            w.writerow(head)
            w.writerows(rows)
    return d, t, r


def standards_of(path):
    root = ET.parse(path).getroot()
    return {m.get("id"): [tr.text for tr in m.findall("TRANSL") if tr.get("kindOf") == "standard"]
            for m in root.iter("M")}


def test_dialect_condition_limits_context_and_whole_gloss_rules(tmp_path):
    d, t, r = make_dialect_corpus(tmp_path, {"central.xml": ("Central", None), "northern.xml": ("Northern", None),
                                             "southern.xml": ("Southern", None), "none.xml": (None, None)})
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    for name in ("central.xml", "northern.xml"):
        assert standards_of(d / name) == {"w1m1": ["1SG.GEN"], "w2m1": ["1SG.POSS"], "w3m1": ["1PL.INCL.POSS"]}, name
    for name in ("southern.xml", "none.xml"):     # not listed / no dialect at all: the limited rules do not fire
        assert standards_of(d / name) == {"w1m1": ["1SG"], "w2m1": ["my"], "w3m1": ["1PL.INCL.POSS"]}, name


def test_dialect_on_the_sentence_overrides_the_text(tmp_path):
    d, t, r = make_dialect_corpus(tmp_path, {"a.xml": ("Southern", "Northern"), "b.xml": ("Central", "Eastern")})
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    assert standards_of(d / "a.xml")["w1m1"] == ["1SG.GEN"]
    assert standards_of(d / "b.xml")["w1m1"] == ["1SG"]


def test_whole_gloss_accepts_only_a_dialect_condition(tmp_path):
    d, t, r = make_dialect_corpus(tmp_path, {"a.xml": ("Central", None)},
                                  rules=DIALECT_RULES + [("your(s)&+free", "WHOLE-GLOSS→2SG.POSS", "not allowed")])
    p = run(d, t, r)
    assert p.returncode != 0
    assert "WHOLE-GLOSS" in (p.stderr + p.stdout) and "+dialect" in (p.stderr + p.stdout)


# ---- codes in a gloss with parentheses (maintainer 2026-12-16: "what i meant was to fix the converter to handle
# codes in parentheses"; infix-gloss page round 4, card 1: "Yes, but not in YeddaPalemeqBlog") ----

def test_codes_convert_around_and_inside_parentheses(tmp_path):
    d, t, r = make_r7_corpus(tmp_path, [
        _w("w1", "a", "AF-climb(mountain)"),   # words in the parentheses, code outside: AF converts
        _w("w2", "b", "(PF)here"),              # code inside parentheses not attached after a gloss
        _w("w3", "c", "PF-(one.after.another)-AF"),
        _w("w4", "d", "（AF）"),                 # full-width
    ])
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    assert m_standards(d) == {"w1m1": ["AV-climb(mountain)"], "w2m1": ["(PV)here"],
                              "w3m1": ["PV-(one.after.another)-AV"], "w4m1": ["（AV）"]}
    assert "parentheses kept" in p.stdout


def test_square_brackets_still_make_the_whole_gloss_residue(tmp_path):
    d, t, r = make_r7_corpus(tmp_path, [_w("w1", "a", "AF-go[x]"), _w("w2", "b", "AF-go(x)[y]")])
    p = run(d, t, r)
    assert p.returncode == 0, p.stderr
    assert m_standards(d) == {"w1m1": ["AF-go[x]"], "w2m1": ["AF-go(x)[y]"]}
    assert "residue" in p.stdout
