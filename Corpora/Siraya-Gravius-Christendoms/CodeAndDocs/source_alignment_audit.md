# Source Alignment Audit

This report checks `CodeAndDocs/extraction_report.csv`, `page_readings.tsv`, `page_reading_additions.tsv` and `dutch_blocks.tsv` against the generated XML.
Each S is one block of the printed page (a question, an answer, a heading or a paragraph), as `dutch_blocks.tsv` groups the printed lines (maintainer, 2026-12-14, review page round 7: "A: one record per block").
For every OCR record and every restored printed line it checks that the record's text is inside the S that lists it, in printed order; that OCR records on the repeated scan page (continuation PDF page 68) and page-furniture records are in no S; and that the S originals, read in order, hold every character of the records and nothing else.
For every S it checks the source range (first to last record), the Dutch TRANSL against `dutch_blocks.tsv`, and that the standard tier is the original with only line-break hyphens left out, with no PHON.

## Results

- Records audited: 8850 (OCR records kept: 8059; left out: 172; restored or split-off printed lines: 619)
- XML S (blocks): 2953; with a Dutch TRANSL: 2952
- Block kinds in dutch_blocks.tsv: question 1121, answer 1120, prose 362, heading 289, other 61
- Line-break hyphens left out of the standard tier: 1110, in 873 S
- Rejected OCR rows retained for review: 1075
- Repeated normalized source occurrences explicitly audited: 213
- Total OCR rows accounted for: 9306
- OCR records carrying OCR review flags (kept in extraction_report.csv; every line was since read from the page image): 3623
- Record audit failures: 0
- Block failures: 0
- Source-accounting failures: 0

## Page Coverage

- Expected source-column crops audited: 289
- Crops with zero retained rows: 0
- Retained rows per crop: min 19, median 29, max 35

## Output

- `CodeAndDocs/source_alignment_audit.csv`
- `CodeAndDocs/source_coverage_by_page.csv`
- `CodeAndDocs/source_spotcheck_samples.md`
