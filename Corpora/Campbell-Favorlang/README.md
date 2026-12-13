# Campbell-Favorlang

This corpus contains the Favorlang material in William Campbell's 1896
edition of *The Articles of Christian Instruction in Favorlang-Formosan*. It
has 1,050 Favorlang (`bzg`) sentences, including 684 sermon sentences, with
366 English and 366 Dutch translations.

## Languages and dialects

One language: Babuza-Favorlang (ISO 639-3 `bzg`). The corpus is a single file,
[XML/Babuza-Favorlang/campbell_1896_favorlang_christian_instruction.xml](XML/Babuza-Favorlang/campbell_1896_favorlang_christian_instruction.xml),
whose `<TEXT>` carries `xml:lang="bzg"` and `dialect="Favorlang"`.

Favorlang (Babuza) is a distinct language from Siraya; the corpus is tagged
`bzg` with `dialect="Favorlang"`, matching the treatment in
[Latham 1862](../Latham-1862/README.md).

## Source

Favorlang material from Campbell's 1896 edition of *The Articles of Christian
Instruction in Favorlang-Formosan*. The XML's `source` attribute identifies the
copy used as Internet Archive item `cu31924026424675`. The book prints parallel
Dutch and Favorlang columns with English translations on the same page,
followed by five Favorlang-only sermons (described in
[CodeAndDocs/source_alignment_audit.md](CodeAndDocs/source_alignment_audit.md)).

The five sermons contribute 684 sentences after Madeline Boese's completed
review merged two OCR boundary errors and excluded the printed author
signature. Madeline Boese's completed sermon review is preserved in
[`CodeAndDocs/sermon_review.tsv`](CodeAndDocs/sermon_review.tsv). The reviewed
decisions account for all 687 pre-review sermon units: two pairs are merged,
the printed author signature is excluded, and 684 reviewed forms are emitted.

There is no audio.

## Statistics

