# Extraction Summary

Source PDFs processed: 2
Render DPI: 300
OCR backend: vision
Retained source records: 8231
Rejected OCR lines: 1075
Rejected repeated normalized source lines: 213
Retained records with review flags: 3623
Retained records with possible Dutch residue: 43

## Retained Records By Source

- `beginning`: 2465
- `patar_continuation`: 5766

## Notes

- PDF text extraction returned only page breaks, so extraction uses rendered page images.
- The first source PDF is processed from PDF page 12 through 54, folios 1 verso to 44 recto.
- The continuation PDF is processed from PDF page 1 through 102, folios 44 verso to 144 verso (the right side of page 102 is the Dutch register and is skipped).
- The final continuation spread's right crop is a Dutch register/index page and is intentionally skipped.
- This stage OCRs only the Siraya column; the Dutch comes from `dutch_blocks.tsv`, read from the page images.
- The filter is intentionally conservative and rejects Dutch/front-matter/noise lines for review.
- The frozen OCR reports were made when the filter also rejected a line repeating an earlier one (flag `duplicate_normalized_source_line`). That step is gone: the catechism repeats its questions and answers. Those lines, and the other printed lines with no OCR record, are restored from `page_reading_additions.tsv`.
- Continuation PDF page 68 photographs the spread of page 67 a second time; it is skipped and takes no folio. The `source` labels name the folio the book prints (on the right-hand page only): `folio_2r` is folio 2 recto, `folio_1v` the left-hand page before it. The `printed_page` column of the frozen reports counts pages from the scan and is not printed in the book.
- Running headers, catchwords and records holding only OCR noise or a margin Bible reference are left out of the XML (their readings are kept in `page_readings.tsv`).

## Outputs

- XML: `XML/Siraya/gravius_1662_formulier_des_christendoms.xml`
- Retained-line report: `CodeAndDocs/extraction_report.csv`
- Rejected-line report: `CodeAndDocs/rejected_lines.csv`
