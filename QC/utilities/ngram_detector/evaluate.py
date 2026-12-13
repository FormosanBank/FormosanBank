"""Held-out evaluation shared by the n-gram classifier and the existing dialect
detector: the same documents, the same stratified round-robin folds, the same
metrics (``metrics_from_confusion``) and the same ``unknown``-threshold
calibration (``calibrate_threshold``, coverage at >= 0.95 accuracy on the
documents the model commits to)."""
from __future__ import annotations

import time
from collections import defaultdict
from pathlib import Path

import numpy as np

from QC.utilities.dialect_detector.evaluate import (
    _fold_assignment, calibrate_threshold, metrics_from_confusion,
)
from QC.utilities.ngram_detector.data import Doc, all_docs, dialect_docs
from QC.utilities.ngram_detector.model import NgramClassifier, View
from QC.utilities.ngram_detector.tokenize import WORD_SEP


def fold_assignment(labels: list[str], paths: list[Path], k: int) -> np.ndarray:
    """Per-label round-robin folds, deterministic by path (same rule as the
    existing detector's ``_fold_assignment``)."""
    folds = np.zeros(len(labels), dtype=np.int64)
    by_label: dict[str, list[int]] = defaultdict(list)
    for i, l in enumerate(labels):
        by_label[l].append(i)
    for l in sorted(by_label):
        for j, i in enumerate(sorted(by_label[l], key=lambda i: str(paths[i]))):
            folds[i] = j % k
    return folds


def summarise(true: list[str], pred: list[str], prob: list[float], precision_floor: float = 0.95) -> dict:
    confusion: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for t, p in zip(true, pred):
        confusion[t][p] += 1
    conf = {k: dict(v) for k, v in confusion.items()}
    records = [(pr, t == p) for t, p, pr in zip(true, pred, prob)]
    thr = calibrate_threshold(records, precision_floor) if records else 0.5
    committed = [c for pr, c in records if pr >= thr]
    return {
        "n": len(true),
        "top1": sum(1 for t, p in zip(true, pred) if t == p) / len(true) if true else 0.0,
        "metrics": metrics_from_confusion(conf),
        "confusion": conf,
        "threshold": thr,
        "coverage": len(committed) / len(records) if records else 0.0,
        "accuracy_committed": sum(committed) / len(committed) if committed else 0.0,
    }


def _featurise(texts: list[str], char_n: int, word_n: int) -> tuple[View, View, object, object]:
    cv = View("char", char_n, "")
    wv = View("word", word_n, WORD_SEP)
    return cv, wv, cv.matrix(texts), wv.matrix(texts)


def cross_validate_dialect(lang_code: str, corpora_path: Path, orthographies_path: Path,
                           k: int = 5, char_n: int = 2, word_n: int = 2, delta: float = 1.0,
                           with_existing: bool = True, top_n: int = 2000) -> dict | None:
    """Both classifiers on the existing detector's documents and folds."""
    from QC.utilities.dialect_detector.graphemes import load_letter_inventories
    from QC.utilities.dialect_detector.model import fit_model_from_docs, language_name_for

    name = language_name_for(lang_code)
    if name is None:
        return None
    kept, _dropped = dialect_docs(corpora_path, lang_code)
    present = sorted({d.dialect for d in kept})
    if len(present) < 2:
        return None
    labeled = _fold_assignment(kept, present, k)
    docs = [d for d, _ in labeled]
    folds = np.asarray([f for _, f in labeled])
    texts = [d.text for d in docs]
    labels = [d.dialect for d in docs]
    cv, wv, Xc, Xw = _featurise(texts, char_n, word_n)
    inventories = load_letter_inventories(name, orthographies_path) if with_existing else {}

    rows = []   # per-document results
    t0 = time.time()
    for f in range(k):
        tr = np.flatnonzero(folds != f)
        te = np.flatnonzero(folds == f)
        if len(te) == 0:
            continue
        ng = NgramClassifier.fit([texts[i] for i in tr], [labels[i] for i in tr], char_n, word_n, delta,
                                 char_view=cv, word_view=wv, Xc=Xc[tr], Xw=Xw[tr])
        s = ng.score_matrices(Xc[te], Xw[te])
        ex = None
        if with_existing and inventories:
            ex = fit_model_from_docs(lang_code, name, inventories, [docs[i] for i in tr], top_n=top_n)
        for j, i in enumerate(te):
            k_ng = int(np.argmax(s["proba"][j]))
            row = {"path": str(docs[i].path), "true": labels[i], "fold": int(f),
                   "ngram_pred": ng.classes[k_ng], "ngram_prob": float(s["proba"][j, k_ng]),
                   "ngram_margin": float(np.sort(s["score"][j])[-1] - np.sort(s["score"][j])[-2])
                   if len(ng.classes) > 1 else 0.0}
            if ex is not None:
                ranked = ex.score_text(docs[i].text)
                row["existing_pred"] = ranked[0][0]
                row["existing_prob"] = float(ranked[0][1])
            rows.append(row)
    out = {
        "language": name, "lang_code": lang_code, "k": k, "n": len(rows),
        "config": {"char_n": char_n, "word_n": word_n, "delta": delta},
        "classes": present, "seconds": round(time.time() - t0, 1),
        "ngram": summarise([r["true"] for r in rows], [r["ngram_pred"] for r in rows],
                           [r["ngram_prob"] for r in rows]),
        "rows": rows,
    }
    if rows and "existing_pred" in rows[0]:
        out["existing"] = summarise([r["true"] for r in rows], [r["existing_pred"] for r in rows],
                                    [r["existing_prob"] for r in rows])
    return out


