"""Tests for QC/utilities/NonAVDetector.py.

Synthetic files and a small hand-made model, so the tests do not move when corpus glosses or the trained model change;
the last test checks that the stored model and the documentation page agree.
"""
import csv
import json

import pytest

from QC.utilities import NonAVDetector as N

# Seediq: hard = A (genitive pronoun on the verb), soft = A + D (next word a genitive case marker). Saisiyat: no test.
MODEL = {"genitive_forms": {}, "languages": {"Seediq": {"hard": ["A"], "soft": ["A", "D"]}, "xsy": {"hard": [], "soft": []}}}


def _w(wid, form, gloss):
    return (f'<W id="{wid}"><FORM kindOf="standard">{form}</FORM>'
            f'<TRANSL kindOf="standard" xml:lang="eng">{gloss}</TRANSL></W>')


def _file(root, rel, lang, sentences, dialect=""):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    d = f' dialect="{dialect}"' if dialect else ""
    body = "".join(f'<S id="{sid}">' + "".join(_w(*w) for w in ws) + "</S>" for sid, ws in sentences)
    p.write_text(f'<?xml version="1.0" encoding="UTF-8"?><TEXT id="t" xml:lang="{lang}"{d}>{body}</TEXT>', encoding="utf-8")
    return rel


@pytest.fixture()
def root(tmp_path):
    _file(tmp_path, "Corpora/Toy/XML/Seediq/toy.xml", "trv", [
        ("S1", [("S1W1", "kita-an", "see-LV"), ("S1W2", "na", "GEN"), ("S1W3", "laqi", "child")]),   # D fires
        ("S2", [("S2W1", "kita-an=na", "see-LV=3SG.GEN"), ("S2W2", "laqi", "child")]),               # A fires
        ("S3", [("S3W1", "m-ekan", "AV-eat"), ("S3W2", "ka", "NOM"), ("S3W3", "laqi", "child")]),     # nothing fires
    ])
    _file(tmp_path, "Corpora/Toy/XML/Saisiyat/toy.xml", "xsy", [("T1", [("T1W1", "kita-en", "see-PV")])])
    _file(tmp_path, "Corpora/Toy/XML/Thao/toy.xml", "ssf", [("U1", [("U1W1", "kan-in", "eat-PV")])])
    return tmp_path


def _rows(*pairs, group="g"):
    return [dict(path=p, w_id=i, group=group) for p, i in pairs]


SEEDIQ = "Corpora/Toy/XML/Seediq/toy.xml"


def test_hard_and_soft_per_test(root):
    out = N.detect(_rows((SEEDIQ, "S1W1"), (SEEDIQ, "S2W1"), (SEEDIQ, "S3W1")), root, MODEL)
    got = [(r["w_id"], r["hard"], r["soft"], r["tests_fired"], r["glossed_voice"], r["language"]) for r in out]
    assert got == [("S1W1", 0, 1, "D", "non-AV", "Seediq"),
                   ("S2W1", 1, 1, "A", "non-AV", "Seediq"),
                   ("S3W1", 0, 0, "", "AV", "Seediq")]


def test_listing_the_next_word_as_a_verb_switches_test_D_off(root):
    """The verb list is the definition of 'verb': test D needs the next word not to be one."""
    out = N.detect(_rows((SEEDIQ, "S1W1"), (SEEDIQ, "S1W2")), root, MODEL)
    assert (out[0]["soft"], out[0]["tests_fired"]) == (0, "")


def test_na_rows_and_reasons(root):
    out = N.detect(_rows(("Corpora/Toy/XML/Saisiyat/toy.xml", "T1W1"), ("Corpora/Toy/XML/Thao/toy.xml", "U1W1")), root, MODEL)
    assert [(r["hard"], r["soft"], r["na_reason"]) for r in out] == [
        ("NA", "NA", "no test for this language"), ("NA", "NA", "language not covered")]


