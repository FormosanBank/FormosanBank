# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

FormosanBank is a corpus collection for the 16 Formosan (indigenous Taiwanese) languages, plus the Python QC tooling that validates, cleans, and reports on it. The project is modeled after TalkBank. Code is small and procedural; the heart of the repo is the XML data under [Corpora/](Corpora/) and the conventions that make it consistent.

## Development workflow: corpus dev happens elsewhere

**New corpora are not developed in this repo.** Initial processing of a new corpus happens in a corpus-specific repo (most are siblings at `~/Documents/Projects/Formosan/Formosan-<CorpusName>/`). Only after a corpus passes QC and is approved for publication is it ported into `Corpora/` here.

Reasons:
1. Prevents users from depending on data that hasn't passed QC.
2. Original source data may include private content that can't be shared publicly.
3. Working-state organization during processing is messier than the published layout under `Corpora/<Name>/{XML,CodeAndDocs}/`.

If a task involves *creating* or *substantially reworking* a corpus rather than maintaining the published version, the work likely belongs in the corpus-specific dev repo, not here.

To audit a dev repo's preprocessing before porting, use the `audit-dev-repo` skill (briefing: [.claude/skills/audit-dev-repo/briefing.md](.claude/skills/audit-dev-repo/briefing.md)).

## Related repos

- **The documentation site** (formerly the separate `FormosanBankGitbook` repo, merged in 2026-10) — public-facing docs for end-users and contributors, published at https://formosanbank.github.io/FormosanBank/ by [.github/workflows/pages.yaml](.github/workflows/pages.yaml). Hand-written pages are in [docs/site/](docs/site/) (`en-us/` canonical; `zh-TW/` and `pwn/` partial translations); each **corpus page is that corpus's `README.md`** (registered in [docs/site/corpus_pages.csv](docs/site/corpus_pages.csv), layout in [docs/tools/readme_layout.py](docs/tools/readme_layout.py)); the POLICIES / audio-permissions pages, all statistics tables, the language pages and growth figures are **generated at build time** by [docs/tools/build_site.py](docs/tools/build_site.py) — never commit a generated page or table. Build locally: `python docs/tools/build_site.py` (output in `site/`, gitignored).
- **`../Formosan-<CorpusName>/`** — per-corpus development repos. See "Development workflow" above.
- **`../FormosanPrivateSources/`** — reference grammars, grammar sketches and texts-with-grammar for Formosan languages (the 16-book 語法概論 series, the 19 language chapters of the 2024 Brill handbook, plus theses and monographs), filed as `<Language>/<Dialect>/`. **A good place to look up grammatical information about a Formosan language** (case markers, voice affixes, pronouns, abbreviation lists, orthography). Its `README.md` says what each file is and which dialect it describes — check the dialect before applying a book. Private, copyrighted material: a plain folder, not a git repo, so it is absent from worktrees; never copy its files into this repo.

## Environment

Python 3.13 (the repo `.venv`). CI is mixed: tests/xml-validation/audio-validation use 3.13; corpus-metrics/token-comparison/duplicate-sentences still pin 3.10 (worth standardizing). A `.venv` exists in the repo root — activate it before running anything: `source .venv/bin/activate`. Deps are pinned in [requirements.txt](requirements.txt).

Audio files (`*.wav`, `*.mp3`) are gitignored and pulled per-corpus via [run_audio_downloads.sh](run_audio_downloads.sh), which iterates `Corpora/*/download_audio_data.sh`. Audio downloads require `git-lfs`, `jq`, and the `hf` (huggingface) CLI.

## Corpus layout and XML schema

Each corpus *should* contain (this is the standard, not always followed in older corpora):
- `README.md` — description of the corpus, where the source data came from, and how to run the scripts under `CodeAndDocs/`
- `download_audio_data.sh` — only if the corpus has audio
- `XML/` — the canonical, published data, often further split by language (e.g. [Corpora/Wikipedias/XML/Amis/](Corpora/Wikipedias/XML/Amis/)) or sub-corpus (e.g. [Corpora/ePark/XML/](Corpora/ePark/XML/))
- `CodeAndDocs/` — the scripts required to **reproduce** the contents of `XML/` from the original source data. This is reproducibility infrastructure, not just ingestion notes.

