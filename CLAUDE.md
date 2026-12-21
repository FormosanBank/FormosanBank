# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

FormosanBank is a corpus collection for the 16 Formosan (indigenous Taiwanese) languages, plus the Python QC tooling that validates, cleans, and reports on it. The project is modeled after TalkBank. Code is small and procedural; the heart of the repo is the XML data under [Corpora/](Corpora/) and the conventions that make it consistent.

## Development workflow: corpus dev happens elsewhere

**New corpora are not developed in the FormosanBank repo.** A new corpus is processed in its own repo (a sibling, `../Formosan-<CorpusName>/`) and ported into `Corpora/` only after it passes QC and is approved: unreviewed data must not be depended on, sources may hold private content, and working files are messier than the published layout. Creating a new corpus belongs in its dev repo. To audit one before porting, use the `audit-dev-repo` skill. Substantial reworking of a corpus may involve returning to the dev repo or may not; this would be discussed and decided on.

## Related repos

- **Documentation site:** hand-written pages in `docs/site/`; each corpus page is that corpus's `README.md`; policy pages, statistics tables, language pages and figures are **generated at build time** by `docs/tools/build_site.py`. Never hand-edit a generated page or table; use the generation code.
- **`../FormosanPrivateSources/`:** reference grammars per `<Language>/<Dialect>/`, the place to look up a language's grammar. Check the dialect in its `README.md` before applying a book. Private and copyrighted: never copy its files here; it is absent from worktrees.

## Environment

Python 3.13 in the repo `.venv` (`source .venv/bin/activate`); deps in `requirements.txt`. Audio is gitignored and pulled per corpus by `run_audio_downloads.sh`.

## Corpus layout and XML schema

Each corpus has `README.md`, `XML/` (the published data) and `CodeAndDocs/` (everything needed to **reproduce** `XML/` from the source), plus `download_audio_data.sh` if it has audio.

```
TEXT > S (sentence: FORM original + standard, PHON, TRANSL, AUDIO) > W (word) > M (morpheme)
```

The schema is `QC/validation/xml_template.xsd`; attributes are listed in `QC/validation/ATTRIBUTES.md`.

**`kindOf="original"` vs `kindOf="standard"` is critical:**
- **`original`**: the text as the **actual source** prints it, not a raw scrape. OCR and scraping errors **should** be corrected; punctuation may be normalized. The source's **spelling** must be preserved.
- **`standard`**: the same content in FormosanBank's common orthography. It is produced by the tools, never edited by hand.

QC that compares corpora uses `--kindOf standard`; anything about fidelity to the source uses `original`. If a corpus has only one sentence FORM, run `QC/utilities/standardize.py --copy` before other checks.

**`trv` means Seediq-or-Truku, never just Truku.** Language identity is `xml:lang` + `dialect`: `trv` + `dialect="Truku"` is Truku, anything else is Seediq. Codes are in `languages.csv`, dialects in `dialects.csv`.

## QC script conventions

Most QC scripts take `by_language`, `by_corpus` or `by_path`; `by_path` on one corpus's `XML/` is the safest. The validators print a per-rule summary and write one findings CSV; every rule is in `QC/validation/RULES.md` (generated: never hand-edit). The pipeline order is in `QC/README.md`. `clean_xml.py` changes XML in place: diff before committing.

## Running tests

While developing, run only the test files for what you changed: its own tests, any test that names it (search `tests/` for the file name), and, for a script cited in `.claude/skills/`, `tests/skills/test_skill_citations.py`, which runs every cited script with `--help`. Run the whole suite again during development only when there is a specific concern. Report which test files ran; never describe a targeted run as "the tests pass". The one full run before a merge is the pull request's CI run. If the CI rejects based on the full run, do a full run locally after any attempted fix.

## Corpus metrics and token deltas (CI-coupled)

**Never hand-edit anything under `statistics/`, the growth figures, or `statistics/audio_durations.csv`.** CI writes them on push to `main` (`.github/workflows/corpus-metrics.yaml`); the counting rules live in `QC/corpus_counts.py`. Details: `docs/claude/corpus-metrics.md`.

## Never pin FormosanBank (binding)

Maintainer, 2026-11-29: *"The builds should ALWAYS use the most recent FormosanBank checkout. The should NEVER EVER EVER EVER EVER EVER run on an old version. Why on Earth is still still coming up? We only record what was used to build. That's it. Nothing else. We do not pin. Ever ever ever ever ever. Write that anywhere and everywhere you can so it never happens again."*

- Every build (dev repo or `Corpora/<name>/CodeAndDocs/generate_xml.sh`) uses the **current** FormosanBank checkout: `FORMOSANBANK_PATH`/`FORMOSANBANK_ROOT`, default the sibling checkout, `git pull`ed first.
- It only **records** the commit it used, in `CodeAndDocs/provenance.json` (POL-052). It never pins, checks or enforces a commit: no `pinned_commit`, no "HEAD must equal …", no "refusing to build" on a commit, a dirty checkout or a dependency that changed during the run.
- A pin or gate found in any script is **deleted**, never "re-pinned" to a newer commit. Never put a pin into a brief, a plan, an audit remediation or a template.

## Never find-replace XML or scrapes (binding)

Maintainer, 2026-12-21: *"All edits must always be done through reproducible code. Where possible, it should use the tsv registers or shared tools."*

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

- When **porting** a corpus from its dev repo into `Corpora/`, move everything necessary for reproducing the XMLs to the `<CorpusName>/CodeAndDocs` folder and explain in the `README.md` how to reproduce. Include `download_audio_data.sh` only if the corpus has audio. The only exception is anything in a folder named `Private` and any subfolders. (Reminder: don't develop new corpora directly here — see "Development workflow" above.)

## Read these when the task touches them

- Dictionary files, element order in the XSD, dialect labels and their sources, the documentation site's parts, logs and the Orthographies folder: `docs/claude/xml-and-layout.md`
- QC script flags, the pipeline order, recording hand edits, CI Python versions, audio tools: `docs/claude/qc-conventions.md`
- Statistics CSVs, history files, growth figures, audio durations, the two CI workflows: `docs/claude/corpus-metrics.md`
