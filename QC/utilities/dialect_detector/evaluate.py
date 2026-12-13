"""Held-out evaluation: stratified round-robin folds, forced-choice accuracy,
macro-F1 from the confusion matrix, and the ``unknown``-threshold calibration
(coverage at >= 0.95 accuracy on the documents the model commits to)."""
from __future__ import annotations

import time
import warnings
from collections import defaultdict
from pathlib import Path

import numpy as np

from QC.utilities.dialect_detector.data import iter_labeled_documents
from QC.utilities.dialect_detector.ngram import NgramClassifier, View
from QC.utilities.dialect_detector.tokenize import WORD_SEP, all_letter_marks, letter_marks


def evaluate_language(lang_code: str, model, corpora_path: Path) -> dict:
    """Apparent (train = test) accuracy of a dialect model. Optimistic; use
    cross_validate for honest numbers."""
    kept, dropped = iter_labeled_documents(corpora_path, lang_code)
    if dropped:
        warnings.warn(
            f"{lang_code}: {len(dropped)} document(s) skipped with dialect labels "
            f"that map to no candidate: {sorted({d.dialect for d in dropped})}",
            RuntimeWarning,
            stacklevel=2,
        )
    confusion: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    top1 = top2 = n = 0
    ambiguous: list[tuple[float, str, str, str]] = []  # (margin, path, true, pred)
    for doc in kept:
        ranked = model.score_text(doc.text)
        if not ranked:
            continue
        n += 1
        pred = ranked[0][0]
        confusion[doc.dialect][pred] += 1
        top1 += int(pred == doc.dialect)
        top2 += int(doc.dialect in {r[0] for r in ranked[:2]})
        margin = ranked[0][1] - (ranked[1][1] if len(ranked) > 1 else 0.0)
        ambiguous.append((margin, str(doc.path), doc.dialect, pred))
    ambiguous.sort(key=lambda r: r[0])
    return {
        "language": getattr(model, "language_name", lang_code),
        "confusion": {k: dict(v) for k, v in confusion.items()},
        "metrics": metrics_from_confusion({k: dict(v) for k, v in confusion.items()}),
        "top1": top1 / n if n else 0.0,
        "top2": top2 / n if n else 0.0,
        "n": n,
        "most_ambiguous": ambiguous[:20],
    }


def metrics_from_confusion(confusion: dict[str, dict[str, int]]) -> dict[str, float]:
    dialects = sorted(confusion)
    total = sum(sum(r.values()) for r in confusion.values())
    correct = sum(confusion[d].get(d, 0) for d in dialects)
    accuracy = correct / total if total else 0.0
    precisions, recalls, f1s, weighted, support_sum = [], [], [], 0.0, 0
    for d in dialects:
        tp = confusion[d].get(d, 0)
        fp = sum(confusion[o].get(d, 0) for o in dialects if o != d)
        fn = sum(confusion[d].get(o, 0) for o in dialects if o != d)
        support = sum(confusion[d].values())
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        precisions.append(prec); recalls.append(rec); f1s.append(f1)
        weighted += f1 * support; support_sum += support
    k = len(dialects) or 1
    return {
        "accuracy": accuracy,
        "macro_precision": sum(precisions) / k,
        "macro_recall": sum(recalls) / k,
        "macro_f1": sum(f1s) / k,
        "weighted_f1": weighted / support_sum if support_sum else 0.0,
    }


def calibrate_threshold(records, precision_floor: float = 0.95) -> float:
    """Choose the `unknown` threshold from held-out (top_prob, is_correct) records.

    A document is *committed* when its top probability >= threshold. Returns the
    threshold that MAXIMISES coverage subject to accuracy-on-committed >=
    precision_floor (ties broken toward the lower threshold = more coverage). If
    no threshold reaches the floor at any coverage, falls back to the threshold
    that maximises accuracy-on-committed, tie-broken toward a HIGHER threshold
    (fewer, more-confident commits).
    """
    if not records:
        return 0.5
    n = len(records)
    thresholds = sorted({p for p, _ in records})
    best_feasible = None   # (coverage, -threshold), threshold
    best_effort = None     # (accuracy, threshold), threshold
    for t in thresholds:
        committed = [c for p, c in records if p >= t]
        if not committed:
            continue
        acc = sum(committed) / len(committed)
        cov = len(committed) / n
        effort_key = (acc, t)
        if best_effort is None or effort_key > best_effort[0]:
            best_effort = (effort_key, t)
        if acc >= precision_floor:
            feas_key = (cov, -t)
            if best_feasible is None or feas_key > best_feasible[0]:
                best_feasible = (feas_key, t)
    if best_feasible is not None:
        return best_feasible[1]
    return best_effort[1] if best_effort is not None else max(thresholds)


def _fold_assignment(kept, present, k):
    """Per-dialect round-robin fold labels (deterministic by path)."""
    by_dialect = defaultdict(list)
    for doc in kept:
        by_dialect[doc.dialect].append(doc)
    labeled = []  # (doc, fold)
    for d in present:
        for i, doc in enumerate(sorted(by_dialect[d], key=lambda x: str(x.path))):
            labeled.append((doc, i % k))
    return labeled


