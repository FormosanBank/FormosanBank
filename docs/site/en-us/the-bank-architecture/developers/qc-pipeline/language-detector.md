---
icon: language
---

# Language detector

> Guesses which Formosan language a corpus file is written in from its standard-tier text (`dialect_detector --task language`), or which language *and* dialect in one step (`--task fine`). A check that the data is what its `xml:lang` says it is — informational, never a CI gate.

## What it's for

A file whose `xml:lang` is wrong still validates: the schema only checks that the code is a real ISO 639-3 code. The language detector reads the text itself and says which of the bank's languages it looks like, so a mislabeled file, a file in the wrong language folder, or a source that silently mixes languages can be caught before publication. It is the companion of [dialect_detector](dialect-detector.md) (same package, same model, different question) and of [declared_vs_detected.py](declared-vs-detected.md), which does the same job for the dialect and source-orthography declarations.

Two ways of asking, chosen with `--task`:

| Task | Classes | Question it answers |
| --- | --- | --- |
| `language` | the 17 languages of `languages.csv`; `trv` is split into Seediq and Truku by `dialect="Truku"`; dialects are collapsed | Which language is this file? |
| `fine` | every `<Language>/<Dialect>` pair that has labelled files (43 as of 2026-12) | Which language and which dialect, in one step? |

`language` trains on every published file with a standard tier (13,967 in 2026-12), including corpora the dialect task excludes. `fine` trains only on files with a recognised `dialect` label that are not on the dialect task's exclusion list (today: NTU_Paiwan_ASR, whose `dialect` is the speaker's rather than the text's), so it is the stronger check for a corpus whose language has several dialects, and the only automatic dialect check for languages outside the seven the dialect task covers.

## How it works

The model is the one described on the [dialect_detector](dialect-detector.md) page: per class, a character n-gram and a word n-gram model (orders 1–2, add-δ smoothing with δ=0.01, orders interpolated with EM-fitted weights); a file is scored by its mean log-probability per token under every class, the two views averaged, and a softmax across classes gives probabilities. Because the language is unknown when the file is scored, words are tokenised with the union of the punctuation marks that are letters in any `Orthographies/Ortho113` table (`' - . : ^ _`). A file comes back `unknown` when the top probability is under the task's calibrated threshold or it has no standard tier.

Models (`language.json.gz`, `fine.json.gz`) live in `QC/utilities/dialect_models/`, gitignored, and are trained on first use (about a minute each on the full bank).

Held-out accuracy, stratified 5-fold cross-validation on 2026-12-13:

| Task | Documents | Classes | Top-1 | Macro-F1 | Share committed at ≥ 0.95 accuracy |
| --- | --: | --: | --: | --: | --: |
| `language` | 13,967 | 17 | 0.975 | 0.875 | 1.000 |
| `fine` | 985 | 43 | 0.933 | 0.942 | 0.930 |
| `fine`, read at language level | 985 | 17 | 0.997 | 0.993 | 1.000 |

Nearly every `language` error is a Wikipedia stub of a few words, or one of two expected affinities: Truku ↔ Seediq (one ISO code, closely related varieties) and Southern Amis → Sakizaya. The macro-F1 is pulled down by Truku: most Truku files are detected, but many short Seediq pages are called Truku too.

## Usage

Run from the FormosanBank repo root after `source .venv/bin/activate`, with the repo root on `PYTHONPATH`:

```bash
# Which language is each file in? (one block per file; trains the model on first use)
PYTHONPATH=. python -m QC.utilities.dialect_detector predict --task language \
  --path Corpora/<Corpus>/XML --top 1

# Language and dialect in one step
PYTHONPATH=. python -m QC.utilities.dialect_detector predict --task fine \
  --path Corpora/<Corpus>/XML --top 3

# Honest held-out accuracy
PYTHONPATH=. python -m QC.utilities.dialect_detector crossvalidate --task language
PYTHONPATH=. python -m QC.utilities.dialect_detector crossvalidate --task fine --out fine.json
```

The flags are those of [dialect_detector](dialect-detector.md); `--task` selects the question, `--path` a file or a directory (searched recursively), `--top` how many ranked classes to print per file.

## Output & side effects

Read-only on the corpus; `predict` writes the model file when it is missing. One block per file:

```
File: Corpora/Presidential_Apologies/XML/Saaroa/Saaroa.xml
Task: language  (xml:lang=sxr)
  existing dialect: Saaroa
  guess: Saaroa  (top1 p=0.714, threshold 0.066)
    Saaroa                   p=0.714  char=-1.935  word=-8.476
    Kanakanavu               p=0.031  char=-2.725  word=-13.966
    Paiwan                   p=0.023  char=-3.162  word=-14.113
```

`guess` is the detector's answer (`unknown` below the threshold; `(no standard tier)` replaces it for a file with nothing to score); `char` and `word` are the two views' mean log-probabilities. The `existing dialect` line is the file's own label, printed for comparison. For a whole corpus, tally declared language against guess:

```bash
PYTHONPATH=. python -m QC.utilities.dialect_detector predict --task language \
  --path Corpora/<Corpus>/XML --top 1 > language_check.log
grep -E "^Task:|guess:|no standard tier" language_check.log | paste - - \
  | sed -E 's/.*xml:lang=([a-z]+)\).*(guess: [A-Za-z]+|no standard tier).*/\1  \2/' | sort | uniq -c
```

On the 16 one-file-per-language apology texts this gives one line per language, each `guess` matching its code (`trv` splitting into one Seediq and one Truku file). A line where the guess does not match the code is a question for a human, not a defect to fix: the detector is statistical, and the known confusions above are benign.

## When to run it

On every corpus at port time (the `port-corpus-in` skill runs the `language` task right after [declared_vs_detected.py](declared-vs-detected.md) and quotes the tally in its summary), when a source's language is uncertain, or when a file lands in an unexpected language folder. Design notes and the full results table are in `QC/utilities/dialect_detector/README.md`.

## Related

- [Utility functions overview](README.md)
- [dialect_detector](dialect-detector.md)
- [declared_vs_detected.py](declared-vs-detected.md)
- [validate_dialect.py](validate-dialect.md)
