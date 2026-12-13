# Dialect detector

An **informational** utility that guesses, from a FormosanBank XML file's
**standard** tier, one of three things. It never mutates XML and never gates CI.

| task | classes | question |
|---|---|---|
| `dialect` (default) | the dialects of the file's known language: Amis, Atayal, Bunun, Paiwan, Puyuma, Rukai and `trv` (= Truku + Seediq's three dialects) | which dialect is this? |
| `language` | the 17 languages of `languages.csv`, `trv` split into Seediq and Truku by `dialect="Truku"`, dialects collapsed | which language is this? |
| `fine` | every `<Language>/<Dialect>` pair with labelled files (43 as of 2026-12) | language and dialect in one step |

Single-dialect languages are `unsupported` for the `dialect` task. Pazeh and
Babuza-Favorlang remain out of scope until each has standard-tier files labelled
in at least two dialects (maintainer, 2026-10-18: "I see no reason not to include
Pazeh (Pazeh, Kaxabu) and Babuza-Favorlang (Babuza, Favorlang)").

> Run everything from the repo root with the project venv. The examples use
> `python`; in this repo that is `PYTHONPATH=. .venv/bin/python`.

## Quick start

```bash
PYTHONPATH=. python -m QC.utilities.dialect_detector predict --path Corpora/<Corpus>/XML/<file-or-dir>
PYTHONPATH=. python -m QC.utilities.dialect_detector predict --task language --path Corpora/<Corpus>/XML/<file>
```

Example output:

```
File: Corpora/ePark/XML/.../Amis/Hengchun_Amis.xml
Language: ami -> Amis
  existing dialect: Hengchun
  guess: Hengchun  (top1 p=0.271, threshold 0.305)
    Hengchun                 p=0.271  char=-1.972  word=-6.912
    Coastal                  p=0.241  char=-2.017  word=-7.103
    ...
```

- **`guess`** is the top class, or **`unknown`** when its probability is below
  the task's calibrated threshold (or the file has no standard tier).
- `char` and `word` are the average log-probability per token of the file under
  that class's character and word n-gram models; `p` is the softmax over
  classes of their mean. Because the score is a per-token average the
  probabilities are compressed (a confident call reads as 0.3 to 0.6, not
  0.99); the threshold is calibrated on that scale.
- `--path` accepts a file or a directory (scored recursively); `--lang <iso>`
  overrides `xml:lang` for the `dialect` task.

**Models are trained on demand.** `predict` (and `QC/validation/declared_vs_detected.py`)
load `QC/utilities/dialect_models/<Language>.json.gz`, `language.json.gz` or
`fine.json.gz`; when the file is missing they train it first (a minute or two
per model) and save it. The folder is gitignored. To refresh after new labelled
data lands:

```bash
PYTHONPATH=. python -m QC.utilities.dialect_detector train              # the seven dialect models
PYTHONPATH=. python -m QC.utilities.dialect_detector train --task all   # plus language and fine (~2 min, 58 MB)
```

`train` also **calibrates each model's `unknown` threshold** from a held-out
cross-validation (maximise coverage while keeping accuracy on committed files at
or above 0.95).

## Training documents

A labelled training document has the matching `xml:lang`, a `dialect` that maps
to a candidate (exact or via the aliases in `hints.py`; not blank or `unknown`),
and a non-empty standard tier. Never training documents:

- anything under a corpus's `CodeAndDocs/` (snapshots there are copies of
  published files and would count twice);
- for the **dialect** and **fine** tasks, files matching
  [`training_exclusions.tsv`](training_exclusions.tsv), each row with its reason.
  Today that is all of NTU_Paiwan_ASR, whose `dialect` names the speaker rather
  than the text (maintainer, 2026-12-13: "we should exclude NTU ASR for dialect
  classification if we aren't already (it can and should be used for language
  classification, where we lump across dialects)"). The **language** task
  therefore keeps those files.

## Checking how well it works

```bash
PYTHONPATH=. python -m QC.utilities.dialect_detector crossvalidate [--task dialect|language|fine|all] [--language ami] [--out results.json]
PYTHONPATH=. python -m QC.utilities.dialect_detector evaluate [--language ami]      # apparent (train = test); optimistic
```

