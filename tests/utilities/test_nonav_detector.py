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