The XML schema is defined by [QC/validation/xml_template.xsd](QC/validation/xml_template.xsd) (migrated from DTD in Phase 4.5; [QC/validation/xml_template.dtd](QC/validation/xml_template.dtd) is retained on disk as a fallback only). The structure is:

```
TEXT
└── S                    ← sentence tier; usually at least "original" and "standard" FORMs
    ├── FORM*            ← kindOf="original"|"standard"|"alternate"
    ├── PHON*
    ├── TRANSL*
    ├── AUDIO?
    └── W*               ← word tier (only when corpus is word-segmented)
        ├── FORM*, PHON*, TRANSL*, AUDIO?
        └── M*           ← morpheme tier
            └── FORM*, PHON*, TRANSL*, AUDIO?
```

The diagram shows the nesting only. **The attributes of each element are listed in [QC/validation/ATTRIBUTES.md](QC/validation/ATTRIBUTES.md)**, which is generated from the XSD and guarded by a test; look there, not here, for what an element may carry.

**Dictionaries and word lists (POL-065).** A file whose S elements are dictionary entries (headwords and derived forms with definitions), not example sentences, carries `dictionary="yes"` on TEXT; each S names its root in `original_root` (source spelling), `standard_root` (standard orthography, derived) and `root_id` (the id of the root's own S; a root with no definition still gets an S, an entry with no root of its own that is the root of other entries is its own root, an entry with no root that is the root of nothing has no root attributes, several roots are comma-separated). Affixes get no entry, unless the source names one as the root of other entries. A source's example sentences and its word list go in separate files.

Per the XSD (via `xs:choice maxOccurs="unbounded"`), sibling order of FORM/PHON/TRANSL/AUDIO/W within S — and FORM/PHON/TRANSL/AUDIO/M within W — is **not enforced**. The diagram shows a typical order, not a required one. (Prior to 2026-06-01 the XSD forced W to the end of S and M to the end of W; this was relaxed because AUDIO needs to be positionable anywhere within S and W, and XSD 1.0 can't express "AUDIO flexible, W/M trailing" without UPA violations. W/M-at-end is now a soft documentation convention.)

The `kindOf="original"` vs `kindOf="standard"` distinction is **critical** and not just cosmetic:
- **`original`**: the text as it appeared in the **actual original source** (the printed book, the web page, etc.) — *not* necessarily identical to a raw scrape/OCR pass. The goal is fidelity to the real source text, so OCR and scraping errors **should** be corrected (by hand-edit or script) to match what the source actually prints; punctuation may also be normalized. The one thing that must be preserved is the source's **spelling** (its orthographic letter choices). So: fixing `u`→`ʉ` because the OCR misread a barred vowel, or restoring a dropped final period, keeps the tier *more* faithful and is expected; silently changing spelling, or dropping a real letter/punctuation the source has, is the error to catch.
- **`standard`**: the same content transliterated into FormosanBank's single common standard orthography. This exists because Formosan language orthographies are not highly standardized in the wild — different sources spell the same word different ways. The `standard` tier is the project's attempt to put everything in a single comparable form.

QC scripts that compare across corpora or compute orthographic statistics generally want `--kindOf standard`. Anything claiming to represent the source faithfully should use `--kindOf original`.

Two conventions that most QC code assumes:
1. **Two sentence-tier `FORM` elements** (original and standard). If a corpus only has one, create the standard tier with `python QC/utilities/standardize.py --copy --corpora_path <path>` *before* running punctuation/orthography checks. `--copy` does not normalize spelling — it just duplicates the original so QC scripts have a consistent tier to inspect; actual transliteration requires a TSV mapping.
2. **`--kindOf standard`** is the default for orthography extraction; token counting (see "Corpus metrics" below) uses the standard sentence-level `FORM` with original fallback.

`xml:lang` uses ISO 639-3 codes (validated against [QC/validation/iso-639-3.txt](QC/validation/iso-639-3.txt)). The canonical code→language map is [languages.csv](languages.csv) at repo root (single source of truth per POL-039; loaded by `QC/corpus_counts.load_language_codes`, which every other consumer imports). Dialect labels come from the `dialect` attribute; the canonical list is in [dialects.csv](dialects.csv).

Dialect synonyms, the villages tied to each dialect, and how each corpus got its dialect label live in [docs/site/dialect_sources.yaml](docs/site/dialect_sources.yaml) (the Standardization > Dialects page is built from it). When a corpus is ported or relabelled, add or update its record there and run `python docs/tools/dialect_page.py --check`.

**`trv` means Seediq-or-Truku, never just Truku.** ISO 639-3 has a single code `trv` for the whole Seediq family, so every Seediq *and* Truku text is tagged `xml:lang="trv"`; language identity comes from the `dialect` attribute: `trv` + `dialect="Truku"` → Truku, anything else (including no dialect) → Seediq. Never read `trv` as "Truku" from the code alone — e.g. [Corpora/Wikipedias/XML/Seediq/](Corpora/Wikipedias/XML/Seediq/) is `xml:lang="trv"` and is the *Seediq* Wikipedia (there is no Truku Wikipedia). This resolution also selects which reference materials apply (`QC/validation/reference/Truku/` vs `Seediq/`, conversion-table columns, attestation dictionaries).

## QC script conventions

Most validation/extraction scripts share a `search_by` positional with three modes:
- `by_language --language <Name> --corpora_path <path>`
- `by_corpus --corpus <Name> --corpora_path <path>`
- `by_path --path <file-or-dir>`

When in doubt, `by_path` against a single corpus's `XML/` directory is the safest target. Many scripts accept `--verbose` and `--log_dir <path>` so logs don't get scattered next to scripts or inside corpora.

The finding-based validators (`validate_xml`, `validate_text`, `validate_glosses`) print a compact per-rule **summary** with mnemonic names (e.g. `V060 W_count_matches_word_count: 1`) and write **one findings CSV** (path printed as `Details: …`); per-finding detail lives in the CSV, not the terminal. Every rule is catalogued in [QC/validation/RULES.md](QC/validation/RULES.md) — id, mnemonic, severity, what it checks — generated from the code by `QC/validation/rules_catalogue.py` and guarded by a test; regenerate it when you add a rule, never hand-edit. Flags: `--csv <path>` (`--soft-csv` is a deprecated alias); exit 1 on any HARD finding unless `--no-exit-on-hard`.

The full pipeline is documented in [QC/README.md](QC/README.md). The typical order is:
0. `QC/cleaning/apply_manual_edits.py` — re-apply recorded hand edits first, before any other cleaning (no-op if no `CodeAndDocs/manual_edits.xml`)
1. `QC/validation/validate_xml.py` (XSD conformance)
2. `QC/utilities/standardize.py --copy` (only if standard tier is missing)
3. `QC/validation/validate_text.py` (B9.4 consolidation of `validate_punct.py` + `non_ascii_counts.py`)
4. `QC/orthography/orthography_extract.py --kindOf standard --by_dialect true`
5. `QC/validation/validate_orthography.py` and `validate_vocabulary.py` against [QC/validation/reference/](QC/validation/reference/) (per-language reference orthographies and vocabularies)
6. `QC/validation/validate_glosses.py` only for corpora with `W`/`M` segmentation

`clean_xml.py` modify XML in place — diff before committing.

- **Reproducible hand edits.** `QC/utilities/capture_manual_edits.py` records hand edits to a corpus's XML (diffed against git) into `<corpus>/CodeAndDocs/manual_edits.xml`; `QC/cleaning/apply_manual_edits.py` re-applies them first in the cleaning pipeline, keeps no-op records with a salient warning (`--prune` removes them — an explicit maintenance action for when the upstream build has absorbed the fix), and writes a `manual_edits.md` changelog. Shared logic lives in `QC/cleaning/manual_edits_common.py`.

## Running tests

While developing, run only the test files for what you changed: its own tests, any test that names it (search `tests/` for the file name), and, for a script cited in `.claude/skills/`, `tests/skills/test_skill_citations.py`, which runs every cited script with `--help`. Run the whole suite again during development only when there is a specific concern. Report which test files ran; never describe a targeted run as "the tests pass". The one full run before a merge is the pull request's CI run. If the CI rejects based on the full run, do a full run locally after any attempted fix.

## Corpus metrics and token deltas (CI-coupled)

[QC/corpus_counts.py](QC/corpus_counts.py) is the single source of truth for counting rules (used by `get_corpus_stats.py`, `corpus_metrics.py`, and `count_tokens.py`): tokens come from sentence-level `FORM` only (standard tier, original fallback) and are whitespace chunks containing at least one letter or digit; language identity comes from `xml:lang` + `dialect` (`trv` + dialect `Truku` → Truku, otherwise Seediq). These scripts feed two GitHub Actions:

- **[.github/workflows/corpus-metrics.yaml](.github/workflows/corpus-metrics.yaml)** runs on push to `main`: `QC/utilities/get_corpus_stats.py --all` regenerates `statistics/*_corpora_stats.csv` (the per-corpus CSVs the documentation site reads at build time), then [QC/corpus_metrics.py](QC/corpus_metrics.py) `--stats-dir statistics` aggregates them and, via `--history-extend`, adds one row to [statistics/corpus_size_history.csv](statistics/corpus_size_history.csv) for **each XML-changing commit since the last cached row** (so multi-commit pushes don't leave gaps in the growth graph; it falls back to a single HEAD append when there's no gap or the cached tip isn't an ancestor of HEAD). It also extends [statistics/language_history.csv](statistics/language_history.csv) (per corpus, language and dialect, one row set per XML-changing commit; written by [QC/language_history.py](QC/language_history.py), source of the site's growth figures) and statistics/dictionary_history.csv (dictionary headwords and unique spellings per language and dialect, one row set per XML-changing commit that has a dictionary file; written by [QC/dictionary_history.py](QC/dictionary_history.py), source of the site's dictionary figures). The workflow auto-commits the CSVs, the history CSVs, and the growth PNGs — **do not hand-edit any of them**; the site then rebuilds (pages.yaml runs on Corpus Metrics completion). Audio *seconds* live in [statistics/audio_durations.csv](statistics/audio_durations.csv) — the source of truth, keyed by `(corpus, language, dialect)`, holding the seconds plus the audio-counts they were computed against. CI's `get_corpus_stats.py` only **reads** it to fill the seconds columns and emits a `STALE AUDIO` warning when a corpus's current XML audio-count no longer matches `count_at_compute` (run `get_corpus_stats.py --report-stale-audio` for the full worklist). The seconds are refreshed only on demand by [QC/utilities/refresh_audio_stats.py](QC/utilities/refresh_audio_stats.py) (pulls one corpus's HF audio, recomputes, deletes it) or [QC/utilities/update_audio_stats.py](QC/utilities/update_audio_stats.py) (audio already local). CI never writes `audio_durations.csv`.
- **[.github/workflows/token-comparison.yaml](.github/workflows/token-comparison.yaml)** runs on PRs and pushes, comparing [QC/count_tokens.py](QC/count_tokens.py) output (computed from XML, since checkouts may have stale CSVs) against the PR base or previous push.

`QC/corpus_metrics.py --history-extend` is the incremental path (resume from the cached CSV, sample only commits since its last row, seeded by a one-time snapshot of the corpus at that commit). `QC/corpus_metrics.py --history-rebuild` (XML mode, no `--stats-dir`) instead restates the entire history CSV from git blobs under the current rules — a full first-parent walk that takes a long time. History rows written before 2026-06 used different counting rules (first FORM, all whitespace chunks); the discontinuity is accepted.

## Never pin FormosanBank (binding)

Maintainer, 2026-11-29: *"The builds should ALWAYS use the most recent FormosanBank checkout. The should NEVER EVER EVER EVER EVER EVER run on an old version. Why on Earth is still still coming up? We only record what was used to build. That's it. Nothing else. We do not pin. Ever ever ever ever ever. Write that anywhere and everywhere you can so it never happens again."*

- Every build (dev repo or `Corpora/<name>/CodeAndDocs/generate_xml.sh`) uses the **current** FormosanBank checkout: `FORMOSANBANK_PATH`/`FORMOSANBANK_ROOT`, default the sibling checkout, `git pull`ed first.
- It only **records** the commit it used, in `CodeAndDocs/provenance.json` (POL-052). It never pins, checks or enforces a commit: no `pinned_commit`, no "HEAD must equal …", no "refusing to build" on a commit, a dirty checkout or a dependency that changed during the run.
- A pin or gate found in any script is **deleted**, never "re-pinned" to a newer commit. Never put a pin into a brief, a plan, an audit remediation or a template.

## Never find-replace XML or scrapes (binding)

Maintainer, 2026-12-21: *"We should NEVER EVER EVER do find-replace. Not here. Not elsewhere. Never. Nothing changes unless it changes through reproducible code."* And, the same day: *"no XML or scrapes are ever changed through find-replace. All edits must always be done through reproducible code. Where possible, it should use the tsv registers or shared tools."*

- **No XML file and no scrape is ever changed by find-replace.** That covers the published XML under `Corpora/`, the XML and the scraped or OCR'd text in a dev repo, and every other file a build reads as its source text. Find-replace means any edit that is not the output of committed code: an editor's search-and-replace, `sed` / `perl -pi`, a one-off or throwaway script, a direct edit of the file, or copying differences in from a tool run on a temporary copy.
- **Every change is made by changing what the committed code reads, then running that code**: the corpus's own build (`CodeAndDocs/generate_xml.sh`) or the shared pipeline tool, on the real files. Commit what that run writes. "I checked it equals what the tool would produce" is not a substitute.
- **Where possible, the change is a row in a TSV table the build already reads, or a run of a shared tool**: the corpus's correction table (e.g. `Corpora/NTUFormosanCorpus/CodeAndDocs/gloss_fixes.tsv`, `Corpora/ePark/CodeAndDocs/corrections.tsv`), the conversion tables in `Glossing/ConversionTables/` and `Orthographies/ConversionTables/`, the tools under `QC/`. Write new corpus-specific build code only when no table or shared tool can make the change.
- **If the build or tool cannot make the change, stop and say so**, and propose the fix to the build or tool (a shared tool needs the maintainer's approval, see below). Do not work around the gap with a script.
- `capture_manual_edits.py` (see "Reproducible hand edits" above) preserves an edit a human has already made by hand. It is not a way to make an edit, and it does not turn a find-replace into reproducible code.

## Changes that need the maintainer's approval

Binding for every Claude session and every agent it launches (maintainer ruling, 2026-10-16: "CHANGING A SHARED TOOL
WITHOUT ASKING ME ABOUT IT SHOULD NEVER HAPPEN!").

- **Shared files change only with the maintainer's approval, asked for first.** Shared = `QC/`, `Orthographies/`,
  `POLICIES.md`, `.github/`, `.claude/`, `.githooks/`, `tests/` outside `tests/corpora/`, the root CSVs, and the root
  project files (`CLAUDE.md`, `README.md`, `requirements*.txt`, …). Corpus folders (`Corpora/<name>/`), `tests/corpora/`,
  the pending lists, `claudeplans/` and `docs/` are not shared.
- **Agent instructions contain only the maintainer's rulings, quoted.** Anything else goes under "proposals: do not
  implement". Before launching an agent, check every instruction line against `claudeplans/sweep-qa-decision-log.md`.
- **Every agent prompt says:** edit only `Corpora/<this corpus>/` (plus what a quoted ruling names); any deviation from the
  instructions: stop and report it, don't implement it.
- **After an agent finishes, before reporting:** list every file it changed outside its corpus folder and put each one to
  the maintainer as a question.
- **Never cite a ruling the maintainer did not make** (in code comments, commit messages, docs or reports).
- **Enforced at commit time:** `.githooks/commit-msg` refuses a commit that touches a shared file unless the message
  carries `Shared-change-approved: <the maintainer's words, with the date>`. `.claude/hooks/install-git-guard.py`
  (SessionStart) installs it into the repo's hooks folder every session.

## Conventions worth preserving

- Per-corpus logs land in `logs/` subdirs that are gitignored; prefer `--log_dir`/`--output_dir` flags to keep output out of the tree entirely.
- `Orthographies/` holds reference orthography PDFs and tables (e.g. [Orthographies/Ortho113.pdf](Orthographies/Ortho113.pdf), [Orthographies/ConversionTables/](Orthographies/ConversionTables/)). `QC/validation/reference/<Language>/` is what the validators actually consume — keep them in sync if you add a language.
- When **porting** a corpus from its dev repo into `Corpora/`, move everything necessary for reproducing the XMLs to the `<CorpusName>/CodeAndDocs` folder and explain in the `README.md` how to reproduce. Include `download_audio_data.sh` only if the corpus has audio. (Reminder: don't develop new corpora directly here — see "Development workflow" above.)
