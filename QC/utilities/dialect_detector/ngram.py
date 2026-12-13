"""Interpolated n-gram class models, one view for characters and one for words.

The classifier behind every task of the dialect detector (dialect within a
language, language, language/dialect pair); model.py wraps it.

For a class c and a view (characters or words) with maximum order n, the
probability of a token t after its context h is the Jelinek-Mercer mixture

    P_c(t | h) = sum_{j=1..n} lambda_j * P_c^(j)(t | h_j)

where P_c^(j) is the add-delta-smoothed order-j estimate

    P_c^(j)(t | h_j) = (count_c(h_j t) + delta) / (count_c(h_j) + delta * V)

with V the size of the training token vocabulary (order-1 types), and h_j the
last j-1 tokens of the context. The mixture weights lambda are shared across
classes and fitted by EM on documents held out from the counting documents
(deleted interpolation), separately for each view.

A document is scored by its average log P_c per token in each view; the two
views are averaged with equal weight and a softmax across classes turns the
scores into the probabilities the CLI prints. Everything is vectorised over a
sparse document-by-type count matrix so a fold over the whole bank runs in
seconds once the documents are tokenised.
"""
from __future__ import annotations

import gzip
import json
from array import array
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import scipy.sparse as sp

from QC.utilities.dialect_detector.tokenize import WORD_SEP, char_tokens, word_regex, word_tokens

MIN_HELDOUT_DOCS = 4   # a class with fewer documents contributes nothing to EM


def ngram_type_counts(tokens: list[str], n: int, sep: str) -> Counter:
    """Counts of every n-gram type of orders 1..n in `tokens`.

    A type is the tokens joined by `sep`; for characters `sep` is empty, so the
    string's length is its order.
    """
    out: Counter = Counter()
    L = len(tokens)
    for order in range(1, n + 1):
        if L < order:
            break
        if order == 1:
            out.update(tokens)
        elif sep == "":
            s = "".join(tokens)
            out.update(s[i:i + order] for i in range(L - order + 1))
        else:
            out.update(sep.join(tokens[i:i + order]) for i in range(L - order + 1))
    return out


