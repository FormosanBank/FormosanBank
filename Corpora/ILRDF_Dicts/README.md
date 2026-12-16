# ILRDF Dictionaries

Example sentences and headword entries for all sixteen Formosan languages,
drawn from the Council of Indigenous Peoples / Indigenous Languages Research
and Development Foundation (ILRDF) online dictionary,
<https://e-dictionary.ilrdf.org.tw/>.

## Languages and dialects

One folder per language, `XML/<Language>/`, each holding a sentence file
`<Language>.xml` and a headword file `<Language>_dictionary.xml`. Both files of
a language carry the same values on `<TEXT>`:

| Language | `xml:lang` | `dialect` | `glottocode` |
|---|---|---|---|
| Amis | `ami` | `Xiuguluan` | `cent2104` |
| Atayal | `tay` | `Sekolik` | none |
| Bunun | `bnn` | `Junqun` | `sout2930` |
| Kanakanavu | `xnb` | `unknown` | none |
| Kavalan | `ckv` | `unknown` | none |
| Paiwan | `pwn` | `Northern` | none |
| Puyuma | `pyu` | `Nanwang` | `nanw1237` |
| Rukai | `dru` | `Wutai` | `buda1252` |
| Saaroa | `sxr` | `unknown` | none |
| Saisiyat | `xsy` | `unknown` | none |
| Sakizaya | `szy` | `unknown` | none |
| Seediq | `trv` | `Tegudaya` | `teke1282` |
| Thao | `ssf` | `unknown` | none |
| Truku | `trv` | `Truku` | none |
| Tsou | `tsu` | `unknown` | none |
| Yami | `tao` | `unknown` | none |

**Language and dialect** are as FormosanBank published them before the rebuild: Amis `Xiuguluan`, Atayal `Sekolik`, Bunun `Junqun`, Paiwan `Northern`, Puyuma `Nanwang`, Rukai `Wutai`, Seediq `Tegudaya`, Truku `Truku`; the other eight `unknown`. Seediq and Truku share `xml:lang="trv"`; `dialect="Truku"` is what makes the Truku files count as Truku.

**Language and dialect.** `xml:lang`, `dialect` and `glottocode` are as
FormosanBank published them before the rebuild: Amis `Xiuguluan`
(`cent2104`), Atayal `Sekolik`, Bunun `Junqun` (`sout2930`), Paiwan
`Northern`, Puyuma `Nanwang` (`nanw1237`), Rukai `Wutai` (`buda1252`),
Seediq `Tegudaya` (`teke1282`), Truku `Truku`; the other eight `unknown`.
Seediq and Truku share `xml:lang="trv"`; `dialect="Truku"` is what makes the
Truku files count as Truku.

The build takes these values from FormosanBank's 2024 publication of the corpus
(`generate_xml.py`, `text_attributes`); where that publication had none, the
dialect is `unknown`. The rebuild does not read a dialect from the ILRDF
source; whether the source distinguishes dialects for these eight languages is
not documented in this repository.

## Source

#### Overview

