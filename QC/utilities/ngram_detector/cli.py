from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

from QC.utilities.dialect_detector.data import extract_standard_text, xml_lang
from QC.utilities.dialect_detector.model import IN_SCOPE_LANGS, language_name_for
from QC.utilities.ngram_detector.model import NgramClassifier

_REPO = Path(__file__).resolve().parents[3]
DEFAULT_CORPORA = _REPO / "Corpora"
DEFAULT_ORTH = _REPO / "Orthographies" / "Ortho113"
DEFAULT_MODELS = _REPO / "QC" / "utilities" / "ngram_models"

TASKS = ("dialect", "language", "fine")


def _model_path(models_dir: Path, task: str, language_name: str | None = None) -> Path:
    if task == "dialect":
        return Path(models_dir) / f"dialect_{language_name}.json.gz"
    return Path(models_dir) / f"{task}.json.gz"


def _fmt_summary(name: str, s: dict) -> str:
    m = s["metrics"]
    return (f"{name:<10}{s['n']:>6}{s['top1']:>9.3f}{m['macro_f1']:>9.3f}"
            f"{s['threshold']:>8.3f}{s['coverage']:>9.3f}{s['accuracy_committed']:>9.3f}")


_HEADER = f"{'':<10}{'n':>6}{'top1':>9}{'macroF1':>9}{'thr':>8}{'cover':>9}{'acc|c':>9}"


def _cmd_crossvalidate(a) -> int:
    from QC.utilities.ngram_detector.evaluate import (
        cross_validate_dialect, cross_validate_language, load_all,
    )
    results = {}
    if a.task == "dialect":
        langs = [a.language] if a.language else IN_SCOPE_LANGS
        print(f"(held-out {a.k}-fold on the existing detector's documents and folds; "
              f"char_n={a.char_n} word_n={a.word_n} delta={a.delta})")
        for lc in langs:
            r = cross_validate_dialect(lc, a.corpora_path, a.orthographies, k=a.k, char_n=a.char_n,
                                       word_n=a.word_n, delta=a.delta, with_existing=not a.no_existing)
            if r is None:
                print(f"  (skipping {lc})")
                continue
            results[lc] = r
            print(f"\n{r['language']} ({lc}) n={r['n']} classes={len(r['classes'])}  [{r['seconds']}s]")
            print(_HEADER)
            print(_fmt_summary("ngram", r["ngram"]))
            if "existing" in r:
                print(_fmt_summary("existing", r["existing"]))
    else:
        docs = load_all(a.corpora_path)
        print(f"{len(docs)} documents with a standard tier; char_n={a.char_n} word_n={a.word_n} delta={a.delta}")
        from QC.utilities.ngram_detector.evaluate import _featurise
        feats = _featurise([d.text for d in docs], a.char_n, a.word_n)
        modes = ["language", "fine"] if a.task == "both" else [a.task]
        for mode in modes:
            r = cross_validate_language(docs, mode, k=a.k, char_n=a.char_n, word_n=a.word_n,
                                        delta=a.delta, featurised=feats)
            results[mode] = r
            print(f"\nmode={mode} n={r['n']} classes={len(r['classes'])}  [{r['seconds']}s]")
            print(_HEADER)
            print(_fmt_summary(mode, r["summary"]))
            if "summary_as_language" in r:
                print(_fmt_summary("->language", r["summary_as_language"]))
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\nwrote {a.out}")
    return 0


