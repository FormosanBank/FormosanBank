# FormosanBank QC

This folder contains lightweight scripts for checking FormosanBank XML corpora. The scripts are intentionally modular: run the checks that match the corpus state instead of treating every warning as an automatic data error.

**Looking up a rule id?** [`validation/RULES.md`](validation/RULES.md) lists every rule — id, mnemonic, severity, and what it checks — grouped by the validator that runs it. It is generated from the code by `validation/rules_catalogue.py` and checked by a test, so it cannot drift; do not edit it by hand.

## Expected XML Tiers

Most validation scripts inspect the standardized sentence tier:

```xml
<S id="...">
    <FORM kindOf="original">...</FORM>
    <FORM kindOf="standard">...</FORM>
</S>
```

If a corpus only has one sentence-level `FORM`, create the standard tier first:

```bash
python QC/utilities/standardize.py \
  --copy \
  --corpora_path /path/to/corpus-or-Final_XML
```

`--copy` does not normalize spelling. It preserves the source text as `kindOf="original"` and creates `kindOf="standard"` as an exact copy so the QC scripts have a consistent tier to inspect.

To actually normalize orthography, provide a TSV mapping:

```bash
python QC/utilities/standardize.py \
  --corpora_path /path/to/corpus-or-Final_XML \
  --tsv_path /path/to/orthography-map.tsv \
  --target_column standard
```

The TSV must include an `original` column and a target column such as `standard` or a dialect name. Replacements are applied globally and sequentially with Python string replacement, so review the diff after running it.

Bunun written the 2005 way (Ortho94) uses `-` both as a syllable separator and where a glottal stop is heard (Ortho113 Bunun note 1). A letter table cannot tell the two apart, so `Bunun_94_113` conversions can add a word-by-word reference: in the standard tier, a word's hyphens become `'` when texts of the same dialect that write the glottal stop with `'` write the word with `'` at least three times as often as with `-` (maintainer, 2026-12-16).

```bash
python QC/utilities/hyphen_glottal.py --language bnn --corpora_path Corpora --out bunun_glottal_reference.tsv
python QC/utilities/standardize.py --corpora_path /path/to/Final_XML \
  --tsv_path Orthographies/ConversionTables/Bunun_94_113.tsv \
  --hyphen-glottal-reference bunun_glottal_reference.tsv
```

Generate original and standard sentence-level PHON after the FORM tiers are
ready:

```bash
python QC/utilities/add_phonology.py \
  --corpora_path /path/to/corpus-or-Final_XML \
  --orthography TaiwanNandao
```

The standard PHON tier always uses `Orthographies/Ortho113`. The original PHON
tier uses `Orthographies/<orthography>` when a reviewed source profile exists.
Profiles use longest-grapheme, single-pass mapping and can include an ordered
`<Language>.rules.tsv` file for documented context rules. Unknown characters
are written as `*` and must be reviewed rather than silently copied.

The utility processes each available tier independently. This means a source
profile can still produce original PHON when no Ortho113 table exists, as with
Pazeh. If a source already provides expert phonology directly, retain it with
`--preserve-existing-original`; the standard tier is still regenerated when a
standard table exists. See `Orthographies/readme.md` for the profile and rules
formats and their reviewed boundaries.

## Validation pipeline (staged)

The validator suite is a **staged pipeline** of separate executables that share a Finding/Severity framework but are run independently. XML format must pass before later stages produce meaningful output.

| Stage | Validator | Rule module | What it checks |
|---|---|---|---|
| 1 | `QC/validation/validate_xml.py` | `QC/validation/rules/hard.py` | XML format: schema, IDs, attributes, structural validity. |
| 1 | `QC/validation/validate_dialect.py` | (n/a — informational) | Prints a `(xml:lang, dialect) -> count` summary. Run right after `validate_xml.py`; requires human eyeballing to confirm the distribution looks right. |
| 2 | `QC/validation/validate_glosses.py` | `QC/validation/rules/gloss.py` | Gloss artifacts: V060–V065. SOFT rules emit warnings; HARD rules cause nonzero exit. |
| 2 | `QC/validation/validate_text.py` | `QC/validation/rules/text.py` | Text content of `FORM`/`TRANSL`: punctuation, character set, null/segmentation markers (consolidated the retired `validate_punct.py` + `non_ascii_counts.py` in B9.4). |
| 2 | `QC/validation/validate_swadesh.py` | `QC/validation/rules/swadesh.py` | `swadesh_id` (POL-069): the registry is valid (V175, HARD) and the items sharing an id, across the whole bank, have Mandarin or English translations that agree at least 80% (V176, SOFT). Run it on any corpus that carries `swadesh_id`; `--path` adds a dev repo's XML to the published items. V174 (every id used is registered) runs in `validate_xml.py`. |

Gloss validation can be **run on any corpus**, including unsegmented ones — rules naturally no-op when iterating empty `W`/`M` lists. SOFT rules (V060/V061/V065) are review-not-gate: they surface candidate cleanups without blocking the build.

## Basic Flow

Run XML validation first:

```bash
python QC/validation/validate_xml.py by_path \
  --path /path/to/Final_XML
