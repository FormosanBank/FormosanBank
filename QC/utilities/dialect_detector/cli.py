from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from QC.utilities.dialect_detector import model as M
from QC.utilities.dialect_detector.data import extract_standard_text, xml_lang

_REPO = Path(__file__).resolve().parents[3]
DEFAULT_CORPORA = _REPO / "Corpora"
DEFAULT_ORTH = _REPO / "Orthographies" / "Ortho113"
DEFAULT_MODELS = _REPO / "QC" / "utilities" / "dialect_models"


def _discover(path: Path) -> list[Path]:
    path = Path(path)
    if path.is_file():
        return [path] if path.suffix.lower() == ".xml" else []
    return sorted(path.rglob("*.xml"))


def _cmd_train(a) -> int:
    tasks = M.TASKS if a.task == "all" else (a.task,)
    trained = M.train_all(a.corpora_path, a.orthographies, a.models_dir, tasks=tasks,
                          delta=a.delta, char_n=a.char_n, word_n=a.word_n)
    print(f"Trained: {', '.join(trained) or '(none)'} -> {a.models_dir}")
    return 0


def _cmd_predict(a) -> int:
    cache: dict[str, M.DialectModel | None] = {}
    for xml_path in _discover(a.path):
        try:
            root = ET.parse(xml_path).getroot()
        except ET.ParseError:
            continue
        if root.tag != "TEXT":
            continue
        lc = a.lang or xml_lang(root)
        if a.task == "dialect":
            name = M.language_name_for(lc)
            if name is None:
                print(f"{xml_path}: unsupported language {lc or '(missing)'}")
                continue
            key = f"dialect:{name}"
            if key not in cache:
                cache[key] = M.ensure_model("dialect", a.models_dir, a.corpora_path, a.orthographies,
                                            language_name=name, lang_code=lc, delta=a.delta)
            header = f"\nFile: {xml_path}\nLanguage: {lc} -> {name}"
        else:
            key = a.task
            if key not in cache:
                cache[key] = M.ensure_model(a.task, a.models_dir, a.corpora_path, a.orthographies, delta=a.delta)
            header = f"\nFile: {xml_path}\nTask: {a.task}" + (f"  (xml:lang={lc})" if lc else "")
        model = cache[key]
        if model is None:
            print(f"{xml_path}: no model could be trained for {key}")
            continue
        pred = M.predict_root(model, root)
        print(header)
        existing = (root.get("dialect") or "").strip()
        if existing:
            print(f"  existing dialect: {existing}")
        if pred.top is None:
            print("  (no standard tier)")
            continue
        label = "unknown" if pred.is_unknown else pred.top
        print(f"  guess: {label}  (top1 p={pred.probability:.3f}, threshold {model.threshold:.3f})")
        for d, p, comps in pred.ranked[: a.top]:
            comp = "  ".join(f"{k}={comps[k]:+.3f}" for k in model.components)
            print(f"    {d:<24} p={p:.3f}  {comp}")
    return 0


def _cmd_evaluate(a) -> int:
    from QC.utilities.dialect_detector.evaluate import evaluate_language
    langs = [a.language] if a.language else M.IN_SCOPE_LANGS
    print("(apparent accuracy; train = test — not held-out)")
    for lc in langs:
        model = M.build_model(lc, a.corpora_path, a.orthographies, a.delta, a.char_n, a.word_n)
        if model is None:
            print(f"  (skipping {lc}: unsupported language or no trainable data)")
            continue
        rep = evaluate_language(lc, model, a.corpora_path)
        print(f"\n{rep['language']} ({lc}): n={rep['n']} "
              f"top1={rep['top1']:.4f} top2={rep['top2']:.4f} "
              f"macro_f1={rep['metrics']['macro_f1']:.4f}")
    return 0


_HEADER = f"{'':<12}{'n':>6}{'top1':>9}{'macroF1':>9}{'thr':>8}{'cover':>9}{'acc|c':>9}"


