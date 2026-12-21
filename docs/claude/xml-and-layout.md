# Corpus layout, XML schema and related material

Detail moved out of the root `CLAUDE.md` on 2026-12-21 so that it is read only when a task needs it. The sections are as they stood there (links re-pointed to this folder); the rules that every task needs are still in `CLAUDE.md`.

## Related repos

- **The documentation site** (formerly the separate `FormosanBankGitbook` repo, merged in 2026-10) — public-facing docs for end-users and contributors, published at https://formosanbank.github.io/FormosanBank/ by [.github/workflows/pages.yaml](../../.github/workflows/pages.yaml). Hand-written pages are in [docs/site/](../../docs/site/) (`en-us/` canonical; `zh-TW/` and `pwn/` partial translations); each **corpus page is that corpus's `README.md`** (registered in [docs/site/corpus_pages.csv](../../docs/site/corpus_pages.csv), layout in [docs/tools/readme_layout.py](../../docs/tools/readme_layout.py)); the POLICIES / audio-permissions pages, all statistics tables, the language pages and growth figures are **generated at build time** by [docs/tools/build_site.py](../../docs/tools/build_site.py) — never commit a generated page or table. Build locally: `python docs/tools/build_site.py` (output in `site/`, gitignored).
- **`../Formosan-<CorpusName>/`** — per-corpus development repos. See "Development workflow" above.
- **`../FormosanPrivateSources/`** — reference grammars, grammar sketches and texts-with-grammar for Formosan languages (the 16-book 語法概論 series, the 19 language chapters of the 2024 Brill handbook, plus theses and monographs), filed as `<Language>/<Dialect>/`. **A good place to look up grammatical information about a Formosan language** (case markers, voice affixes, pronouns, abbreviation lists, orthography). Its `README.md` says what each file is and which dialect it describes — check the dialect before applying a book. Private, copyrighted material: a plain folder, not a git repo, so it is absent from worktrees; never copy its files into this repo.

## Corpus layout and XML schema

Each corpus *should* contain (this is the standard, not always followed in older corpora):
- `README.md` — description of the corpus, where the source data came from, and how to run the scripts under `CodeAndDocs/`
- `download_audio_data.sh` — only if the corpus has audio
- `XML/` — the canonical, published data, often further split by language (e.g. [Corpora/Wikipedias/XML/Amis/](../../Corpora/Wikipedias/XML/Amis/)) or sub-corpus (e.g. [Corpora/ePark/XML/](../../Corpora/ePark/XML/))
- `CodeAndDocs/` — the scripts required to **reproduce** the contents of `XML/` from the original source data. This is reproducibility infrastructure, not just ingestion notes.

The XML schema is defined by [QC/validation/xml_template.xsd](../../QC/validation/xml_template.xsd) (migrated from DTD in Phase 4.5; [QC/validation/xml_template.dtd](../../QC/validation/xml_template.dtd) is retained on disk as a fallback only). The structure is:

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

The diagram shows the nesting only. **The attributes of each element are listed in [QC/validation/ATTRIBUTES.md](../../QC/validation/ATTRIBUTES.md)**, which is generated from the XSD and guarded by a test; look there, not here, for what an element may carry.

