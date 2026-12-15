# Gravius 1662 Formulier des Christendoms (Siraya)

Daniel Gravius's 1662 Siraya catechism and formulary, *'t Formulier des Christendoms*, transcribed from the Siraya column of the print, one record per block (a question, an answer, a heading or a paragraph), with the Dutch of the same block, read from the page images, as its translation.

## Languages and dialects

The one XML file, `XML/Siraya/gravius_1662_formulier_des_christendoms.xml`, declares `xml:lang="fos"` (Siraya) and `dialect="Siraya"` on `<TEXT>`. The Siraya text is the sentence-level `FORM`; the Dutch column of the print is carried as `TRANSL xml:lang="nld"`.

## Source

Daniel Gravius, *'t Formulier des Christendoms* (1662). Each printed page carries the Siraya text and its Dutch in parallel columns. The transcription was made from two scans of the book (Basecamp card 8788920923), identified by SHA-256 in [CodeAndDocs/source_manifest.sha256](CodeAndDocs/source_manifest.sha256):

| Scan | PDF pages used | Folios |
| --- | --- | --- |
| `gravius_1662_formulier_des_christendoms_beginning_97.pdf` | 11 (right side only) –54 | 1 recto – 44 recto |
| `gravius_card_patar_merged.pdf` | 1–102 | 44 verso – 144 verso |

PDF page 68 of the second scan is a second scan of PDF page 67 (both are stamped 230/231); it is left out. The book numbers its leaves (folios), printing the number on the right-hand page only; the labels name the folio and side as the book counts them: `folio_2r` is folio 2 recto (a right-hand page), `folio_1v` the left-hand page before it. Every word was then checked against the Utrecht University Library copy of the book. The scans are not distributed with the corpus.

The corpus has 2,953 records in printed order, each one block as the print sets it in both columns: a question, an answer, a heading or a paragraph. 2,952 carry the Dutch of the block; the other (s6832) is printed opposite a Dutch block that holds only a Bible reference. Each record's `source` attribute gives the first and last printed Siraya line (scan, PDF page, side, folio and line) and the Dutch column's page and lines, e.g. `beginning:pdf_page_12:left:folio_1v:line_9 to beginning:pdf_page_12:left:folio_1v:line_10; Dutch: B012L:15-17`.

Audio: None.

## Statistics

