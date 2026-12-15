# ILRDF toʉsvʉsvʉtʉ and Kita!

Two magazines of the Indigenous Languages Research and Development Foundation (ILRDF, 財團法人原住民族語言研究發展基金會), each article printed in a Formosan language with its Mandarin translation: *toʉsvʉsvʉtʉ* 談論雜誌 (4 issues, 2022–2024; feature articles) and *Kita!說族語* 族語學習型刊物 (3 issues, 2025–2026; language-learning units). 108 files, 4,651 sentences in 16 languages, 1,055 of them also with English, and 54 article recordings.

## Languages and dialects

Each article's language and dialect are the ones it prints in its heading near the top of its first page (the language's own name, then the Chinese name, e.g. `kari Truku 太魯閣語`, `lrekai zoko wathakongadavadavane 多納魯凱語`). Four articles print no heading (`kita_01_007`, `tsvt_01_009`, `tsvt_01_012`, `tsvt_03_019`); their language comes from the article text.

| Language | `xml:lang` | Dialects (`dialect`), files / sentences |
|---|---|---|
| Amis | `ami` | Coastal 1 / 45, Malan 1 / 74, Southern 3 / 99, Xiuguluan 4 / 144 |
| Atayal | `tay` | FourSeasons 5 / 172, Sekolik 3 / 114, Wenshui 2 / 89 |
| Bunun | `bnn` | Junqun 2 / 63, Kaqun 4 / 191, Luanqun 1 / 45 |
| Kanakanavu | `xnb` | Kanakanavu 4 / 160 |
| Kavalan | `ckv` | Kavalan 7 / 262 |
| Paiwan | `pwn` | Central 1 / 70, Eastern 2 / 148, Northern 3 / 95, Southern 1 / 80 |
| Puyuma | `pyu` | Jianhe 2 / 106, Nanwang 3 / 97, Xiqun 1 / 39 |
| Rukai | `dru` | Dawu 3 / 127, Dona 2 / 120, Maolin 1 / 116, Wanshan 2 / 61, Wutai 1 / 74 |
| Saaroa | `sxr` | Saaroa 4 / 149 |
| Saisiyat | `xsy` | Saisiyat 6 / 238 |
| Sakizaya | `szy` | Sakizaya 6 / 290 |
| Seediq | `trv` | DeluValley 3 / 163, Duda 1 / 34, Tegudaya 2 / 134 |
| Thao | `ssf` | Thao 7 / 282 |
| Truku | `trv` | Truku 6 / 283 |
| Tsou | `tsu` | Tsou 9 / 294 |
| Yami | `tao` | Yami 5 / 193 |

The files are of three kinds:

- **Articles (95 files, 4,374 sentences).** One file per magazine article, including front matter (issue 4's dedication and contents, issue 3's staff page), `XML/<Language>/ILRDF_<magazine>_<issue>_<article>_<language>[_<dialect>].xml` (e.g. `ILRDF_Kita_03_005_paiwan_northern`). Sentences are in print order.
- **Tsou section names (3 of the 9 Tsou files).** toʉsvʉsvʉtʉ prints its section names in Tsou on the pages of articles in every language (`’oyona yahioa 工作站` in a Bunun article). They are Tsou, so they are not filed in the article they appear in: `ILRDF_Tousvusvutu_01_000_tsou` (44 sentences), `_03_000_tsou` (57) and `_04_000_tsou` (35) hold every printed occurrence in page order, each beginning with the seven names on its contents page. Issue 1's running headers print the Tsou name without Chinese; their Chinese is the one the contents page prints beside the same name. Issue 2 prints no Tsou section names. Only issue 4 says that the magazine's name, cover text and contents are in Tsou (p. 4: 《toʉsvʉsvʉtʉ》為鄒語談論之意，本刊物名稱、封面文字與目錄皆以鄒語呈現).
- **Dictionaries (10 files, 141 entries).** Twelve articles print a box of ten vocabulary words (單字銀行, 本篇詞彙). These are entries of dictionary files (`dictionary="yes"`, POL-065), one per language and dialect with both magazines together, `ILRDF_Vocabulary_<language>[_<dialect>]`: Kavalan and Thao have two boxes (20 entries); Amis Southern (file `amis_nanshi`), Atayal FourSeasons (file `atayal_cquliq`), Bunun Kaqun, Paiwan Northern, Rukai Dawu, Rukai Wanshan, Saisiyat and Sakizaya one (10). Entries follow the box's printed numbering. A Chinese gloss that lists several senses with 、 is one TRANSL per sense, all but the first `ver="alt"`. Kita 3's boxes (Paiwan Northern, Rukai Wanshan, Thao) print each word's root in colour: those 30 entries carry `original_root` and `root_id`, and a root that is not itself an entry has an entry of its own with a FORM only (21 such entries, at the end of their files).