def _cmd_train(a) -> int:
    from QC.utilities.ngram_detector.data import dialect_docs
    from QC.utilities.ngram_detector.evaluate import load_all
    written = []
    if a.task in ("dialect", "all"):
        for lc in IN_SCOPE_LANGS:
            kept, _ = dialect_docs(a.corpora_path, lc)
            if len({d.dialect for d in kept}) < 2:
                continue
            m = NgramClassifier.fit([d.text for d in kept], [d.dialect for d in kept],
                                    a.char_n, a.word_n, a.delta)
            p = _model_path(a.models_dir, "dialect", language_name_for(lc))
            m.save(p)
            written.append(p)
    if a.task in ("language", "fine", "all"):
        docs = load_all(a.corpora_path)
        for task in (["language", "fine"] if a.task == "all" else [a.task]):
            if task == "language":
                use, labels = docs, [d.language for d in docs]
            else:
                use = [d for d in docs if d.fine_label is not None]
                labels = [d.fine_label for d in use]
            m = NgramClassifier.fit([d.text for d in use], labels, a.char_n, a.word_n, a.delta)
            p = _model_path(a.models_dir, task)
            m.save(p)
            written.append(p)
    for p in written:
        print(f"wrote {p} ({p.stat().st_size / 1e6:.1f} MB)")
    return 0


def _discover(path: Path) -> list[Path]:
    path = Path(path)
    if path.is_file():
        return [path] if path.suffix.lower() == ".xml" else []
    return sorted(path.rglob("*.xml"))


def _cmd_predict(a) -> int:
    cache: dict[str, NgramClassifier | None] = {}
    for xml_path in _discover(a.path):
        try:
            root = ET.parse(xml_path).getroot()
        except ET.ParseError:
            continue
        if root.tag != "TEXT":
            continue
        text = extract_standard_text(root)
        print(f"\nFile: {xml_path}")
        if not text:
            print("  (no standard tier)")
            continue
        if a.task == "dialect":
            lc = a.lang or xml_lang(root)
            name = language_name_for(lc)
            if name is None:
                print(f"  unsupported language {lc or '(missing)'}")
                continue
            key = f"dialect_{name}"
        else:
            key = a.task
        if key not in cache:
            mp = _model_path(a.models_dir, a.task, key.removeprefix("dialect_"))
            cache[key] = NgramClassifier.load(mp) if mp.exists() else None
            if cache[key] is None:
                print(f"  no trained model at {mp} (run `train --task {a.task}`)")
        model = cache[key]
        if model is None:
            continue
        existing = (root.get("dialect") or "").strip()
        if existing:
            print(f"  existing dialect: {existing}")
        ranked = model.rank_text(text)
        print(f"  guess: {ranked[0][0]}  (p={ranked[0][1]:.3f})")
        for c, p, comps in ranked[: a.top]:
            print(f"    {c:<24} p={p:.3f}  char={comps['char']:+.3f}  word={comps['word']:+.3f}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Interpolated n-gram classifier: dialect within a language, language, or language/dialect.")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("train", "predict", "crossvalidate"):
        sp = sub.add_parser(name)
        sp.add_argument("--corpora_path", type=Path, default=DEFAULT_CORPORA)
        sp.add_argument("--orthographies", type=Path, default=DEFAULT_ORTH)
        sp.add_argument("--models_dir", type=Path, default=DEFAULT_MODELS)
        sp.add_argument("--char_n", type=int, default=2)
        sp.add_argument("--word_n", type=int, default=2)
        sp.add_argument("--delta", type=float, default=1.0)
        if name == "train":
            sp.add_argument("--task", choices=TASKS + ("all",), default="all")
        if name == "predict":
            sp.add_argument("--task", choices=TASKS, required=True)
            sp.add_argument("--path", type=Path, required=True)
            sp.add_argument("--lang", type=str, default=None)
            sp.add_argument("--top", type=int, default=5)
        if name == "crossvalidate":
            sp.add_argument("--task", choices=TASKS + ("both",), default="dialect",
                            help="dialect | language | fine | both (= language and fine)")
            sp.add_argument("--language", type=str, default=None, help="one ISO code (dialect task)")
            sp.add_argument("--k", type=int, default=5)
            sp.add_argument("--no_existing", action="store_true",
                            help="dialect task: skip the existing detector")
            sp.add_argument("--out", type=Path, default=None, help="write full results as JSON")
    a = p.parse_args(argv)
    return {"train": _cmd_train, "predict": _cmd_predict, "crossvalidate": _cmd_crossvalidate}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
