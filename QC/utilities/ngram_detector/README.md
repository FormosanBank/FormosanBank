# n-gram detector

An **informational** classifier that answers one of three questions about a
FormosanBank XML file from its **standard** tier, never writing anything back:

| task | classes | what it is for |
|---|---|---|
| `dialect` | the dialects of one known language (same seven languages as the [dialect detector](../dialect_detector/README.md)) | a second opinion next to the dialect detector |
| `language` | the 17 languages of `languages.csv` with `trv` split into Seediq and Truku by `dialect="Truku"`, dialects collapsed | which language is this file? |
| `fine` | every `<Language>/<Dialect>` pair that has labelled files | language and dialect in one step |

It is a cleaned-up descendant of the classifier Zakir Makhani wrote on the
`corpora-analysis` branch (`QC/orthography/dialect_detector.py`). What was kept:
one model per class built from character n-grams and word n-grams of orders
1..n with add-one smoothing, orders combined by interpolation, a document scored
by its average log-probability per token in each view, the two views averaged,
and a softmax across classes. What changed, and why:

- **Held-out evaluation.** The original scored the same files its reference
  models were built from. `crossvalidate` now uses the dialect detector's own
  stratified round-robin folds (`QC.utilities.dialect_detector.evaluate._fold_assignment`),
  so a file is never in the profile it is scored against, and so the two
  classifiers are compared on identical documents and splits.
- **Interpolation weights.** The original's "deleted interpolation" set each
  order's weight to the geometric mean of its probability at ten positions.
  The weights are now fitted by EM on documents held out from the counting
  documents (one in five per class, deterministic), pooled across classes,
  separately for the character and the word view: standard Jelinek-Mercer
  deleted interpolation.
- **Conditional probabilities.** The context count `count(h)` is read from the
  (n-1)-gram table instead of being recomputed by scanning every n-gram, and
  the smoothing denominator uses the token vocabulary size (so the smoothed
  distribution sums to one) instead of the number of distinct n-gram types.
- **Tokenisation is language-agnostic**, because the language detector does
  not know the language: words are casefolded runs of word characters plus the
  punctuation marks that are letters somewhere in Ortho113 (`' ^ : _ -`), and
  the character view keeps a single space between words so n-grams see word
  boundaries.
- **Vectorised.** Documents become a sparse document-by-type count matrix once;
  a fold over all 13,800 documents then takes seconds instead of hours.
- Removed: the dead code paths, the 4-tuple/3-tuple return mismatch, and the
  hard-coded list of four reference corpora. Training documents are exactly the
  dialect detector's (its `training_exclusions.tsv` applies; nothing under
  `CodeAndDocs/`).

> Run from the repo root with the project venv: `PYTHONPATH=. .venv/bin/python`.

## Commands

```bash
# Held-out comparison with the dialect detector, same documents and folds
PYTHONPATH=. python -m QC.utilities.ngram_detector crossvalidate --task dialect [--language ami] [--out results.json]

# Language detector, dialects collapsed ("language"), every language/dialect pair ("fine"), or both
PYTHONPATH=. python -m QC.utilities.ngram_detector crossvalidate --task both [--out results.json]

# Train and persist models (QC/utilities/ngram_models/*.json.gz), then predict
PYTHONPATH=. python -m QC.utilities.ngram_detector train --task all
PYTHONPATH=. python -m QC.utilities.ngram_detector predict --task language --path Corpora/<Corpus>/XML/<file-or-dir>
```

Flags shared by every command: `--char_n` (default 2), `--word_n` (default 2),
`--delta` (add-delta smoothing, default 1.0), `--corpora_path`, `--models_dir`.

`crossvalidate` prints, per model: `n`, `top1` (held-out forced-choice
accuracy), `macroF1`, and `thr` / `cover` / `acc|c`: the `unknown` threshold
calibrated by the dialect detector's own rule (maximise the share of documents
the model commits to while keeping accuracy on those at or above 0.95), the
share committed, and the accuracy on them. `--out` writes every per-document
prediction so disagreements can be read.

## Files

| File | Responsibility |
|---|---|
| `tokenize.py` | Word and character tokenisation. |
| `model.py` | `View` (vocabulary, sparse matrix, order/context/suffix index), `NgramClassifier` (`fit`, `score_matrices`, `rank_text`, `save`, `load`), EM for the mixture weights. |
| `data.py` | Documents for the three tasks (`Doc`, `all_docs`, `dialect_docs`). |
| `evaluate.py` | Folds, `summarise`, `cross_validate_dialect` (both classifiers), `cross_validate_language`. |
| `cli.py`, `__main__.py` | `train` / `predict` / `crossvalidate`. |