## Source

The ILRDF e-books (flipbooks) of the seven issues, retrieved 2026-05-14:

| Magazine | Issue | Year | E-book |
|---|---|---|---|
| toʉsvʉsvʉtʉ | 1 | 2022 | https://www.ilrdf.org.tw/webpage/toxsvxsvxtx01/ |
| toʉsvʉsvʉtʉ | 2 | 2023 | https://www.ilrdf.org.tw/webpage/toxsvxsvxtx02/ |
| toʉsvʉsvʉtʉ | 3 | 2023 | https://www.ilrdf.org.tw/webpage/toxsvxsvxtx03/ |
| toʉsvʉsvʉtʉ | 4 | 2024 | https://www.ilrdf.org.tw/webpage/toxsvxsvxtx04/ |
| Kita!說族語 | 1 | 2025 | https://www.ilrdf.org.tw/webpage/Kita1/ |
| Kita!說族語 | 2 | 2025 | https://www.ilrdf.org.tw/webpage/Kita2/ |
| Kita!說族語 | 3 | 2026 | https://www.ilrdf.org.tw/webpage/kita3/ |

The text comes from the e-books' own text layer (20,223 text blocks on 557 magazine pages), saved in `CodeAndDocs/Source/` and checked page by page against the page images and PDFs. Issues 3 and 4 also have English editions; their English is an `eng` TRANSL on 1,016 article sentences and 39 dictionary entries.

