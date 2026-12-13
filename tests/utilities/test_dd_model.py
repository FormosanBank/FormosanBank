import xml.etree.ElementTree as ET
from pathlib import Path

from QC.utilities.dialect_detector.model import (
    COMPONENTS, build_model, load_model, model_path, predict_root, save_model,
)


def _toy_tsv(orth: Path):
    orth.mkdir(parents=True, exist_ok=True)
    (orth / "Toy.tsv").write_text(
        "letter\tAlpha\tBeta\tdefault\n"
        "v\tv\tNA\tv\n" "f\tNA\tf\tf\n" "i\ti\ti\ti\n" "k\tk\tk\tk\n" "a\ta\ta\ta\n" "'\t'\t'\t'\n",
        encoding="utf-8")


def _toy_corpus(corp: Path):
    def w(rel, lang, dia, *txt):
        p = corp / rel; p.parent.mkdir(parents=True, exist_ok=True)
        forms = "".join(f'<S id="{i}"><FORM kindOf="standard">{t}</FORM></S>'
                        for i, t in enumerate(txt))
        p.write_text(f'<TEXT xml:lang="toy" dialect="{dia}">{forms}</TEXT>', encoding="utf-8")
    for n in range(4): w(f"XML/a{n}.xml", "toy", "Alpha", "vik va", "viva")
    for n in range(4): w(f"XML/b{n}.xml", "toy", "Beta", "fik fa", "fifa")


def _toy_setup(tmp_path, monkeypatch):
    import QC.utilities.dialect_detector.candidates as cand
    monkeypatch.setattr(cand, "candidate_dialects", lambda lc: ["Alpha", "Beta"])
    import QC.utilities.dialect_detector.model as m
    monkeypatch.setattr(m, "language_name_for", lambda lc: "Toy")
    orth = tmp_path / "orth"; _toy_tsv(orth)
    corp = tmp_path / "corp"; _toy_corpus(corp)
    return corp, orth


def test_build_model_learns_to_separate(tmp_path, monkeypatch):
    corp, orth = _toy_setup(tmp_path, monkeypatch)
    model = build_model("toy", corp, orth)
    assert model is not None
    assert model.components == COMPONENTS
    assert model.dialects == ["Alpha", "Beta"]
    assert model.classifier.marks == "'"           # the toy table's one punctuation letter
    ranked = model.score_text("vik viva")
    assert ranked[0][0] == "Alpha"
    assert model.score_text("fik fifa")[0][0] == "Beta"
    assert abs(sum(p for _, p, _ in ranked) - 1.0) < 1e-9


def test_save_load_roundtrip_preserves_ranking_and_threshold(tmp_path, monkeypatch):
    corp, orth = _toy_setup(tmp_path, monkeypatch)
    model = build_model("toy", corp, orth)
    model.threshold = 0.42
    out = model_path(tmp_path / "models", "dialect", "Toy")
    assert out.name == "Toy.json.gz"
    save_model(model, out)
    loaded = load_model(out)
    assert loaded.dialects == model.dialects
    assert loaded.threshold == 0.42 and loaded.task == "dialect" and loaded.language_name == "Toy"
    assert loaded.score_text("vik viva")[0][0] == model.score_text("vik viva")[0][0]


def test_predict_unknown_when_below_threshold(tmp_path, monkeypatch):
    corp, orth = _toy_setup(tmp_path, monkeypatch)
    model = build_model("toy", corp, orth)
    model.threshold = 0.99   # force unknown for a clear Alpha doc
    root = ET.fromstring('<TEXT xml:lang="toy" dialect="unknown">'
                         '<S id="1"><FORM kindOf="standard">vik viva</FORM></S></TEXT>')
    pred = predict_root(model, root)
    assert pred.top == "Alpha"            # ranking still reported
    assert pred.is_unknown is True        # but gated


def test_ensure_model_trains_when_missing(tmp_path, monkeypatch):
    from QC.utilities.dialect_detector.model import ensure_model
    corp, orth = _toy_setup(tmp_path, monkeypatch)
    models = tmp_path / "models"
    m1 = ensure_model("dialect", models, corp, orth, language_name="Toy", lang_code="toy", quiet=True)
    assert m1 is not None and (models / "Toy.json.gz").exists()
    m2 = ensure_model("dialect", models, corp, orth, language_name="Toy", lang_code="toy", quiet=True)
    assert m2.dialects == m1.dialects and m2.threshold == m1.threshold