class View:
    """One tokenisation view: its growing vocabulary and the structural arrays
    (order, context, suffix) the probability computation needs."""

    def __init__(self, name: str, n: int, sep: str, marks: str | None = None):
        self.name = name
        self.n = n
        self.sep = sep
        self.marks = marks                  # None = union of all orthographies' marks
        self._word_re = word_regex(marks)
        self.vocab: dict[str, int] = {}
        self.types: list[str] = []
        self._order = np.zeros(0, dtype=np.int8)
        self._ctx = np.zeros(0, dtype=np.int64)
        self._suf = np.zeros(0, dtype=np.int64)

    # ---- tokens -> matrix -------------------------------------------------
    def tokens_of(self, text: str) -> list[str]:
        words = word_tokens(text, self._word_re)
        return char_tokens(words) if self.sep == "" else words

    def matrix(self, texts: list[str]) -> sp.csr_matrix:
        """Document-by-type counts for `texts`, extending the vocabulary with any
        new type. Rows align with `texts`."""
        indptr = array("q", [0])
        indices = array("i")
        data = array("i")
        vocab = self.vocab
        types = self.types
        for text in texts:
            counts = ngram_type_counts(self.tokens_of(text), self.n, self.sep)
            for t, c in counts.items():
                i = vocab.get(t)
                if i is None:
                    i = len(types)
                    vocab[t] = i
                    types.append(t)
                indices.append(i)
                data.append(c)
            indptr.append(len(indices))
        X = sp.csr_matrix(
            (np.frombuffer(data, dtype=np.int32).copy(),
             np.frombuffer(indices, dtype=np.int32).copy(),
             np.frombuffer(indptr, dtype=np.int64).copy()),
            shape=(len(texts), len(types)),
        )
        self._refresh_index()
        return X

    def _split(self, t: str) -> list[str]:
        return list(t) if self.sep == "" else t.split(self.sep)

    def _refresh_index(self) -> None:
        """Recompute order/context/suffix arrays for types added since last time."""
        start = len(self._order)
        total = len(self.types)
        if start == total:
            return
        order = np.zeros(total, dtype=np.int8)
        ctx = np.full(total, -1, dtype=np.int64)
        suf = np.full(total, -1, dtype=np.int64)
        order[:start] = self._order
        ctx[:start] = self._ctx
        suf[:start] = self._suf
        vocab = self.vocab
        sep = self.sep
        for i in range(start, total):
            parts = self._split(self.types[i])
            o = len(parts)
            order[i] = o
            if o > 1:
                ctx[i] = vocab[sep.join(parts[:-1])]
                suf[i] = vocab[sep.join(parts[1:])]
        self._order, self._ctx, self._suf = order, ctx, suf

    @property
    def size(self) -> int:
        return len(self.types)

    # ---- probabilities ----------------------------------------------------
    def order_probs(self, counts: np.ndarray, v1: int, delta: float) -> np.ndarray:
        """Add-delta estimate P^(order)(t | h) for every type, under `counts`
        (a dense vector over the vocabulary) with token-vocabulary size `v1`."""
        counts = np.asarray(counts, dtype=np.float64)
        P = np.empty(len(counts), dtype=np.float64)
        o1 = self._order == 1
        n1 = counts[o1].sum()
        P[o1] = (counts[o1] + delta) / (n1 + delta * v1)
        for j in range(2, self.n + 1):
            oj = self._order == j
            P[oj] = (counts[oj] + delta) / (counts[self._ctx[oj]] + delta * v1)
        return P

    def top_order_idx(self) -> np.ndarray:
        return np.flatnonzero(self._order == self.n)

    def interpolated(self, P: np.ndarray, lambdas: np.ndarray, top: np.ndarray) -> np.ndarray:
        """Mixture probability of each top-order type in `top` (indices)."""
        acc = lambdas[self.n - 1] * P[top]
        t = top
        for j in range(self.n - 1, 0, -1):
            t = self._suf[t]
            acc = acc + lambdas[j - 1] * P[t]
        return acc

    def per_order_matrix(self, P: np.ndarray, top: np.ndarray) -> np.ndarray:
        """(len(top), n) matrix of P^(j) for j=1..n at each top-order type."""
        cols = [None] * self.n
        cols[self.n - 1] = P[top]
        t = top
        for j in range(self.n - 1, 0, -1):
            t = self._suf[t]
            cols[j - 1] = P[t]
        return np.stack(cols, axis=1)


def _class_counts(X: sp.csr_matrix, rows: np.ndarray) -> np.ndarray:
    if len(rows) == 0:
        return np.zeros(X.shape[1], dtype=np.float64)
    return np.asarray(X[rows].sum(axis=0)).ravel().astype(np.float64)


def _sparse_counts(X: sp.csr_matrix, rows: np.ndarray) -> sp.csr_matrix:
    """Class counts as a 1xV sparse row (dense vectors for ~50 classes over a
    multi-million-type vocabulary would not fit in memory)."""
    return sp.csr_matrix(_class_counts(X, rows))


def _dense(cnt, V: int) -> np.ndarray:
    arr = cnt.toarray().ravel() if sp.issparse(cnt) else np.asarray(cnt, dtype=np.float64)
    if len(arr) < V:                      # vocabulary grew since training
        arr = np.concatenate([arr, np.zeros(V - len(arr))])
    return arr


def _heldout_rows(rows_sorted: np.ndarray, every: int = 5) -> tuple[np.ndarray, np.ndarray]:
    """Deterministic split of one class's training rows: every `every`-th row
    (by the caller's ordering) is held out for EM, the rest count."""
    mask = np.zeros(len(rows_sorted), dtype=bool)
    mask[every - 1::every] = True
    return rows_sorted[~mask], rows_sorted[mask]