The table of word counts, audio, translations and glossing is generated from
`statistics/Siraya-Gravius-Christendoms_corpora_stats.csv` and appears on this corpus's page
on the [FormosanBank site](https://formosanbank.github.io/FormosanBank/).

## How to cite

If you use this corpus, or anything derived from it, in a publication, cite both
FormosanBank and:

- Gravius, Daniel. 1662. *'t Formulier des Christendoms.*

```bibtex
@book{gravius1662Formulier,
  author = {Gravius, Daniel},
  title = {'t Formulier des Christendoms},
  year = {1662}
}
```

## License

**License:** public domain
**Rights source:** TO BE CONFIRMED BY THE MAINTAINER

The book was printed in 1662. See the central [LICENSE.md](../../LICENSE.md) and [AI-USE-ADDENDUM.md](../../AI-USE-ADDENDUM.md) for FormosanBank's use terms.

## Notes and caveats

- Each record is one block of the print, not a sentence: a block may hold several sentences. In the original tier a word broken at the end of a printed line keeps its hyphen (`kama-do-an`). Brackets printed in the Siraya text are kept. Spacing around punctuation is made uniform, as in the Dutch: no space before `, ; : ? ! . )` and one space after `, ; :` (the print often sets a space before a mark when it spreads a line; `ki Alid ?` is written `ki Alid?`).
- The Dutch was transcribed block by block from the page images of the Utrecht University Library copy (`CodeAndDocs/dutch_blocks.tsv`). Blackletter long s and round r are written `s` and `r`, small capitals as capitals and the et-cetera sign as `&c.`; slashes, brackets and spelling are as printed; spacing is made uniform (`d'eerste`, one space after a full stop, none inside brackets). A word broken at a line end or at the foot of a page is joined; in roman type, where `-` is both the break sign and a hyphen, a line-end hyphen is dropped when the Dutch prints that word elsewhere without one. Running headers, catchwords, cross-reference letters such as `(a)`, verse numbers and margin notes are left out; the exception is 7 cross-references that name the letter in the sentence itself (`Siet Vrage 31. aen de letter (b).`, Siraya `... ka 31. patagh (b)`), where the letter is kept in both columns.
- The catechism repeats questions and answers; repeated blocks are kept as separate records.
- **POL-058:** Siraya has no standard orthography in `standards.csv`, so no orthography profile is extracted and none is compared.
- Siraya has no designated modern standard spelling. The standard tier is a copy of the original, except that a word broken across printed lines loses the break hyphen where the book prints that word unbroken only without it (1,110 hyphens in 873 records; the words are listed in `CodeAndDocs/standard_hyphens.tsv`). There is no phonology tier.

**POL-047 deviation:** after the shared `standardize.py --copy`, the corpus step `CodeAndDocs/standard_hyphens.py` drops those line-break hyphens from the standard tier (maintainer, 2026-12-14: "B: drop it in the standard tier where only the unhyphenated form is printed"). Siraya has no orthography profile, so there is no phonology step.

## Reproduction and processing

### How to reproduce

From a FormosanBank checkout, using its Python environment:

```bash
bash Corpora/Siraya-Gravius-Christendoms/CodeAndDocs/generate_xml.sh
```

From the development repository, with a FormosanBank checkout beside it (or set `FORMOSANBANK_ROOT`), run `bash CodeAndDocs/generate_xml.sh`.

The FormosanBank commit the published XML was last built with is recorded in
[CodeAndDocs/provenance.json](CodeAndDocs/provenance.json) (POL-052; provenance
only, a rebuild always runs the current tools).

The build reads only files in `CodeAndDocs/` and the shared FormosanBank tools: the frozen OCR reports and the page readings. It does not need the scans. It builds in a temporary folder and replaces `XML/` with the result, so a rerun on a clean checkout changes nothing.

### What each step does

`CodeAndDocs/generate_xml.sh` runs with `set -euo pipefail`, so any failing step stops the build. `FORMOSANBANK_ROOT` (default: two levels above the corpus folder if that holds `QC/`, otherwise a `FormosanBank` folder beside the corpus folder) chooses the shared tools, and `PYTHON` (default: that checkout's `.venv/bin/python3` if it exists, otherwise `python3`) the interpreter. The steps, in order:

1. **`CodeAndDocs/build_xml.py --from-report --xml <stage>/XML/Siraya/gravius_1662_formulier_des_christendoms.xml`** writes the records:
   - It reads the frozen OCR report `CodeAndDocs/extraction_report.csv` (8,231 OCR lines of the Siraya column, with scan, page, side and line) and `CodeAndDocs/rejected_lines.csv` (1,075 OCR lines that were not made records, with the reason in `flags`). These two reports are fixed by SHA-256 in `CodeAndDocs/frozen_ocr_manifest.sha256`.
   - It replaces each OCR line's text with its reading in `CodeAndDocs/page_readings.tsv`: a transcription of the printed line made by reading the scan word by word (8,231 rows; `⏎` marks a printed line break inside a record). The build stops if a row's `ocr_text` no longer matches the OCR line it replaces. The `note` column records what the reader saw and every later change to the line: spellings settled by how the word is spelled elsewhere in the corpus (listed in `CodeAndDocs/attestation_corrections.tsv`), changes made after comparing with the Utrecht copy (which undid 106 of the 218 spellings changed that way, where the print shows a different spelling; the table's `status` column marks them), and the maintainer's rulings on review pages (87 changes, listed with the ruling's words in `CodeAndDocs/review_corrections.tsv`). These two tables record changes already made in `page_readings.tsv`; the build does not read them.
   - It leaves out the 61 lines on the repeated scan page and the 111 lines the readers marked as page furniture (105 running headers, 3 catchwords, 2 lines holding only a Bible reference and 1 line of noise; a 106th running header is on the repeated page).
   - It adds 616 printed lines that the OCR missed or rejected, from `CodeAndDocs/page_reading_additions.tsv` (each with its reading, the record it follows, and a new id such as `s0032a`); their `source` attribute ends `restored: a printed line with no OCR record`. Seven rows of that table are not added: 4 catchwords and 3 lines on the repeated scan page. Folio 1 recto (PDF page 11 of the first scan, before the OCR's page range) comes entirely from this table: its 31 lines, in 7 rows with `insert_after` `(start)`, come before the first OCR record.
   - It moves 7 records whose OCR order differs from the printed order (`PLACE_BEFORE` in `build_xml.py`: s1352 before s1351, s2447 before s2446, s2750 before s2749, s3780 before s3779, s5410 before s5409, s6836 before s6835, s7783 before s7782), and splits 3 records in which the OCR joined two printed lines around another record (`SPLIT_AROUND`: s2094, s3174, s5919). The first printed line keeps the record's id; the later line becomes a new record after the one printed before it (s2093a, s3173a, s5918a), with `split: the later printed line(s) of …` in its `source`.
   - This gives 8,678 Siraya records (one or more printed lines each). It groups their 9,396 printed lines into the 2,953 blocks of `CodeAndDocs/dutch_blocks.tsv` (columns: the Siraya lines of the block, its kind, its Dutch, the Dutch column's page and lines, the reader's confidence, doubts and notes). The build stops unless the table uses every printed line once, in printed order.
   - It writes one S per block: the block's printed lines joined (a line-end hyphen is kept and joins the next line without a space) as `FORM kindOf="original"`, and the block's Dutch as `TRANSL xml:lang="nld"` with `notes="Dutch column, read from the Utrecht University Library copy"`. Each S takes the id of its first record.
2. **`QC/cleaning/apply_manual_edits.py --corpora_path <stage>/XML`** re-applies recorded hand edits; this corpus has none, so it does nothing.
3. **`QC/cleaning/clean_xml.py --corpora_path <stage>/XML --warnings_dir <stage>/reports`** normalizes Unicode and HTML entities and writes `[ ]` as `( )`; its warnings go to the temporary folder.
4. **`QC/utilities/standardize.py --corpora_path <stage>/XML --copy`** adds a `FORM kindOf="standard"` to every S as an exact copy of the original `FORM`.
5. **`CodeAndDocs/standard_hyphens.py --xml <same file>`** (the deviation above) finds every word broken across printed lines, and drops the break hyphen in the standard tier where the corpus prints the word unbroken only without that hyphen. It writes the changed words to `CodeAndDocs/standard_hyphens.tsv` (columns `printed_broken`, `standard`).
6. No phonology step: there is no Siraya orthography profile.
7. **Install.** `XML/` is deleted and replaced by the staged `XML/`.
8. **Provenance.** The FormosanBank checkout's `HEAD` commit is written to [CodeAndDocs/provenance.json](CodeAndDocs/provenance.json).

`CodeAndDocs/tests/test_gravius_pipeline.py` checks the result: every OCR line is a record or rejected with a reason, the record set and order described above, the 2,953 blocks and their Dutch, and that the standard tier is the original less 1,110 line-break hyphens. Its scan-hash check runs only when the scans are present. `CodeAndDocs/audit_source_alignment.py` writes `CodeAndDocs/source_alignment_audit.csv` and `.md`: for every record, that its text is inside the S of its block, in printed order; for every S, that its original is its printed lines joined, that its standard tier differs only by dropped line-break hyphens, its source range, and its Dutch against `dutch_blocks.tsv`.

How the frozen reports were made (not part of the build; it needs the scans): `build_xml.py` without `--from-report` cropped the Siraya columns and read them with Apple Vision (`CodeAndDocs/vision_ocr.swift`) or Tesseract. The Dutch column was not OCR'd for the build: it was read from the page images into `CodeAndDocs/dutch_blocks.tsv`.

## Development repository

Not ported: `CodeAndDocs/run_qc_pipeline.sh` (runs `generate_xml.sh`, then the audit, the FormosanBank validators, the tests and ruff, writing logs to `logs/<run id>/`) and `scripts/reproduce.sh` (runs it twice and compares the outputs). `CodeAndDocs/qc_summary.md` holds the last QC results.

Basecamp card: <https://app.basecamp.com/3340659/buckets/31258415/card_tables/cards/8788920923>