def _fmt(name: str, s: dict) -> str:
    return (f"{name:<12}{s['n']:>6}{s['top1']:>9.3f}{s['metrics']['macro_f1']:>9.3f}"
            f"{s['threshold']:>8.3f}{s['coverage']:>9.3f}{s['accuracy_committed']:>9.3f}")


def _strip(result: dict) -> dict:
    return {k: v for k, v in result.items() if k != "records"}


def _cmd_crossvalidate(a) -> int:
    from QC.utilities.dialect_detector.evaluate import cross_validate, cross_validate_language
    results: dict = {}
    print(f"(honest held-out {a.k}-fold; precision floor {a.precision_floor}; "
          f"char_n={a.char_n} word_n={a.word_n} delta={a.delta})")
    if a.task in ("dialect", "all"):
        langs = [a.language] if a.language else M.IN_SCOPE_LANGS
        print(_HEADER)
        for lc in langs:
            cv = cross_validate(lc, a.corpora_path, a.orthographies, k=a.k, delta=a.delta,
                                char_n=a.char_n, word_n=a.word_n)
            if cv is None or not cv["rows"]:
                print(f"  (skipping {lc}: unsupported language or no trainable data)")
                continue
            results[lc] = _strip(cv)
            print(_fmt(cv["language"], cv))
    if a.task in ("language", "fine", "all"):
        from QC.utilities.dialect_detector.data import all_docs
        docs = all_docs(a.corpora_path)
        print(f"\n{len(docs)} documents with a standard tier")
        print(_HEADER)
        for task in (["language", "fine"] if a.task == "all" else [a.task]):
            cv = cross_validate_language(docs, task, a.orthographies, k=a.k, delta=a.delta,
                                         char_n=a.char_n, word_n=a.word_n)
            results[task] = _strip(cv)
            if "as_language" in cv:
                results[task]["as_language"] = _strip(cv["as_language"])
            print(_fmt(f"{task} ({len(cv['classes'])})", cv))
            if "as_language" in cv:
                print(_fmt("  ->language", cv["as_language"]))
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\nwrote {a.out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Guess the dialect (given the language), the language, or the language/dialect "
                    "pair of FormosanBank XML from its standard tier.")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("train", "predict", "evaluate", "crossvalidate"):
        sp = sub.add_parser(name)
        sp.add_argument("--corpora_path", type=Path, default=DEFAULT_CORPORA)
        sp.add_argument("--orthographies", type=Path, default=DEFAULT_ORTH)
        sp.add_argument("--models_dir", type=Path, default=DEFAULT_MODELS)
        sp.add_argument("--delta", type=float, default=M.DEFAULT_DELTA,
                        help="add-delta smoothing constant")
        sp.add_argument("--char_n", type=int, default=M.DEFAULT_CHAR_N)
        sp.add_argument("--word_n", type=int, default=M.DEFAULT_WORD_N)
        if name == "train":
            sp.add_argument("--task", choices=M.TASKS + ("all",), default="dialect")
        if name == "predict":
            sp.add_argument("--task", choices=M.TASKS, default="dialect")
            sp.add_argument("--path", type=Path, required=True)
            sp.add_argument("--lang", type=str, default=None, help="override xml:lang (dialect task)")
            sp.add_argument("--top", type=int, default=6, help="ranked rows to print")
        if name == "evaluate":
            sp.add_argument("--language", type=str, default=None)
        if name == "crossvalidate":
            sp.add_argument("--task", choices=M.TASKS + ("all",), default="dialect")
            sp.add_argument("--language", type=str, default=None, help="one ISO code (dialect task)")
            sp.add_argument("--k", type=int, default=5)
            sp.add_argument("--precision_floor", type=float, default=0.95)
            sp.add_argument("--out", type=Path, default=None, help="write per-document results as JSON")
    a = p.parse_args(argv)
    return {
        "train": _cmd_train,
        "predict": _cmd_predict,
        "evaluate": _cmd_evaluate,
        "crossvalidate": _cmd_crossvalidate,
    }[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
