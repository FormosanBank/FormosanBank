# QC summary

- Run: 2026-12-15, `FROZEN_OCR=1 CodeAndDocs/run_qc_pipeline.sh` (logs in the ignored `logs/final-20261215/`)
- FormosanBank commit used (recorded in `CodeAndDocs/provenance.json`; never required): `fe263a35e70c2c04afb3eb6ac0ba0f15ca62658f`

## Output

- `XML/Siraya/gravius_1662_formulier_des_christendoms.xml` (built by `CodeAndDocs/generate_xml.sh`): 2,953 S, one per block of the print (a question, an answer, a heading or a paragraph); 2,952 Dutch (`nld`) TRANSL; each S has one original FORM and one standard FORM; no PHON, W or M.
- Original tier: the block's printed Siraya lines, joined. Each line is the word-by-word reading from the page images (`page_readings.tsv`, `page_reading_additions.tsv`), checked against the Utrecht copy, with the maintainer's review-page rulings (`review_corrections.tsv`) and the attestation rule (`attestation_corrections.tsv`) applied; spacing around punctuation made uniform by the build (no space before `, ; : ? ! . )`, one after `, ; :`; review page round 11; 104 S).
- Records: 8,231 OCR records, less 61 on continuation PDF page 68 (a second photograph of page 67) and 111 page-furniture records, plus 616 printed lines the OCR missed (`page_reading_additions.tsv`; 31 of them are folio 1 recto, before the OCR's page range) and 3 lines split off glued records; 7 records moved to their printed place. These 8,678 records hold 9,396 printed lines, grouped into the 2,953 blocks of `dutch_blocks.tsv`.
- Dutch tier: the Dutch column read block by block from the page images of the Utrecht copy (`dutch_blocks.tsv`); review pages rounds 8 to 10 applied (cross-reference letters left out, except in the 7 blocks where the sentence names the letter, kept in both columns; uniform spacing; line-end hyphens joined in roman and blackletter; 24 doubtful words settled).
- Standard tier: a copy of the original less 1,110 line-break hyphens in 873 S (`standard_hyphens.py`; the 545 words are in `standard_hyphens.tsv`).

## Checks

- `generate_xml.sh` run twice: identical XML (SHA-256 `b9577224…`) and no other file changed.
- Source alignment audit: 8,850 record rows (8,059 OCR records kept, 172 left out, 616 restored, 3 split), 0 failures; 2,953 blocks, 0 failures (original = printed lines joined, standard differs only by dropped line-break hyphens, source range, Dutch = `dutch_blocks.tsv`).
- `validate_xml`: no findings.
- `validate_text`: 0 HARD; 10,647 SOFT.
  - In the Dutch: V122 slashes 2,342 (the Dutch comma, as printed) and parentheses 125 + 125.
  - In the Siraya: V116 non-ASCII letters 5,259 (mostly `æ` 4,357, `â` 333, `ä` 180); V122 parentheses 248 + 248 (124 + 124 on each tier); V133 hyphens in the standard tier 2,300.
- `validate_duplicate_sentences` (original tier): 0 HARD; 55 SOFT groups (420 S). The catechism repeats its questions and answers, so the build keeps repeated blocks.
- Unit tests (`CodeAndDocs/tests/`): 7 pass, one of them checking the punctuation spacing in every FORM (the 3 tests of the deleted Dutch OCR reports went with them).
- Ruff (`CodeAndDocs/`): all checks passed.