def test_summary_counts_leave_na_rows_out_of_tested(root):
    rows = _rows((SEEDIQ, "S1W1"), (SEEDIQ, "S2W1"), group="x") + _rows(("Corpora/Toy/XML/Saisiyat/toy.xml", "T1W1"), group="x")
    summ = {(s["group"], s["language"]): s for s in N.summarize(N.detect(rows, root, MODEL), "group")}
    assert summ[("x", "Seediq")]["soft flagged / tested"] == "2 / 2 (100.0%)"
    assert summ[("x", "all languages")]["rows"] == 3
    assert summ[("x", "all languages")]["hard flagged / tested"] == "1 / 2 (50.0%)"


def _write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def test_cli_passes_extra_columns_through_in_order(root, tmp_path):
    model = tmp_path / "model.json"
    model.write_text(json.dumps(MODEL), encoding="utf-8")
    src, out = tmp_path / "in.csv", tmp_path / "out.csv"
    _write_csv(src, ["note", "path", "w_id"], [["b", SEEDIQ, "S2W1"], ["a", SEEDIQ, "S1W1"]])
    assert N.main(["--verbs", str(src), "--out", str(out), "--root", str(root), "--model", str(model)]) == 0
    got = list(csv.DictReader(open(out, encoding="utf-8")))
    assert list(got[0]) == ["note", "path", "w_id"] + N.RESERVED
    assert [(r["note"], r["w_id"], r["hard"]) for r in got] == [("b", "S2W1", "1"), ("a", "S1W1", "0")]


@pytest.mark.parametrize("header,rows,message", [
    (["path", "w_id"], [[SEEDIQ, "nope"]], "not found"),
    (["path", "w_id"], [[SEEDIQ, "S1W1"], [SEEDIQ, "S1W1"]], "duplicate"),
    (["path", "w_id", "hard"], [[SEEDIQ, "S1W1", "x"]], "reserved"),
    (["file", "w_id"], [[SEEDIQ, "S1W1"]], "missing required column"),
])
def test_bad_input_stops_the_run(root, tmp_path, header, rows, message):
    src = tmp_path / "in.csv"
    _write_csv(src, header, rows)
    with pytest.raises(SystemExit) as e:
        N.detect(N.read_verb_csv(src)[1], root, MODEL)
    assert message in str(e.value)


def test_stored_model_matches_the_documentation_page():
    model = json.loads(N.MODEL_PATH.read_text(encoding="utf-8"))
    page = N.DOC_PATH.read_text(encoding="utf-8")
    for name, body in N.doc_tables(model).items():
        assert f"<!-- nonav:{name}:start -->\n{body}\n<!-- nonav:{name}:end -->" in page, name


def test_hps_ku_genitive_is_read_as_glossed_when_detecting(tmp_path):
    """Training reads HundredPaiwanStories ku 1SG.GEN as 1SG (the glossers chose GEN from the verb's voice); detection
    reads it as glossed. Maintainer 2026-12-14: "if it is (after our standardization) glossed as GEN, it really ought
    to be considered GEN!\""""
    rel = _file(tmp_path, "Corpora/HundredPaiwanStories/XML/Paiwan/s.xml", "pwn",
                [("P1", [("P1W1", "ku", "1SG.GEN"), ("P1W2", "kin-a-an", "PFV-eat-LV")])])
    model = {"genitive_forms": {}, "languages": {"pwn": {"hard": ["A"], "soft": ["A"]}}}
    out = N.detect(_rows((rel, "P1W2")), tmp_path, model)
    assert (out[0]["hard"], out[0]["tests_fired"]) == (1, "A")
    sents = N.load_listed_files(tmp_path, _rows((rel, "P1W2")))
    assert N.strip_hps_ku(sents) == 1   # what training does to the same sentence


def _unglossed_file(root):
    """A Seediq file whose second sentence has words but no standard-tier gloss (like the Yedda Palemeq blog)."""
    rel = "Corpora/Toy2/XML/Seediq/part.xml"
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text('<?xml version="1.0" encoding="UTF-8"?><TEXT id="t" xml:lang="trv"><S id="G1">' + _w("G1W1", "kita-an", "see-LV")
                 + '</S><S id="G2"><W id="G2W1"><FORM kindOf="standard">kita-an</FORM></W></S></TEXT>', encoding="utf-8")
    return rel