```

If the corpus has audio, validate audio next. `validate_audio.py` is an
always-on, lightweight check (no ML deps) that produces a single
`broken_audio.csv` with a `kind` column (`missing`, `unloadable`,
`silent`, `invalid_range`). HARD findings (V100-V103) cause non-zero
exit; SOFT findings (V104-V105, words-per-sec out of range) warn but
don't fail.

```bash
python QC/validation/validate_audio.py \
  --xml_path /path/to/corpus/XML \
  --path /path/to/corpus/Audio \
  --log_dir /path/to/qc-output/logs \
  [--check_silence]
```

Silence detection covers WAV (via RMS) and MP3 (via `ffprobe -af
silencedetect`). The MP3 path requires `ffmpeg`/`ffprobe` on `$PATH`.
Pass `--check_silence` to enable; otherwise silence is skipped to keep
the check fast for large corpora.

To remove broken entries afterward, run `clean_audio.py` against the
generated `broken_audio.csv`:

```bash
python QC/cleaning/clean_audio.py \
  --corpus_path /path/to/corpus \
  --broken_csv  /path/to/qc-output/logs/broken_audio.csv \
  --apply              # default is --dry-run
  [--also-delete-files]
```

`--apply` modifies the XML in place by removing each listed `<AUDIO>`
element. `--also-delete-files` also deletes the matching audio file
from `<corpus>/Audio/`. Default is `--dry-run`: print the intended
changes, modify nothing.

Run text-content validation after `FORM kindOf="standard"` exists:

```bash
python QC/validation/validate_text.py by_path \
  --path /path/to/Final_XML
```

`validate_text.py` (added in B9.4) replaced the legacy
`validate_punct.py` and `non_ascii_counts.py` scripts (both since deleted) with one
Finding-framework-aware validator. It checks the *textual content* of
`<FORM>` and `<TRANSL>`: smart quotes, imbalanced parentheses,
repeated punctuation, consecutive dashes, multiple whitespace,
mismatched smart quotes, non-ASCII characters (excluding CJK),
null-symbol propagation between W/M/S tiers, parens/slashes in source
forms (SOFT review diagnostics), and `=` leftovers in the
S-level standard tier. HARD findings exit 1; SOFT findings go to a
CSV artifact (`--csv`; `--soft-csv` is a deprecated alias) for review.

Extract orthographic information from the standard tier:

```bash
python QC/orthography/orthography_extract.py \
  --corpora_path /path/to/Final_XML \
  --corpus all \
  --language All \
  --kindOf standard \
  --by_dialect true \
  --output_dir /path/to/qc-output/extract_logs
```

Compare orthography and vocabulary against the reference data:

```bash
python QC/validation/validate_orthography.py \
  --o_info /path/to/qc-output/extract_logs \
  --reference QC/validation/reference

