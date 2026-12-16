# ePark Data

ePark (族語E樂園) is the online language-learning platform for the Indigenous
languages of Taiwan, built by the Indigenous Languages Research and Development
Foundation (ILRDF). This corpus holds its learning materials, sentences, word lists
and short texts, with Mandarin (and for some subcorpora English) translations and audio,
in 42 dialects of 16 Formosan languages.

**Two kinds of audio in the nine-level materials.** In
`jiu_jie_jiao_cai_nine_level_materials`, sentences and words were recorded separately.
Each sentence has its own recording on the sentence (`S/AUDIO`, 19,035 recordings), and
almost every word has its own recording of that word spoken on its own (`W/AUDIO`,
127,317 recordings, median length 1.5 seconds). The word recordings are not cut out of
the sentence recordings, and a word that occurs several times has a different recording
each time. Depending on whether short, one-word recordings are useful for your work, you
may want to extract both kinds, or only the sentence recordings. FormosanBank's audio
statistics count both.

This repository contains code and data for processing and structuring the ePark dataset into the [FormosanBank XML format](https://ai4commsci.gitbook.io/formosanbank/the-bank-architecture/formosanbank-xml-format). The dataset includes various Formosan dialects and is organized to assist in linguistic research and language preservation.

## Languages and dialects

The published XML has 762 files. Each of the 11 subcorpora has one file per dialect
(42 files in each of 10 subcorpora, and 16 in `hui_ben_ping_tai_picture_book_platform`,
which covers one dialect of each language), 436 files in all, plus the East Toda file of
the nine-level materials (see Notes and caveats). Files sit at
`XML/<subcorpus>/<Language>/<Dialect>_<Language>.xml`, or
`XML/<subcorpus>/<Language>/<Language>.xml` for languages with a single dialect.

Five lesson subcorpora (`sheng_huo_hui_hua_pian_daily_conversation`,
`yue_du_shu_xie_pian_reading_writing`, `wen_hua_pian_cultural_section`,
`ju_xing_pian_guo_zhong_sentence_patterns_junior_high` and
`ju_xing_pian_gao_zhong_sentence_patterns_senior_high`) also have, beside each lesson
file, a word-list file holding the words ePark lists as that lesson's vocabulary:
`<Dialect>_<Language>_vocabulary.xml` (or `<Language>_vocabulary.xml`), 210 files.
These word-list files and the 42 files of `xue_xi_ci_biao_learning_vocabulary`
carry `dictionary="yes"` on their `<TEXT>`. A word-list entry that is an affix
(written with a leading or trailing hyphen, such as Kavalan `si-`) carries
`bound="yes"` on its `S`.

Recordings that belong to no transcribed sentence (for example the earlier recordings of
sentences the ePark site has since rewritten and re-recorded) are kept as untranscribed
audio in a file beside the one they came from, `<file name>_untranscribed.xml`
(115 files), whose `<TEXT>` holds only `AUDIO` elements.

Every `<TEXT>` carries `xml:lang` (ISO 639-3) and a `dialect` attribute:

| Language | `xml:lang` | `dialect` values |
| --- | --- | --- |
| Amis | `ami` | Coastal, Hengchun, Malan, Southern, Xiuguluan |
| Atayal | `tay` | FourSeasons, Sekolik, Wanda, Wenshui, YilanZeaol, Zeaol |
| Bunun | `bnn` | Junqun, Kaqun, Luanqun, Tanqun, Zhuoqun |
| Kanakanavu | `xnb` | Kanakanavu |
| Kavalan | `ckv` | Kavalan |
| Paiwan | `pwn` | Central, Eastern, Northern, Southern |
| Puyuma | `pyu` | Jianhe, Nanwang, Xiqun, Zhiben |
| Rukai | `dru` | Dawu, Dona, Eastern, Maolin, Wanshan, Wutai |
| Saaroa | `sxr` | Saaroa |
| Saisiyat | `xsy` | Saisiyat |
| Sakizaya | `szy` | Sakizaya |
| Seediq | `trv` | DeluValley, Duda, Tegudaya |
| Thao | `ssf` | Thao |
| Truku | `trv` | Truku |
| Tsou | `tsu` | Tsou |
| Yami | `tao` | Yami |

Seediq and Truku share the ISO code `trv`; `dialect="Truku"` marks the Truku files,
and the other `trv` dialects are Seediq. For single-dialect languages the `dialect`
value is the language name. Each numbered source file is matched to a dialect in
[CodeAndDocs/epark_dialects.py](CodeAndDocs/epark_dialects.py); the dialect names and
glottocodes come from FormosanBank's [dialects.csv](../../dialects.csv).

## Source

#### Overview

[The ePark corpus](https://web.klokah.tw/) is a comprehensive and interactive resource for the preservation, learning, and revitalization of Indigenous languages of Taiwan. Developed by the Indigenous Languages Research and Development Foundation ([ILRDF](https://www.ilrdf.org.tw/)), this digital platform caters to a wide audience, including preschoolers, students, adults, and language teachers, with resources and tools designed to support various learning levels and linguistic goals. The corpus is available in all recognized 42 official dialects across the 16 different Formosan languages. The corpus is invaluable for documenting and preserving linguistic diversity, and it includes text, audio recordings, and translations, making it a comprehensive resource for research, education, and language revitalization.

Visit the ePark corpus online platform at [https://web.klokah.tw/](https://web.klokah.tw/).

Please note that ePark is a collection of educational material that is split into topics. The Final_XML folder will have subfolders and their names would start with the ePark version (e.g. ep1) followed by the topic name in Chinese (e.g. 九階教材). These topics could be something like "9th Period Teaching Materials" or "Cultural Topics." Unless you are interested in differentiating between the specific type of the educational materials in your research, the topic names shouldn't be relevant.

In the published `XML/` folder the topics (subcorpora) carry romanized names:
`hui_ben_ping_tai_picture_book_platform`, `jiu_jie_jiao_cai_nine_level_materials`,
`ju_xing_pian_gao_zhong_sentence_patterns_senior_high`,
`ju_xing_pian_guo_zhong_sentence_patterns_junior_high`,
`qing_jing_zu_yu_contextual_indigenous_language`,
`sheng_huo_hui_hua_pian_daily_conversation`, `tu_hua_gu_shi_pian_picture_story`,
`wen_hua_pian_cultural_section`, `xue_xi_ci_biao_learning_vocabulary`,
`yue_du_shu_xie_pian_reading_writing` and `zu_yu_duan_wen_indigenous_language_essays`.

Data was originally received in three packages, here named ePark 1, 2, and 3. This has no significance outside how it was mailed to us. But based on what was in which archive, the code varies a little.

#### Acknowledgments

The ePark corpus was developed through collaboration between ILRDF, educators, linguists, and Indigenous communities. Without the tremendous effort and collaborations of these entities, it wouldn't have been possible to have such a valuable resource in FormosanBank.

#### Downloading published audio

Most sentences (and, in `jiu_jie_jiao_cai_nine_level_materials`, many words) have
an `AUDIO` element. To download the published audio, from the FormosanBank repository root, run:

```bash
Corpora/ePark/download_audio_data.sh
```

This downloads the pinned public audio archives from Hugging Face. The XML
`AUDIO/@url` values are source references and are not the bulk-download path.

## Statistics

The table of word counts, audio, translations and glossing is generated from
`statistics/ePark_corpora_stats.csv` and appears on this corpus's page
on the [FormosanBank site](https://formosanbank.github.io/FormosanBank/).

## How to cite

If you use this corpus, or anything derived from it, in a publication, cite both
FormosanBank and:

* Indigenous Languages Research and Development Foundation. (2020). _族語E樂園_. https://web.klokah.tw/

## License

**License:** CC BY-NC-SA 4.0
**Rights source:** the ePark source site, which publishes these materials under this licence; date not recorded in this repository; evidence: ask maintainer

The content of the ePark corpus is released under the Creative Commons CC BY-NC-SA 4.0 license. Further information is available at [https://web.klokah.tw/creativeCommons/](https://web.klokah.tw/creativeCommons/).

The website's current licence page excludes 「十二年國教課程原住民族語文教材」 (the
Indigenous-language teaching materials of the twelve-year national curriculum) from
CC BY-NC-SA. FormosanBank was given permission to use levels 1 to 9 of the nine-level
materials (`jiu_jie_jiao_cai_nine_level_materials`), uses only those levels, and
publishes them under CC BY-NC-SA 4.0 as collected.

#### License and AI Use

This corpus is subject to its source license and the central FormosanBank terms in [LICENSE.md](../../LICENSE.md) and [AI-USE-ADDENDUM.md](../../AI-USE-ADDENDUM.md). Commercial AI Use is prohibited without prior written permission.

The `@copyright` value was recorded without a version (`CC-BY-NC-SA`) until
2026-10-16, when it was normalized to `CC BY-NC-SA 4.0` under POL-042 (a value
that names no version is 4.0).

## Notes and caveats

- There are some cases where the audio does not entirely match the text. For instance, the text describes a conversation, and the speaker only reads what is said. So `Pawang, "iyat bbengan pazih pi?"` gets rendered as `iyat bbengan pazih pi?`. These do not seem to be very common, so they have not been dealt with.

- The nine-level materials (`jiu_jie_jiao_cai_nine_level_materials`) contain 437 sentences in a variety the ePark site lists separately from Toda Seediq; we call it East Toda. It is not a dialect FormosanBank recognizes, so its file is labelled Toda (`dialect="Duda"`) and kept in its own folder, `Seediq/East_Toda/`, so that it can be analysed separately. It differs regularly from the other Toda file: for example `d` → `j` (diyax → jiyax), `u` → `aw` (musa → mawsa), `i` → `ey` (hiya → heyya).

- The sound files corresponding to individual words in `jiu_jie_jiao_cai_nine_level_materials` are iffy. The original datasource had some errors in it. We cleaned it up quite a bit, but it is likely some inaccuracies remain. Use with caution.

## Reproduction and processing

### How to reproduce

From the root of a FormosanBank checkout:

```bash
source .venv/bin/activate
bash Corpora/ePark/CodeAndDocs/generate_xml.sh
```

- **Needs** Python 3 with `lxml` (the FormosanBank `.venv` has it) and the FormosanBank
  checkout that contains this folder: the build runs that checkout's shared tools
  (`QC/cleaning/clean_xml.py`, `QC/utilities/standardize.py`, `QC/utilities/add_phonology.py`,
  `QC/cleaning/suppress_transl_annotations.py`) and reads its `Orthographies/`. Use a
  current checkout. `PYTHON=<interpreter>` selects the Python; `REPORTS=<folder>` keeps the
  cleaners' warning reports (default: a new temporary folder).
- **Reads** only committed files: the source data received from ILRDF
  (`CodeAndDocs/ePark_1/`, `ePark_2/`, `ePark_3/`), the tables in `CodeAndDocs/` named in
  the steps below, and `CodeAndDocs/frozen/audio_layer.tsv.gz`. It needs no network access
  and downloads no audio.
- **Writes** every file under `XML/` (all old XML files are deleted first) and
  `CodeAndDocs/provenance.json`, which records the FormosanBank commit the build ran
  against. Nothing checks that commit.
- Takes about 15 minutes.

### What each step does

`generate_xml.sh` prints each step's number and name as it runs. The work happens in
`CodeAndDocs/Final_XML/`, which the last steps move to `XML/`.

| Step | Script (and the table it reads) | What it does |
| --- | --- | --- |
| 1 | `ePark1and2.py` | Turns the ePark 1 and 2 source CSVs into XML: one file per dialect and topic, one `S` per row with the Formosan text, its Mandarin (and, where the CSV has it, English) translation and an `AUDIO` element; in ePark 1, rows whose audio file name contains `C` are words of the sentence before them and become its `W` elements. |
| 2 | `ePark3.py` | Turns the ePark 3 source (XML for the two sentence-pattern subcorpora, CSV for the picture story and picture book subcorpora) into XML the same way. Picture-book pages with no Formosan text are skipped. |
| 3 | `add_dialects.py` | Puts `dialect` and `glottocode` on each `TEXT`, from the file name and FormosanBank's `dialects.csv`. Which numbered ePark edition is which dialect is in `epark_dialects.py`. |
| 4 | (in `generate_xml.sh`) | Renames the topic folders from `ep<N>_<Chinese name>` to the romanized names (table below). |
| 5 | `clean_source_prefixes.py`, `update_xml_ids.py` | Removes the `ePark1`/`ePark2`/`ePark3` prefix from `TEXT/@source` and sets each `TEXT` id to `<subcorpus>_<file name>`. |
| 6 | `apply_corrections.py` (`corrections.tsv`) | Corrects the original tier and the translations where they differ from what ePark prints. It also removes sentences the rulings remove (for example the 40 nine-level sentences the website no longer has); their recordings become untranscribed audio. One row per change; a row whose old text is not found stops the build. |
| 7 | `QC/cleaning/clean_xml.py` | FormosanBank's standard cleaning (whitespace, punctuation, characters). |
| 8 | `apply_audio_layer.py` (`frozen/audio_layer.tsv.gz`) | Gives every sentence and word its `AUDIO` element from the frozen audio layer: the file names, source URLs and times of the recordings published on Hugging Face. |
| 8b | `apply_senior_recordings.py` (`senior_high_recordings.tsv`) | In the senior-high sentence patterns, gives each sentence its own recording where the source gave one recording to two different sentences. |
| 8c | `apply_site_text.py` (`site_text.tsv`) | Puts the ePark website's current text into the original tier for the sentences listed (and, in the nine-level materials, the site's word list with it). |
| 8e | `apply_word_recordings.py` (`word_recordings.tsv`) | For the nine-level words the website respelled or replaced: the site's recording where the site changed it, otherwise the recording already published. |
| 8e2 | `apply_rewritten_recordings.py` (`rewritten_recordings.tsv`) | The site's sentence and word recordings for the 248 nine-level sentences the website has rewritten. The recordings published before for these sentences become untranscribed audio (step 16b). |
| 8e3 | `apply_east_toda.py` (`east_toda.tsv`) | Writes the 437 East Toda nine-level sentences, with their words and recordings, to `jiu_jie_jiao_cai_nine_level_materials/Seediq/East_Toda/Duda_Seediq.xml` (see Notes and caveats). |
| 8e4 | `apply_site_only.py` (`site_only.tsv`) | Adds the 30 level 1–9 nine-level sentences the website has and the source did not, with the site's word lists and recordings, each after the sentence that precedes it in the site's level–lesson–position order (ids `L<level>_C<lesson>_<position>`). |
| 8f | `apply_vocabulary.py` (`vocabulary.tsv`) | Brings the learning vocabulary in line with the website: the site's spelling, Chinese and level for each entry, one entry per alternative where an entry gives several, the site's remarks as entries of their own, entries the site has and the source did not. |
| 8d | `QC/cleaning/clean_xml.py` | Cleans the website's text brought in by steps 8c to 8f. |
| 9 | `fix_audio_urls.py` | Removes the doubled slash in picture-book recording URLs (`sound//` → `sound/`). |
| 10 | `fix_question_mark_spacing.py` | Spacing around `?`, `!`, `,` and `.`. |
| 10b | `resolve_alternatives.py` | Resolves the alternatives ePark prints inside sentences and words (`a/b`, `a(b)`), drops word rows that are only punctuation, and removes the space before `;` `:` `!` `?` `,`. |
| 10c | `drop_mismatched_words.py` | Drops the word rows of nine-level sentences whose word rows are not that sentence's words; their recordings become untranscribed audio. |
| 10d | `split_word_lists.py` | Marks the word lists with `dictionary="yes"` and moves each lesson's vocabulary into a `_vocabulary.xml` file beside the lesson file (see Languages and dialects); gives `bound="yes"` to affix entries. |
| 11 | `standardize_and_phonology.py` (`standard_restores.tsv`, `glottal_pairs.tsv`, `bunun_glottal_reference.tsv`) | Makes the standard tier with `QC/utilities/standardize.py` (one conversion table per file, listed below; a word-list file can take a different table from its lesson file) and the `PHON` tiers with `QC/utilities/add_phonology.py`. |
| 12 | `drop_unmapped_phon.py` | Removes an original-tier `PHON` that came out as nothing but `*` (no sound values for that dialect's source spelling). |
| 13 | `fix_parenthetical_spacing.py` | Adds the missing space before an inline parenthesis (`manokos(manakboz)` → `manokos (manakboz)`). |
| 14 | `QC/cleaning/clean_xml.py` | Cleans again, now that the standard tier exists. |
| 15 | `QC/cleaning/suppress_transl_annotations.py` | Marks the annotations inside translations (FormosanBank's shared rule). |
| 16b | `untranscribed_companions.py` | Moves recordings that belong to no sentence into a `<file name>_untranscribed.xml` file beside the file they came from. |
| 16c | `add_swadesh_ids.py` (`vocabulary.tsv`) | Gives each learning-vocabulary entry `swadesh_id="epark-vocabulary:<code>"`, where the code is the website's own item number for that word, the same in all 42 dialects. Entries made from a remark get none. |
| 16d | `add_swadesh_sentences.py` (`swadesh_sentences.tsv`, `swadesh_judged.tsv`) | Gives `swadesh_id` to sentences that are the same item in several dialects: sentence patterns by the source's class and order (`epark-senior-high`, `epark-junior-high`), contextual lessons by lesson order (`epark-contextual`); the essays get none. A sentence joins an item's id only if its Chinese matches: identical, the same apart from a bracketed note, in word lists a shared gloss, or read and judged a restatement (`swadesh_judged.tsv` lists each such judgment). A different personal, people, language or place name, a different number, or a negation (不, 沒, 別) in only one is never a match. Dialects that agree among themselves but not with the largest group get their own id (`<item>b`, `<item>c` …). |
| 17 | (in `generate_xml.sh`) | One XML declaration for every file; moves `Final_XML/` to `XML/`. |
| 18 | (in `generate_xml.sh`) | Writes `provenance.json`. |

Each script's opening comment says in full what it does and which of the
maintainer's decisions it carries out.

#### Topic folder names (step 4)

The Chinese topic name is also the first word of each file's `TEXT/@source` (for
example `九階教材 Coastal_Amis`).

| Folder written by steps 1 and 2 | Published folder |
| --- | --- |
| `ep1_九階教材` | `jiu_jie_jiao_cai_nine_level_materials` |
| `ep2_學習詞表` | `xue_xi_ci_biao_learning_vocabulary` |
| `ep2_情境族語` | `qing_jing_zu_yu_contextual_indigenous_language` |
| `ep2_文化篇` | `wen_hua_pian_cultural_section` |
| `ep2_族語短文` | `zu_yu_duan_wen_indigenous_language_essays` |
| `ep2_生活會話篇` | `sheng_huo_hui_hua_pian_daily_conversation` |
| `ep2_閱讀書寫篇` | `yue_du_shu_xie_pian_reading_writing` |
| `ep3_句型篇國中` | `ju_xing_pian_guo_zhong_sentence_patterns_junior_high` |
| `ep3_句型篇高中` | `ju_xing_pian_gao_zhong_sentence_patterns_senior_high` |
| `ep3_圖畫故事篇` | `tu_hua_gu_shi_pian_picture_story` |
| `ep3_繪本平台` | `hui_ben_ping_tai_picture_book_platform` |

#### Conversion table per file (step 11)

The standard tier is the original tier converted with one table from
`Orthographies/ConversionTables/` (or copied unchanged, "copy"). The original-tier `PHON`
uses the sound values of the original spelling (Ortho94 = the 2005 writing system,
Ortho113 = the 2024 one); the standard-tier `PHON` always uses Ortho113.

| Files | Standard tier | Original `PHON` |
| --- | --- | --- |
| Amis in the picture-book, nine-level and contextual subcorpora | `Amis_113lib_113` | Ortho113Liberal |
| Five Amis files written the 2005 way | `Amis_94_113` | Ortho94 |
| Every Nanwang Puyuma file | `Puyuma_94_113` (`lr` → `ll`) | Ortho94 |
| Seediq Delu Valley and Tegudaya | copy | Ortho94 |
| The 25 Bunun files written the 2005 way: both sentence-pattern subcorpora, and the daily-conversation vocabulary files | `Bunun_94_113`, plus the hyphen rule below | Ortho94 |
| Every Tsou file | `Tsou_113_113` (`x` → `ʉ`) | Ortho113 |
| Everything else | copy | Ortho113 |

The 2005 Bunun writing system uses `-` both to separate syllables and, in some
words, where the 2024 system writes the glottal stop `'`. In the 25 Bunun files, a
word's letter-to-letter hyphens become `'` in the standard tier where other Bunun
texts of the same dialect write the word with `'` at least three times as often as
with `-` and without any mark together; every other hyphen is left as it is. The counts are in
`CodeAndDocs/bunun_glottal_reference.tsv`, made from the Bunun files in FormosanBank
that use `'` and seldom `-` by
`python QC/utilities/hyphen_glottal.py --language bnn --corpora_path Corpora --out Corpora/ePark/CodeAndDocs/bunun_glottal_reference.tsv`;
the file is committed and the build does not remake it.

Two tables then edit the standard tier, each row matching exactly once:
`standard_restores.tsv` puts back words a conversion table wrongly respells, and
`glottal_pairs.tsv` gives a nine-level sentence and its word row the same spelling
where they differ only by a glottal stop and the language's dictionaries give only
one of the two.

#### Files in `CodeAndDocs/` that the build does not run

- `snapshot_audio_layer.py` wrote `frozen/audio_layer.tsv.gz` from the published XML.
- Audio preparation, used when the recordings were first collected: `download_missing_audio.py`,
  `add_audio_saisiyat.py`, `clean_audio_filenames.py`, `rename_audio_files.py`,
  `verify_audio_files.py`, `check_missing_audio.sh`, `check_missing_symlinks.py`,
  `convert_missing_m4a.sh`, `convert_mp3_to_wav_fast.sh`, `convert_mp3_to_wav_efficient.sh`,
  `update_xml_mp3_to_wav_fast.sh`, and their logs `conversion.log` and `missing_audio_files.txt`.
- `check_word_count_mismatches.py` and `fix_word_segmentation.py`: find and fix sentences
  whose number of `W` elements differs from their number of words.
- `original_build_reports/`: reports from earlier builds.
- `requirements.txt`: `requests` and `tqdm`, needed by the download code in steps 1 and 2
  (the build itself sets `EPARK_NO_AUDIO_DOWNLOAD=1`).

#### Code breakdown

This breakdown provides an in-depth look at the functionality of two main Python scripts in the ePark project, explaining each section's purpose and the functions implemented.

##### Part 1: ePark1and2.py

This script processes the data files in `ePark_1` and `ePark_2` directories, downloads associated audio files (when available), and organizes the data into structured XML format.

**Imports**

- **csv**: For reading and writing CSV files.
- **xml.etree.ElementTree**: For creating and modifying XML elements.
- **xml.dom.minidom**: For pretty-printing XML.
- **os**: For file and directory operations.
- **requests**: For downloading audio files from URLs.
- **ThreadPoolExecutor, as_completed**: For concurrent downloading of audio files.
- **tqdm**: For displaying progress bars.
- **normalize_audio_url** (from `learning_vocabulary_audio_urls.py`): For rewriting retired learning-vocabulary audio URLs.

**Functions**

1. **prettify(elem)**: Converts an XML element into a pretty-printed string for better readability.

2. **download_audio(url, save_path, file_name, lang, dialect, failed_audio)**: Downloads audio files. If download fails, it records the failure details in `failed_audio.csv`.

3. **download_all_audios(audio_urls, save_path, lang, dialect, failed_audio)**: Uses a thread pool to download multiple audio files concurrently. It returns nothing; failures are recorded in `failed_audio.csv` by `download_audio`.

4. **create_xml(curr_ePark, out_ePark, file, dialect, lang, lang_code, dir, ePark, failed_audio)**: Reads data from a CSV file, constructs XML elements, downloads audio files, and saves the resulting XML.

5. **ePark1_2(curr_dir, dialects, lang_codes, ePark_ver)**: Processes ePark versions 1 and 2, iterating over directories and files to create XML files for each dialect.

6. **main()**: Initializes variables, gets the edition-to-dialect mapping from `epark_dialects.py`, and initiates processing of ePark versions 1 and 2.

---

##### Part 2: ePark3.py

This script processes the data files in `ePark_3` directory for various ePark topics, including “句型篇國中” and “句型篇高中”. It handles different data structures in XML and audio files, organizes them into structured XML, and performs concurrent downloading.

**Imports**

- **os, shutil**: For file and directory operations.
- **xml.etree.ElementTree, xml.dom.minidom**: For XML creation, manipulation, and pretty-printing.
- **csv, requests, tqdm, ThreadPoolExecutor, as_completed, defaultdict, threading**: For handling CSV files, downloading files, concurrent processing, progress display, and thread-safe operations.

**Functions**

1. **prettify(elem)**: Converts an XML element into a pretty-printed string.

2. **create_root(ePark, dialect, lang)**: Creates the root XML element with metadata attributes for an ePark topic.

3. **process_match_items(item, types, audio_path, type_id, class_num)**: Handles "match" type items where pairs of sentences and translations are stored.

4. **process_multiple_sentences_single_audio(item, types, audio_path, type_id, class_num)**: Processes items where multiple sentences share a single audio file.

5. **process_multiple_sentences_multiple_audio(item, types, audio_path, type_id, class_num)**: Processes items where each sentence has its own audio file.

6. **process_single_sentence_item(item, types, audio_path, type_id, class_num)**: Processes items containing a single sentence and translation.

7. **process_item_by_type(ePark, item, types, audio_path)**: Determines the correct function to process an item based on type and ePark topic.

8. **process_epark_sentence_patterns(ePark, path, output_path, dialects, lang_codes)**: Processes the ePark sentence patterns for topics like “句型篇國中” and “句型篇高中”.

9. **download_audio(save_path, url, file_name)**: Downloads audio from a URL to a specified path.

10. **process_data_point(data_point, dialects, audio_output_dict, download_url, ePark, failed_audio_entries, s_elements_dict)**: Processes a single data point, appends failed audio entries for reprocessing, and stores “S” elements. (In the current code it also takes `skipped_blank_entries` and `entries_lock`, and skips rows with no Formosan text.)

11. **process_epark_topics_with_csv(ePark, path, output_path, dialects, lang_codes, data_file, download_url)**: Processes ePark topics where data is stored in CSV files, downloading audio files concurrently.

12. **process_topics4and5_items(item, tag_org, tag_zh, root, path, idx, audio_output, ePark, lang, dialect, failed_audio)**: Processes items for specific ePark topics like "生活會話篇" and "閱讀書寫篇".

13. **process_epark_conversation_reading(ePark, path, output_path, dialects, lang_codes, xml_file)**: Processes the “生活會話篇” and “閱讀書寫篇” topics by creating XML and managing audio downloads.

14. **main()**: Reads dialect mappings, processes each ePark topic, and organizes XML and audio files.

Functions 12 and 13 are no longer called by `main()` (see step 2).

---

##### Key Processing Steps

1. **Audio Downloads**: Concurrently downloads audio files for each sentence or item, managing failures and retries.
2. **XML Generation**: Constructs well-structured XML files that encapsulate the dialect, sentence, translation, and audio details.
3. **Multi-threaded Processing**: Implements concurrent processing for downloading audio and processing large files.

There is no automatic retry: a failed download is recorded, and a re-run skips
files already downloaded, so re-running retries only the failures.