The [**Indigenous Languages Research and Development Foundation**](https://www.ilrdf.org.tw/) **(ILRDF)** dictionaries are a comprehensive digital resource designed to preserve and promote Taiwan’s indigenous languages. Built upon the foundational [writing systems ](https://yongfu.name/temp-data/pdf/writingsystemsdoc.pdf)announced in 2005 by the [Council of Indigenous Peoples](https://www.cip.gov.tw/en/index.html) and the Ministry of Education, these dictionaries represent the culmination of nearly seven years of collaborative effort involving hundreds of participants. The ILRDF dictionaries serve as an essential tool for language revitalization, education, and research, ensuring the cultural and linguistic heritage of Taiwan's indigenous peoples is preserved for future generations.&#x20;

The **ILRDF Dictionaries Corpus** is an integral part of the FormosanBank project, providing a rich and structured dataset of the 16 officially recognized Formosan languages: **Amis**, **Atayal**, **Saisiyat**, **Thao**, **Seediq**, **Bunun**, **Paiwan**, **Rukai**, **Truku**, **Kavalan**, **Tsou**, **Kanakanavu**, **Saaroa**, **Puyuma**, **Yami**, and **Sakizaya**. These dictionaries are invaluable for documenting and preserving linguistic diversity. They include text, audio recordings, and translations, making them a comprehensive resource for research, education, and language revitalization.

Visit the **Indigenous Languages Online Dictionary** at [https://e-dictionary.ilrdf.org.tw](https://e-dictionary.ilrdf.org.tw) to explore the 16 indigenous language dictionaries.

#### What is in it

The corpus was rebuilt in 2026 from committed snapshots of the ILRDF dictionary API (retrieved 2026-05-04), keeping the sentence ids FormosanBank had already published from its 2024 scrape. It publishes two things per language: sentences and headword entries.

Rebuilt in 2026 from committed snapshots of the ILRDF dictionary API
(retrieved 2026-05-04), keeping the sentence ids FormosanBank had already
published from its 2024 scrape.

| | Sentences | Dictionaries |
|---|---:|---:|
| Files | 16 | 16 |
| `S` records | 184,106 | 139,993 |
| Translations (`TRANSL`) | 187,301 | 163,829 |
| `AUDIO` in an `S` (at most one per `S`) | 130,755 | — |
| untranscribed `AUDIO` (in `<Language>_untranscribed.xml`, one file per language) | 1,438 | — |
| Variant readings (`FORM kindOf="original" ver="alt"`) | 2,024 | 494 |

| Language | `S` (sentences) | under a main id | new (GUID id) | of which 2024-only | `AUDIO` in an `S` | untranscribed `AUDIO` | headword entries |
|---|---:|---:|---:|---:|---:|---:|---:|
| Amis | 9,037 | 5,615 | 3,422 | 4 | 6,560 | 32 | 8,440 |
| Atayal | 9,191 | 6,410 | 2,781 | 89 | 6,885 | 172 | 6,520 |
| Bunun | 12,367 | 9,022 | 3,345 | 6 | 10,444 | 59 | 7,512 |
| Kanakanavu | 8,837 | 5,647 | 3,190 | 537 | 6,609 | 160 | 4,706 |
| Kavalan | 10,647 | 8,384 | 2,263 | 138 | 9,287 | 62 | 7,297 |
| Paiwan | 7,837 | 5,424 | 2,413 | 3 | 5,812 | 81 | 6,619 |
| Puyuma | 9,631 | 7,279 | 2,352 | 36 | 8,208 | 134 | 8,659 |
| Rukai | 15,236 | 10,474 | 4,762 | 2 | 12,958 | 13 | 13,011 |
| Saaroa | 7,161 | 4,156 | 3,005 | 209 | 4,837 | 130 | 6,192 |
| Saisiyat | 9,339 | 6,211 | 3,128 | 38 | 7,600 | 93 | 6,283 |
| Sakizaya | 8,495 | 5,565 | 2,930 | 1 | 6,766 | 118 | 7,099 |
| Seediq | 7,659 | 5,495 | 2,164 | 29 | 6,115 | 43 | 6,007 |
| Thao | 9,854 | 6,656 | 3,198 | 22 | 7,653 | 127 | 5,619 |
| Truku | 29,718 | 4,762 | 24,956 | 6 | 5,810 | 24 | 32,895 |
| Tsou | 7,181 | 2,954 | 4,227 | 116 | 4,882 | 149 | 5,775 |
| Yami | 21,916 | 19,158 | 2,758 | 15 | 20,329 | 41 | 7,359 |
| **Total** | **184,106** | **113,212** | **70,894** | **1,251** | **130,755** | **1,438** | **139,993** |

"Under a main id" includes the `-opt` records split from a main sentence
(alternatives, and one `S` per recording); "2024-only" sentences are
explained below, under "Notes and caveats".

The **example sentences** (`XML/<Language>/<Language>.xml`) carry the source's Chinese translation and, where the source has one, a recording. The **headword entries** (`XML/<Language>/<Language>_dictionary.xml`) give one `<S>` per headword and one `<TRANSL>` per sense; each sense after the first is a `ver="alt"` TRANSL, and its part of speech is on that sense's `TRANSL/@notes`. Neither has a word or morpheme tier: the source carries no morphological analysis.

**Sentences** — `XML/<Language>/<Language>.xml`, one `<S>` per example
sentence, with the source's Chinese translation and its recordings.

**Dictionaries** — `XML/<Language>/<Language>_dictionary.xml`, one `<S>` per
headword and one `<TRANSL>` per sense; each sense after the first is a
`ver="alt"` TRANSL (POL-025). A sense's part of speech rides on that sense's
`TRANSL/@notes`. There is no `W` or `M` tier: the source carries no
morphological analysis.

#### Audio

Most example sentences have a recording from the source (`AUDIO` with `url`
and `file`; `TEXT/@audio="segmented"`). The headword files have no audio. The
audio files are not in git: `download_audio_data.sh` fetches them from
FormosanBank's Hugging Face audio store (it runs
`QC/utilities/download_audio.py --corpus ILRDF_Dicts`). How recordings were
chosen, named and dropped is under "Notes and caveats".

Hugging Face allows at most 10,000 files in one folder, so the three
largest languages (Bunun, Rukai, Yami; `sharded_languages` in the repo-root
`audio_sources.json`) are stored in 16 subfolders each, `<Lang>/<Lang>/0/`
to `<Lang>/<Lang>/f/`, chosen by the first hex digit of the SHA-256 of the
file name (`name_shard` in `QC/validation/validate_hf_audio.py`). This
replaces Rukai's earlier `batch_1/` and `batch_2/` folders ("Shard big
languages by name (Recommended)", maintainer, 2026-10-18). Files the XML
references that are not yet at their Hugging Face path are listed by
`audio_upload_manifest.py` in
[CodeAndDocs/docs/audio_upload_manifest.csv](CodeAndDocs/docs/audio_upload_manifest.csv)
(59,407 rows: 33,817 new files to upload, 4.0 GB, and 25,590 Bunun, Rukai
and Yami files already on Hugging Face under the old layout, column
`hf_old_path`, which move into the subfolders by a copy on Hugging Face).

#### Background

The project began in 2007 with the systematic compilation of dictionaries for  the **16 indigenous languages**. Each dictionary took two years to complete, involving the dedication of language teachers, experts, and scholars. By 2014, all dictionaries had been completed, marking a significant milestone in the documentation of Taiwan's indigenous languages.

Recognizing the importance of sustainability, the ILRDF digitized these dictionaries and launched the **Indigenous Languages Online Dictionary** platform. This digital transformation allows the dictionaries to remain dynamic, expandable, and maintainable, becoming a vital resource for language promotion, teaching, research, and learning.

#### Features of the ILRDF Online Dictionaries

1. **Online Access and Search**
   * Users can search for words, view their definitions, listen to pronunciations, and explore examples in real-time.
2. **Downloadable Resources**
   * The platform offers downloadable content for offline learning, including:
     * Word cards
     * Full dictionary text
     * Chinese-indexed versions
3. **Interactive Learning Tools**
   * Features include:
     * **Online Quizzes:** Test your knowledge of the languages.
     * **Word Suggestions:** Contribute or recommend new words.
     * **Examples and Applications:** Practical sentences for immediate learning and use.
4. **Community Engagement**
   * Users can share feedback or discuss usage questions in the **discussion area**, fostering a collaborative environment.
   * Periodic expert consultations ensure updates and accuracy, with the final decisions on word usage returned to the respective indigenous communities
5. **API for Data Collection**
   * The ILRDF provides an **API** that facilitates streamlined data collection and integration into FormosanBank, ensuring efficient access to the full range of dictionary content.

#### Key Features of the Corpus

1. **Comprehensive Data**
   * The corpus offers a rich resource for the study of Formosan languages: example sentences with audio for most of them, plus the full headword inventory of all sixteen dictionaries. The generated statistics table (under "Statistics", below) gives the current breakdown by language.
2. **Audio Integration**
   * High-quality audio files accompany most example sentences, providing an invaluable resource for analyzing pronunciation, phonology, and spoken language contexts.
3. **Translation Availability**
   * Example sentences are translated into **Chinese**, ensuring accessibility for researchers and learners.

#### Significance

1. **Language Preservation**
   * The dictionaries support the documentation and revitalization of endangered indigenous languages, ensuring they remain a living cultural asset.
2. **Accessibility**
   * The online platform makes these resources available to a global audience, transcending geographical boundaries.
3. **Education and Research**
   * With rich examples and structured content, the dictionaries are invaluable for both language learners and researchers.

#### Acknowledgments

This project is made possible through the collaboration of native speakers, linguists, and researchers. Special thanks to the **Indigenous Languages Research and Development Foundation** ([ILRDF](https://www.ilrdf.org.tw/)) for their invaluable contributions and to the broader Formosan communities for their support and engagement.

## Statistics

The table of word counts, audio, translations and glossing is generated from
`statistics/ILRDF_Dicts_corpora_stats.csv` and appears on this corpus's page
on the [FormosanBank site](https://formosanbank.github.io/FormosanBank/).

## How to cite

If you use this corpus, or anything derived from it, in a publication, cite both
FormosanBank and:

the dictionary/ies corresponding to the languages that were used.

* **Amis**: Council of Indigenous Peoples, & Indigenous Languages Research and Development Foundation. (n.d.). _原住民族語言線上辭典: 阿美語_ \[Indigenous Languages Online Dictionary: Amis language]. Retrieved 2026-05-04, from [https://e-dictionary.ilrdf.org.tw/](https://e-dictionary.ilrdf.org.tw/)
* **Atayal**: Council of Indigenous Peoples, & Indigenous Languages Research and Development Foundation. (n.d.). _原住民族語言線上辭典: 泰雅語_ \[Indigenous Languages Online Dictionary: Atayal language]. Retrieved 2026-05-04, from [https://e-dictionary.ilrdf.org.tw/](https://e-dictionary.ilrdf.org.tw/)
* **Bunun**: Council of Indigenous Peoples, & Indigenous Languages Research and Development Foundation. (n.d.). _原住民族語言線上辭典: 布農語_ \[Indigenous Languages Online Dictionary: Bunun language]. Retrieved 2026-05-04, from [https://e-dictionary.ilrdf.org.tw/](https://e-dictionary.ilrdf.org.tw/)
* **Kanakanavu**: Council of Indigenous Peoples, & Indigenous Languages Research and Development Foundation. (n.d.). _原住民族語言線上辭典: 卡那卡那富語_ \[Indigenous Languages Online Dictionary: Kanakanavu language]. Retrieved 2026-05-04, from [https://e-dictionary.ilrdf.org.tw/](https://e-dictionary.ilrdf.org.tw/)
* **Kavalan**: Council of Indigenous Peoples, & Indigenous Languages Research and Development Foundation. (n.d.). _原住民族語言線上辭典: 噶瑪蘭語_ \[Indigenous Languages Online Dictionary: Kavalan language]. Retrieved 2026-05-04, from [https://e-dictionary.ilrdf.org.tw/](https://e-dictionary.ilrdf.org.tw/)
* **Paiwan**: Council of Indigenous Peoples, & Indigenous Languages Research and Development Foundation. (n.d.). _原住民族語言線上辭典: 排灣語_ \[Indigenous Languages Online Dictionary: Paiwan language]. Retrieved 2026-05-04, from [https://e-dictionary.ilrdf.org.tw/](https://e-dictionary.ilrdf.org.tw/)
* **Puyuma**: Council of Indigenous Peoples, & Indigenous Languages Research and Development Foundation. (n.d.). _原住民族語言線上辭典: 卑南語_ \[Indigenous Languages Online Dictionary: Puyuma language]. Retrieved 2026-05-04, from [https://e-dictionary.ilrdf.org.tw/](https://e-dictionary.ilrdf.org.tw/)
* **Rukai**: Council of Indigenous Peoples, & Indigenous Languages Research and Development Foundation. (n.d.). _原住民族語言線上辭典: 魯凱語_ \[Indigenous Languages Online Dictionary: Rukai language]. Retrieved 2026-05-04, from [https://e-dictionary.ilrdf.org.tw/](https://e-dictionary.ilrdf.org.tw/)
* **Saaroa**: Council of Indigenous Peoples, & Indigenous Languages Research and Development Foundation. (n.d.). _原住民族語言線上辭典: 拉阿魯哇語_ \[Indigenous Languages Online Dictionary: Saaroa language]. Retrieved 2026-05-04, from [https://e-dictionary.ilrdf.org.tw/](https://e-dictionary.ilrdf.org.tw/)
* **Saisiyat**: Council of Indigenous Peoples, & Indigenous Languages Research and Development Foundation. (n.d.). _原住民族語言線上辭典: 賽夏語_ \[Indigenous Languages Online Dictionary: Saisiyat language]. Retrieved 2026-05-04, from [https://e-dictionary.ilrdf.org.tw/](https://e-dictionary.ilrdf.org.tw/)
* **Sakizaya**: Council of Indigenous Peoples, & Indigenous Languages Research and Development Foundation. (n.d.). _原住民族語言線上辭典: 撒奇萊雅語_ \[Indigenous Languages Online Dictionary: Sakizaya language]. Retrieved 2026-05-04, from [https://e-dictionary.ilrdf.org.tw/](https://e-dictionary.ilrdf.org.tw/)
* **Seediq**: Council of Indigenous Peoples, & Indigenous Languages Research and Development Foundation. (n.d.). _原住民族語言線上辭典: 賽德克語_ \[Indigenous Languages Online Dictionary: Seediq language]. Retrieved 2026-05-04, from [https://e-dictionary.ilrdf.org.tw/](https://e-dictionary.ilrdf.org.tw/)
* **Thao**: Council of Indigenous Peoples, & Indigenous Languages Research and Development Foundation. (n.d.). _原住民族語言線上辭典: 邵語_ \[Indigenous Languages Online Dictionary: Thao language]. Retrieved 2026-05-04, from [https://e-dictionary.ilrdf.org.tw/](https://e-dictionary.ilrdf.org.tw/)
* **Truku**: Council of Indigenous Peoples, & Indigenous Languages Research and Development Foundation. (n.d.). _原住民族語言線上辭典: 太魯閣語_ \[Indigenous Languages Online Dictionary: Truku language]. Retrieved 2026-05-04, from [https://e-dictionary.ilrdf.org.tw/](https://e-dictionary.ilrdf.org.tw/)
* **Tsou**: Council of Indigenous Peoples, & Indigenous Languages Research and Development Foundation. (n.d.). _原住民族語言線上辭典: 鄒語_ \[Indigenous Languages Online Dictionary: Tsou language]. Retrieved 2026-05-04, from [https://e-dictionary.ilrdf.org.tw/](https://e-dictionary.ilrdf.org.tw/)
* **Yami**: Council of Indigenous Peoples, & Indigenous Languages Research and Development Foundation. (n.d.). _原住民族語言線上辭典: 雅美語_ \[Indigenous Languages Online Dictionary: Yami language]. Retrieved 2026-05-04, from [https://e-dictionary.ilrdf.org.tw/](https://e-dictionary.ilrdf.org.tw/)

Each citation is the `citation` attribute of that language's `<TEXT>` (the
same in its sentence file and its headword file).

## License

**License:** CC BY-NC 4.0
**Rights source:** the Indigenous Languages Research and Development Foundation (ILRDF), which publishes these dictionaries under this licence; date not recorded in this repository; evidence: ask maintainer

The `@copyright` value was recorded without a version (`CC-BY-NC`) until
2026-10-16, when it was normalized to `CC BY-NC 4.0` under POL-042 (a value
that names no version is 4.0).

Every `TEXT` carries `copyright="CC BY-NC 4.0"`. See also
[CodeAndDocs/source_data/RIGHTS.md](CodeAndDocs/source_data/RIGHTS.md).

FormosanBank publishes this corpus under **CC BY-NC 4.0** (the `copyright` value of every `TEXT` element).

The online dictionary's current [copyright statement](https://e-dictionary.ilrdf.org.tw/about?id=6c987092-47c7-ef11-bd58-00155db40116) says that ILRDF-authored works may be reproduced, publicly broadcast, or publicly transmitted within a reasonable scope when the source is identified. Other protected uses require permission unless an applicable fair-use provision applies. Users should consult the current statement and the source terms before reusing this corpus.

## Notes and caveats

#### Summary

* **1,251 sentences are no longer in ILRDF's current dictionary.** They are kept as FormosanBank published them in 2024 and carry an `S/@source` saying so.
* **24 `?` are left where the source lost a letter** (Kanakanavu, Saaroa and Tsou), because the intended word could not be confirmed.
* **1,438 recordings are published without a transcription**, as `AUDIO` directly under `TEXT`, with `AUDIO/@source` naming the example it belongs to.
* **13 sentences have no recording**, because every recording the source has for them is broken or could not be downloaded.

#### Headword files

* **Roots.** An entry's root is the one ILRDF's data names; no word was segmented to find one. 203 headwords had listed roots that ended in a number. This number did not reliably suggest a distinct root -- the words in question had meanings plausibly related to the already-listed root. Thus, they were deleted. In Seediq, 8 headwords listed as their root a different word for the same thing, not a word they are built on (*kucu* 'shoe' listed *ramil*); those 8 roots are not written. They are listed in [`root_removals.tsv`](CodeAndDocs/dictionary_format/root_removals.tsv). In Kanakanavu, 13 roots that have no entry of their own are spelled in the source both with and without a glottal stop (`vura'ʉ-` and `vuraʉ-`, both under words for 'hit'). Each pair is one root: the entries that name either spelling point to one record, and each entry's `original_root` keeps the spelling the source gives it. The pairs are listed in [`glottal_root_only_links.tsv`](CodeAndDocs/dictionary_format/glottal_root_only_links.tsv) and the last row of [`glottal_root_links.tsv`](CodeAndDocs/dictionary_format/glottal_root_links.tsv).
* **Voice.** `voice` on an original FORM is ILRDF's own focus label for that word, written as the source has it; two labels on one definition are joined by a period. ILRDF publishes no definition of its labels. The standard FORM's `voice` is derived from it by the shared conversion table `Glossing/ConversionTables/ILRDF_Dicts.tsv`: 主事 is AV, 受事 is PV, 處所 is LV, and 受惠, 工具 and 受益 are OV. The other six labels are not standardized, because it is not known what they mark in each language; they stay on the original FORM only. Of the 13,327 entries with a label, 12,352 have a standard voice. Where a definition pairs an unstandardized label with a standardized one, the standard FORM keeps the unstandardized label as the source writes it, in the source's order: `使役.PV` 120, `AV.使役` 83, `AV.互相` 10, `PV.使役` 3. Thao has no OV, so its one 工具 stays as written (`LV.工具`). The 975 entries without a standard voice have only unstandardized labels. How often each label is written, by language:

| Label | Standard voice | Total | By language |
|---|---|---|---|
| 主事 | AV | 7,198 | Atayal 1,824; Bunun 2,050; Kavalan 546; Saaroa 418; Saisiyat 47; Sakizaya 197; Thao 298; Tsou 1,818 |
| 受事 | PV | 3,522 | Amis 4; Atayal 1,020; Bunun 473; Kavalan 671; Puyuma 1; Saaroa 306; Saisiyat 32; Sakizaya 144; Thao 345; Tsou 526 |
| 處所 | LV | 1,207 | Atayal 271; Bunun 316; Saisiyat 29; Sakizaya 21; Thao 199; Tsou 371 |
| 工具 | OV (Thao: not standardized) | 265 | Atayal 130; Bunun 111; Saisiyat 14; Sakizaya 9; Thao 1 |
| 受惠 | OV | 189 | Atayal 189 |
| 受益 | OV | 19 | Bunun 19 |
| 使役 | not standardized | 724 | Bunun 188; Kavalan 461; Saaroa 16; Sakizaya 59 |
| 指示 | not standardized | 320 | Tsou 320 |
| 成果 | not standardized | 73 | Bunun 73 |
| 互相 | not standardized | 63 | Bunun 63 |
| 時間 | not standardized | 8 | Bunun 8 |
| 原因 | not standardized | 3 | Bunun 3 |

* **Bound forms.** 1,466 entries are tagged `bound="yes"`: forms the source writes with a hyphen at an edge. 584 of them are roots the source names but gives no entry, so they have no translation. 61 are affixes that other entries name as their root; an affix that no entry names as its root has no entry.

#### Phonology and the standard tier

**Derived tiers** come from the shared FormosanBank tools: the `standard` FORM from `standardize.py`, the IPA `PHON` from `add_phonology.py`. The original tier is assumed to be written in the 2005 official orthography (Ortho113) for all sixteen languages, so both PHON tiers are generated from the same table.

Both PHON tiers are generated, never hand-edited. **The original tier is
assumed to be written in Ortho113** for all sixteen languages (maintainer,
2026-10-16), so original and standard PHON are generated from the same
Ortho113 table, with the column chosen by each file's `dialect`.

The standard tier is the original with accents removed (`standardize.py
--remove_accents`), so it keeps the source's spelling, except in two languages
that go through a shared conversion table:

* **Puyuma** (Nanwang) writes `lr`, the 1994 spelling, which the official
  orthography writes `ll`:
  [`Puyuma_94_113.tsv`](../../Orthographies/ConversionTables/Puyuma_94_113.tsv)
  converts it in 6,030 entries (e.g. `Alripay` → `Allipay`, `-agelr` →
  `-agell`; `standard_root` follows).
* **Tsou** types `x` for `ʉ`:
  [`Tsou_113_113.tsv`](../../Orthographies/ConversionTables/Tsou_113_113.tsv)
  converts it in 56 entries (e.g. `mxchx` → `mʉchʉ`).

#### Source-side alternatives

* **620 records whose alternative wordings could not be read unambiguously are not published as text**; each is listed in [`split_report.csv`](CodeAndDocs/docs/split_report.csv).

#### Recordings

* **One `S` per distinct recording; identical copies kept once.** The same sentence is often printed under several headwords, each copy with its own recording. Byte-identical copies are published once (98,529 copies). A sentence with *k* different recordings becomes *k* `S` with the same text and translations (15,599 added `S`).
* **FormosanBank's 2024 recording first.** Where the 2024 recording is byte-identical to a 2026 one, the file keeps its existing name. Where the 2026 source has a different usable recording, the 2026 one goes on the sentence under a new file name, and the 2024 recording is kept without a transcription (708 recordings).
* **File types are kept.** 2,162 recordings are WebM (`.webm`) and 16 MP4 (`.mp4`); they are not converted.
* **Yami: the village is in the file name.** The source records most Yami sentences in three villages. They are published as three `S` (朗島 first, then 野銀, then 漁人), with files named `<id>_<village>.<ext>`, e.g. `Yami_4596_野銀.mp3`.
* **Broken recordings are dropped.** 157 files from the 2026 source are empty, and 3 Paiwan files could not be downloaded. Where the sentence has another working recording, that one is used; 13 sentences are left with no recording.
* **One recording printed for several sentences.** In 285 cases the 2024 publication attached one recording to two to four different sentences. Where they were really one sentence printed twice (18 cases), they are merged into one `S`, the other reading kept as a variant. In the other 267 cases no member keeps the recording; the 244 that the 2026 source no longer has are published once without a transcription.
* **Recordings of alternatives.** When the source prints alternatives in one item, its recording is not attached to any of the resulting sentences; it is published without a transcription (486 recordings).

Every recording that is not published, and why, is in [`audio_not_published.csv`](CodeAndDocs/docs/audio_not_published.csv) (99,963 rows, 98,534 of them identical copies).

## Reproduction and processing

### How to reproduce

The corpus is rebuilt from committed snapshots of the ILRDF API, with no network access and no environment variables:

```bash
bash Corpora/ILRDF_Dicts/CodeAndDocs/generate_xml.sh
```

This rebuilds everything from committed files and needs no network access and
no environment variables (`PYTHON` optionally selects the interpreter). The
shared QC tools come from the FormosanBank checkout the script sits in. The
FormosanBank commit the published XML was built against is recorded in
[CodeAndDocs/provenance.json](CodeAndDocs/provenance.json) (POL-052; provenance
only, a rebuild always runs the current tools).
`CodeAndDocs/validate.sh` runs the published-id audit and the corpus tests.

What the build needs: a Python with the repository's `requirements.txt`
installed (the corpus scripts use `lxml` and `rapidfuzz`). It reads only
files under `Corpora/ILRDF_Dicts/CodeAndDocs/` and the shared tools and
`Orthographies/Ortho113` of the same checkout; it writes the 32 XML files under
`XML/`, `manual_edits.xml/.md`, `old_to_new_ids.csv`,
`docs/split_report.csv`, `docs/audio_not_published.csv`,
`docs/recording_split_ids.csv`, `docs/edge_space_report.csv` and
`provenance.json`, and prints a digest of the XML (see
[CodeAndDocs/docs/reproduction.md](CodeAndDocs/docs/reproduction.md)).

To check the result:

```bash
bash Corpora/ILRDF_Dicts/CodeAndDocs/validate.sh
```

It runs `generate_xml.py audit` (every id in the XML must be declared in
`source_data/published_ids.csv`, no declared id may silently disappear, and
no id may come to point at different source GUIDs) and then the corpus's own
tests (`python -m pytest CodeAndDocs/tests`).

The audio is not needed for the build. To fetch it, run
`Corpora/ILRDF_Dicts/download_audio_data.sh`. The corpus XML, retained processing materials, and audio download script are available in FormosanBank.

To add phonology to these files yourself, from the repository root:

```bash
for d in Corpora/ILRDF_Dicts/XML/*/; do
    case "$(basename "$d")" in Puyuma|Tsou) continue ;; esac
    python QC/utilities/standardize.py --corpora_path "$d" \
        --remove_accents --ortho-path Orthographies/Ortho113
done
python QC/utilities/standardize.py --corpora_path Corpora/ILRDF_Dicts/XML/Puyuma \
    --tsv_path Orthographies/ConversionTables/Puyuma_94_113.tsv --ortho-path Orthographies/Ortho113
python QC/utilities/standardize.py --corpora_path Corpora/ILRDF_Dicts/XML/Tsou \
    --tsv_path Orthographies/ConversionTables/Tsou_113_113.tsv --ortho-path Orthographies/Ortho113
python QC/utilities/add_phonology.py --corpora_path Corpora/ILRDF_Dicts/XML \
    --orthography Ortho113
```

Re-scraping the API is a separate, deliberate step ([`docs/reproduction.md`](CodeAndDocs/docs/reproduction.md)), because it can add, remove or reword source records. The FormosanBank commit the published XML was built against is recorded in [`provenance.json`](CodeAndDocs/provenance.json).

**Full regeneration** re-scrapes the ILRDF API first; see
[CodeAndDocs/docs/reproduction.md](CodeAndDocs/docs/reproduction.md).

**POL-047 deviation:** besides the canonical steps, the build runs six
corpus-local steps — `generate_dictionary.py` (headword files),
`build_manual_edits.py` (renders `manual_edits.xml` from the reviewed repair
table), `split_alternatives.py` (source-side alternatives, after the
manual edits and before `clean_xml.py`, because the repairs must match the
unsplit text), `one_recording_per_s.py` (after the split, so that only
sentences that keep their recordings are split by recording) and
`tidy_edge_spaces.py` (after `clean_xml.py`, which turns full-width
`？！．` into ASCII and so exposes some of these spaces) and
`untranscribed_companions.py` (last: moves the recordings that belong to no
sentence into a file of their own).

The steps, in order:

1. `generate_xml.py generate` — sentences from the snapshots; main's ids from
   the frozen ledger; main's withdrawn sentences from the 2024 snapshot;
   recordings (below); dialects from main.
2. `generate_dictionary.py` — headword entries.
3. `build_manual_edits.py`, then the shared `QC/cleaning/apply_manual_edits.py`.
4. `split_alternatives.py --apply`.
5. `one_recording_per_s.py` — one `S` per distinct recording.
6. `QC/cleaning/clean_xml.py`.
7. `tidy_edge_spaces.py` — spaces next to punctuation at the edges of a form.
8. `dictionary_format.py` — headword files: roots, voice, merged entries, bound forms.
9. `QC/utilities/standardize.py --remove_accents --ortho-path Orthographies/Ortho113`, one language at a time; Puyuma with `--tsv_path Orthographies/ConversionTables/Puyuma_94_113.tsv` and Tsou with `--tsv_path Orthographies/ConversionTables/Tsou_113_113.tsv` instead.
10. `QC/glossing/apply_gloss_standard.py --voice-attribute-only` — headword files: the standard FORM's voice.
11. `QC/utilities/add_phonology.py --orthography Ortho113`.
12. `untranscribed_companions.py` — recordings that belong to no sentence into `<Language>_untranscribed.xml`.

`generate_xml.sh` itself prints these as thirteen steps ("1/13" to "13/13"),
because it counts rendering `manual_edits.xml` and applying it separately.
The next section follows the script's thirteen steps.

### What each step does

Before step 1, `generate_xml.sh` compares the FormosanBank commit it is run
from with the one recorded in `provenance.json` and prints a note if they
differ; nothing stops on it (POL-052). It makes an empty temporary folder for
step 7 and deletes it on exit. Every corpus script is run from
`CodeAndDocs/`.

#### Step 1/13: `generate_xml.py generate` (sentence files)

- Reads `source_data/source_manifest.json` and, for each of the 16 languages,
  its gzipped API snapshot under `source_data/snapshots/`; it stops if the
  SHA-256 of the compressed or uncompressed snapshot differs from the
  manifest.
- Loads the exclusion and override tables: `audio_exclusions.json`
  (recordings never used), `source_content_exclusions.json` (translations
  that are not translations) and `translation_language_overrides.json`.
- Walks every published headword of the snapshot (one with a frequency above
  0 or a source) and every example sentence under it. Each sentence's text is
  Unicode-normalized (NFC, zero-width spaces removed), curly and CJK quotation
  marks (`‘’“”「」『』《》`) become straight `'` and `"`, and runs of spaces
  are collapsed. A sentence with no letter or digit, or whose text is a
  placeholder (`-`, `---`), is skipped. A sentence whose translation is a
  placeholder is set aside and published only if the frozen id ledger claims
  it.
- In Kanakanavu, Saaroa and Tsou, a `?` between two letters is replaced only
  when the repaired word (with `ʉ`, or `ɨ`) already occurs intact in that
  language's snapshot; the most frequent attested candidate wins.
- Sentences with identical text are merged into one record, which takes the
  lowest of their source GUIDs as its id. A translation is tagged `zho`,
  unless an override names another language or the "translation" is the
  sentence itself (then the language's own ISO code). Recordings whose storage
  id is in `audio_exclusions.json` are left out.
- Maps the records onto FormosanBank's 2024 publication: reads the
  hash-checked 2024 snapshot (`source_data/main_2024/`) and
  `source_data/main_id_ledger.csv` (it stops unless the ledger covers every
  2024 id exactly). A record the ledger matches keeps the 2024 id; 2024
  duplicates merged into it add their distinct translations; a ledger row
  `withdrawn` is published from the 2024 snapshot with the `S/@source` above.
- Chooses each sentence's recordings by the rules in `audio_recordings.py`
  (see "Recordings" above), using the frozen `audio_fingerprints.tsv` and
  `audio_rulings.json`. A 2024 recording replaced by a different 2026 one
  becomes untranscribed audio.
- Leaves out the record `source_repairs.json` marks `withdraw` (Puyuma_888),
  publishing its recording as untranscribed audio, and applies
  `shared_clips.json` (merge the 18 pairs; take the shared recording off the
  other groups' sentences, and publish 244 of them once as untranscribed
  audio).
- Writes `XML/<Language>/<Language>.xml`: `TEXT` with `id`
  (`ILRDF_Dicts_<Language>`), `xml:lang`, `source`, `audio="segmented"`,
  `dialect` and `glottocode` from the 2024 publication (else
  `dialect="unknown"`), `copyright`, `citation` and `BibTeX_citation`; then
  the untranscribed `AUDIO`; then one `S` per record, sorted by text, holding
  the original `FORM`, any `ver="alt"` FORMs, the `TRANSL`s (a second one in
  the same language gets `ver="alt"`) and the `AUDIO`s.
- After all 16 languages, writes `old_to_new_ids.csv` (adding a row for each
  ruled sentence that publishes nothing) and `docs/audio_not_published.csv`.
  It stops if an override or exclusion was never used, or if one recording
  URL belongs to sentences with different texts.

#### Step 2/13: `generate_dictionary.py` (headword files)

For each language, takes every published headword of the snapshot, normalized
as above, merges headwords with identical text (id `<Language>_d` + the lowest
word GUID), and gives it one `TRANSL xml:lang="zho"` per distinct sense
(the source's Chinese explanation; empty or placeholder senses skipped).
Senses after the first get `ver="alt"`; the source's parts of speech, joined
with `; `, go in that sense's `TRANSL/@notes`. Headword senses listed in
`source_content_exclusions.json` are left out (it stops if one is never used),
and a headword left with no sense is not published. The `TEXT` attributes are
the sentence file's, with `_dictionary` added to the `id`. Writes
`XML/<Language>/<Language>_dictionary.xml`.

#### Step 3/13: `build_manual_edits.py --xml-dir XML`

Reads `source_data/source_repairs.json`, ignores the `withdraw` repair
(handled in step 1), finds every `S` whose original FORM is exactly a repair's
"before" text, and writes `manual_edits.xml` with the "after" text. It exits
with an error if a repair finds no target. It runs before the split (step 5)
because the split rewrites the text a repair matches on (one Thao record is
both repaired and split).

#### Step 4/13: `QC/cleaning/apply_manual_edits.py --corpora_path XML`

The shared tool re-applies the records in `manual_edits.xml` to the original
tier (POL-030) and regenerates the changelog `manual_edits.md`.

#### Step 5/13: `split_alternatives.py --apply --xml-dir XML --report docs/split_report.csv`

Runs over the sentence and headword files. A sentence with `S/@source` (a
2024-only sentence) is left untouched. A sentence named in
`source_data/alternative_rulings.json` is replaced by exactly the `S`
records the ruling lists (it stops if a ruling finds no record). Every other
original FORM goes through the automatic resolution:

1. `=`: an inline `(= x)` or a trailing `= x` yields two readings.
2. A record holding several sentences is cut into fragments: numbered
   examples `1.` `2.`…, a slash after sentence-final punctuation, or
   `(a) / (b)`.
3. In each fragment, every slash site is classified. Options with different
   word counts are a **lexical alternative** (only if the longer option
   shares a word, at Levenshtein similarity 0.60 or more, with the shorter
   one); options with the same word count and similarity 0.50 or more are a
   **spelling variant**; anything else is not confident, and the fragment is
   dropped. More than 4 lexical readings also drops the fragment.
4. A bracket is kept as written if it holds Chinese or Japanese characters,
   a word listed in `source_data/bracket_annotations.csv`, a capitalized
   word (a proper noun) or a number; otherwise it is classified like a slash
   option against the word before it, or the fragment is dropped.

A headword differs in one respect: a slash between whole headwords is two
entries (or one entry with a spelling variant), never "not confident", and a
spaced trailing bracket that is not annotation is read as a second form.

Lexical alternatives become separate `S` (the first keeps the id, then `-opt`,
`-opt3` …); spelling variants become `FORM kindOf="original" ver="alt"`.
A rewritten original FORM gets `notes="source: <the source text>"`. Whenever
a record is rewritten, split, deleted, or replaced by a ruling that does not
keep its audio, its `AUDIO` moves to the top of `TEXT` as untranscribed
audio, with `AUDIO/@source` "ILRDF example <id>; its source text prints
alternatives". A record with no readable fragment is deleted. Every rewritten,
dropped and ruled record is written to `docs/split_report.csv`.

#### Step 6/13: `one_recording_per_s.py --xml-dir XML --report docs/recording_split_ids.csv`

In the sentence files only, replaces each `S` that still holds more than one
`AUDIO` by one copy per recording (same FORMs and TRANSLs, one `AUDIO` each),
ids `<id>`, `<id>-opt`, `<id>-opt3` …; it stops if such an id already exists.
The added ids are written to `docs/recording_split_ids.csv`.

#### Step 7/13: `QC/cleaning/clean_xml.py --corpora_path XML --reference_dir <empty folder>`

The shared cleaner: replaces non-breaking spaces, NFC-normalizes, unescapes
HTML entities and normalizes punctuation and spacing in every non-standard
FORM (this is where full-width `？！．` become ASCII), and cleans the
`TRANSL` text. Because `--reference_dir` points at an empty folder, no
`attestation.txt` is found, so the cleaner's attestation-based apostrophe
(glottal) correction of the original tier does not run for this corpus. Its
warnings file is deleted at the end of the build.

#### Step 8/13: `tidy_edge_spaces.py --xml-dir XML --report docs/edge_space_report.csv`

On every original FORM (base and `ver="alt"`, sentence and headword files)
applies, in this order: remove a stray leading period; remove the space after
opening punctuation at the start; remove the spaces inside a bracket group
that ends the text; remove the space before sentence-final `.` `?` `!`;
remove the space before closing punctuation at the end. Writes every changed
form, with the rules that fired, to `docs/edge_space_report.csv`.

#### Step 9/13: `dictionary_format.py --xml-dir XML --report docs/dictionary_format_report.csv`

Headword files only. It runs after the two cleaning steps because its tables
name each record by the text those steps leave on the original tier. In order:

1. **Yami bracketed companions.** A source headword such as `nginom (ji)` is
   the word `nginom` in the form used with `ji`. The record of the companion
   word is dropped. Where the dictionary also has the plain word, the
   bracketed word's translations join that entry, each with the note
   `with ji`; otherwise the word keeps its own entry with that note on its
   FORM.
2. **Affixes.** The entries in `dictionary_format/affix_removals.tsv` are
   dropped: affixes get no entry. The affixes in
   `dictionary_format/affixes_kept_as_roots.tsv` are the exception: other
   entries name them as their root, so they keep their entry, tagged
   `bound="yes"`, and are their own root.
3. **Merged entries.** The entries in `dictionary_format/glottal_merges.tsv`
   (spellings that differ only by `'` or `^`, meanings very close) and
   `dictionary_format/same_spelled_merges.tsv` become one entry: the spelling
   ILRDF counts as more frequent is the FORM, another spelling is a FORM with
   `ver="alt"`, and the translations are joined without repeats.
4. **Voice.** The source's focus label of a definition is written as `voice`
   on the original FORM of a one-word entry; two labels on one definition
   are joined by a period in the source's order. An entry whose definitions
   carry different labels becomes one record per label (ids `<id>`,
   `<id>-f2`, …), and its definitions with no label a record with no voice.
5. **Roots.** `S/@original_root` is the source's root (`derivativeRoot`); a
   number at its end is dropped; `X(Y)` is two roots. `S/@root_id` is the
   entry of that spelling: exactly, else ignoring capitals (never Kavalan `R`
   or Saisiyat `S`) and the marks `-` `<>`. A root that differs from an entry
   by `'` or `^` is that entry's only where the pair is listed in
   `dictionary_format/glottal_root_links.tsv` (pairs read for meaning one by
   one); two such roots with no entry are one root where the pair is listed in
   `dictionary_format/glottal_root_only_links.tsv`; otherwise it is a root of
   its own. A root listed for the entry in `dictionary_format/root_removals.tsv`
   is not written. A root
   with no entry gets a record with a FORM and no translation. An entry for
   which the source names no root is its own root when other entries name
   it as their root, and has no root attributes otherwise. Where an entry of exactly
   the root's spelling exists, it is the one named, capitals included. A root
   that is an entry split by focus label (step 4) names every record of that
   entry: the spelling once per record in `original_root`, their ids in the
   same order in `root_id`. A word split off a headword that held two words
   (`-opt` ids) takes the headword's root only if the root is part of the
   word; otherwise it has no root attributes. A multi-word phrase is never a
   root: an entry whose source root is a phrase has no root attributes, no
   record is made for the phrase, and a multi-word entry is never its own
   root. Every root is a record of one of the corpus's dictionary files.
6. **Record decisions.** The rows of `dictionary_format/record_edits.tsv`,
   each naming a record's id, its FORM and the translation it expects: a
   translation that is not one is removed or corrected; an editor's remark is
   taken out of a translation or a headword; a reference in brackets after a
   definition, and a definition that only says which words a root is the
   root of, move to the FORM's `notes`; a multi-word headword loses its
   final punctuation; a record of the sentence file that is a word leaves it
   or becomes an entry (rows with `sentences` in the first column act on
   `XML/<Language>/<Language>.xml`). When a sentence-file record that is a
   word leaves the file because the same word is already an entry, its
   recording goes to that entry (`dictionary_format/recordings_moved_to_entries.tsv`,
   six rows naming the entry, its translation and the recording). Eight headword
   entries carry a recording (Thao 5, Tsou 3); the `AUDIO` counts in the tables
   above are those of the sentence files.
7. **Bound forms.** An entry whose FORM begins or ends with a hyphen, or is
   wholly in angle brackets, is tagged `bound="yes"`. The file is marked
   `dictionary="yes"`.

Every table row names a record's id and the text it expects; the step stops
if a row no longer matches. What it did to each record is written to
`docs/dictionary_format_report.csv`. `S/@standard_root` is written by step 10.

#### Step 10/13: `QC/utilities/standardize.py --remove_accents --ortho-path Orthographies/Ortho113`, once per language; Puyuma and Tsou with `--tsv_path`

Creates the `standard` FORM of every sentence and headword by copying the
original (variant FORMs get matching standard variants), removes null units
from `S`, and strips accents except those the language's reference
orthography attests. No letter conversion is applied, except in Puyuma
(`Puyuma_94_113.tsv`, Nanwang column: `lr` → `ll`) and Tsou
(`Tsou_113_113.tsv`: `x` → `ʉ`), which run with `--tsv_path` in place of
`--remove_accents`; that mode strips accents the same way. `--ortho-path` is
used only for the check of whether a hyphen is a letter. Its warnings files,
one per language, are deleted at the end of the build.

#### Step 11/13: `QC/glossing/apply_gloss_standard.py --voice-attribute-only --write`, once per headword file

Writes `voice` on the standard FORM of each headword entry from the original
FORM's label, through `Glossing/ConversionTables/ILRDF_Dicts.tsv` (the rules
file it also needs is `CodeAndDocs/dictionary_format/voice.rules.tsv`). A
label the table does not convert gets no standard voice. Sentence files are
not touched.

#### Step 12/13: `QC/utilities/add_phonology.py --corpora_path XML --orthography Ortho113`

Generates the original and standard `PHON` from the Ortho113 tables, the IPA
column chosen by each file's `dialect`.

#### Step 13/13: `untranscribed_companions.py --xml-dir XML`

The steps above leave every recording that belongs to no sentence directly
under the language file's `TEXT`. An `AUDIO` there reads as a recording of
the whole file, so this step moves them, in order, into
`<Language>_untranscribed.xml` beside it: the same `TEXT` start tag with
`_untranscribed` added to its id, and nothing but the `AUDIO` elements
(1,438 recordings in 16 files). The language file keeps every other byte.

#### After step 13

Deletes `cleaner_warnings.csv`, `html_entities.log` and
`standardize_warnings.csv` from `XML/` (POL-033: review output, not corpus
data), writes `provenance.json` with the current FormosanBank commit, and
prints the commit and the XML digest.

#### Files in `CodeAndDocs/`

| | |
|---|---|
| `generate_xml.sh` | the reproduction entry point (build only) |
| `validate.sh` | id audit + corpus tests |
| `generate_xml.py` | sentences; also the `ledger` and `audit` modes |
| `generate_dictionary.py` | headword entries |
| `dictionary_format.py` | headword files: roots, voice, merged entries, affixes, bound forms |
| `dictionary_format/*.tsv` | the reviewed tables that step reads: affixes removed or kept as bound roots, entries merged, root corrections, roots linked to an entry across `'` or `^`, record decisions |
| `qc_settings.json` | per-corpus validator settings, each with its reason: a root is matched to its entry without regard to capitals, and without regard to `'` and `^` |
| `split_alternatives.py` | source-side alternatives and the per-sentence rulings |
| `build_manual_edits.py` | renders `manual_edits.xml` from the repair table |
| `match_main_ids.py` | one-off: matched main's sentences to the 2026 source; wrote `main_id_ledger.csv` |
| `snapshot_main_xml.py` | one-off: wrote the POL-035 snapshot in `source_data/main_2024/` |
| `audio_recordings.py` | which recordings each sentence carries, and their file names |
| `one_recording_per_s.py` | build step: one `S` per distinct recording |
| `untranscribed_companions.py` | build step: recordings that belong to no sentence into `<Language>_untranscribed.xml` |
| `tidy_edge_spaces.py` | build step: the space next to punctuation at the start/end of an original FORM |
| `freeze_audio_fingerprints.py` | one-off: wrote `source_data/audio_fingerprints.tsv` from the fingerprinting run |
| `audio_upload_manifest.py` | lists referenced audio not yet at its Hugging Face path (`docs/audio_upload_manifest.csv`: new files, and files that only move into the sharded folders), offline, from the frozen listing; uploads nothing |
| `refresh_source.py` / `.sh` | re-scrape the API into snapshots (not part of reproduction) |
| `tests/` | `python -m pytest CodeAndDocs/tests` |
