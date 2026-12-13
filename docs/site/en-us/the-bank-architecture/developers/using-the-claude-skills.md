---
icon: robot
---

# Using the Claude Skills

The QC and corpus-lifecycle work described in [Running an Audit](running-an-audit.md) and [Porting a Corpus In](porting-a-corpus.md) is also packaged as a set of **Claude Code skills** that live in the FormosanBank repo under [`.claude/skills/`](https://github.com/FormosanBank/FormosanBank/tree/main/.claude/skills). They are checked into version control, so anyone with [Claude Code](https://claude.com/claude-code) and a clone of the repo can use them — you don't need to be the original maintainer.

Each skill is a guided recipe: it gathers the inputs it needs, runs the QC scripts in the right order, and — crucially — **pauses for human judgment** at the points where a decision can't be automated (which orthography a corpus uses, whether a finding is a real bug, which files to port). The skills don't replace the underlying scripts documented in the [Utility functions](qc-pipeline/README.md) section; they orchestrate them.

## How to invoke a skill

From a Claude Code session opened in your FormosanBank clone, either:

- **Type the skill name as a slash command**, e.g. `/run-qc-pipeline`, or
- **Describe the task** — the skills are written to trigger on the matching intent (e.g. "QC this dev repo" or "port this corpus in").

{% hint style="info" %}
Several skills operate across **two repositories at once** — a sibling `Formosan-<Name>/` dev repo and FormosanBank. Start Claude Code in FormosanBank and grant access to the other directory (Claude Code's `--add-dir` / additional-directories setting) so the scripts and the data are both in scope.
{% endhint %}

The corpus-processing skills make **working-tree changes only**. They do not commit or push, so you review the diffs and open the pull requests yourself. The one exception is `setup-new-dev-repo`, which creates an initial local scaffold commit and asks before any push.

## The corpus lifecycle

The skills line up with the stages a corpus passes through, from creation to publication:

```
setup-new-dev-repo  →  (ingest source, develop XML)  →  run-qc-pipeline
        →  audit-dev-repo  →  port-corpus-in  →  (published in Corpora/ and on this site)
```

With two supporting skills used on demand: `sample-sentences-for-expert-review` (manual content review) and `refresh-audio-stats` (recompute audio durations).

## The skills

### `setup-new-dev-repo`

Bootstraps a fresh `Formosan-<Name>/` dev repo with the standard layout (`XML/`, `CodeAndDocs/`, `Private/`), a Python `.venv` installed from FormosanBank's `requirements.txt`, a `.gitignore` (audio is gitignored), a README scaffold that already carries the Rights, reproduction and Notes and Issues sections the port requires, a `CodeAndDocs/generate_xml.sh` skeleton with the five canonical steps written out (one entry point, staging build, provenance written at the end), a `tests/test_source_accounting.py` template to fill in before the parser (every source unit emitted or rejected with a reason), and a SessionStart venv-check safety hook. Surfaces decisions like whether to set up a git remote and whether to include audio scaffolding. Use it when starting a corpus that doesn't yet have its own repo.

### `run-qc-pipeline`

Runs the full QC sequence on a **dev repo**: [apply_manual_edits](qc-pipeline/manual-edits.md) (replays recorded hand edits first; no-op if none) → [clean_xml](qc-pipeline/clean-xml.md) → [orthography_detector](qc-pipeline/orthography-detector.md) (**pauses for your answer** about the source orthography) → [standardize](qc-pipeline/standardize.md) → [add_phonology](qc-pipeline/add-phonology.md) → the validators ([validate_xml](qc-pipeline/validate-xml.md), [validate_text](qc-pipeline/validate-text.md), [orthography_extract](qc-pipeline/orthography-extract.md) + [validate_orthography](qc-pipeline/validate-orthography.md)/[validate_vocabulary](qc-pipeline/validate-vocabulary.md), and [validate_glosses](qc-pipeline/validate-glosses.md) if the corpus is segmented). It writes timestamped logs and a README-style `qc-summary.md` with a heuristic "ready to port?" verdict. It reports findings; it does not fix them.

### `audit-dev-repo`

The guided version of [Running an Audit](running-an-audit.md). Reads a dev repo's preprocessing, maps each transformation onto FormosanBank's pipeline, runs the validators on its output, and diffs the `original` tier against the source for dropped characters/punctuation and extraction artifacts — **pausing for the maintainer's judgment on each concern** before writing the report. Use it when reviewing a new dev repo's preprocessing prior to QC and porting. Since October 2026 it starts by profiling the corpus (tiers, audio, source kind, new or re-port) and loads per-shape checklists — every corpus, dictionary, glossed, text with translation, audio, re-port — each item saying what to look for, how to check it, what counts as acceptable and the case in the bank it comes from.

### `port-corpus-in`

The guided version of [Porting a Corpus In](porting-a-corpus.md). Refuses a dev repo without the published build shape (one `generate_xml.sh`, self-contained, provenance written, a source-accounting test), moves a QC'd corpus into `Corpora/<Name>/` with the standard layout, enforces the `Private/` no-leak invariant (including a content-hash check after the copy), then runs the gate GitHub will run — the three validators compared against `main`, the static build-shape tests, the build itself with a clean-tree check, the corpus's own tests, and for a re-port the content-delta check with an audit page that traces every change to a decision — checks that the text is what the labels say ([declared_vs_detected.py](qc-pipeline/declared-vs-detected.md) for dialect and source orthography, the [language detector](qc-pipeline/language-detector.md) for `xml:lang`), and registers the corpus page on this site (its README is the page; one row in `docs/site/corpus_pages.csv`). It checks the age of the language's attestation dictionary and asks, rather than refreshing it. It **surfaces decisions rather than guessing** — corpus name, which XML to copy, README handling, the corpus page's slug and menu label, how to populate audio seconds — and never commits.

### `sample-sentences-for-expert-review`

Wraps [sample_sentences.py](qc-pipeline/sample-sentences.md) to pull N random `<S>` from a **published** corpus and format them as a print/email-ready report for a native speaker or linguist to spot-check — catching bad translations, unnatural phrasing, and wrong-content sentences that no automated validator can. It also drafts a cover note for the reviewer. Read-only.

### `refresh-audio-stats`

Wraps [refresh_audio_stats.py](qc-pipeline/audio-duration-stats.md) to recompute one corpus's audio durations by pulling its audio from Hugging Face, updating `statistics/audio_durations.csv`, and deleting the download. Use when a corpus's audio changed or `get_corpus_stats.py --report-stale-audio` flags it. It is **never** part of CI — one corpus at a time, on demand.

## What the skills are not

- **Not committers for corpus changes.** You commit those working-tree edits and open the PRs. `setup-new-dev-repo` only creates the new repository's initial scaffold commit.
- **Not fix-it tools.** `run-qc-pipeline` and `audit-dev-repo` *report*; you decide what to fix, and fixes happen in the dev repo's reproduction scripts so regeneration preserves them.
- **Not a substitute for understanding the scripts.** When a skill does something surprising, the per-script pages in the [Utility functions](qc-pipeline/README.md) section are the ground truth.

## Related

- [Utility functions overview](qc-pipeline/README.md)
- [Running an Audit](running-an-audit.md)
- [Porting a Corpus In](porting-a-corpus.md)