`crossvalidate` is honest held-out evaluation: stratified per-class round-robin
5-fold over documents, refitting on each fold's training split. It prints `n`,
`top1` (forced-choice accuracy), `macroF1`, and `thr` / `cover` / `acc|c`: the
calibrated threshold, the share of documents committed at it, and the accuracy
on those. `--out` writes every per-document prediction.

Held-out results on 2026-12-13 (`delta=0.01`, char and word orders 1-2):

| task | documents | classes | top-1 | macro-F1 | coverage at ≥0.95 |
|---|--:|--:|--:|--:|--:|
| dialect, Amis | 87 | 5 | 0.782 | 0.808 | 0.356 |
| dialect, Atayal | 109 | 6 | 1.000 | 1.000 | 1.000 |
| dialect, Bunun | 68 | 5 | 1.000 | 1.000 | 1.000 |
| dialect, Paiwan | 158 | 4 | 0.709 | 0.680 | 0.228 |
| dialect, Puyuma | 44 | 4 | 1.000 | 1.000 | 1.000 |
| dialect, Rukai | 89 | 6 | 1.000 | 1.000 | 1.000 |
| dialect, Seediq/Truku | 81 | 4 | 0.938 | 0.910 | 0.988 |
| language | 13,967 | 17 | 0.975 | 0.875 | 1.000 |
| fine | 985 | 43 | 0.933 | 0.942 | 0.930 |
| fine, read at language level | 985 | 17 | 0.997 | 0.993 | 1.000 |

Amis's four common-orthography dialects and Paiwan's four dialects share a
writing system and can only be told apart lexically, so short or genre-neutral
text legitimately comes back `unknown`. In the `language` task nearly every
error is a Wikipedia stub of a few words, or the two expected affinities:
Truku ↔ Seediq (one ISO code) and Southern Amis → Sakizaya.

## How it works

One model per task (per language for `dialect`). Each class gets a character
n-gram model and a word n-gram model (orders 1..2, add-δ smoothing with
δ=0.01), the orders combined by Jelinek-Mercer interpolation with weights
fitted by EM on documents held out from the counting documents. A file is
scored by its average log-probability per token under each class in each view;
the two views are averaged; a softmax across classes gives the probabilities;
below the calibrated threshold the model abstains (`unknown`).

Words are casefolded runs of word characters plus the punctuation marks that
are letters in the orthography table of the language being classified
(`Orthographies/Ortho113/<Language>.tsv`: `'` almost everywhere, `^ :` in Amis,
`:` in Saisiyat, `_` in Atayal and Rukai, `-` in Bunun and Thao, `.` in Thao);
marks that can also end a sentence count only inside a word. The `language`
and `fine` tasks, which do not know the language, use the union of all tables.
The character view keeps one space between words so n-grams see word edges.

Everything is vectorised over a sparse document-by-type count matrix: a fold
over all 13,967 documents takes under 30 s.

The design descends from a classifier Zakir Makhani wrote in 2026 on the
unmerged `corpora-analysis` branch; the rebuild (2026-12-13) replaced the
previous orthography-plus-combiner detector after a same-fold comparison on the
694 labelled files: mean held-out top-1 over the seven languages 0.918 vs
0.891, macro-F1 0.914 vs 0.858, with the new model ahead on Amis, Puyuma, Rukai
and Seediq, behind on Paiwan, and tied on Atayal and Bunun.

## Files

| File | Responsibility |
|---|---|
| `tokenize.py` | Word and character tokenisation; the per-language punctuation marks. |
| `ngram.py` | `View` (vocabulary, sparse matrix, order/context/suffix index), `NgramClassifier` (`fit`, `score_matrices`, `rank_text`, `save`, `load`), EM for the mixture weights. |
| `candidates.py`, `hints.py` | Candidate dialect set + label/alias reconciliation. |
| `data.py` | Corpus walking, standard-tier extraction, `iter_labeled_documents` (dialect task), `all_docs` / `Doc` (language tasks). |
| `training_exclusions.tsv` | Labelled files never used for dialect training, each with its reason. |
| `model.py` | `DialectModel`, `build_model` / `fit_model_from_docs` / `build_language_model`, `save_model` / `load_model` / `ensure_model`, `predict_root`, `train_all`. |
| `evaluate.py` | `cross_validate`, `cross_validate_language`, `calibrate_threshold`, `metrics_from_confusion`, `summarise`. |
| `cli.py`, `__main__.py` | `train` / `predict` / `evaluate` / `crossvalidate`. |