def test_retrain_skips_listed_words_outside_the_training_data(root, capsys):
    rel = _unglossed_file(root)
    model = N.train(root, _rows((SEEDIQ, "S1W1"), (rel, "G1W1"), (rel, "G2W1")))
    assert "1 listed word(s) skipped" in capsys.readouterr().err
    assert model["trained_on"]["verbs"] == "verb list"


def test_retrain_still_stops_on_a_word_missing_from_its_file(root):
    rel = _unglossed_file(root)
    with pytest.raises(SystemExit) as e:
        N.train(root, _rows((SEEDIQ, "S1W1"), (rel, "G9W9")))
    assert "1 listed word(s) not found" in str(e.value) and "G9W9" in str(e.value)


# ---- maintainer 2026-12-22: nominalised and relativised words; genitives that belong to a nominalisation
def _wd(form, morphs, lang="Seediq"):
    return {"form": form, "gloss": None, "morphs": morphs, "lang": lang, "id": form}


def test_nominalised_words_are_never_training_words_and_relativised_words_are():
    assert N.gold(_wd("ni-kun", [("ni", "PFV.PV"), ("kun", "eat")])) == "nonAV"
    assert N.gold(_wd("ni-kun-an", [("ni", "PFV.NMLZ"), ("kun", "eat"), ("an", "PV.NMLZ")])) is None
    # maintainer 2026-12-22: "I changed my mind about REL. Those stay in our analyses."
    assert N.gold(_wd("ni-kun-a", [("ni", "PFV.PV"), ("kun", "eat"), ("a", "REL")])) == "nonAV"
    assert N.gold(_wd("m-kan=ay", [("m", "AV"), ("kan", "eat"), ("ay", "關係詞")])) == "AV"


def test_genitive_on_a_nominalised_word_is_hidden_but_not_on_other_words():
    ws = [_wd("kita-an", [("kita", "see"), ("an", "LV")]),
          _wd("qan-an-ku", [("qan", "eat"), ("an", "NMLZ"), ("ku", "1SG.GEN")]),
          _wd("laqi=na", [("laqi", "child"), ("na", "3SG.GEN")])]
    out = N.mask_nmlz(ws, 0, "Seediq")
    assert out[1]["morphs"][2] == ("ku", "1SG.POSSR")          # on the nominalised word: hidden
    assert out[2]["morphs"][1] == ("na", "3SG.GEN")            # on an ordinary noun: this rule leaves it
    assert N.mask_nmlz(ws, 1, "Seediq")[1]["morphs"][2] == ("ku", "1SG.GEN")   # the word being tested is never touched


def test_separate_clitic_after_a_nominalised_word_is_hidden():
    ws = [_wd("matas", [("matas", "write(AV)")], "Truku"),
          _wd("rnisuh", [("r", ""), ("n", "<NMLZ>"), ("isuh", "brush")], "Truku"),
          _wd("=mu", [("=mu", "1SG.GEN")], "Truku"),
          _wd("na", [("na", "GEN")], "Truku")]
    out = N.mask_nmlz(ws, 0, "Truku")
    assert out[2]["morphs"] == [("=mu", "1SG.POSSR")]
    assert out[3]["morphs"] == [("na", "GEN")]                 # a case marker word after it is not a clitic: kept


def test_detect_reports_na_for_a_nominalised_word_and_classifies_a_relativised_one(tmp_path):
    rel = _file(tmp_path, "Corpora/Toy/XML/Seediq/rel.xml", "trv", [
        ("R1", [("R1W1", "kita-an=na", "see-LV=3SG.GEN")]),
        ("R2", [("R2W1", "kita-an=na", "see-REL=3SG.GEN")]),
        ("R3", [("R3W1", "kita-an=na", "see-NMLZ=3SG.GEN")])])
    rows = [{"path": rel, "w_id": w} for w in ("R1W1", "R2W1", "R3W1")]
    out = {r["w_id"]: r for r in N.detect(rows, tmp_path, MODEL)}
    assert out["R1W1"]["hard"] == 1
    assert out["R2W1"]["hard"] == 1 and out["R2W1"]["na_reason"] == ""       # relativised: classified like any verb
    assert out["R3W1"]["hard"] == "NA" and out["R3W1"]["soft"] == "NA"
    assert out["R3W1"]["na_reason"] == "nominalised word"


