# ILRDF Little Prince and Talking Leaf

**Languages:** 15 Formosan languages (Amis, Atayal, Bunun, Kanakanavu, Kavalan, Paiwan, Puyuma, Rukai, Saaroa, Saisiyat, Sakizaya, Seediq, Truku, Tsou, Yami). Thao is not in the source.

Two children's books in parallel translation, each sentence paired with the same Mandarin in every language, from the reading pages of the Indigenous Languages Research and Development Foundation (ILRDF, 原住民族語言研究發展基金會):

| Book | Sentences per language | Languages | S total |
| --- | --- | --- | --- |
| The Little Prince (children's edition) | 64, plus the title as S 0 | 15 | 975 |
| The Talking Leaf | 147 | 15 | 2,202 (Atayal S1, S70 and S75 left out; Atayal S76 published as S75b) |

## Languages and dialects

One XML file per book and language: `XML/<Language>/<Book>_<Language>.xml` (`LittlePrince`, `TalkingLeaf`), 30 files.

The source pages do not record dialects; ILRDF named them for us (2026-12-14). Each file's `dialect` is FormosanBank's name for the dialect ILRDF gave:

| Language | The Little Prince | The Talking Leaf |
|---|---|---|
| Amis | Xiuguluan (ILRDF: Siukulan) | Southern (ILRDF: Nanshi) |
| Atayal | Sekolik (ILRDF: Squliq) | Sekolik (ILRDF: Squliq) |
| Bunun | Junqun (ILRDF: Isbukun) | Junqun (ILRDF: Isbukun) |
| Paiwan | `unknown` (ILRDF has no record of it) | Central |
| Puyuma | Nanwang | Xiqun (ILRDF: Ulivelivek, Chulu) |
| Rukai | Wutai (ILRDF: Budai) | Wutai (ILRDF: Budai) |
| Seediq | Tegudaya (ILRDF: Tgdaya) | Tegudaya (ILRDF: Tgdaya) |

The single-dialect languages carry the language name (`Kanakanavu`, `Kavalan`, `Saaroa`, `Saisiyat`, `Sakizaya`, `Tsou`, `Yami`), and Truku carries `dialect="Truku"` with `xml:lang="trv"` (the code shared with Seediq; the Seediq files are `trv` with the Tegudaya dialect).

## Source

The source pages are `https://ilrdc.tw/research/reading/announce.php?lid=N`, one page per language (`lid` 1–16; `lid=4`, Thao, is absent). The maintainer downloaded them on 2026-12-12 into the four files committed under `CodeAndDocs/source/`:

| File | What it is |
| --- | --- |
| `little_prince_formosan_ILRDC2015.json` | The Little Prince: per language, the Formosan title, the translator, the page URL and 64 rows (`id`, `para`, `ab` = Formosan, `zh` = Mandarin) |
| `little_prince_formosan_ILRDC2015.csv` | The same 960 rows flattened (one row per sentence); not read by the build |
| `talking_leaves_formosan_ILRDC.json` | The Talking Leaf: per language, the page URL and 147 rows (`sentence_no`, `paragraph`, `source_span_id`, `formosan`, `mandarin`) |
| `talking_leaves_formosan_ILRDC.csv` | The same 2,205 rows flattened; not read by the build |

The site is not reachable from the build container, so the download script is not in this repository. The test suite checks that each CSV carries exactly the JSON's rows.

## Statistics

The table of word counts, audio, translations and glossing is generated from
`statistics/ILRDF_LittlePrinceTalkingLeaf_corpora_stats.csv` and appears on this corpus's page
on the [FormosanBank site](https://formosanbank.github.io/FormosanBank/).

## How to cite

If you use this corpus, or anything derived from it, in a publication, cite both
FormosanBank and the book in the language you use.

Each TEXT carries its own `citation` and `BibTeX_citation`, naming ILRDF, the year (The Little Prince 2015, The Talking Leaf 2016), the book, the language, the page URL, and for The Little Prince the Formosan title and the translator. For example:

> Indigenous Languages Research and Development Foundation (原住民族語言研究發展基金會). (2016). The Talking Leaf [Saisiyat translation]. https://ilrdc.tw/research/reading/announce.php?lid=3

## License

**License:** CC BY-NC-SA 4.0
**Rights source:** the Indigenous Languages Research and Development Foundation (ILRDF, 原住民族語言研究發展基金會), 2026-09-09; evidence: ask maintainer

ILRDF gave FormosanBank permission to publish these translations under CC BY-NC-SA 4.0 (2026-09-09).

## Notes and caveats

- **Atayal Talking Leaf has gaps.** In the source, Atayal S1 repeats the title (S14), S70 repeats S69 and S75 repeats S74, so the Atayal translations of those three sentences are missing; they are left out. Atayal S76 names Sally (Sali), whom every other language that names her does so in S75, so it is published as `S id="75b"` with the Mandarin of S75 and S76 together; the Atayal file therefore has no S76. All other sentences in all 30 files are paired with their own Mandarin: checked by sentence length against the other languages, by numbers, and by names (Talking Leaf).
- **Notes and glosses in the Formosan text.** Some translators put the Chinese term in parentheses after a word, e.g. Amis `lien-he-kuo(聯合國)`, Seediq `(日)` after Japanese loans. These glosses are kept in the original tier and left out of the standard tier and its IPA. The Tsou translator's note in The Little Prince S31 (in Chinese, saying the numbers could not be put into Tsou) is in the `notes` attribute of both FORMs, not in their text.

## Reproduction and processing

### How to reproduce

```bash
bash Corpora/ILRDF_LittlePrinceTalkingLeaf/CodeAndDocs/generate_xml.sh
```

The FormosanBank commit the published XML was last built with is recorded in
[CodeAndDocs/provenance.json](CodeAndDocs/provenance.json) (POL-052; provenance
only, a rebuild always runs the current tools).

`FORMOSANBANK_ROOT` names the FormosanBank checkout (default: the checkout this corpus sits in), and `PYTHON` the interpreter (default: that checkout's `.venv`). Always use the current FormosanBank checkout; the build records the commit it used in [CodeAndDocs/provenance.json](CodeAndDocs/provenance.json) and never checks it.

The files in `CodeAndDocs/`:

| File | Purpose |
| --- | --- |
| `generate_xml.sh` | The one entry point (POL-047): builds in a staging folder, installs into `XML/`, writes `provenance.json` |
| `generate_xml.py` | Reads the two JSON files and the decision tables and writes the original tier (FORM `kindOf="original"` and the Mandarin TRANSL) |
| `decisions/source_decisions.tsv` | The maintainer's per-sentence decisions (leave out a sentence, drop a translation, delete or replace a string, move a string into FORM/@notes, join a source line break, renumber a sentence, add another row's Mandarin), each with the source text it expects, the reason and the ruling; the build stops if the source no longer matches |
| `decisions/dialect_assignments.tsv` | TEXT/@dialect for each file whose dialect ILRDF named (13 of the 14 multi-dialect files; Little Prince Paiwan has none) |
| `decisions/standard_keep_parentheses.tsv` | Chinese parenthetical groups that stay in the standard tier (the number units `(億)` and `(萬)` in Talking Leaf Saisiyat S3), each with the count it expects and the ruling |
| `scripts/copy_notes_to_standard.py` | Gives the standard FORM the original FORM's `notes` |
| `scripts/remove_standard_cjk_annotations.py` | Removes Chinese-only parenthetical glosses from the standard tier and rewrites its IPA; copied from `Corpora/Presidential_Apologies/CodeAndDocs/scripts/`, with an added `--keep` table |
| `rejected.tsv` | Source rows the build leaves out, with the reason (written by the build) |
| `tests/test_source_accounting.py` | Every source row and Little Prince title is published or rejected; the CSVs equal the JSON; the original tier keeps every letter of the source |
| `provenance.json` | The FormosanBank commit the last build used (written by the build; never edited by hand) |

### What each step does

1. `generate_xml.py --source CodeAndDocs/source --out <stage>/XML --rejected CodeAndDocs/rejected.tsv --decisions CodeAndDocs/decisions`: one TEXT per book and language. `S/@id` is the sentence's position within the language (1–64, 1–147), so sentence N is the same sentence in every language. Each Little Prince file also gets `S id="0"`: the book's title in that language (the source's `title_ab`), with the Mandarin 小王子. The Formosan text and the Mandarin are taken as given except that runs of whitespace, including the source's line breaks, become one space. The source's paragraph numbers are not kept. It then applies `decisions/source_decisions.tsv`:
   - Talking Leaf Atayal S1 is left out (it repeats the title, S14, against the Mandarin 編譯的話), and listed in `rejected.tsv`.
   - Talking Leaf Atayal S70 (a copy of S69) and S75 (a copy of S74) are left out. Atayal S76 is published as `S id="75b"`, its TRANSL the Mandarin of S75 followed by that of S76 (actions `renumber` and `prepend_translation_from`).
   - Talking Leaf Yami S1 keeps its Formosan text but has no Mandarin: 編譯的話 is not its translation.
   - Talking Leaf Amis S12 (a timeline) loses its 17 `**` list bullets.
   - Little Prince Tsou S31: the translator's Chinese note moves from the FORM text into FORM/@notes, prefixed `Translator's note: `.
   - Little Prince Saaroa: 17 of the source's 51 line breaks between two letters fall inside a word and are joined (e.g. `kapita⏎nʉna` → `kapitanʉna`); the other 34 become spaces. A break is joined where the joined word is attested in the ILRDF Saaroa dictionary or other FormosanBank Saaroa text and the evidence favours one word over two (each row in the table gives the counts). These rows are applied to the raw text, before line breaks become spaces.
   - Talking Leaf Bunun S126: the doubled single quotes `‘’patasan … sasaipuk’’at` are double quotes, with the missing space before the word `at`: `“patasan … sasaipuk” at`.
   - Six dashes that are punctuation touching the word before them get a space on each side, so the cleaner leaves a free-standing `-` instead of a hyphenated word: Talking Leaf S17 in Rukai, Kanakanavu, Truku and Sakizaya (twice; the dashes around the list of five tribes), and Little Prince Saisiyat S30 `Sa’--`.
   - Little Prince Yami S36: the source's first letter is a full-width `Ｍ` (U+FF2D); it becomes `M` (`Manakenakem`, as S37 and S62 spell the word), so the IPA reads it.
2. `apply_manual_edits.py`: no-op (there is no `manual_edits.xml`).
3. `clean_xml.py`: the shared cleaner. In this corpus it turns typographic apostrophes and quotes into ASCII (3,667 `’` → `'`), full-width punctuation into ASCII, every dash into `-`, `!!` into `!`, and in the Mandarin makes `＂` the only double quote.
4. `standardize.py --copy`: the standard tier is a copy of the original tier; the books are written in the official orthography (Ortho113). Exceptions: three files are written in Ortho94, so their standard tier goes through the shared `Orthographies/ConversionTables/<Language>_94_113.tsv`: Little Prince Puyuma (Nanwang; `lr` becomes `ll`, 58 of its 65 sentences change), Little Prince Amis (Xiuguluan; `u` becomes `o`, one word in S6: `cu` → `co`) and Talking Leaf Kavalan (the table is empty, so its standard tier is unchanged). Tsou runs with `--tsv_path Orthographies/ConversionTables/Tsou_113_113.tsv` instead, which converts `x` typed for `ʉ` and removes accents; its two files have neither, so their standard tier is still an exact copy.
   - 4a. `scripts/copy_notes_to_standard.py`: the standard FORM of Tsou S31 gets the same `notes`.
5. `add_phonology.py --orthography Ortho113`: IPA for both tiers. The dialect selects the Ortho113 table column; Little Prince Paiwan, whose dialect is `unknown`, uses the `default` column. The original tier of the three Ortho94 files uses the Ortho94 table. In Talking Leaf Kavalan that leaves `c` and `g` unmapped (`*` in the IPA) in English names and Mandarin loanwords (`Cherokee`, `George`, `yencumin`), which Ortho94 Kavalan does not write.
   - 5a. `scripts/remove_standard_cjk_annotations.py --formosanbank-root <FB>`: removes the Chinese-only parenthetical glosses from the standard tier and rewrites the IPA without them. A group counts only if it holds a Chinese character and no Latin letter, so mixed glosses such as `(State of Tennessee田納西州)` stay. `--keep decisions/standard_keep_parentheses.tsv` spares the number units `(億)` and `(萬)` in Talking Leaf Saisiyat S3 (`3(億)7 siyen ban(萬)`, 370 million), which are part of the number, not glosses.

**POL-047 deviation:** two corpus-local steps run after the shared ones. `copy_notes_to_standard.py` runs after `standardize.py`, because `--copy` writes only the FORM's text and the Tsou note belongs on both tiers. `remove_standard_cjk_annotations.py` runs after `add_phonology.py`, because it rewrites the standard IPA; it is the script Presidential_Apologies uses for the same purpose.
