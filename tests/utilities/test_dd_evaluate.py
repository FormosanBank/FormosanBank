from pathlib import Path

from QC.utilities.dialect_detector.evaluate import (
    calibrate_threshold, cross_validate, cross_validate_language, evaluate_language,
    fold_assignment, metrics_from_confusion, summarise,
)


def _toy(tmp_path, monkeypatch):
    import QC.utilities.dialect_detector.candidates as cand
    monkeypatch.setattr(cand, "candidate_dialects", lambda lc: ["Alpha", "Beta"])
    import QC.utilities.dialect_detector.model as m
    monkeypatch.setattr(m, "language_name_for", lambda lc: "Toy")
    from tests.utilities.test_dd_model import _toy_tsv, _toy_corpus
    orth = tmp_path / "orth"; _toy_tsv(orth)
    corp = tmp_path / "corp"; _toy_corpus(corp)
    return m, corp, orth


def test_evaluate_language_reports_top1_top2(tmp_path, monkeypatch):
    m, corp, orth = _toy(tmp_path, monkeypatch)
    model = m.build_model("toy", corp, orth)
    rep = evaluate_language("toy", model, corp)
    assert rep["top1"] == 1.0
    assert rep["top2"] == 1.0
    assert set(rep["confusion"]) == {"Alpha", "Beta"}


def test_perfect_confusion_gives_one():
    conf = {"A": {"A": 5}, "B": {"B": 3}}
    mx = metrics_from_confusion(conf)
    assert mx["accuracy"] == 1.0
    assert mx["macro_f1"] == 1.0


def test_off_diagonal_lowers_scores():
    conf = {"A": {"A": 3, "B": 1}, "B": {"B": 4}}
    mx = metrics_from_confusion(conf)
    assert 0.0 < mx["accuracy"] < 1.0
    assert mx["macro_f1"] < 1.0


def test_calibrate_commits_everything_when_all_correct():
    recs = [(0.9, True), (0.7, True), (0.55, True)]
    t = calibrate_threshold(recs, precision_floor=0.95)
    assert t <= 0.55  # commit all


def test_calibrate_picks_max_coverage_meeting_floor():
    recs = [(0.9, True), (0.8, True), (0.45, False), (0.40, False)]
    t = calibrate_threshold(recs, precision_floor=0.95)
    assert t == 0.8


def test_calibrate_infeasible_floor_stays_selective():
    recs = [(0.6, False), (0.5, False)]
    t = calibrate_threshold(recs, precision_floor=0.95)
    assert t >= 0.6


def test_summarise_calibrates_threshold_and_metrics():
    s = summarise(["A", "A", "B", "B"], ["A", "B", "B", "B"], [0.9, 0.6, 0.8, 0.7])
    assert s["n"] == 4 and s["top1"] == 0.75 and s["metrics"]["accuracy"] == 0.75
    assert abs(s["threshold"] - 0.7) < 1e-12          # excludes exactly the one wrong, low-confidence answer
    assert s["coverage"] == 0.75 and s["accuracy_committed"] == 1.0


def test_fold_assignment_is_round_robin_per_label_by_path():
    folds = fold_assignment(["A", "A", "A", "B", "B"], ["a3", "a1", "a2", "b2", "b1"], k=2)
    assert folds.tolist() == [0, 0, 1, 1, 0]   # A by path: a1->0, a2->1, a3->0; B: b1->0, b2->1


def test_cross_validate_held_out_separates_toy(tmp_path, monkeypatch):
    m, corp, orth = _toy(tmp_path, monkeypatch)
    rep = cross_validate("toy", corp, orth, k=2)
    assert rep["n"] == 8           # 4 Alpha + 4 Beta, all scored held-out
    assert rep["top1"] == 1.0      # separable -> held-out still perfect
    assert len(rep["records"]) == 8 and len(rep["rows"]) == 8
    assert rep["config"]["marks"] == "'"


def test_cross_validate_language_fine_drops_unlabelled_and_excluded(tmp_path, monkeypatch):
    from QC.utilities.dialect_detector.data import Doc
    docs = []
    for i in range(6):
        docs.append(Doc(Path(f"x/a{i}.xml"), "Alpha", "A1" if i % 2 else "A2", "vik va viva " * 5))
        docs.append(Doc(Path(f"x/b{i}.xml"), "Beta", "B1", "fik fa fifa " * 5))
    docs.append(Doc(Path("x/u.xml"), "Beta", None, "fik fa"))                          # no dialect
    docs.append(Doc(Path("x/e.xml"), "Beta", "B1", "fik fa", dialect_excluded=True))   # NTU-style exclusion
    (tmp_path / "orth").mkdir()
    lang = cross_validate_language(docs, "language", tmp_path / "orth", k=2)
    fine = cross_validate_language(docs, "fine", tmp_path / "orth", k=2)
    assert lang["n"] == 14                       # every document counts for the language task
    assert fine["n"] == 12                       # the unlabelled and the excluded one are left out
    assert set(fine["classes"]) == {"Alpha/A1", "Alpha/A2", "Beta/B1"}
    assert fine["as_language"]["top1"] == 1.0