**Audio.** The magazines publish a recording for each page or part of a page (364 MP3s, 9.1 hours). For each of the 54 articles that has them, they are joined in reading order into one WAV, published on Hugging Face as [FormosanBank/ILRDF_Tousvusvutu_Kita](https://huggingface.co/datasets/FormosanBank/ILRDF_Tousvusvutu_Kita); `bash download_audio_data.sh` downloads them into `Audio/`.

## Statistics

The table of word counts, audio, translations and glossing is generated from
`statistics/ILRDF_Tousvusvutu_Kita_corpora_stats.csv` and appears on this corpus's page
on the [FormosanBank site](https://formosanbank.github.io/FormosanBank/).

## How to cite

If you use this corpus, or anything derived from it, in a publication, cite both
FormosanBank and the magazine:

> 財團法人原住民族語言研究發展基金會 (Indigenous Languages Research and Development Foundation). 2022–2024. 《toʉsvʉsvʉtʉ》談論雜誌, issues 1–4. Taipei: ILRDF.

> 財團法人原住民族語言研究發展基金會 (Indigenous Languages Research and Development Foundation). 2025–2026. 《Kita!說族語》族語學習型刊物, issues 1–3. Taipei: ILRDF.

Each TEXT carries its own `citation` and `BibTeX_citation` naming the article, e.g. `ILRDF. 2025. O maan ko SDGs hananay? SDGs 是什麼？. 《Kita!說族語》第1期.`

## License

**License:** CC BY-NC 4.0
**Rights source:** the Indigenous Languages Research and Development Foundation (ILRDF), 2026-09-09; evidence: ask maintainer

ILRDF gave FormosanBank permission to publish the two magazines (2026-09-09). The recordings carry the same licence (POL-045).

## Notes and caveats

- **Audio is per article, not per sentence.** Each text with audio has one `AUDIO` element under `TEXT`, naming one recording: the magazine's page recordings for that article joined in reading order (page, then printed track number). Its sentences carry no audio of their own and no start or end times. The order of every recording is listed in `CodeAndDocs/Metadata/article_audio_tracks.csv`.
- **Seven Wanshan Rukai song lines are in an older spelling and have no standard tier or IPA.** Kita 3 (pp. 12 and 14) reprints two songs from a 1999 song book (郁德芳《魯凱族民歌》): `ILRDF_Kita_03_003_rukai_wanshan_U004` to `U007` ("Colisi") and `U013` to `U015` ("Apasili silio" and its prelude). Their spelling system is not today's and is not known: where the page also prints the modern form, the 1999 `z` is today's `dh` and `b` is `v`, while the same `l` is today's `l`, `lr` or `r`, so no table converts it. These sentences have their original FORM and translations only. The teacher's modern versions on the same pages are standardized normally.
- **Long paragraphs with quotations were cut only where certain.** The e-book text runs some long paragraphs together with their quoted speech. 27 such paragraphs were cut into sentences at quotation marks where the cut point was certain (57 sentences); the other long paragraphs (80) are still one sentence each. Revisiting them is tracked in [issue #469](https://github.com/FormosanBank/FormosanBank/issues/469).
- **Printed labels are sentences; names are left out.** Formosan text printed with its Chinese translation is kept whatever it is: each article's language heading, box and level labels, running headers (including issue 1's Tsou section names), the role word of credits (譯者 and the like). Personal names, the board roster and the French song titles in `ILRDF_Tousvusvutu_01_018_paiwan_southern` are left out. The English of issues 3 and 4 comes from separate English editions, which translate the Chinese: each English sentence was paired with ours through the Chinese, and where the English and Chinese editions print different numbers, the TRANSL's `notes` says so.

## Reproduction and processing

### How to reproduce

```bash
bash Corpora/ILRDF_Tousvusvutu_Kita/CodeAndDocs/generate_xml.sh
```

The FormosanBank commit the published XML was last built with is recorded in
[CodeAndDocs/provenance.json](CodeAndDocs/provenance.json) (POL-052; provenance
only, a rebuild always runs the current tools).

`FORMOSANBANK_ROOT` names the FormosanBank checkout (default: the checkout this corpus sits in) and `PYTHON` the interpreter (default: that checkout's `.venv`). The build reads only `CodeAndDocs/` and FormosanBank's shared tools, builds in a temporary directory and installs `XML/`, `CodeAndDocs/Metadata/xml_index.csv` and `CodeAndDocs/Metadata/language_mapping.csv`; a second run leaves `git status` empty. It takes about 6 seconds.

To refresh the source from ILRDF (network needed; never run by the build): `bash Corpora/ILRDF_Tousvusvutu_Kita/CodeAndDocs/refresh_source.sh`. It re-crawls the issue indexes and e-books, re-extracts the page text into an ignored `data/` folder, and rewrites the snapshot in `CodeAndDocs/Source/` (`blocks.jsonl`, `toc.json`, `manifest.json`) with `scripts/snapshot_source.py`, keeping only the magazine pages listed in `CodeAndDocs/Metadata/pages.csv`; it ends with `git diff --stat`, so a change to the source shows. Pages past each issue's last magazine page are dropped: toʉsvʉsvʉtʉ 3 pp. 113–131, Kita 1 pp. 49–52 and Kita 2 pp. 53–54 (1,173 blocks, 1,128 of them repeating an earlier block word for word).

The corpus's own tests (99): `FORMOSANBANK_ROOT=$PWD .venv/bin/python -m pytest Corpora/ILRDF_Tousvusvutu_Kita/CodeAndDocs/tests -q`, from the FormosanBank root.

The article recordings were made with `scripts/combine_article_audio.py --audio-root <folder holding data/raw/assets/audio/> --out-dir <Audio folder>`: it checks every page MP3 against the SHA-256 recorded in `CodeAndDocs/Metadata/audio_manifest.csv`, joins each article's tracks with ffmpeg (from `imageio-ffmpeg`, in `CodeAndDocs/requirements.txt`) into a 44.1 kHz 16-bit stereo WAV named after the TEXT id, and checks each WAV's length against its inputs, deleting any output that fails. The page MP3s are not in this repository; their URLs are in `audio_manifest.csv`.

### What each step does

`generate_xml.sh` runs, in order:

1. **`scripts/prepare_build.py`, then `scripts/build_formosanbank_xml.py`** (corpus-local; on a copy of `CodeAndDocs/`). From the saved text blocks and the decision tables below, they rebuild the 4,128 aligned units (4,117 magazine units; 11 units from five ILRDF web announcements about the magazines are not published, the permission covering the magazines only) and write the original tier, the Chinese and English translations, the TEXT-level AUDIO and the dictionary files. On the way:
   - The TEXT id is the file name. Sentence ids are `<file name>_U001`, `_U002`, … in document order; an optional reading takes its sentence's id plus `-opt`.
   - Spaces between two Chinese characters are deleted, in the Chinese and in Chinese printed inside a Formosan sentence (they are the page's line breaks and justification). Every comma in the Formosan text is followed by a space, except between two digits (3,400).
   - Each table row names the text it applies to, and the build stops if that text has changed or the row matches more or less than it should:

     | Table (`CodeAndDocs/Metadata/`) | What it does |
     |---|---|
     | `article_headings.csv`, `article_corrections.csv`, `text_ids.csv`, `language_registry.csv` | each article's printed language heading, article boundaries, file names |
     | `source_block_components.jsonl`, `source_layout_groups.json`, `source_corrections.csv`, `source_ids.csv`, `source_search_mirrors.json` | how the e-book's text blocks are cut and paired into Formosan + Chinese units, in reading order (including 173 pairs printed on one line), and corrections to the extraction |
     | `review_text_corrections.csv` | find/replace corrections checked against the pages: letter-spaced words, line-end hyphens, page and step numbers, barred ʉ the e-book's text lost |
     | `review_sentence_edits.csv` | whole-sentence fixes: a caption or speaker's label joined onto a sentence, Chinese that belongs to a neighbouring heading, the long-quotation cuts |
     | `exercise_fills.csv` | fill-in-the-blank exercises get the answer printed at the foot of the page in the blank, with `notes="填空題。答案取自頁底解答。"` on the FORM (most Kita fills are in `source_layout_groups.json`); the printed answer stays a sentence of its own with `notes="Ans:"`. Blanks the reader fills with their own details (a meeting script) are kept as printed. |
     | `label_sentences.csv` | language labels and role words that the extraction did not make into sentences |
     | `picture_text_sentences.csv` | 83 sentences printed only inside five pictures of toʉsvʉsvʉtʉ 1 (pp. 18, 20, 23, 30, 50), typed from the page scans |
     | `print_order.csv` | stretches the e-book's text has out of print order |
     | `english_translations.csv` | the English editions' sentences, each repeating the Formosan and Chinese it is paired with |
     | `tsou_section_names.csv` | the Tsou section names, with page and source block |
     | `vocabulary_boxes.csv`, `vocabulary_roots.csv` | the dictionary entries and their roots |
     | `pages.csv`, `issues.csv`, `url_inventory.csv`, `audio_manifest.csv`, `audio_unit_pages.csv`, `article_audio_tracks.csv` | pages, issues, URLs and recordings |
2. **`QC/cleaning/apply_manual_edits.py`**: no-op (this corpus has no `manual_edits.xml`).
3. **`QC/cleaning/clean_xml.py`**: dashes, quotation marks and apostrophes, null glyphs, entities (POL-010/011/012).
4. **`QC/utilities/standardize.py`**: the standard tier is a copy of the original (`--copy`) for every language except Tsou, which goes through `Tsou_113_113.tsv` (it changes nothing here), and the two Tousvusvutu Nanwang Puyuma files (`01_011`, `04_016`), which are written in the 1994 spelling (lr) and go through `Puyuma_94_113.tsv` (lr → ll).
5. **`QC/utilities/add_phonology.py`**: IPA for both tiers with Ortho113; the original tier of the two 1994-spelling Puyuma files is read with Ortho94.
6. **`scripts/blank_standard_units.py`** (corpus-local): removes the standard FORM, the standard IPA and the original-tier IPA of the seven Wanshan song lines listed in `CodeAndDocs/Metadata/unstandardized_units.csv`.
7. Installs `XML/` and writes `CodeAndDocs/provenance.json`.

**Source accounting.** Every one of the 20,223 saved text blocks is either in the XML or listed with a reason. `scripts/source_accounting.py` counts a block as in the XML when a sentence cites it in `xml_index.csv` (15,409 blocks) or when all its text is found in the same issue's XML, compared without case, digits, punctuation or the ʉ/u difference (2,673 blocks); 1,277 blocks have no text. The other 864 are rows of `CodeAndDocs/Metadata/left_out_source_blocks.csv`, each with its reason and the maintainer's ruling: 277 personal names and the board roster, 140 credits other than their role word, 124 imprint, credit, web-address and reference-list blocks, 92 blocks of ILRDF news web pages (not magazine pages; their Formosan is quoted from articles already in the XML), 73 with no Formosan, 53 contents-page words, 32 tribe names over the Kita 3 medal tables, 27 on the Kita 1 and toʉsvʉsvʉtʉ 2 covers, 15 inside graphics, 4 Chinese labels naming a root (詞根), 4 French song titles, 3 of a Chinese footnote on old village names, 1 blank left unfilled, 16 with no words (ligature debris), and 3 that are in the XML in a form the text search cannot see. `CodeAndDocs/tests/test_source_accounting.py` fails if a block is neither in the XML nor listed.
