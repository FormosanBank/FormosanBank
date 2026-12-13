"""Model objects for the three tasks, their training, persistence and prediction.

The classifier itself is ``ngram.NgramClassifier``. This module wraps it with
what the rest of the bank needs: a per-task model file, the ``unknown``
threshold calibrated on held-out folds, the language-code resolution, and
``ensure_model``, which trains a model on the spot when none is on disk
(maintainer, 2026-12-13: "have the utility automatically retrain if there is no
local model").
"""
from __future__ import annotations

import json
import warnings
from dataclasses import dataclass, field
from pathlib import Path

from QC.validation._dialect_inventory import ISO_TO_LANGUAGE
from QC.utilities.dialect_detector import candidates as C
from QC.utilities.dialect_detector.data import all_docs, extract_standard_text, iter_labeled_documents
from QC.utilities.dialect_detector.ngram import NgramClassifier
from QC.utilities.dialect_detector.tokenize import all_letter_marks, letter_marks

COMPONENTS = ["char", "word"]
DEFAULT_UNKNOWN_THRESHOLD = 0.50
DEFAULT_DELTA = 0.01          # maintainer 2026-12-13 ("OK, let's do that, then.")
DEFAULT_CHAR_N = 2
DEFAULT_WORD_N = 2
TASKS = ("dialect", "language", "fine")

IN_SCOPE_LANGS = ["ami", "tay", "bnn", "pwn", "pyu", "dru", "trv"]


def language_name_for(lang_code: str) -> str | None:
    if lang_code == "trv":
        return "Seediq"   # the TSV that carries Truku + Seediq dialect columns
    return ISO_TO_LANGUAGE.get(lang_code)


def model_path(models_dir: Path, task: str, language_name: str | None = None) -> Path:
    """Where a model lives: ``<Language>.json.gz`` for the dialect task,
    ``language.json.gz`` / ``fine.json.gz`` for the language tasks."""
    if task == "dialect":
        if not language_name:
            raise ValueError("the dialect task needs a language name")
        return Path(models_dir) / f"{language_name}.json.gz"
    if task in TASKS:
        return Path(models_dir) / f"{task}.json.gz"
    raise ValueError(f"unknown task {task!r}")


@dataclass
class DialectModel:
    """One trained model: the classes it ranks and the classifier behind them."""
    task: str                          # "dialect" | "language" | "fine"
    classes: list[str]
    classifier: NgramClassifier
    lang_code: str | None = None       # dialect task only
    language_name: str | None = None   # dialect task only
    threshold: float = DEFAULT_UNKNOWN_THRESHOLD
    components: list[str] = field(default_factory=lambda: list(COMPONENTS))

    @property
    def dialects(self) -> list[str]:   # name kept for callers of the previous detector
        return self.classes

    def score_text(self, text: str) -> list[tuple[str, float, dict[str, float]]]:
        """Return [(class, probability, {component: score}), ...] best-first."""
        return self.classifier.rank_text(text)


def _fit(task, classes_docs, delta, marks, char_n, word_n, lang_code=None, name=None) -> DialectModel | None:
    labels = [l for l, _ in classes_docs]
    if len(set(labels)) < 2:
        return None
    clf = NgramClassifier.fit([t for _, t in classes_docs], labels, char_n, word_n, delta, marks=marks)
    return DialectModel(task=task, classes=clf.classes, classifier=clf,
                        lang_code=lang_code, language_name=name)


def fit_model_from_docs(lang_code: str, name: str, docs: list, orthographies_path: Path | None = None,
                        delta: float = DEFAULT_DELTA, char_n: int = DEFAULT_CHAR_N,
                        word_n: int = DEFAULT_WORD_N) -> DialectModel | None:
    """Fit a dialect model from an explicit list of LabeledDoc (the cross-validation
    path). Word tokenisation uses the marks that are letters in this language's
    Ortho113 table; None if fewer than two dialects have data."""
    marks = letter_marks(Path(orthographies_path) / f"{name}.tsv") if orthographies_path else None
    return _fit("dialect", [(d.dialect, d.text) for d in docs], delta, marks, char_n, word_n, lang_code, name)


def build_model(lang_code: str, corpora_path: Path, orthographies_path: Path,
                delta: float = DEFAULT_DELTA, char_n: int = DEFAULT_CHAR_N,
                word_n: int = DEFAULT_WORD_N) -> DialectModel | None:
    """Dialect model for one language from every labelled training document."""
    name = language_name_for(lang_code)
    if name is None or len(C.candidate_dialects(lang_code)) < 2:
        return None
    kept, dropped = iter_labeled_documents(corpora_path, lang_code)
    if dropped:
        warnings.warn(
            f"{lang_code}: {len(dropped)} document(s) skipped with dialect labels "
            f"that map to no candidate: {sorted({d.dialect for d in dropped})}",
            RuntimeWarning, stacklevel=2,
        )
    return fit_model_from_docs(lang_code, name, kept, orthographies_path, delta, char_n, word_n)


def language_task_docs(docs, task: str) -> list[tuple[str, str, object]]:
    """(label, text, doc) for the language tasks. ``language`` uses every
    document; ``fine`` only those with a dialect label that is not excluded from
    dialect training."""
    if task == "language":
        return [(d.language, d.text, d) for d in docs]
    if task == "fine":
        return [(d.fine_label, d.text, d) for d in docs if d.fine_label is not None]
    raise ValueError(task)


