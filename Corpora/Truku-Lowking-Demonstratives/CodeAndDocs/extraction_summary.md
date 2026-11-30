# Extraction Summary

Total XML sentence records: 660
Raw non-appendix source records before consolidation: 411
Non-appendix records: 390
Appendix records: 270
Consolidated main-text source occurrences: 21
Appendix lines that repeat an earlier line (kept, lettered ids): 25
Appendix Mandarin-only turns (kept, lettered ids): 12
Rejected lines: 4
Records with Chinese translations: 344
Records with English translations: 9
Segmented word records: 3516
Morpheme records: 3258
Morpheme glosses: 3258
Word glosses: 2723
Records with unequal source segmentation/gloss token counts preserved in review sidecars: 38

## Retained Records By Source

- `frog_story_004`: 67
- `game_design_001`: 87
- `game_design_013`: 82
- `pear_story_001`: 34

## Notes

- Primary extraction uses the embedded PDF text layer with `pdftotext -layout`; the complete inventory independently compares MuPDF structured text, and 40 distributed records were checked with local Tesseract OCR and rendered page images.
- Scope covers the Truku abstract, numbered Truku examples, source paradigms and tables, inline prose examples, and Appendix B/C transcripts.
- Main-text records preserve natural forms, source segmentation, Chinese word and morpheme glosses, and every aligned Chinese or English free translation.
- When source segmentation and gloss rows have unequal token counts, the generator does not guess an alignment: aligned surface/segmentation words are retained and the exact full source segmentation and gloss strings are preserved in the review CSVs.
- Line-numbered discourse examples are paired by speaker and turn; prosodic pauses remain in the intermediate report but are excluded from word/morpheme token alignment.
- Narrative uncertainty markers are protected before sentence splitting so they do not create false boundaries.
- Narrative records use page spans when one extracted sentence crosses a physical page boundary.
- Chinese task prompts and parenthetical timing notes are removed from FORM; transcription uncertainty is preserved as `<UNCLEAR/>`.
- Texts and dialogues are not folded: every printed appendix line, repeats and Mandarin-only turns included, is its own record in `CodeAndDocs/extraction_report.csv`, in printed order, with its S id.
- Unknown `??`/`???` spans are preserved inline as `<UNCLEAR/>`; tentative source readings such as `word(??)` are retained and annotated on FORM.
- The parsed source line and page metadata are preserved in `CodeAndDocs/extraction_report.csv` for review.

## Outputs

- XML: `XML/Truku/lowking_2019_truku_demonstratives.xml`
- Main linguistic records: `CodeAndDocs/linguistic_records.csv`
- Exact interlinear tiers: `CodeAndDocs/interlinear_tiers.csv`
- Interlinear review queue: `CodeAndDocs/interlinear_alignment_review.csv`
- Retained-line report: `CodeAndDocs/extraction_report.csv`
- Rejected-line report: `CodeAndDocs/rejected_lines.csv`
- Consolidated main-text occurrences: `CodeAndDocs/main_consolidated_occurrences.csv`
