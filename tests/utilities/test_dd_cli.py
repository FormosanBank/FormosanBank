from QC.utilities.dialect_detector.cli import main


def test_cli_train_then_predict_runs_and_reports(tmp_path, monkeypatch, capsys):
    import QC.utilities.dialect_detector.candidates as cand
    monkeypatch.setattr(cand, "candidate_dialects", lambda lc: ["Alpha", "Beta"])
    import QC.utilities.dialect_detector.model as m
    monkeypatch.setattr(m, "language_name_for", lambda lc: "Toy")
    monkeypatch.setattr(m, "IN_SCOPE_LANGS", ["toy"])
    from tests.utilities.test_dd_model import _toy_tsv, _toy_corpus
    orth = tmp_path / "orth"; _toy_tsv(orth)
    corp = tmp_path / "corp"; _toy_corpus(corp)
    models = tmp_path / "models"
    rc = main(["train", "--corpora_path", str(corp),
               "--orthographies", str(orth), "--models_dir", str(models)])
    assert rc == 0 and (models / "Toy.json.gz").exists()
    target = corp / "XML" / "a0.xml"
    rc = main(["predict", "--path", str(target), "--models_dir", str(models),
               "--corpora_path", str(corp), "--orthographies", str(orth)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "Alpha" in out and "guess:" in out


def test_cli_predict_trains_a_missing_model(tmp_path, monkeypatch, capsys):
    import QC.utilities.dialect_detector.candidates as cand
    monkeypatch.setattr(cand, "candidate_dialects", lambda lc: ["Alpha", "Beta"])
    import QC.utilities.dialect_detector.model as m
    monkeypatch.setattr(m, "language_name_for", lambda lc: "Toy")
    from tests.utilities.test_dd_model import _toy_tsv, _toy_corpus
    orth = tmp_path / "orth"; _toy_tsv(orth)
    corp = tmp_path / "corp"; _toy_corpus(corp)
    models = tmp_path / "models"          # nothing trained yet
    rc = main(["predict", "--path", str(corp / "XML" / "b0.xml"), "--models_dir", str(models),
               "--corpora_path", str(corp), "--orthographies", str(orth)])
    assert rc == 0 and (models / "Toy.json.gz").exists()
    out = capsys.readouterr().out
    assert "training it now" in out and "Beta" in out