def fold_assignment(labels: list[str], paths: list, k: int) -> np.ndarray:
    """Per-label round-robin folds, deterministic by path (the same rule as
    _fold_assignment, for the language tasks)."""
    folds = np.zeros(len(labels), dtype=np.int64)
    by_label: dict[str, list[int]] = defaultdict(list)
    for i, l in enumerate(labels):
        by_label[l].append(i)
    for l in sorted(by_label):
        for j, i in enumerate(sorted(by_label[l], key=lambda i: str(paths[i]))):
            folds[i] = j % k
    return folds


def summarise(true: list[str], pred: list[str], prob: list[float], precision_floor: float = 0.95) -> dict:
    """Confusion, metrics, and the calibrated threshold with its coverage."""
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
        "records": records,
    }


def _featurise(texts, char_n, word_n, marks):
    cv = View("char", char_n, "", marks)
    wv = View("word", word_n, WORD_SEP, marks)
    return cv, wv, cv.matrix(texts), wv.matrix(texts)


def _run_folds(texts, labels, paths, folds, k, char_n, word_n, delta, marks, extra=None):
    cv, wv, Xc, Xw = _featurise(texts, char_n, word_n, marks)
    rows = []
    for f in range(k):
        tr = np.flatnonzero(folds != f)
        te = np.flatnonzero(folds == f)
        if len(te) == 0 or len({labels[i] for i in tr}) < 2:
            continue
        clf = NgramClassifier.fit([""] * len(tr), [labels[i] for i in tr], char_n, word_n, delta,
                                  marks=marks, char_view=cv, word_view=wv, Xc=Xc[tr], Xw=Xw[tr])
        s = clf.score_matrices(Xc[te], Xw[te])
        for j, i in enumerate(te):
            kk = int(np.argmax(s["proba"][j]))
            row = {"path": str(paths[i]), "true": labels[i], "fold": int(f),
                   "pred": clf.classes[kk], "prob": float(s["proba"][j, kk])}
            if extra:
                row.update(extra(i))
            rows.append(row)
    return rows


def cross_validate(lang_code, corpora_path, orthographies_path, k: int = 5,
                   delta: float = 0.01, char_n: int = 2, word_n: int = 2) -> dict | None:
    """Honest held-out evaluation of the dialect task: stratified per-dialect
    K-fold, refitting on each fold's training split. Returns {language, n,
    top1, metrics, confusion, threshold, coverage, accuracy_committed,
    records, rows}; `records` is a list of (top_prob, is_correct) for threshold
    calibration and `rows` has one entry per document. None if the language is
    out of scope or has fewer than two attested dialects."""
    from QC.utilities.dialect_detector.model import language_name_for

    name = language_name_for(lang_code)
    if name is None:
        return None
    kept, _dropped = iter_labeled_documents(corpora_path, lang_code)
    present = sorted({d.dialect for d in kept})
    if len(present) < 2:
        return None
    labeled = _fold_assignment(kept, present, k)
    docs = [d for d, _ in labeled]
    folds = np.asarray([f for _, f in labeled])
    marks = letter_marks(Path(orthographies_path) / f"{name}.tsv")
    t0 = time.time()
    rows = _run_folds([d.text for d in docs], [d.dialect for d in docs], [d.path for d in docs],
                      folds, k, char_n, word_n, delta, marks)
    out = summarise([r["true"] for r in rows], [r["pred"] for r in rows], [r["prob"] for r in rows])
    out.update({"language": name, "lang_code": lang_code, "k": k, "classes": present,
                "config": {"char_n": char_n, "word_n": word_n, "delta": delta, "marks": marks},
                "seconds": round(time.time() - t0, 1), "rows": rows})
    return out


def cross_validate_language(docs, task: str, orthographies_path: Path, k: int = 5,
                            delta: float = 0.01, char_n: int = 2, word_n: int = 2) -> dict:
    """Held-out evaluation of the ``language`` or ``fine`` task over `docs`
    (from data.all_docs). For ``fine`` the result also carries
    ``as_language``: the same predictions with the dialect dropped, so the two
    tasks can be compared on the language question."""
    from QC.utilities.dialect_detector.model import language_task_docs

    rows_in = language_task_docs(docs, task)
    labels = [l for l, _, _ in rows_in]
    texts = [t for _, t, _ in rows_in]
    paths = [d.path for _, _, d in rows_in]
    langs = [d.language for _, _, d in rows_in]
    folds = fold_assignment(labels, paths, k)
    marks = all_letter_marks(orthographies_path)
    t0 = time.time()
    rows = _run_folds(texts, labels, paths, folds, k, char_n, word_n, delta, marks,
                      extra=lambda i: {"language": langs[i]})
    out = summarise([r["true"] for r in rows], [r["pred"] for r in rows], [r["prob"] for r in rows])
    out.update({"task": task, "k": k, "classes": sorted(set(labels)),
                "config": {"char_n": char_n, "word_n": word_n, "delta": delta, "marks": marks},
                "seconds": round(time.time() - t0, 1), "rows": rows})
    if task == "fine":
        out["as_language"] = summarise([r["language"] for r in rows],
                                       [r["pred"].split("/")[0] for r in rows],
                                       [r["prob"] for r in rows])
    return out