python QC/validation/validate_vocabulary.py \
  --o_info /path/to/qc-output/extract_logs \
  --reference QC/validation/reference
```

Run gloss validation on any corpus; rules naturally no-op on unsegmented ones. Six rules are registered (see `QC/validation/rules/gloss.py`):

| Rule | Severity | What it flags |
|---|---|---|
| V060 | SOFT | `<W>` count does not match the whitespace-delimited word count in S-level `FORM[@kindOf="original"]`. |
| V061 | SOFT | `<M>` count does not match the morpheme count implied by W's FORM segmentation markers (`-`, `=`, `<...>`). |
| V062 | SOFT | `<M>` with infix-shaped FORM (`-X-`) has no angle-bracket gloss (`<X>`) in the parent W's TRANSL. |
| V063 | HARD / SOFT | When the S-level FORM has > 3 segmentation markers, the W children's FORMs must collectively retain at least N/2 markers in each tier. HARD when the tier is present and under-retains; **SOFT** when the *file* has no standard-tier W FORM at all (nothing was stripped — there is simply no standard tier to check, so retention is unverifiable). See V014: a corpus may legitimately lack a standard tier. |
| V064 | SOFT | `<M>` element with no `<TRANSL>` child. |
| V065 | SOFT | `<W>` element with no `<TRANSL>` child. |

**V063's standard-tier test is per FILE, not per sentence.** A standard tier is all-or-nothing for an XML file: if a file has one, it should appear in every sentence in that file. So the presence test runs once per file, and in a file that *does* have a standard tier the standard branch stays HARD for every sentence — including a sentence that happens to carry no standard FORMs, because in such a file a sentence missing the tier is a defect worth failing on. A partially populated standard tier is itself an anomaly, not a normal case to accommodate; it is separately reported by V014 (SOFT), which counts every element missing a standard FORM.

**V062/V064/V065 are the gloss-presence family — reported, never fatal.** Gloss coverage and gloss notation are flagged so an unexpected gap is visible, but they cannot fail a run: some corpora legitimately gloss only part of their material (V064/V065), and some record infix glosses in prose rather than Leipzig angle brackets (V062) — a notation difference, not missing data, and POL-036 makes any standardized `<AV>` gloss additive anyway.

Exit code: 1 if any HARD finding; 0 otherwise. Of the rules above, only V063's under-retention case is HARD (the remaining HARD gloss rules — V066/V067/V069 — live further down `rules/gloss.py`). SOFT findings (V060/V061/V062/V064/V065, and V063's no-standard-tier case) emit warnings to stderr but do not fail the run.

```bash
# Validate one XML file
python QC/validation/validate_glosses.py by_path --path /path/to/file.xml \
  --output_dir /path/to/qc-output

# Validate a directory tree
python QC/validation/validate_glosses.py by_path --path /path/to/Final_XML \
  --check_morpho \
  --output_dir /path/to/qc-output

# Validate one corpus by name (walks its canonical XML/)
python QC/validation/validate_glosses.py by_corpus \
  --corpus ePark --corpora_path Corpora \
  --output_dir /path/to/qc-output

# Validate every file across all corpora whose root xml:lang matches
python QC/validation/validate_glosses.py by_language \
  --language ami --corpora_path Corpora \
  --output_dir /path/to/qc-output
```

For verse-level or sentence-only corpora with no `W`/`M` segmentation, V060–V065 no-op: gloss-tier checks are not applicable where there is no gloss tier (POL-041). A file that segments *some* sentences and not others is reported instead by `validate_xml.py` as SOFT **V148** (W-tier presence), not by V060. The two legacy CSV artifacts (`validation_results.csv` for V060, `validation_m_mismatches.csv` for V061) are preserved for backward compatibility with prior callers.

Detect duplicate `<S>` sentences within a corpus (within-file matches are HARD findings; cross-file matches in the same corpus are SOFT):

```bash
python QC/validation/validate_duplicate_sentences.py by_path \
  --path /path/to/Final_XML \
  --output /path/to/qc-output/duplicate_sentences.csv