def fit_lambdas(view: View, X: sp.csr_matrix, y: np.ndarray, rows_by_class: dict[int, np.ndarray],
                v1: int, delta: float, n_iter: int = 200, tol: float = 1e-6) -> np.ndarray:
    """EM for the mixture weights, pooled over classes, on held-out documents."""
    n = view.n
    top = view.top_order_idx()
    probs_blocks, weight_blocks = [], []
    for k, rows in rows_by_class.items():
        if len(rows) < MIN_HELDOUT_DOCS:
            continue
        count_rows, held = _heldout_rows(rows)
        if len(held) == 0 or len(count_rows) == 0:
            continue
        counts = _class_counts(X, count_rows)
        P = view.order_probs(counts, v1, delta)
        M = view.per_order_matrix(P, top)              # (T, n)
        H = X[held][:, top].sum(axis=0)                 # held-out counts of top types
        H = np.asarray(H).ravel()
        nz = np.flatnonzero(H)
        probs_blocks.append(M[nz])
        weight_blocks.append(H[nz].astype(np.float64))
    if not probs_blocks:
        return np.full(n, 1.0 / n)
    M = np.vstack(probs_blocks)
    w = np.concatenate(weight_blocks)
    lam = np.full(n, 1.0 / n)
    for _ in range(n_iter):
        r = M * lam
        r /= r.sum(axis=1, keepdims=True)
        new = (r * w[:, None]).sum(axis=0) / w.sum()
        if np.abs(new - lam).max() < tol:
            lam = new
            break
        lam = new
    return lam


