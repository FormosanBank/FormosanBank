import random

import numpy as np
import pytest

from QC.utilities.ngram_detector.evaluate import fold_assignment, summarise
from QC.utilities.ngram_detector.model import NgramClassifier, View, ngram_type_counts
from QC.utilities.ngram_detector.tokenize import char_tokens, word_tokens


def test_word_tokens_keep_orthographic_punctuation_and_casefold():
    assert word_tokens("Ma'ulah Kaku n_gasal a:e ka-ta") == ["ma'ulah", "kaku", "n_gasal", "a:e", "ka-ta"]
    assert word_tokens("tao, tao. tao!") == ["tao", "tao", "tao"]


def test_char_tokens_mark_word_boundaries():
    assert char_tokens(["ab", "c"]) == ["a", "b", " ", "c"]


def test_ngram_type_counts_all_orders():
    c = ngram_type_counts(list("abab"), 2, "")
    assert c["a"] == 2 and c["b"] == 2 and c["ab"] == 2 and c["ba"] == 1
    w = ngram_type_counts(["x", "y", "x"], 2, "\x1f")
    assert w["x"] == 2 and w["x\x1fy"] == 1 and w["y\x1fx"] == 1


def test_view_index_links_context_and_suffix():
    v = View("char", 3, "")
    v.matrix(["abc"])
    i = v.vocab["abc"]
    assert v._order[i] == 3
    assert v.types[v._ctx[i]] == "ab"
    assert v.types[v._suf[i]] == "bc"
    assert v._ctx[v.vocab["a"]] == -1


def _toy_corpus(seed=0):
    rng = random.Random(seed)
    alpha = ["kaku", "misa", "tala", "paqa", "nani", "wala"]
    beta = ["kakuh", "misu", "tolo", "pekeh", "nini", "wolo"]
    docs, labels = [], []
    for k in range(12):
        docs.append(" ".join(rng.choice(alpha) for _ in range(40))); labels.append("Alpha")
        docs.append(" ".join(rng.choice(beta) for _ in range(40))); labels.append("Beta")
    return docs, labels


def test_fit_separates_toy_classes_and_lambdas_are_a_distribution():
    docs, labels = _toy_corpus()
    m = NgramClassifier.fit(docs, labels, char_n=2, word_n=2)
    assert m.classes == ["Alpha", "Beta"]
    for lam in (m.char_lambdas, m.word_lambdas):
        assert lam.shape == (2,) and abs(lam.sum() - 1) < 1e-9 and (lam >= 0).all()
    test, test_labels = _toy_corpus(seed=99)
    s = m.score_texts(test)
    pred = [m.classes[i] for i in s["proba"].argmax(axis=1)]
    assert pred == test_labels
    assert np.allclose(s["proba"].sum(axis=1), 1.0)


def test_unseen_types_at_prediction_time_do_not_crash():
    docs, labels = _toy_corpus()
    m = NgramClassifier.fit(docs, labels)
    ranked = m.rank_text("zzzq zzzq qqq")   # nothing seen in training
    assert len(ranked) == 2 and abs(sum(p for _, p, _ in ranked) - 1) < 1e-9


def test_save_load_roundtrip(tmp_path):
    docs, labels = _toy_corpus()
    m = NgramClassifier.fit(docs, labels)
    p = tmp_path / "m.json.gz"
    m.save(p)
    m2 = NgramClassifier.load(p)
    a = m.score_texts(["kaku misa tala"])["score"]
    b = m2.score_texts(["kaku misa tala"])["score"]
    assert np.allclose(a, b)
    assert m2.classes == m.classes and np.allclose(m2.char_lambdas, m.char_lambdas)


def test_fold_assignment_is_round_robin_per_label_by_path():
    labels = ["A", "A", "A", "B", "B"]
    paths = ["a3", "a1", "a2", "b2", "b1"]
    folds = fold_assignment(labels, paths, k=2)
    # A sorted by path: a1->0, a2->1, a3->0 ; B: b1->0, b2->1
    assert folds.tolist() == [0, 0, 1, 1, 0]


def test_summarise_calibrates_threshold_and_metrics():
    s = summarise(["A", "A", "B", "B"], ["A", "B", "B", "B"], [0.9, 0.6, 0.8, 0.7])
    assert s["n"] == 4 and s["top1"] == 0.75
    assert s["metrics"]["accuracy"] == 0.75
    # the one wrong answer has the lowest confidence, so the threshold can exclude just it
    assert s["threshold"] == pytest.approx(0.7)
    assert s["coverage"] == 0.75 and s["accuracy_committed"] == 1.0