```

The validator compares whitespace-normalized FORM text on the `kindOf="standard"` tier by default; pass `--tier original` to compare the source tier. Cross-corpus duplicate detection (e.g. "is this Glosbe sentence also in ePark?") is a separate tool: see `QC/utilities/find_duplicate_sentences.py`.

## Cleaning

Before running other cleaners, re-apply any recorded hand edits:

```bash
python QC/cleaning/apply_manual_edits.py --corpora_path <XML-dir>
```

No-op (prints "nothing to do" and exits 0) if the corpus has no `CodeAndDocs/manual_edits.xml`. See "Manual edits" below for how to record edits in the first place.

`QC/cleaning/clean_xml.py` normalizes unicode and HTML entities in place.

`clean_xml.py` also performs the `'`-as-quotation correction on the `original`
tier for languages that have a `QC/validation/reference/<Language>/attestation.txt`
dictionary: apostrophes used as quotation marks become `"` (`c031`), stranded
glottals separated by whitespace are rejoined to their word (`c032`) — both
logged to the **durable, committed** `quote_corrections.csv` (append-only;
POL-035) — while ambiguous cases go to the ephemeral `cleaner_warnings.csv`
as `c030` warnings (suppressed for the Wikipedias corpus; POL-033).

The rules run in this order (`QC/utilities/classify_quotes.py`,
`apply_quote_corrections`; maintainer rulings of 2026-10-14):

1. A `''` and the next `''` in the utterance, opening and closing a stretch,
   become `"` (two apostrophes typed for a double quote).
2. Wrap rules. A translation wrapped whole in quotation marks is consumed: it is
   never evidence of a quotation. If the utterance is wrapped whole in `'`, those
   two become `"`; if it is wrapped in `"`, it is left alone.
3. The quotation rules 1–4 (`_quotation_targets`), each requiring the opening
   quote before the closing one and every quote-bearing word unattested.
   Attestation looks a word up whole and by its one-sided forms against
   `<Language>/attestation.txt` (single-word FORMs, every word with `'` at both
   edges, and words written that way 50+ times with the bare forms 10× rarer;
   minus any word whose `'` stands next to a consonant). For Saisiyat, Saaroa,
   Bunun, Kanakanavu, Paiwan, Puyuma and Rukai, a `'` next to a consonant is
   preferred as the quotation mark when a rule has several candidates, unless
   the word is attested (`attestation.txt`, or the headwords in
   `attestation_consonant.txt`). `QC/utilities/build_attestation_dict.py`
   generates both files.

`QC/cleaning/remove_duplicate_sentences.py` removes duplicate `<S>` elements detected by the validator above. **It modifies XML in place** — the default is `--dry-run`; pass `--apply` to actually mutate files. Within each duplicate group it deterministically keeps the first occurrence by `(file, S id)` sort order.

```bash
# Plan only (default; nothing is written):
python QC/cleaning/remove_duplicate_sentences.py by_path \
  --path /path/to/Final_XML

# After reviewing the dry-run plan, actually remove:
python QC/cleaning/remove_duplicate_sentences.py by_path \
  --path /path/to/Final_XML --apply

# Include cross-file duplicates within the corpus (default scope is file-only):
python QC/cleaning/remove_duplicate_sentences.py by_path \
  --path /path/to/Final_XML --scope corpus --apply
```

### Manual edits (reproducible hand edits)

Some corrections (often surfaced by `validate_text`/`validate_glosses`) can only be made by hand. To keep them reproducible across rebuilds, record them instead of editing the published XML ad hoc:

1. Hand-edit the `<S>` blocks in the corpus XML directly.
2. Run `python QC/utilities/capture_manual_edits.py --corpora_path <XML-dir>`. It diffs the working tree against the git baseline (`--baseline-ref`, default `HEAD`) and records each changed/added/deleted `<S>` into `<corpus-root>/CodeAndDocs/manual_edits.xml` (standard tier + PHON stripped; new sentences get an `after` placement hint).
3. Commit `manual_edits.xml`.
4. On every rebuild, `python QC/cleaning/apply_manual_edits.py --corpora_path <XML-dir>` re-applies them (first in the cleaning pipeline), prunes entries that have become no-ops (printing a `pruned no-op` warning for each), and regenerates the readable `CodeAndDocs/manual_edits.md` changelog.

Splitting a multi-option sentence: edit the original `<S>` to a single variant and add new `<S>` (with fresh ids) for the others; `capture`/`apply` keep them adjacent via the `after` hint.

**Discipline:** `apply` expects the XML to be fresh pre-manual build output. Run it on a freshly rebuilt tree; re-running it on already-applied XML prunes entries as no-ops (recoverable via git, and announced by warnings).

## Dialect and language detection (informational)

Guess, from the **standard** tier, the dialect of a file whose language is known (Amis, Atayal, Bunun, Paiwan, Puyuma, Rukai, `trv`=Truku+Seediq), the language of any file (17 classes, dialects collapsed), or the language/dialect pair. A maintainer aid, not a CI gate; it never mutates XML. One interpolated character-plus-word n-gram model per class, scored by average log-probability per token; it returns `unknown` when the top probability is below the task's calibrated threshold or the file has no standard tier.

```bash
# Guess the dialect of one file or a directory of files (trains the language's model on first use).
PYTHONPATH=. python -m QC.utilities.dialect_detector predict --path Corpora/<Corpus>/XML/<file>.xml

# Guess the language, or the language/dialect pair.
PYTHONPATH=. python -m QC.utilities.dialect_detector predict --task language --path <file>
PYTHONPATH=. python -m QC.utilities.dialect_detector predict --task fine --path <file>

# Refresh the models after new labelled XMLs land (dialect only / everything).
PYTHONPATH=. python -m QC.utilities.dialect_detector train [--task all]

# Honest held-out accuracy (stratified 5-fold; refits per fold).
PYTHONPATH=. python -m QC.utilities.dialect_detector crossvalidate [--task dialect|language|fine|all] [--language ami]
```

Models live under `QC/utilities/dialect_models/` (gitignored); `predict` trains a missing one on the spot, and `train` **calibrates each model's `unknown` threshold** from a held-out cross-validation (maximize coverage while keeping accuracy-on-committed ≥ 0.95). NTU_Paiwan_ASR is excluded from dialect training (its `dialect` is the speaker's) but used for language training; see `training_exclusions.tsv`.

Held-out top-1 (2026-12-13): **1.000 for Atayal/Bunun/Puyuma/Rukai, 0.94 Seediq, 0.78 Amis, 0.71 Paiwan**; language 0.975 over 13,967 files; language/dialect pair 0.933 over 985 files. Amis's common-orthography dialects and Paiwan's dialects are written with identical letter inventories, so they can only be separated lexically and short text legitimately comes back `unknown` (Amis commits ~36%, Paiwan ~23% at ≥0.95 precision).

**Full documentation** (usage, retraining, interpreting output, how it works): [QC/utilities/dialect_detector/README.md](utilities/dialect_detector/README.md).

## Hugging Face audio parity

Published audio lives in Hugging Face datasets, and the XML's `<AUDIO file=…>`
references are the contract. Two tools, one read-only and one that writes:

```bash
# Report drift (CI runs this; anonymous; never writes):
python QC/validation/validate_hf_audio.py

# Repair one dataset so it holds exactly the clips the XML references.
# DRY RUN by default — prints what would be sliced/uploaded/deleted:
python QC/utilities/sync_hf_audio.py --repo FormosanBank/<Dataset> \
    --xml Corpora/<Corpus>/XML[/<Subdir>]
# Against a branch without checking it out:
python QC/utilities/sync_hf_audio.py --repo FormosanBank/<Dataset> \
    --xml Corpora/<Corpus>/XML --from-ref origin/<branch>
# Do it (needs HF_TOKEN with write access, and ffmpeg for the slicing):
python QC/utilities/sync_hf_audio.py --repo … --xml … --apply
```