@dataclass
class NgramClassifier:
    classes: list[str]
    char_n: int = 2
    word_n: int = 2
    delta: float = 0.01
    marks: str | None = None   # punctuation marks that count as letters; None = union
    char_view: View = field(default=None)   # type: ignore[assignment]
    word_view: View = field(default=None)   # type: ignore[assignment]
    char_counts: dict[str, object] = field(default_factory=dict)   # class -> 1xV sparse counts
    word_counts: dict[str, object] = field(default_factory=dict)
    char_v1: int = 1
    word_v1: int = 1
    char_lambdas: np.ndarray = field(default=None)   # type: ignore[assignment]
    word_lambdas: np.ndarray = field(default=None)   # type: ignore[assignment]
    class_docs: dict[str, int] = field(default_factory=dict)

    # ---- fitting -------------------------------------------------------------
    @classmethod
    def fit(cls, texts: list[str], labels: list[str], char_n: int = 2, word_n: int = 2,
            delta: float = 0.01, marks: str | None = None,
            char_view: View | None = None, word_view: View | None = None,
            Xc: sp.csr_matrix | None = None, Xw: sp.csr_matrix | None = None) -> "NgramClassifier":
        """Fit from documents. Pass pre-built views and matrices (rows = texts)
        to avoid re-tokenising, as cross-validation does."""
        classes = sorted(set(labels))
        if char_view is None:
            char_view = View("char", char_n, "", marks)
            Xc = char_view.matrix(texts)
        if word_view is None:
            word_view = View("word", word_n, WORD_SEP, marks)
            Xw = word_view.matrix(texts)
        assert Xc is not None and Xw is not None
        y = np.asarray([classes.index(l) for l in labels])
        rows_by_class = {k: np.flatnonzero(y == k) for k in range(len(classes))}
        m = cls(classes=classes, char_n=char_view.n, word_n=word_view.n, delta=delta,
                marks=char_view.marks, char_view=char_view, word_view=word_view)
        m.class_docs = {c: int(len(rows_by_class[k])) for k, c in enumerate(classes)}
        for view, X, counts_out, attr in ((char_view, Xc, m.char_counts, "char"),
                                          (word_view, Xw, m.word_counts, "word")):
            total = _class_counts(X, np.arange(X.shape[0]))
            v1 = int(np.count_nonzero(total[view._order[:len(total)] == 1]))
            v1 = max(v1, 1)
            setattr(m, f"{attr}_v1", v1)
            lam = fit_lambdas(view, X, y, rows_by_class, v1, delta)
            setattr(m, f"{attr}_lambdas", lam)
            for k, c in enumerate(classes):
                counts_out[c] = _sparse_counts(X, rows_by_class[k])
        return m

    # ---- scoring -------------------------------------------------------------
    def _view_scores(self, view: View, X: sp.csr_matrix, counts: dict[str, object],
                     v1: int, lambdas: np.ndarray) -> np.ndarray:
        """(docs, classes) average log-probability per top-order token."""
        V = view.size
        top = view.top_order_idx()
        Xt = X[:, top].tocsr()
        ntok = np.asarray(Xt.sum(axis=1)).ravel().astype(np.float64)
        out = np.zeros((X.shape[0], len(self.classes)), dtype=np.float64)
        for k, c in enumerate(self.classes):
            P = view.order_probs(_dense(counts[c], V), v1, self.delta)
            logp = np.log(view.interpolated(P, lambdas, top))
            out[:, k] = Xt @ logp
        with np.errstate(invalid="ignore", divide="ignore"):
            out = np.where(ntok[:, None] > 0, out / np.maximum(ntok, 1)[:, None], 0.0)
        return out

    def score_matrices(self, Xc: sp.csr_matrix, Xw: sp.csr_matrix) -> dict[str, np.ndarray]:
        """Scores for documents already featurised with this model's views."""
        sc = self._view_scores(self.char_view, Xc, self.char_counts, self.char_v1, self.char_lambdas)
        sw = self._view_scores(self.word_view, Xw, self.word_counts, self.word_v1, self.word_lambdas)
        combined = 0.5 * (sc + sw)
        z = combined - combined.max(axis=1, keepdims=True)
        e = np.exp(z)
        proba = e / e.sum(axis=1, keepdims=True)
        return {"char": sc, "word": sw, "score": combined, "proba": proba}

    def score_texts(self, texts: list[str]) -> dict[str, np.ndarray]:
        Xc = self.char_view.matrix(texts)
        Xw = self.word_view.matrix(texts)
        return self.score_matrices(Xc, Xw)

    def rank_text(self, text: str) -> list[tuple[str, float, dict[str, float]]]:
        """[(class, probability, {char:…, word:…}), …] best first."""
        s = self.score_texts([text])
        rows = [(c, float(s["proba"][0, k]), {"char": float(s["char"][0, k]), "word": float(s["word"][0, k])})
                for k, c in enumerate(self.classes)]
        rows.sort(key=lambda r: (-r[1], r[0]))
        return rows

    # ---- persistence ---------------------------------------------------------
    def save(self, path: Path, extra: dict | None = None) -> None:
        """Write the model as gzipped JSON; `extra` keys (e.g. "meta") ride along."""
        def view_payload(view: View, counts: dict[str, object]) -> dict:
            per_class = {}
            for c, cnt in counts.items():
                cnt = _dense(cnt, view.size)
                nz = np.flatnonzero(cnt)
                per_class[c] = [nz.tolist(), cnt[nz].astype(int).tolist()]
            return {"n": view.n, "types": view.types, "counts": per_class}
        payload = {
            "classes": self.classes, "delta": self.delta, "class_docs": self.class_docs,
            "marks": self.marks,
            "char": view_payload(self.char_view, self.char_counts),
            "word": view_payload(self.word_view, self.word_counts),
            "char_v1": self.char_v1, "word_v1": self.word_v1,
            "char_lambdas": self.char_lambdas.tolist(), "word_lambdas": self.word_lambdas.tolist(),
        }
        payload.update(extra or {})
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(path, "wt", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False)

    @staticmethod
    def read_payload(path: Path) -> dict:
        with gzip.open(Path(path), "rt", encoding="utf-8") as fh:
            return json.load(fh)

    @classmethod
    def load(cls, path: Path) -> "NgramClassifier":
        return cls.from_payload(cls.read_payload(path))

    @classmethod
    def from_payload(cls, d: dict) -> "NgramClassifier":

        marks = d.get("marks")

        def view_from(name: str, sep: str, p: dict) -> tuple[View, dict[str, np.ndarray]]:
            v = View(name, p["n"], sep, marks)
            v.types = list(p["types"])
            v.vocab = {t: i for i, t in enumerate(v.types)}
            v._refresh_index()
            counts = {}
            for c, (idx, vals) in p["counts"].items():
                arr = np.zeros(len(v.types), dtype=np.float64)
                arr[np.asarray(idx, dtype=np.int64)] = np.asarray(vals, dtype=np.float64)
                counts[c] = sp.csr_matrix(arr)
            return v, counts

        cv, cc = view_from("char", "", d["char"])
        wv, wc = view_from("word", WORD_SEP, d["word"])
        return cls(classes=d["classes"], char_n=cv.n, word_n=wv.n, delta=d["delta"], marks=marks,
                   char_view=cv, word_view=wv, char_counts=cc, word_counts=wc,
                   char_v1=d["char_v1"], word_v1=d["word_v1"],
                   char_lambdas=np.asarray(d["char_lambdas"]), word_lambdas=np.asarray(d["word_lambdas"]),
                   class_docs=d.get("class_docs", {}))
