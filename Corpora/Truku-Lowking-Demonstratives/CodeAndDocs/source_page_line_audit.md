# Source Page-Line Audit

This audit classifies every nonblank `pdftotext -layout` line on PDF pages 290-298,
covering the Appendix B/C transcript scope. Transcript lines must either be represented
by retained XML rows, mapped to a canonical repeated XML row, or logged with a supported rejection reason.

## Results

- Nonblank source lines checked: 286
- Audit failures: 0

## Lines By PDF Page

- 290: 37
- 291: 36
- 292: 29
- 293: 37
- 294: 39
- 295: 21
- 296: 38
- 297: 39
- 298: 10

## Lines By Classification

- `appendix_or_table_header`: 16
- `game_dialogue_line`: 173
- `narrative_transcript_line`: 84
- `page_number`: 9
- `section_header`: 4

## Lines By Disposition

- `covered_by_extracted_sentences`: 84
- `non_transcript`: 29
- `rejected_line_logged`: 4
- `retained_in_xml`: 169

## Output

- `CodeAndDocs/source_page_line_audit.csv`