`sync_hf_audio.py` slices missing clips out of the whole-story recording named
by `AUDIO/@url` with ffmpeg, uploads them and deletes the clips nothing
references any more, in a single Hub commit; it then prints the revision SHA
and file count to record in `audio_sources.json`. Run it after any rebuild
that changes sentence boundaries, and re-run `validate_hf_audio.py` afterwards.
It is only for datasets of `.mp3` clips cut from a source recording (AUDIO with
`url`, `start` and `end`, e.g. the NTU Stories): if any AUDIO under `--xml`
lacks those, or the dataset holds other audio files (`.wav`, whole
recordings), it stops without reporting, since it cannot see those files and
would otherwise propose deleting them. Check such corpora with
`validate_hf_audio.py --corpus <name>`.

## Corpus Metrics

**Shared counting rules** live in `QC/corpus_counts.py`: tokens are whitespace-separated chunks containing at least one Unicode letter or digit (digit-only chunks count; punctuation-only chunks like `?` do not); per sentence, the `standard` FORM is used if non-empty, otherwise the `original` FORM, otherwise 0; language identity comes from `xml:lang` + `dialect` attributes (`trv` + `Truku` dialect → Truku, otherwise Seediq). This module is imported by `get_corpus_stats.py`, `corpus_metrics.py`, and `count_tokens.py`.

The statistics pipeline is **inverted**: `get_corpus_stats.py` counts and writes per-corpus CSVs; `corpus_metrics.py` aggregates those CSVs for snapshots and appends to the size-over-time history.

**Step 1 — generate per-corpus CSVs** (writes `statistics/<Corpus>_corpora_stats.csv` for each corpus):

```bash
python QC/utilities/get_corpus_stats.py Corpora/ePark   # one corpus
python QC/utilities/get_corpus_stats.py --all            # all corpora under Corpora/
python QC/utilities/get_corpus_stats.py --all --strict   # exit nonzero if any XML fails to parse
```

Audio *seconds* columns (`transcribed_audio_seconds`, `untranscribed_audio_seconds`) are **never computed** by `get_corpus_stats.py` — CI has no audio files. They carry forward from the existing committed CSV. To refresh them from local audio files, run the manual command:

```bash
python QC/utilities/update_audio_stats.py Corpora/ePark  # one corpus
python QC/utilities/update_audio_stats.py --all           # all corpora
```

`update_audio_stats.py <corpus>` recomputes durations from already-local audio and writes them to `statistics/audio_durations.csv` directly (no per-corpus CSV needs to exist first). Buckets with no audio found on disk keep their previous seconds — running without audio downloaded will not zero out good data.

### Audio-seconds source of truth

`statistics/audio_durations.csv` is the persistent source of truth for audio seconds, keyed by `(corpus, language, dialect)`. It holds the seconds plus `count_at_compute` (the XML audio-element count at the time of measurement) and a date. CI reads it but **never writes it**.

`get_corpus_stats.py` fills the seconds columns from this file and prints a `STALE AUDIO` warning whenever a corpus's current XML audio-count no longer matches `count_at_compute`. To see the full worklist:

```bash
python QC/utilities/get_corpus_stats.py --report-stale-audio
```

To refresh one corpus whose audio changed (pulls HF audio, recomputes, deletes the download):

```bash
python QC/utilities/refresh_audio_stats.py <corpus>        # add --keep-audio to retain the download
```

To recompute from already-local audio without downloading:

```bash
python QC/utilities/update_audio_stats.py <corpus>         # or --all
```

After either command, commit `statistics/audio_durations.csv` and the per-corpus CSV. The history audio series updates on the next CI push.

**Step 2 — aggregate CSVs and generate metrics** (reads `statistics/` rather than walking XML):

```bash
python QC/corpus_metrics.py Corpora \
  --stats-dir statistics \
  --output-dir corpus-metrics \
  --history-extend \
  --history-cache statistics/corpus_size_history.csv
```