# ---- maintainer 2026-12-22: forms whose doer is genitive whatever the voice
def test_yami_ka_forms_are_never_flagged():
    ka = _wd("ka-kjit", [("ka", "VF"), ("kjit", "dry")], "tao")
    plain = _wd("kan-en", [("kan", "eat"), ("en", "PV")], "tao")
    assert N.genitive_is_no_evidence(ka, "tao") and not N.genitive_is_no_evidence(plain, "tao")
    assert not N.genitive_is_no_evidence(_wd("ka-kan", [("ka", "KA"), ("kan", "eat")], "ami"), "ami")   # Yami only
    ws = [ka, _wd("mo", [("mo", "2SG.GEN")], "tao")]
    assert N.fire(ws, 0, "tao") == set()


def test_amis_sakizaya_pi_forms_without_a_non_actor_voice_are_never_flagged():
    for L in ("ami", "szy"):
        assert N.genitive_is_no_evidence(_wd("pi-palo", [("pi", "PI"), ("palo", "hit")], L), L)
        assert N.genitive_is_no_evidence(_wd("pi-tiik", [("pi", "AV.NFIN"), ("tiik", "hit")], L), L)
        # pi- inside a non-actor form: the other affix carries the voice, so the word is tested as before
        assert not N.genitive_is_no_evidence(_wd("sa-pi-letek", [("sa", "OV"), ("pi", "PI"), ("letek", "chop")], L), L)
        assert not N.genitive_is_no_evidence(_wd("pi-nanum-an", [("pi", "LV"), ("nanum", "water"), ("an", "LV")], L), L)
        assert not N.genitive_is_no_evidence(_wd("mi-palo", [("mi", "AV"), ("palo", "hit")], L), L)   # no pi-
    assert not N.genitive_is_no_evidence(_wd("pi-palo", [("pi", "PI"), ("palo", "hit")], "ckv"), "ckv")   # other languages


# ---- maintainer 2026-12-26: "for clitics, we treat them as attached to their headword even if they are spelled as
# distinct. The `=` in either the FORM or the gloss should tell us that it is a clitic and what it is attached to (which
# side the = is on tells us attachment direction)." / "In all these cases, adjust for the fact that the clitic may be in
# the same W as the headword or may be in an adjacent W." / '=' at both ends: "that's just an error that should be
# addressed" (so: an ordinary word).
def _ws(*words, lang="tay"):
    return [{"id": f"W{k}", "form": f, "gloss": g, "morphs": [], "lang": lang, "_v": None, "tiers": [(g, "")]}
            for k, (f, g) in enumerate(words)]


VERB = ("kita-un", "see-PV")
# what stands between the verb and the words a test looks for -> is it part of the verb?
AFTER_VERB = {
    "clitic inside the verb's W": ([("kita-un=ku", "see-PV=1SG.NOM")], True),
    "clitic word, = on the form": ([VERB, ("=ku", "1SG.NOM")], True),
    "clitic word, = on the form and the gloss": ([VERB, ("=ku", "=1SG.NOM")], True),
    "clitic word, = only on the gloss": ([VERB, ("ku", "=1SG.NOM")], True),
    "two clitic words": ([VERB, ("=cu", "=COS"), ("ku", "=1SG.NOM")], True),
    "= at both ends of the form": ([VERB, ("=ku=", "1SG.NOM")], False),
    "= at both ends of the gloss": ([VERB, ("ku", "=1SG.NOM=")], False),
    "form and gloss point opposite ways": ([VERB, ("=ku", "1SG.NOM=")], False),
    "ordinary word": ([VERB, ("ku", "1SG.NOM")], False),
}


@pytest.mark.parametrize("case", AFTER_VERB)
def test_next_word_tests_and_windows_step_over_enclitic_words(case):
    start, attached = AFTER_VERB[case]
    # C: a genitive pronoun is the next word
    assert ("C" in N.fire(_ws(*start, ("nya'", "3SG.GEN")), 0, "tay")) is attached
    # D, E, W1: a genitive case marker is the next word / within 1 word; then a nominative
    f = N.fire(_ws(*start, ("na", "GEN"), ("laqi", "child"), ("qu", "NOM"), ("tali", "Tali")), 0, "tay")
    assert [t in f for t in ("D", "E", "W1", "W1x")] == [attached] * 4
    assert "W2" in f                                    # two words away at most, either way
    # W2: the genitive is two words after the verb
    f = N.fire(_ws(*start, ("laqi", "child"), ("na", "GEN")), 0, "tay")
    assert ("W2" in f, "W2x" in f, "W1" in f) == (attached, attached, False)


