# Source Spot Checks

Result: **40/40 checks passed**; 0 individual failures.

The sample contains 30 main-text records and 10 appendix records distributed from PDF page 23 through 298.

Each check compares the manually transcribed source text and exact PDF locator with the extraction report and generated XML. Main-text checks also verify source segmentation, gloss, translation, and W/M tier presence; appendix checks include uncertainty and alternate readings.

| Check | PDF / printed page | Source item | XML ID | Category | Result |
|---:|---|---|---|---|---|
| 1 | 23 / 4 | table 1-1 | `table1_1_niyi` | table_entry | pass |
| 2 | 23 / 4 | table 1-1 | `table1_1_gaga` | table_entry | pass |
| 3 | 23 / 4 | table 1-1 | `table1_1_kiya` | table_entry | pass |
| 4 | 24 / 5 | table 1-1 | `table1_1_hini_adverbial` | table_entry | pass |
| 5 | 24 / 5 | table 1-1 | `table1_1_hini_attributive` | table_entry | pass |
| 6 | 24 / 5 | table 1-1 | `table1_1_kehaya` | table_entry | pass |
| 7 | 24 / 5 | table 1-1 | `table1_1_kehenu` | table_entry | pass |
| 8 | 24 / 5 | table 1-1 | `table1_1_kehaw` | table_entry | pass |
| 9 | 24 / 5 | table 1-1 | `table1_1_kesaw` | table_entry | pass |
| 10 | 27 / 8 | 2 | `ex002_r1` | numbered_igt | pass |
| 11 | 36 / 17 | 5 | `ex005_a` | numbered_igt | pass |
| 12 | 38 / 19 | 7 | `ex007_r1` | numbered_igt | pass |
| 13 | 45 / 26 | 13 | `ex013_b` | numbered_igt | pass |
| 14 | 57 / 38 | 21 | `ex021_turn03` | dialogue_igt | pass |
| 15 | 74 / 55 | 29 | `ex029_a` | numbered_igt | pass |
| 16 | 79 / 60 | 35 | `ex035_r2` | numbered_igt | pass |
| 17 | 84 / 65 | 41 | `ex041_turn02` | dialogue_igt | pass |
| 18 | 92 / 73 | 48 | `ex048_r3` | numbered_igt | pass |
| 19 | 100 / 81 | 56 | `ex056_turn01` | dialogue_igt | pass |
| 20 | 119 / 100 | 71 | `ex071_r1` | numbered_igt | pass |
| 21 | 122 / 103 | 73 | `ex073_r1` | numbered_igt | pass |
| 22 | 141 / 122 | 91 | `ex091_b` | numbered_igt | pass |
| 23 | 173 / 154 | 116 | `ex116_turn01` | dialogue_igt | pass |
| 24 | 176 / 157 | 120 | `ex120_turn02` | dialogue_igt | pass |
| 25 | 180 / 161 | 123 | `ex123_turn05` | dialogue_igt | pass |
| 26 | 200 / 181 | 142 | `ex142_turn05` | dialogue_igt | pass |
| 27 | 213 / 194 | 148 | `ex148_b` | numbered_igt | pass |
| 28 | 219 / 200 | 155 | `ex155_turn01` | dialogue_igt | pass |
| 29 | 235 / 216 | 168 | `ex168_r5` | numbered_igt | pass |
| 30 | 243 / 224 | 174 | `ex174_r1` | numbered_igt | pass |
| 31 | 290 / 271 | appendix B Pear Story 001 | `appendix_s0001` | appendix_narrative | pass |
| 32 | 290 / 271 | appendix B Pear Story 001 | `appendix_s0009` | appendix_unclear | pass |
| 33 | 291 / 272 | appendix B/C boundary | `appendix_s0035` | appendix_narrative | pass |
| 34 | 293 / 274 | appendix C game 001 | `appendix_s0102` | appendix_dialogue | pass |
| 35 | 294 / 275 | appendix C game 001 | `appendix_s0151` | appendix_unclear | pass |
| 36 | 295 / 276 | appendix C game 001 | `appendix_s0164` | appendix_alternate | pass |
| 37 | 296 / 277 | appendix C game 013 | `appendix_s0179` | appendix_dialogue | pass |
| 38 | 296 / 277 | appendix C game 013 | `appendix_s0202` | appendix_dialogue | pass |
| 39 | 297 / 278 | appendix C game 013 | `appendix_s0221` | appendix_unclear | pass |
| 40 | 298 / 279 | appendix C game 013 | `appendix_s0233` | appendix_dialogue | pass |

The `ocr_comparison` column in `CodeAndDocs/source_spot_checks.csv` records the independent text/image comparison used for each item.