def build_language_model(task: str, corpora_path: Path, orthographies_path: Path,
                         delta: float = DEFAULT_DELTA, char_n: int = DEFAULT_CHAR_N,
                         word_n: int = DEFAULT_WORD_N, docs=None) -> DialectModel | None:
    """``language`` (17 classes, dialects collapsed) or ``fine`` (language/dialect
    pairs). The language is unknown at prediction time, so word tokenisation
    uses the union of every orthography's marks."""
    if docs is None:
        docs = all_docs(corpora_path)
    rows = language_task_docs(docs, task)
    marks = all_letter_marks(orthographies_path)
    return _fit(task, [(l, t) for l, t, _ in rows], delta, marks, char_n, word_n)


def save_model(model: DialectModel, path: Path) -> None:
    model.classifier.save(Path(path), extra={"meta": {
        "task": model.task, "lang_code": model.lang_code, "language_name": model.language_name,
        "threshold": model.threshold, "components": model.components,
    }})


def load_model(path: Path) -> DialectModel:
    payload = NgramClassifier.read_payload(path)
    clf = NgramClassifier.from_payload(payload)
    meta = payload.get("meta", {})
    return DialectModel(task=meta.get("task", "dialect"), classes=clf.classes, classifier=clf,
                        lang_code=meta.get("lang_code"), language_name=meta.get("language_name"),
                        threshold=meta.get("threshold", DEFAULT_UNKNOWN_THRESHOLD),
                        components=meta.get("components", list(COMPONENTS)))


def _calibrated(model: DialectModel, records, precision_floor: float) -> DialectModel:
    from QC.utilities.dialect_detector.evaluate import calibrate_threshold
    if records:
        model.threshold = calibrate_threshold(records, precision_floor)
    return model


def train_all(corpora_path, orthographies_path, models_dir, tasks=("dialect",),
              delta=DEFAULT_DELTA, char_n=DEFAULT_CHAR_N, word_n=DEFAULT_WORD_N,
              calibrate=True, precision_floor=0.95, k=5) -> list[str]:
    """Build and persist models. When `calibrate`, each model's `unknown`
    threshold comes from a held-out cross-validation so the model commits as
    much as it can while keeping accuracy-on-committed >= precision_floor."""
    from QC.utilities.dialect_detector.evaluate import cross_validate, cross_validate_language
    trained: list[str] = []
    if "dialect" in tasks:
        for lc in IN_SCOPE_LANGS:
            model = build_model(lc, corpora_path, orthographies_path, delta, char_n, word_n)
            if model is None:
                continue
            if calibrate:
                cv = cross_validate(lc, corpora_path, orthographies_path, k=k, delta=delta,
                                    char_n=char_n, word_n=word_n)
                if cv:
                    _calibrated(model, cv["records"], precision_floor)
            save_model(model, model_path(models_dir, "dialect", model.language_name))
            trained.append(lc)
    lang_tasks = [t for t in tasks if t in ("language", "fine")]
    if lang_tasks:
        docs = all_docs(corpora_path)
        for task in lang_tasks:
            model = build_language_model(task, corpora_path, orthographies_path, delta, char_n, word_n, docs=docs)
            if model is None:
                continue
            if calibrate:
                cv = cross_validate_language(docs, task, orthographies_path, k=k, delta=delta,
                                             char_n=char_n, word_n=word_n)
                _calibrated(model, cv["records"], precision_floor)
            save_model(model, model_path(models_dir, task))
            trained.append(task)
    return trained


def ensure_model(task: str, models_dir: Path, corpora_path: Path, orthographies_path: Path,
                 language_name: str | None = None, lang_code: str | None = None,
                 delta: float = DEFAULT_DELTA, quiet: bool = False) -> DialectModel | None:
    """Load the model for `task` (and language, for the dialect task); when the
    file is missing, train it now, save it, and return it. None when there is
    nothing to train (out-of-scope language, fewer than two classes)."""
    path = model_path(models_dir, task, language_name)
    if path.exists():
        try:
            return load_model(path)
        except (OSError, json.JSONDecodeError, KeyError, EOFError) as exc:
            if not quiet:
                print(f"could not load {path} ({exc}); retraining")
    if not quiet:
        print(f"no model at {path}; training it now (this takes a minute or two)")
    if task == "dialect":
        model = build_model(lang_code, corpora_path, orthographies_path, delta)
        if model is None:
            return None
        from QC.utilities.dialect_detector.evaluate import cross_validate
        cv = cross_validate(lang_code, corpora_path, orthographies_path, delta=delta)
        if cv:
            _calibrated(model, cv["records"], 0.95)
        save_model(model, path)
        return model
    train_all(corpora_path, orthographies_path, models_dir, tasks=(task,), delta=delta)
    return load_model(path) if path.exists() else None


@dataclass(frozen=True)
class Prediction:
    top: str | None
    probability: float
    ranked: list[tuple[str, float, dict[str, float]]]
    is_unknown: bool


def predict_root(model: DialectModel, root) -> Prediction:
    text = extract_standard_text(root)
    if not text:
        return Prediction(None, 0.0, [], True)
    ranked = model.score_text(text)
    top, prob, _ = ranked[0]
    return Prediction(top, prob, ranked, prob < model.threshold)