def test_without_any_word_in_between_the_tests_fire_as_before():
    assert {"C", "W1"} <= N.fire(_ws(VERB, ("nya'", "3SG.GEN")), 0, "tay")
    assert {"D", "E", "W1"} <= N.fire(_ws(VERB, ("na", "GEN"), ("laqi", "child"), ("qu", "NOM"), ("tali", "Tali")), 0, "tay")


BEFORE_VERB = {
    "proclitic inside the verb's W": ([("ana=kita-un", "even=see-PV")], True),
    "proclitic word, = on the form": ([("ana=", "even"), VERB], True),
    "proclitic word, = only on the gloss": ([("ana", "even="), VERB], True),
    "= at both ends of the form": ([("=ana=", "even"), VERB], False),
    "ordinary word": ([("ana", "even"), VERB], False),
}


@pytest.mark.parametrize("case", BEFORE_VERB)
def test_previous_word_tests_step_over_proclitic_words(case):
    end, attached = BEFORE_VERB[case]
    ws = _ws(("na", "GEN"), *end)
    f = N.fire(ws, len(ws) - 1, "tay")
    assert ("P1" in f, "W1" in f) == (attached, attached)
    assert {"P2", "W2", "PA"} <= f


@pytest.mark.parametrize("pron, attached", [(("ku=", "1SG.GEN"), True), (("ku", "1SG.GEN="), True),
                                            (("=ku=", "1SG.GEN"), False), (("ku", "1SG.GEN"), False)])
def test_a_proclitic_word_on_the_following_noun_is_not_the_next_word(pron, attached):
    """A genitive pronoun written as a proclitic of the noun after the verb is part of that noun: test C ("the next
    word is a genitive pronoun") reads the noun, as it does for ku=laqi in one W; the window still sees the genitive."""
    f = N.fire(_ws(VERB, pron, ("laqi", "child")), 0, "tay")
    assert ("C" in f) is (not attached) and "W1" in f
    one_w = dict(_ws(("ku=laqi", None))[0], morphs=[("ku=", "1SG.GEN"), ("laqi", "child")])   # the same in one W
    assert "C" not in N.fire(_ws(VERB) + [one_w], 0, "tay")


@pytest.mark.parametrize("clitic, on_the_verb", [(("=mu", "1SG.GEN"), True), (("mu", "=1SG.GEN"), True),
                                                 (("=mu=", "1SG.GEN"), False), (("mu", "1SG.GEN"), False)])
def test_genitive_enclitic_word_is_read_on_the_verb_not_as_the_next_word(clitic, on_the_verb):
    f = N.fire(_ws(VERB, clitic), 0, "tay")
    assert ("A" in f, "C" in f) == (on_the_verb, not on_the_verb)
    assert "A" in N.fire(_ws(("kita-un=mu", "see-PV=1SG.GEN")), 0, "tay")


@pytest.mark.parametrize("case", AFTER_VERB)
def test_truku_oblique_window_does_not_count_clitic_words(case):
    """Truku: an oblique pronoun within 3 words after the verb. Three ordinary words fill the window; a clitic word
    among them (here: on the verb) takes no place."""
    start, attached = AFTER_VERB[case]
    ws = _ws(*start, ("ka", "NOM"), ("laqi", "child"), ("knan", "1SG.OBL"), lang="Truku")
    ws2, i = N.attach_clitics(ws, 0)
    assert bool(N.rule_O(ws2, i, "Truku")) is (attached or len(start) == 1)
    far = _ws(*start, ("ka", "NOM"), ("laqi", "child"), ("bubu", "mother"), ("knan", "1SG.OBL"), lang="Truku")
    far2, i = N.attach_clitics(far, 0)
    assert N.rule_O(far2, i, "Truku") == []


