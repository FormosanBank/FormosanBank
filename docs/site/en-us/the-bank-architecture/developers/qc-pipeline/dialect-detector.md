---
icon: wand-magic-sparkles
---

# dialect_detector

> A machine-learning tool that guesses a corpus file's dialect (given its language), its language, or its language/dialect pair from the standard-tier text — a maintainer aid, never a CI gate, and not part of the core audit/port loop.

## What it's for

Several Formosan languages have multiple dialects (Amis, Atayal, Bunun, Paiwan, Puyuma, Rukai, and `trv` = Truku + Seediq). `dialect_detector` learns what each dialect's spelling and word usage look like and predicts the dialect of new (or mislabeled) files from the **standard** tier (`--task dialect`, the default). The same model class also answers "which language is this file?" with dialects collapsed (`--task language`, 17 classes) and "which language and dialect?" over every labelled pair (`--task fine`); those two tasks are documented on the [Language detector](language-detector.md) page. It is **read-only** — it never mutates XML — and is not part of the standard validator sequence.

## How it works

It is a Python **package** (`QC/utilities/dialect_detector/`) run via `python -m`. A file is a labeled training document when its `xml:lang` matches, its `dialect` attribute is a recognized candidate (not blank/`unknown`), and it has non-empty standard-tier text. Files under a corpus's `CodeAndDocs/` are never training documents. Files matching a pattern in `QC/utilities/dialect_detector/training_exclusions.tsv` (today: all of NTU_Paiwan_ASR, whose `dialect` is the speaker's rather than the text's) are excluded from the `dialect` and `fine` tasks but kept for the `language` task.

Each class gets a character n-gram model and a word n-gram model (orders 1–2, add-δ smoothing with δ=0.01), the orders combined by interpolation with weights fitted by EM on held-out training documents. A file is scored by its average log-probability per token under each class in each view; the views are averaged and a softmax across classes gives probabilities; the model returns **`unknown`** when the top probability is below the task's threshold or the file has no standard tier. Words are tokenised with the punctuation marks that are letters in the language's `Orthographies/Ortho113` table (the apostrophe, Amis `^` and `:`, Bunun and Thao `-`, Thao `.`); the language tasks, which do not know the language, use the union. `train` calibrates each model's threshold from a held-out cross-validation so it commits as much as possible while keeping accuracy-on-committed ≥ 0.95.

**Model storage.** Models are gzipped JSON under `QC/utilities/dialect_models/` (gitignored): `<Language>.json.gz` per language for the dialect task (`trv` is `Seediq.json.gz`, the table that carries both Truku and Seediq columns), plus `language.json.gz` and `fine.json.gz`. **They are trained on demand**: `predict` (and `declared_vs_detected.py`) build a missing model before using it, which takes a minute or two.

## Usage

Run from the FormosanBank repo root after `source .venv/bin/activate`. The package needs the repo root on `PYTHONPATH`:

```bash
# Predict the dialect of one file or a directory of files (trains the model on first use)
PYTHONPATH=. python -m QC.utilities.dialect_detector predict \
  --path Corpora/<Corpus>/XML/<file>.xml

# Predict the language, or the language/dialect pair
PYTHONPATH=. python -m QC.utilities.dialect_detector predict --task language --path <file>
PYTHONPATH=. python -m QC.utilities.dialect_detector predict --task fine --path <file>

# (Re)train models -> QC/utilities/dialect_models/   (default: the seven dialect models)
PYTHONPATH=. python -m QC.utilities.dialect_detector train [--task all]

# Honest held-out accuracy (stratified k-fold, refits per fold)
PYTHONPATH=. python -m QC.utilities.dialect_detector crossvalidate --task dialect --language ami
PYTHONPATH=. python -m QC.utilities.dialect_detector crossvalidate --task all --out results.json

# Apparent (train = test) accuracy — optimistic; prefer crossvalidate
PYTHONPATH=. python -m QC.utilities.dialect_detector evaluate --language ami
```

Subcommands: **`train`**, **`predict`**, **`crossvalidate`**, **`evaluate`**.

| Flag | Subcommands | Default | Notes |
| --- | --- | --- | --- |
| `--task` | `train`, `predict`, `crossvalidate` | `dialect` | `dialect`, `language`, `fine`; `train`/`crossvalidate` also accept `all`. |
| `--corpora_path` | all | `Corpora/` | Source of labeled XML. |
| `--orthographies` | all | `Orthographies/Ortho113` | Letter tables, read for the punctuation marks that count as letters. |
| `--models_dir` | all | `QC/utilities/dialect_models` | Where models are written/read. |
| `--delta` | all | `0.01` | Add-δ smoothing constant. |
| `--char_n`, `--word_n` | all | `2`, `2` | Maximum n-gram orders. |
| `--path` | `predict` | (required) | File or directory of XML to label. |
| `--lang` | `predict` | from `xml:lang` | Override the language code (dialect task). |
| `--top` | `predict` | `6` | Ranked rows to print. |
| `--language` | `evaluate`, `crossvalidate` | all in-scope | Restrict to one language code (dialect task). |
| `--k` | `crossvalidate` | `5` | Cross-validation folds. |
| `--precision_floor` | `crossvalidate` | `0.95` | Accuracy-on-committed floor used for threshold calibration. |
| `--out` | `crossvalidate` | — | Write every per-document prediction as JSON. |

Use `crossvalidate` for honest numbers; `evaluate` is train-on-test and optimistic.

## Output & side effects

`evaluate` and `crossvalidate` are read-only and print to stdout. **`train` writes** models under `QC/utilities/dialect_models/`, and so does `predict` when a model is missing; re-run `train` when new labeled XMLs land so the models grow with the bank. No command ever modifies corpus XML.

## When to run it

Outside the core pipeline, on demand — to sanity-check or propose `dialect` labels for multi-dialect languages, or after adding labeled data (`train`). The port skill runs it through [declared_vs_detected.py](declared-vs-detected.md) on every corpus before publication. It complements, but does not replace, the dialect-attribute checks in [validate_dialect.py](validate-dialect.md). Full design and interpretation notes, with the current held-out numbers, live in `QC/utilities/dialect_detector/README.md`.

## Related

- [Utility functions overview](README.md)
- [Language detector](language-detector.md)
- [declared_vs_detected.py](declared-vs-detected.md)
- [validate_dialect.py](validate-dialect.md)
- [orthography_detector.py](orthography-detector.md)
- [orthography_extract.py](orthography-extract.md)
