# Environment and QC script conventions

Detail moved out of the root `CLAUDE.md` on 2026-12-21 so that it is read only when a task needs it. The sections are as they stood there (links re-pointed to this folder).

## Environment

Python 3.13 (the repo `.venv`). CI is mixed: tests/xml-validation/audio-validation use 3.13; corpus-metrics/token-comparison/duplicate-sentences still pin 3.10 (worth standardizing). A `.venv` exists in the repo root — activate it before running anything: `source .venv/bin/activate`. Deps are pinned in [requirements.txt](../../requirements.txt).

Audio files (`*.wav`, `*.mp3`) are gitignored and pulled per-corpus via [run_audio_downloads.sh](../../run_audio_downloads.sh), which iterates `Corpora/*/download_audio_data.sh`. Audio downloads require `git-lfs`, `jq`, and the `hf` (huggingface) CLI.

## QC script conventions

Most validation/extraction scripts share a `search_by` positional with three modes:
- `by_language --language <Name> --corpora_path <path>`
- `by_corpus --corpus <Name> --corpora_path <path>`
- `by_path --path <file-or-dir>`

When in doubt, `by_path` against a single corpus's `XML/` directory is the safest target. Many scripts accept `--verbose` and `--log_dir <path>` so logs don't get scattered next to scripts or inside corpora.

The finding-based validators (`validate_xml`, `validate_text`, `validate_glosses`) print a compact per-rule **summary** with mnemonic names (e.g. `V060 W_count_matches_word_count: 1`) and write **one findings CSV** (path printed as `Details: …`); per-finding detail lives in the CSV, not the terminal. Every rule is catalogued in [QC/validation/RULES.md](../../QC/validation/RULES.md) — id, mnemonic, severity, what it checks — generated from the code by `QC/validation/rules_catalogue.py` and guarded by a test; regenerate it when you add a rule, never hand-edit. Flags: `--csv <path>` (`--soft-csv` is a deprecated alias); exit 1 on any HARD finding unless `--no-exit-on-hard`.

The full pipeline is documented in [QC/README.md](../../QC/README.md). The typical order is:
0. `QC/cleaning/apply_manual_edits.py` — re-apply recorded hand edits first, before any other cleaning (no-op if no `CodeAndDocs/manual_edits.xml`)
1. `QC/validation/validate_xml.py` (XSD conformance)
2. `QC/utilities/standardize.py --copy` (only if standard tier is missing)
3. `QC/validation/validate_text.py` (B9.4 consolidation of `validate_punct.py` + `non_ascii_counts.py`)
4. `QC/orthography/orthography_extract.py --kindOf standard --by_dialect true`
5. `QC/validation/validate_orthography.py` and `validate_vocabulary.py` against [QC/validation/reference/](../../QC/validation/reference/) (per-language reference orthographies and vocabularies)
6. `QC/validation/validate_glosses.py` only for corpora with `W`/`M` segmentation

`clean_xml.py` modify XML in place — diff before committing.

- **Reproducible hand edits.** `QC/utilities/capture_manual_edits.py` records hand edits to a corpus's XML (diffed against git) into `<corpus>/CodeAndDocs/manual_edits.xml`; `QC/cleaning/apply_manual_edits.py` re-applies them first in the cleaning pipeline, keeps no-op records with a salient warning (`--prune` removes them — an explicit maintenance action for when the upstream build has absorbed the fix), and writes a `manual_edits.md` changelog. Shared logic lives in `QC/cleaning/manual_edits_common.py`.