The table of word counts, audio, translations and glossing is generated from
`statistics/Campbell-Favorlang_corpora_stats.csv` and appears on this corpus's
page on the [FormosanBank site](https://formosanbank.github.io/FormosanBank/).

## How to cite

If you use this corpus, or anything derived from it, in a publication, cite both
FormosanBank and:

Campbell, W. (Ed.). (1896). *The Articles of Christian Instruction in
Favorlang-Formosan*. London: Kegan Paul, Trench, Trubner & Co.

## License

**License:** public domain
**Rights source:** Joshua Hartshorne, 2026-12-13; evidence: ask maintainer

This preserves the corpus's existing public-domain designation.
Campbell's edition was published in London in 1896 by Kegan Paul,
Trench, Trubner & Co.; the copy used is Internet Archive item
`cu31924026424675`. The XML records this as `copyright="public domain"`.

## Notes and caveats

- FormosanBank has no standard orthography for Babuza-Favorlang, so each sentence has only the original spelling: no standard tier and no PHON.
- Only 366 of the 1,050 sentences have English and Dutch translations: the
  sermons are printed with neither.
- The Dutch (`TRANSL xml:lang="nld"`) keeps the book's spelling, including
  apparent misprints (for example `Gy aapt` for `Hy aapt`, p. 24), except
  seven obvious ones that are corrected (for example `sulr` → `sult`, p. 5;
  the list is `DUTCH_MISPRINTS` in `CodeAndDocs/build_xml.py`). The long s is
  written `s`; item numbers and speaker names (`3. Fav.`, `Vre.`) are left out,
  as in the Favorlang and English; the ordinals `1en.`-`6en.` inside answers
  are kept. A word hyphenated at a line end is joined without the hyphen.

## Reproduction and processing

### How to reproduce

```bash
bash Corpora/Campbell-Favorlang/CodeAndDocs/generate_xml.sh
```

The corpus XML, review ledgers, and reconstruction code are in the
[FormosanBank repository](https://github.com/FormosanBank/FormosanBank/tree/main/Corpora/Campbell-Favorlang).
The tracked reviewed-record ledger is sufficient for a source-free rebuild:
no network, no private files. The script overwrites
`XML/Babuza-Favorlang/campbell_1896_favorlang_christian_instruction.xml` in
place. Pass a FormosanBank root as the first argument, or set
`FORMOSANBANK_PATH`, to use a different checkout's shared cleaning tools. Set
`PYTHON` to choose the interpreter; otherwise the script uses that
FormosanBank root's `.venv/bin/python`, falling back to `python3`.

The FormosanBank commit the published XML was built against is recorded in
[CodeAndDocs/provenance.json](CodeAndDocs/provenance.json) (POL-052), which the
script writes at the end of each build. The build always uses the checkout it
is given and never checks that record.

### What each step does

[CodeAndDocs/generate_xml.sh](CodeAndDocs/generate_xml.sh) runs two steps, one
check and a provenance record, stopping at the first error (`set -euo pipefail`).

#### 1. `build_xml.py --from-ledger`

[CodeAndDocs/build_xml.py](CodeAndDocs/build_xml.py) with `--from-ledger`
reads only
[CodeAndDocs/extracted_records.tsv](CodeAndDocs/extracted_records.tsv), the
reviewed-record ledger (1,049 rows, one per sentence), and
[CodeAndDocs/dutch_translations.tsv](CodeAndDocs/dutch_translations.tsv). Before writing anything
it checks that the ledger still has exactly 1,049 rows with distinct
`record_id`s, and that each row's `has_translation`, `form_chars` and
`translation_chars` columns still match its `translation` and `form` text; any
mismatch stops the build.

Two small tables in the script are then applied to the ledger's records:
`BOOK_TITLE` adds the book's title block (printed page 1) as the first sentence,
`book_title`; `CATCHWORD_REPEATS` removes four page-foot catchwords that the
scrape read into the Favorlang text (for example `Ta Ta Pontius` → `Ta
Pontius`, printed pages 50-51). Both are skipped if already applied.

It then writes one `<TEXT>` (id `campbell_1896_favorlang_christian_instruction`,
`xml:lang="bzg"`, `dialect="Favorlang"`, `copyright="public domain"`, and the
citation and BibTeX fixed in the script) and one `<S>` per record, in
ledger order:

- `S/@id` is the ledger's `record_id` (for example
  `section_15_first_sermon_sentence_001`).
- `S/@source` records where the sentence is printed: printed page(s), PDF
  object page(s), section number, record id, record type and label, joined by
  `;` (for example
  `printed_pages_75-78;pdf_object_pages_107-110;section_15;section_15_first_sermon_sentence_001;sermon_sentence;label_sentence_001`).
- `FORM kindOf="original"` is the ledger's `form` column.
- `TRANSL xml:lang="eng"` is the ledger's `translation` column, written only
  when it is non-empty (366 sentences).
- `TRANSL xml:lang="nld"` is the record's `dutch` column in
  `dutch_translations.tsv` (366 sentences), which holds the text as printed,
  with the seven misprints in the script's `DUTCH_MISPRINTS` table corrected.
  The build stops if that file names a record that does not exist, or if a
  listed misprint is not found. Each Dutch row lists the page lines it was
  joined from (`source_lines`, e.g. `pdf33:8; pdf33:9`); the line-by-line
  reading of the Dutch column, with each line's confidence and the uncertain
  words, is
  [CodeAndDocs/dutch_page_lines.tsv](CodeAndDocs/dutch_page_lines.tsv).

The ledger also has a `standard` column; the ledger build does not write it to
the XML. `sermon_review.tsv` is not read in this mode: its decisions are
already applied in the ledger.

The ledger's record types, by count: `sermon_sentence` 684, `numbered_item`
160, `dialogue_turn` 160, `qa_turn` 22, `section_title` 14, `primary_section`
8, `section_preamble` 1.

Without `--from-ledger`, `build_xml.py` rebuilds the ledger itself from the
Internet Archive word-coordinate OCR under `Private/source/` and applies the
source, diacritic, reviewer and sermon-review corrections before writing the
XML. `generate_xml.sh` does not run that mode, and it needs files that are not
in this repository.

#### 2. `QC/cleaning/clean_xml.py --corpora_path XML`

The shared cleaner ([../../QC/cleaning/clean_xml.py](../../QC/cleaning/clean_xml.py))
rewrites the XML in place. It replaces non-breaking spaces with ordinary
spaces, then on each sentence's `FORM`: Unicode NFC normalization, HTML-entity
decoding (logged to `XML/html_entities.log` if any are found), zero-width
character removal, caret-variant and typographic-punctuation normalization to
ASCII, null-morpheme normalization, whitespace collapsing and trimming of
repeated punctuation. `TRANSL` text gets zero-width removal, entity decoding,
caret-variant and punctuation normalization, whitespace collapsing and
repeated-punctuation trimming (no NFC step, no null-morpheme step). It also normalizes translation-language metadata.
Its apostrophe/glottal-stop correction does not run here, because there is no
`QC/validation/reference/Babuza-Favorlang/attestation.txt` for it to consult.
Warnings go to `XML/cleaner_warnings.csv` (no `--warnings_dir` is passed).

#### 3. Warning-file check

If `XML/cleaner_warnings.csv` or `XML/standardize_warnings.csv` exists after
cleaning, the script prints `Unexpected warning sidecar` and exits with an
error, so a published rebuild never carries a warning file.

#### 4. Provenance

The script writes the FormosanBank checkout's `HEAD` commit and the date to
[CodeAndDocs/provenance.json](CodeAndDocs/provenance.json). If that checkout is
not a git repository it prints a note and leaves the file as it was. Then it
prints `Rebuilt Campbell Favorlang XML from the reviewed record ledger.`