def cross_validate_language(docs: list[Doc], mode: str, k: int = 5, char_n: int = 2,
                            word_n: int = 2, delta: float = 1.0,
                            featurised: tuple | None = None) -> dict:
    """`mode` is 'language' (dialects collapsed) or 'fine' (language/dialect
    pairs; documents without a dialect label are left out). Returns summaries
    at the level of the labels used and, for 'fine', also mapped back to the
    language, so the two modes can be compared on the language question."""
    if mode == "language":
        use = list(range(len(docs)))
        labels = [docs[i].language for i in use]
    elif mode == "fine":
        use = [i for i, d in enumerate(docs) if d.fine_label is not None]
        labels = [docs[i].fine_label for i in use]
    else:
        raise ValueError(mode)
    paths = [docs[i].path for i in use]
    folds = fold_assignment(labels, paths, k)
    if featurised is None:
        texts = [docs[i].text for i in use]
        cv, wv, Xc, Xw = _featurise(texts, char_n, word_n)
    else:
        cv, wv, Xc_all, Xw_all = featurised
        Xc, Xw = Xc_all[use], Xw_all[use]
        texts = None
    rows = []
    t0 = time.time()
    for f in range(k):
        tr = np.flatnonzero(folds != f)
        te = np.flatnonzero(folds == f)
        if len(te) == 0:
            continue
        ng = NgramClassifier.fit([""] * len(tr), [labels[i] for i in tr], char_n, word_n, delta,
                                 char_view=cv, word_view=wv, Xc=Xc[tr], Xw=Xw[tr])
        s = ng.score_matrices(Xc[te], Xw[te])
        for j, i in enumerate(te):
            kk = int(np.argmax(s["proba"][j]))
            rows.append({"path": str(paths[i]), "true": labels[i], "fold": int(f),
                         "pred": ng.classes[kk], "prob": float(s["proba"][j, kk]),
                         "language": docs[use[i]].language})
    out = {"mode": mode, "k": k, "n": len(rows), "config": {"char_n": char_n, "word_n": word_n, "delta": delta},
           "classes": sorted(set(labels)), "seconds": round(time.time() - t0, 1),
           "summary": summarise([r["true"] for r in rows], [r["pred"] for r in rows], [r["prob"] for r in rows]),
           "rows": rows}
    if mode == "fine":
        out["summary_as_language"] = summarise([r["language"] for r in rows],
                                               [r["pred"].split("/")[0] for r in rows],
                                               [r["prob"] for r in rows])
    return out


def load_all(corpora_path: Path) -> list[Doc]:
    return all_docs(Path(corpora_path))