The script writes:

- `corpus_metrics.json`
- `corpus_metrics.md`
- `corpus_language_tokens.png`
- `corpus_source_tokens.png`
- `corpus_benchmark_comparison.png`
- `corpus_size_history.csv` when `--history` is used, plus four time-series PNGs: `corpus_size_over_time.png` (tokens), `corpus_transcribed_audio_over_time.png` (hours), `corpus_mandarin_words_over_time.png`, and `corpus_glossed_words_over_time.png`

The history CSV carries, per commit: `tokens`, `sentences`, `xml_files`, `sources`, `languages`, `parse_errors`, `transcribed_audio_seconds`, `zho_transl_count`, and `glossed_words`. The `transcribed_audio_seconds` series is **forward-only**: audio durations cannot be reconstructed from git history (audio files are not in the repo), so `--history-rebuild` writes 0 for historical rows and the series accumulates from rollout onward. Keep it current by running [QC/utilities/update_audio_stats.py](utilities/update_audio_stats.py) against downloaded audio so the per-corpus CSVs carry real seconds; the normal CI `--history` append then picks them up.

There are three history modes, in increasing cost:

- `--history` appends **one row at HEAD** to the size-over-time CSV (replacing the row if re-run on the same commit). Cheapest; skips any commits between runs.
- `--history-extend` resumes from the cached CSV and adds **one row per XML-changing commit since its last entry**, so no commits are skipped even if several land between runs. It snapshots the corpus once at the cached commit, then walks forward applying per-commit diffs. If the cache is empty, its tip is not an ancestor of HEAD (rewritten/diverged history), or there is no gap (≤1 new commit), it safely falls back to a single `--history`-style HEAD append. This is what CI uses. New rows reuse the current counting rules; older cached rows are left untouched.
- `--history-rebuild` restates the **entire** history from git blobs under the current counting rules (slow full first-parent walk; XML mode only, omit `--stats-dir`):

```bash
python QC/corpus_metrics.py Corpora \
  --output-dir corpus-metrics \
  --history-rebuild \
  --history-cache statistics/corpus_size_history.csv
```

History rows written before 2026-06 used different counting rules (first FORM, all whitespace chunks); a `--history-rebuild` run restates all rows under the current rules.

During history rebuild, `corpus_metrics.py` prints progress to stderr for each sampled commit so long runs show status instead of appearing hung. The GitHub workflow uploads the full `corpus-metrics/` directory as a 30-day Actions artifact; on pushes to `main`, the per-corpus CSVs, `statistics/corpus_size_history.csv`, and the four time-series PNGs are committed back.

## Token Delta Regression

`QC/count_tokens.py` counts tokens from XML via `corpus_counts.py` (not from the per-corpus CSVs, because it runs on arbitrary checkouts — e.g. a PR base in a git worktree — where committed CSVs may be stale or absent). Output shape `{LanguageName: [total, {dialect: tokens}]}` is consumed by `tokens_delta.py`, `plot_counts.py`, `plot_deltas.py`, and the token-comparison workflow.

Generate the language/dialect token JSON used by the token delta workflow:

```bash
mkdir -p token-count-artifacts
python QC/count_tokens.py Corpora > token-count-artifacts/current_token_count.json
```

Compare the current checkout against another ref, such as `origin/main`, by counting that ref from a temporary worktree:

```bash
mkdir -p token-count-artifacts
git worktree add --detach /tmp/formosanbank-token-base origin/main
python QC/count_tokens.py /tmp/formosanbank-token-base/Corpora > token-count-artifacts/base_token_count.json
git worktree remove --force /tmp/formosanbank-token-base

python QC/tokens_delta.py \
  token-count-artifacts/base_token_count.json \
  token-count-artifacts/current_token_count.json \
  token-count-artifacts/token_delta.json
```

Optional plots can be generated from inside the artifact directory:

```bash
cd token-count-artifacts
python ../QC/plot_deltas.py token_delta.json
python ../QC/plot_counts.py current_token_count.json 0
mv plot.png language_dialect_counts.png
python ../QC/plot_counts.py current_token_count.json 1
mv plot.png language_counts.png
cd ..
```

The GitHub workflow runs this comparison automatically for PRs against the PR base SHA and for pushes to `main` against the previous push SHA.

## Output Locations

Use explicit output directories when you do not want logs or CSVs written beside the scripts or inside the corpus:

```bash
python QC/validation/validate_xml.py by_path \
  --path /path/to/Final_XML \
  --verbose \
  --log_dir /path/to/qc-output/logs

python QC/validation/validate_text.py by_path \
  --path /path/to/Final_XML \
  --csv /path/to/qc-output/validate_text_findings.csv
```

`orthography_extract.py --output_dir` writes extracted `orthographic_info` files and plots to that directory.

`validate_glosses.py --output_dir` writes:

- `validation_results.csv`
- `validation_m_mismatches.csv`

## MT Data Prep: On-Demand Audio Quality Scoring

For corpora destined for machine translation training, run the
on-demand audio quality pipeline ported from Jacob Ye's
`Formosan-ILRDF_Dicts/data_validation/`. This is NOT part of the
always-on QC suite (it has heavy ML dependencies and takes hours).

**Heavy dependencies** (not in `requirements.txt`; see
`requirements-audio-mt.txt`): `torch`, `torchaudio`, `torchcodec`,
`allosaurus`, `Levenshtein`, `unidecode`.

```bash
pip install -r requirements-audio-mt.txt
```

The CTC pipeline also requires a sibling clone of Jacob's
`data_quality_eval` repo (for the `utils_CTC.get_trellis` /
`backtrack` helpers):

```bash
# clone next to FormosanBank so the default path resolves
cd "$(dirname "$(pwd)")"
git clone https://github.com/AI4CommSci/data_quality_eval
```

Stage 1 — score each `(audio, transcript)` pair on four mismatch metrics
(`ctc`, `wer`, `cer`, `pdm`). Resumable: re-running skips
sentence_ids already in `--out-csv`.

```bash
python QC/validation/validate_audio_quality.py \
  --corpus_path Corpora/ePark \
  --out-csv     Corpora/ePark/results/scores.csv \
  --metrics     all
```

Stage 2 — turn the raw scores into a worklist by rank-normalizing each
metric per-language and flagging the worst K%%. Output is
`suspect_audio.csv`, sorted worst-first.

```bash
python QC/validation/flag_audio_suspicious.py \
  --scores  Corpora/ePark/results/scores.csv \
  --out     Corpora/ePark/results/suspect_audio.csv \
  --worst-pct 5 --min-agreement 1
```

Stage 3 — interactive human triage of the worklist. Plays each clip,
prompts for a single-key verdict (`c`/`w`/`u`/`s`/`p`/`n`/`b`/`q`),
writes to `{Lang}_verdicts.csv`. Resumes from the first unverified
row on re-run.

```bash
python QC/utilities/audio_manual_verify.py \
  --suspicious Corpora/ePark/results/suspect_audio.csv \
  --verdicts   Corpora/ePark/results/Amis_verdicts.csv
```

NOTE: the off-the-shelf wav2vec2 BASE_960H model is English-trained,
so the absolute CTC/WER/CER values are meaningless — only the
*relative* ranking within a language matters. A Formosan-tuned ASR
model would turn this into absolute quality scoring; that's deferred.

## Interpreting Common Warnings

- `No reference orthographic info found`: the extracted language/dialect folder does not match a folder under `QC/validation/reference`. Normalize dialect labels before treating this as an orthography failure.
- Punctuation `non_ascii_characters`: this excludes Chinese characters, but it still flags diacritics, IPA, smart quotes, and other non-ASCII symbols. Review whether these are expected for the source.
- Vocabulary overlap warnings: these are useful for review, but they can be noisy when comparing texts from different genres, such as Bibles against dictionaries or narratives.