**Dictionaries and word lists (POL-065).** A file whose S elements are dictionary entries (headwords and derived forms with definitions), not example sentences, carries `dictionary="yes"` on TEXT; each S names its root in `original_root` (source spelling), `standard_root` (standard orthography, derived) and `root_id` (the id of the root's own S; a root with no definition still gets an S, an entry with no root of its own that is the root of other entries is its own root, an entry with no root that is the root of nothing has no root attributes, several roots are comma-separated). Affixes get no entry, unless the source names one as the root of other entries. A source's example sentences and its word list go in separate files.

Per the XSD (via `xs:choice maxOccurs="unbounded"`), sibling order of FORM/PHON/TRANSL/AUDIO/W within S — and FORM/PHON/TRANSL/AUDIO/M within W — is **not enforced**. The diagram shows a typical order, not a required one. (Prior to 2026-06-01 the XSD forced W to the end of S and M to the end of W; this was relaxed because AUDIO needs to be positionable anywhere within S and W, and XSD 1.0 can't express "AUDIO flexible, W/M trailing" without UPA violations. W/M-at-end is now a soft documentation convention.)

The `kindOf="original"` vs `kindOf="standard"` distinction is **critical** and not just cosmetic:
- **`original`**: the text as it appeared in the **actual original source** (the printed book, the web page, etc.) — *not* necessarily identical to a raw scrape/OCR pass. The goal is fidelity to the real source text, so OCR and scraping errors **should** be corrected (by hand-edit or script) to match what the source actually prints; punctuation may also be normalized. The one thing that must be preserved is the source's **spelling** (its orthographic letter choices). So: fixing `u`→`ʉ` because the OCR misread a barred vowel, or restoring a dropped final period, keeps the tier *more* faithful and is expected; silently changing spelling, or dropping a real letter/punctuation the source has, is the error to catch.
- **`standard`**: the same content transliterated into FormosanBank's single common standard orthography. This exists because Formosan language orthographies are not highly standardized in the wild — different sources spell the same word different ways. The `standard` tier is the project's attempt to put everything in a single comparable form.

QC scripts that compare across corpora or compute orthographic statistics generally want `--kindOf standard`. Anything claiming to represent the source faithfully should use `--kindOf original`.

Two conventions that most QC code assumes:
1. **Two sentence-tier `FORM` elements** (original and standard). If a corpus only has one, create the standard tier with `python QC/utilities/standardize.py --copy --corpora_path <path>` *before* running punctuation/orthography checks. `--copy` does not normalize spelling — it just duplicates the original so QC scripts have a consistent tier to inspect; actual transliteration requires a TSV mapping.
2. **`--kindOf standard`** is the default for orthography extraction; token counting (see "Corpus metrics" below) uses the standard sentence-level `FORM` with original fallback.

`xml:lang` uses ISO 639-3 codes (validated against [QC/validation/iso-639-3.txt](../../QC/validation/iso-639-3.txt)). The canonical code→language map is [languages.csv](../../languages.csv) at repo root (single source of truth per POL-039; loaded by `QC/corpus_counts.load_language_codes`, which every other consumer imports). Dialect labels come from the `dialect` attribute; the canonical list is in [dialects.csv](../../dialects.csv).

Dialect synonyms, the villages tied to each dialect, and how each corpus got its dialect label live in [docs/site/dialect_sources.yaml](../../docs/site/dialect_sources.yaml) (the Standardization > Dialects page is built from it). When a corpus is ported or relabelled, add or update its record there and run `python docs/tools/dialect_page.py --check`.

**`trv` means Seediq-or-Truku, never just Truku.** ISO 639-3 has a single code `trv` for the whole Seediq family, so every Seediq *and* Truku text is tagged `xml:lang="trv"`; language identity comes from the `dialect` attribute: `trv` + `dialect="Truku"` → Truku, anything else (including no dialect) → Seediq. Never read `trv` as "Truku" from the code alone — e.g. [Corpora/Wikipedias/XML/Seediq/](../../Corpora/Wikipedias/XML/Seediq/) is `xml:lang="trv"` and is the *Seediq* Wikipedia (there is no Truku Wikipedia). This resolution also selects which reference materials apply (`QC/validation/reference/Truku/` vs `Seediq/`, conversion-table columns, attestation dictionaries).

## Conventions worth preserving

- Per-corpus logs land in `logs/` subdirs that are gitignored; prefer `--log_dir`/`--output_dir` flags to keep output out of the tree entirely.
- `Orthographies/` holds reference orthography PDFs and tables (e.g. [Orthographies/Ortho113.pdf](../../Orthographies/Ortho113.pdf), [Orthographies/ConversionTables/](../../Orthographies/ConversionTables/)). `QC/validation/reference/<Language>/` is what the validators actually consume — keep them in sync if you add a language.