def test_clitic_side():
    side = lambda f, g: N.clitic_side({"form": f, "gloss": g})   # noqa: E731
    assert [side("=ku", "1SG.NOM"), side("ku", "=1SG.NOM"), side("=ku", None), side("=nami.", "=1PL.GEN")] == ["before"] * 4
    assert [side("na=", "IRR"), side("na", "IRR="), side("na=", None)] == ["after"] * 3
    assert [side("ku", "1SG.NOM"), side("laqi=na", "child=3SG.GEN"), side(None, None)] == [None] * 3
    assert [side("=ku=", "1SG.NOM"), side("ku", "=1SG.NOM="), side("=", "x"), side("=ku", "1SG.NOM=")] == [None] * 4


def test_attach_clitics_folds_clitic_words_into_their_host():
    ws = _ws(("na=", "IRR="), ("m-usa", "AV-go"), ("=cu", "=COS"), ("=ku", "=1SG.NOM"), ("laqi", "child"))
    out, i = N.attach_clitics(ws, 4)
    assert [w["form"] for w in out] == ["m-usa", "laqi"] and i == 1
    assert out[0]["morphs"] == [("na=", "IRR="), ("m-usa", "AV-go"), ("=cu", "=COS"), ("=ku", "=1SG.NOM")]
    assert out[1] is ws[4]
    assert N.clitic_tail(ws, 1) == ws[2:4] and N.clitic_tail(ws, 0) == []
    # the word being tested is never folded into another word; a clitic word after it is still its clitic
    out, i = N.attach_clitics(ws, 2)
    assert [w["form"] for w in out] == ["m-usa", "=cu", "laqi"] and i == 1
    assert out[1]["morphs"] == [("=cu", "=COS"), ("=ku", "=1SG.NOM")]
    # no host: an enclitic word first in the sentence, a proclitic word last, stay words
    lone = _ws(("=ku", "=1SG.NOM"), ("m-usa", "AV-go"), ("na=", "IRR="))
    assert N.attach_clitics(lone, 1) == (lone, 1)
    # no clitic word: the very same list comes back
    plain = _ws(VERB, ("na", "GEN"), ("laqi", "child"))
    assert N.attach_clitics(plain, 0)[0] is plain


def test_attach_clitics_keeps_the_hosts_own_morphemes():
    host = {"id": "W0", "form": "m-kan", "gloss": "AV-eat", "morphs": [("m", "AV"), ("kan", "eat")], "lang": "Truku", "_v": None}
    out, _ = N.attach_clitics([host, _ws(("=ku", "=1SG.NOM"))[0]], 0)
    assert out[0]["morphs"] == [("m", "AV"), ("kan", "eat"), ("=ku", "=1SG.NOM")] and host["morphs"] == [("m", "AV"), ("kan", "eat")]


def test_gloss_only_clitic_after_a_nominalised_word_is_hidden():
    ws = [_wd("matas", [("matas", "write(AV)")], "Truku"),
          _wd("rnisuh", [("r", ""), ("n", "<NMLZ>"), ("isuh", "brush")], "Truku"),
          dict(_wd("mu", [("mu", "1SG.GEN")], "Truku"), gloss="=1SG.GEN")]
    assert N.mask_nmlz(ws, 0, "Truku")[2]["morphs"] == [("mu", "1SG.POSSR")]


def test_detect_reads_a_case_marker_after_a_clitic_word(tmp_path):
    rel = _file(tmp_path, "Corpora/Toy/XML/Seediq/clitic.xml", "trv", [
        ("S1", [("S1W1", "kita-an", "see-LV"), ("S1W2", "=ku", "=1SG.NOM"), ("S1W3", "na", "GEN"), ("S1W4", "laqi", "child")]),
        ("S2", [("S2W1", "kita-an", "see-LV"), ("S2W2", "ku", "1SG.NOM"), ("S2W3", "na", "GEN"), ("S2W4", "laqi", "child")]),
        ("S3", [("S3W1", "kita-an", "see-LV"), ("S3W2", "=na", "=3SG.GEN"), ("S3W3", "laqi", "child")])])
    out = N.detect(_rows((rel, "S1W1"), (rel, "S2W1"), (rel, "S3W1")), tmp_path, MODEL)
    assert [r["tests_fired"] for r in out] == ["D", "", "A"]
