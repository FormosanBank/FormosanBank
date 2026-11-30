# Source Alignment Audit

This audit checks `CodeAndDocs/extraction_report.csv` and
`CodeAndDocs/rejected_lines.csv` against the generated XML, with the
student's review and the maintainer's adjudication applied
(`CodeAndDocs/apply_review.py`; rows it changed carry `reviewed_change`).
It verifies retained-row presence, source provenance strings, original FORM text,
alternate FORM preservation, standard tier count, PHON count, and rejected-row accounting.
Mixed-content `[UNCLEAR]` report markers are compared to inline XML `<UNCLEAR/>`.

## Results

- Retained extraction rows checked: 270
- Rejected rows checked: 4
- Audit failures: 0

## Manual Source Spot Checks

- PDF page 290 / dissertation page 271 confirms the Pear Story opening and preserves source `???` as inline `<UNCLEAR/>` without creating false sentence boundaries.
- PDF pages 291-292 / dissertation pages 272-273 confirm Frog Story continuity across the physical page break.
- PDF pages 293-295 / dissertation pages 274-276 confirm game 1 speaker labels, source repetitions, and uncertain readings.
- PDF pages 296-298 / dissertation pages 277-279 confirm game 13 speaker labels, repeated turns, and fully unclear utterances.
- The source `ga/hega(??)` reading is primary `ga` plus alternate `hega`; FORM notes retain the source uncertainty on `hega` and the earlier `ay(??)` reading.

## Output

- `CodeAndDocs/source_alignment_audit.csv`
