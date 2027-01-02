# NTU Corpus of Formosan Languages

Glossed sentences and stories in ten Formosan languages from National Taiwan
University's online NTU Corpus of Formosan Languages: examples from grammar
books, elicited sentences, and transcribed narratives and conversations, most
with word-by-word and morpheme-by-morpheme glosses in English and Mandarin, and
audio for the grammar examples and the stories.

## Languages and dialects

Ten languages, one dialect each. The language is the `xml:lang` attribute of each
file's `TEXT` element and the dialect its `dialect` attribute; the values below
were read from all 196 published files.

| Language | `xml:lang` | `dialect` | Files (subcorpus) | NTU's source folder |
| --- | --- | --- | --- | --- |
| Amis | `ami` | Coastal | 18 (Stories) | `story/Amis_Ciwkangan` |
| Atayal | `tay` | Wenshui | 11 (Stories) | `story/Atayal_Mayrinax` |
| Bunun | `bnn` | Junqun | 1 (Sentences), 13 (Stories) | `sentence/Bunun_Isbukun`, `story/Bunun_Isbukun` |
| Kanakanavu | `xnb` | Kanakanavu | 2 (Grammar), 1 (Sentences), 19 (Stories) | `Kanakanavu_Kanakanavu` in all three |
| Kavalan | `ckv` | Kavalan | 31 (Stories) | `story/Kavalan_Xinshe` |
| Rukai | `dru` | Wutai | 1 (Sentences), 22 (Stories) | `sentence/Rukai_Vedai`, `story/Rukai_Vedai` |
| Saisiyat | `xsy` | Saisiyat | 20 (Stories) | `story/Saisiyat_Tong-he` |
| Sakizaya | `szy` | Sakizaya | 2 (Grammar), 15 (Stories) | `grammar/Sakizaya_Sakizaya`, `story/Sakizaya_Sakizaya` |
| Seediq | `trv` | Tegudaya | 2 (Grammar), 26 (Stories) | `grammar/Seediq_Tgdaya`, `story/Seediq_Tgdaya` |
| Tsou | `tsu` | Tsou | 12 (Stories) | `story/Tsou_Tsou` |

`trv` is the ISO 639-3 code for both Seediq and Truku; with `dialect="Tegudaya"`
these files are Seediq. NTU's folder names give the dialect as NTU names it:
[dialect_sources.yaml](../../docs/site/dialect_sources.yaml) lists Ciwkangan, Mayrinax, Isbukun, Vedai and
Tgdaya as other names of Coastal, Wenshui, Junqun, Wutai and Tegudaya. For
Kavalan (folder `Xinshe`) and Saisiyat (folder `Tong-he`) the XML records the
language name as the dialect.

## Source

[The NTU Corpus of Formosan Languages](https://corpus.linguistics.ntu.edu.tw/#/) is the first large open corpus of Formosan languages. The NTU Corpus is a comprehensive and meticulously curated dataset representing 10 Indigenous Formosan languages: Kanakanavu, Rukai, Saisiyat, Tsou, Kavalan, Amis, Seediq, Atayal, Sakizaya, and Bunun. This corpus includes texts, audio recordings, elicited sentences, and example sentences from various sources such as grammar books and narrative collections. Designed to support linguistic research and revitalization efforts, the NTU Corpus provides a unique window into the diversity and complexity of Formosan languages.

It consists of three main sections:

* Grammar (examples derived from grammar textbooks)

* Sentences (individual sentences recorded during fieldwork and transcribed and glossed).

* Stories (narratives recorded during fieldwork and transcribed and glossed.)

FormosanBank builds the corpus from NTU's own published data files (JSON), not
from the website: NTU's release of 2026-01-10, with three Saisiyat stories from
its release of 2024-04-08 ("How to reproduce" below names the files). The 52
grammar, 139 sentence and 187 story JSONs become `XML/Grammar` (two files each
for Kanakanavu, Sakizaya and Seediq: the grammar's sentences, `<Language>.xml`, and
the vocabulary list of its appendix 2, `<Language>_wordlist.xml`, a word list whose
`TEXT` carries `dictionary="yes"`), `XML/Sentences` (one file each for Bunun,
Kanakanavu and Rukai) and `XML/Stories` (187 files, one per story, in all ten
languages).

#### Public audio

Run `./download_audio_data.sh` from this corpus directory to download the
public Grammar and Stories datasets from Hugging Face. The download is pinned
by the repository-level `audio_sources.json` contract and does not require a
Hugging Face account.

The Grammar source currently has 3,754 usable recordings. One Seediq URL was
corrected to the filename that is actually published by NTU. Two source URLs
return 404 and one returns an empty response; their unusable `AUDIO` references
were removed and remain documented in `missing_audio.csv` and the per-language
`failed_audio.csv` files.

NTU gives two Sakizaya recordings to two different words each: `Sakizaya_A2-10-132.mp3`
to *misipu* 擦拭 and *misiwasiw* 篩, and `Sakizaya_A2-14-28.mp3` to *sasipu* 橡皮擦 and
*sepat a bataan* 四十. By the numbering of the files, each belongs to the first word of
its pair, *misipu* and *sepat a bataan*, which keep it. *misiwasiw* and *sasipu* have no
audio, and the two recordings are also listed as untranscribed audio in
`Sakizaya_wordlist_untranscribed.xml`
([CodeAndDocs/pipeline/misattributed_audio.tsv](CodeAndDocs/pipeline/misattributed_audio.tsv)).

Only the Grammar and Stories subcorpora have audio: the repository's
`audio_sources.json` lists a Hugging Face dataset for each of those two and none
for Sentences.

#### Glossing conventions

The glossing conventions for the NTU Corpus primarily follow the [**Leipzig Glossing Rules**](https://www.eva.mpg.de/lingua/resources/glossing-rules.php), with modifications to better capture the linguistic specificity of Formosan languages. Below are the alternative treatments for Leipzig Rules 6, 7, and 10, as well as other adopted coding conventions.

##### Modifications to Leipzig Glossing Rules

1. **Rule 6 - Non-Overt Elements**
   * The symbol `[ ]` or `Ø` is not used for glossing non-overt elements.
   * Example:
     * **akoy** (Saisiyat) is glossed as `AF.many`.
     * In Tsou, the non-overt element in **bonu** ('to eat') is glossed as `eat.AF`.
2. **Rule 7 - Inherent Categories**
   * Coding for inherent categories is **not used**.
3. **Rule 10 - Reduplication**
   * Reduplication is not marked by the tilde `~`. Instead, the following conventions are adopted:
     * **Ca Reduplication:** Marked as `Ca-`.
       * Example: **ha-hila** (Saisiyat) is glossed as `Ca-sun`.
     * **Prefix-Type Reduplication:** Marked as `red-` if the reduplicated portion is at the beginning of the word.
       * Example: **m-li-lizaq** (Kavalan) is glossed as `af-red-happy`.
     * **Infix-Type Reduplication:** Marked as `<red>` if the reduplicated portion occurs in the medial position of the word.
       * Example: **sa-ru\<mi'a>mi'ad** (Amis) is glossed as `sa-<red>day`.

##### Glossing Focus Markers

The following focus markers are **new abbreviations** introduced in the NTU Corpus to represent the specific focus morphology of Formosan languages:

* **AF:** Agent Focus
* **PF:** Patient Focus
* **RF (IF):** Referential Focus (Instrumental Focus)
* **LF:** Locative Focus

##### Focus Morphology in Tsou

The Tsou language has a unique focus system compared to other Formosan languages:

* **Agent Focus (AF):** Glossed after the verb stem.
* **Patient Focus (PF):** Glossed similarly.
* Example:
  * **bonU/ana** ('to eat') → `eat.AF/eat.PF`.
  * **boacU/eoeca** ('to bite') → `bite.AF/bite.PF`.
  * Verbs with -m- or m- forms for AF:
    * **tmoecU/teoca** ('to hack') → `hack.AF/hack.PF`.
    * **matvo'ho/patvo'ha** ('to dare to say') → `dare.to.say.AF/dare.to.say.PF`.
    * **mooteo/totea** ('to wait') → `wait.AF/wait.PF`.

##### Replaced Abbreviations

The NTU Corpus uses alternative abbreviations to standard Leipzig Glossing Rules to better fit Formosan languages:

| **Leipzig Abbreviation** | **NTU Corpus Abbreviation** |
| ------------------------ | --------------------------- |
| `caus`                   | `cau`                       |
| `dem`                    | `'this'` and `'that'`       |
| `nmlz`                   | `nmz`                       |
| `recp`                   | `rec`                       |

##### Discourse Coding

The original corpus has a great deal of discourse coding for Sentences and Stories. For purposes of FormosanBank, this has been removed. Interested parties should consult the original.

## Statistics

The table of word counts, audio, translations and glossing is generated from
`statistics/NTUFormosanCorpus_corpora_stats.csv` and appears on this corpus's page
on the [FormosanBank site](https://formosanbank.github.io/FormosanBank/).

## How to cite

If you use this corpus, or anything derived from it, in a publication, cite both
FormosanBank and:

* Sung, L. M., Lily, I., Hsieh, F., &amp; Lin, Z. (2008). Developing an online corpus of Formosan languages. Taiwan Journal of Linguistics, 6(2).

## License

**License:** CC BY-NC 4.0
**Rights source:** not recorded in this repository (the source is NTU's public data release of the NTU Corpus of Formosan Languages, named in [CodeAndDocs/source_release.tsv](CodeAndDocs/source_release.tsv)); date not recorded in this repository; evidence: ask maintainer

The corpus is distributed under CC BY-NC 4.0, the value recorded in the `copyright` attribute of every `TEXT` element. This repository does not record who granted that licence or when; the maintainer holds the evidence. This corpus is subject to its source license and the central FormosanBank terms in [LICENSE.md](../../LICENSE.md) and [AI-USE-ADDENDUM.md](../../AI-USE-ADDENDUM.md). Commercial AI Use is prohibited without prior written permission.

## Notes and caveats

#### Major issues, user beware

* It is known that the audio does not always match the text. It is not clear how common this is.

* NTU's word-by-word glosses are sometimes shifted by one word relative to the words they gloss. The shifts found so far have been repaired; others may remain.

* At the time the NTU Formosan Corpus was created, there were no clear conventions as to whether to write a clitic as a stand-alone word. However, the glosses almost always treat the clitic as attached to another word. As a result, a written word and a `W` element do not always correspond one-to-one.

* There are some translated but unglossed wordlists. These lack W elements on account of not having any segmentation or glossing.

* Where a sentence's word-by-word glosses do not account for its text, its word tier is withdrawn: the sentence is published without `W` elements rather than with glosses attached to the wrong words. This applies to 164 sentences (Grammar 35, Sentences 51, Stories 78).

* In some words, the wordform and its morpheme glosses differ in the number of segments. Many of these cases appear to be due to the wordform not being segmented; others may be due to the wordforms and glosses being out of alignment.

* NTU's inline transcriber and translation notes, in parentheses, are removed from the text and kept as written in `notes` attributes: notes inside a free translation go to `TRANSL/@notes`, notes in the sentence text to `FORM/@notes`. Word and morpheme glosses are left exactly as NTU wrote them. The online NTU Formosan Corpus remains the better place to browse the annotations: the `TEXT` id names the file there and the `S` id the line.

* The original data also has notes written below the free translation. Many of these simply state the source of the information, but others explain words or give further examples. They are kept, in the `notes` attribute of the sentence's original-tier `FORM`, together with the parenthetical notes described above. Where those notes give example sentences with translations, each example is also published as a sentence of its own at the end of its story (18 sentences, from 4 stories; listed in [`CodeAndDocs/pipeline/note_sentences.tsv`](CodeAndDocs/pipeline/note_sentences.tsv)). Their `S` ids end in `-note` and a number, and their `FORM` notes say they are not part of the recording.

#### Minor notes

* For Kavalan, NTU labels the undergoer voice `LF` (locative focus; 處焦 in the Chinese glosses): 611 morpheme glosses in each gloss language, nearly all on the suffix *-an*, and it never uses `PF` for Kavalan. Most other sources call this voice patient voice (Chang's Kavalan grammar writes `PF` for the same suffix), and the Kavalan grammars describe a two-voice system in which the old locative form *-an* now marks patient voice. For the sake of standardization the standard gloss tier writes `PV`; the original tier keeps NTU's `LF`. In the other languages NTU's `LF` is the locative voice and becomes `LV`.

* Source is inconsistent about whether the Kanakanavu "tamna" should be glossed as a function word ("POSS") or as a lexical word ("belong.to/屬於"). Because "tamna" never takes voice or TAM, we standardized to "POSS".

* NTU's Rukai glosses use a private four-way case vocabulary with no documentation: 附著主格/BN ('bound nominative'), 附著屬格/BG ('bound genitive'), 自由斜格/FO ('free oblique'), 自由主題格/FT ('free topic'). In the standard gloss tier these are mapped to the bank's case codes — BN and 附著主格 → NOM, BG and 附著屬格 → GEN, FO and 自由斜格 → OBL (maintainer ruling, 2026-11-17) — so the bound/free distinction is carried by the original tier only. FT/自由主題格 has no ruled mapping yet and is copied as is.


* The Amis text does not use the `^` glottal stop. `^` does appear in the original, but as a discourse marker. 

* The Rukai marker `_` is not used in the text.

* A small subset of sentences in the Grammar subcorpus have no word-by-word glosses (the original data does not include them).

* The original data has a lot of prosodic markup and other dialog markup. This has all been removed.

* Code-switched words that NTU left unglossed are glossed with the name of the language in parentheses: `(Mandarin)` (47 words), `(Hakka)` (4), `(Japanese)` (4) and `(Chinese)` (2). A word written in Han characters is its own Chinese gloss. Likewise, Mandarin speech that a sentence's Chinese translation does not cover is a record of its own, and its Chinese translation is its own text (44 records, all in `Seediq_sdqCon-dialog5_dakis_takun 2020s.xml`).

* NTU transcribes the Stories in intonation units. Units are joined into one sentence up to NTU's sentence-end mark, except that a unit with its own translation ends its sentence. NTU writes an untranscribed word `X` (also `XX`, `XXX`, `XXXX`); FormosanBank publishes it as `<UNCLEAR/>` (see the next note).

* Some English glosses contain Mandarin (e.g. `eng="使役-太陽=完成貌"`), most likely because the glossers were Mandarin-dominant. These are left as they are in the source.

* NTU's word lists write a few words as gloss codes rather than as words: `RED-osa-un` (4 times, Seediq), where NTU's sentence line has `hhaun`; `FIL` (Bunun `bnNr-frog_Laniahu`, record 40), where it has `ai`; and `EXIST`/`NOM` (Saisiyat `SaiNr-election`, record 115). The published sentence text comes from NTU's sentence line, so it has the real words. The Bunun word is written as in the sentence line (`ai`, glossed FIL) and the Saisiyat record is repaired with NTU's 2026 words (`pipeline/gloss_cell_decisions.tsv`, `pipeline/p2_source_repairs.xml`). `RED-osa-un` is not a gloss of `hhaun`, so the three Seediq sentences that contain it (`sdqNr-pear-dakis 2020s_S_42`, `sdqCon-dialog5_dakis_takun 2020s_S_23`, `sdqNr-sisin_dakis 2020s_S_111`) are published without a word tier. Nothing is deleted.

* Some sentences are glossed only in English in the source (no Chinese gloss exists), and some source gloss rows are *echo rows* (the gloss cells just repeat the wordform — common for names and untranslated items). Neither is repairable from the source. A further small set has the Chinese gloss available in a duplicate of the same word elsewhere in the source, repairable on request.

#### Orthography

The NTU source is written in **Ortho94**, the orthography released in ROC year 94 which Ortho113 later revised. The corpus is processed as Ortho94 throughout: the original phonemic tier is generated from Ortho94's letter-to-sound rules, and the standard tier is produced by converting 94 → 113 per language, since Ortho113 is FormosanBank's common orthography.

Eight of the corpus's ten languages carry an empty conversion table (Atayal, Bunun, Kanakanavu, Kavalan, Rukai, Saisiyat, Seediq and Tsou); only the Amis and Sakizaya tables have letter rows. Bunun and Tsou need no letter conversion, their Ortho94 and Ortho113 spellings agreeing; Kanakanavu genuinely differs but cannot be converted in this direction, because Ortho113 introduced letters Ortho94 did not have. This repository does not record why the Atayal, Kavalan, Rukai, Saisiyat and Seediq tables are empty. Accents are removed and capital variants derived in all cases regardless.

## Reproduction and processing

### How to reproduce

The source is NTU's public data release, named file by file in
[CodeAndDocs/source_release.tsv](CodeAndDocs/source_release.tsv): NTU's release of 2026-01-10
(the `gh-pages` branch of github.com/liao961120/glossParser), with three Saisiyat stories taken
from the 2024-04-08 release instead and five upstream files deliberately not used (the table gives
each reason). `CodeAndDocs/refresh_source.sh` fetches that release into `CodeAndDocs/{grammar,sentence,story}`
(`--check` compares the committed files with it); neither `generate_xml.sh` nor `build_subcorpora.sh` runs it, so a
rebuild never depends on NTU's site. The committed JSONs are the starting point, and everything in
`XML/` is derived from them. Every correction to NTU's data is stored as reviewed data rather than
code, and each one checks that the source still holds what it expects: if NTU's data changes, the
build stops instead of silently repairing the wrong thing.

```bash
source ../../.venv/bin/activate
./CodeAndDocs/generate_xml.sh      # the build (POL-047 entry point); runs no checks
./CodeAndDocs/validate.sh          # source-coverage audit + validators + regression check
```

`generate_xml.sh` is a thin wrapper, and it runs no validators: the checks are
in `validate.sh`, so a failing check never blocks the rebuild needed to
investigate it. Audio is not part of the build (`./download_audio_data.sh`).
The FormosanBank commit the XML was built against is recorded in
[CodeAndDocs/provenance.json](CodeAndDocs/provenance.json) (POL-052);
`generate_xml.sh` rewrites that file when it runs at a different commit. It is
a record, not a gate: the build never compares against it.

**POL-047 deviation:** the corpus-local generator is
`CodeAndDocs/pipeline/build_subcorpora.sh` with its builders
`pipeline_{grammar,sentences,stories}.py`, not `generate_xml.py`, and the
shared steps run inside it, per subcorpus, rather than in `generate_xml.sh`:
`QC/cleaning/clean_xml.py` first, then corpus-local repairs, then
`QC/utilities/standardize.py` and `QC/utilities/add_phonology.py` (in
`pipeline/run_standard_and_phon.sh`), so their relative order is the canonical
one. Corpus-local steps run after `add_phonology.py`: for Sentences
`split_two_renderings.py` and `dedupe_bunun63.py`, then for every subcorpus
`mark_unclear.py`, `strip_word_punctuation.py` and the shared `QC/cleaning/strip_word_punctuation.py --ellipses
--sentence-final "."` (ellipses out of word and morpheme glosses; the sentence's closing period off its last
word's glosses) (and, last, `translate_mandarin_speech.py``mark_unclear.py` and `strip_word_punctuation.py` (and, last, `translate_mandarin_speech.py`
for Stories), which must come after the
shared tools because those read only `FORM.text` and would not see
`<UNCLEAR/>` (see the pipeline README). `QC/cleaning/apply_manual_edits.py`
runs after the build rather than first, and before the standard gloss tier is
written; it is a no-op, as there is no `CodeAndDocs/manual_edits.xml`. After the
standard gloss tier is written, `pipeline/apply_gloss_fixes.py` applies
[`CodeAndDocs/gloss_fixes.tsv`](CodeAndDocs/gloss_fixes.tsv): 406 rows, the standard
glosses of 210 words (a word and each of its morphemes take a row per gloss language) that the conversion tables cannot produce (the original tier keeps NTU's
glosses), each row quoting its ruling. They are typing slips whose fix is a
Chinese word (這格 → 這個 'this', Kanakanavu *isi*, Rukai *kay* ×2; 那格 → 那個
'that', Amis *ya*), 和/處所格 → 和/LOC (Kanakanavu *mataa*), 這個屬格 → GEN.這個
(Sakizaya *nuyni*), Tsou *-he* glossed 3PL.GEN in English but 3PL.受格, 3PL.主格
or PL.屬格 in Chinese (*i-he*, *o-he*, *nte-he* → 3PL.GEN), Bunun *mas=sia* and
*tu=sia*, where NTU puts both morphemes' Chinese glosses on the first (斜格處格,
補語詞處格 → OBL, COMP; *=sia*, which has no Chinese gloss, gets LOC from the
English), and the English 1.EPL.DAT of Saisiyat *iniya* (→ 1PL.EXCL.DAT). Thirty-three more make a gloss agree with its twin in the other language: Tsou *'o* glossed NOM in English
but 斜格 in Chinese (×2 → NOM), Tsou *mo-su* 2SG beside 2SG.主格 (→ 2SG.NOM), the typing slip `1SG.GEN.`
(→ 1SG.GEN), Tsou *to* OBL beside 屬格 (→ OBL), *i-he* 3PL.GEN beside 3SG.屬格 (→ 3PL.GEN), *mi-mu* 2PL.NOM beside 2SG.主格
(→ 2PL.NOM), and Kanakanavu *=in* glossed 3SG.GEN in English but 他的 in Chinese (×2, both → 3SG.POSS). From the same page on 2026-12-21: Bunun *kasu* 2SG.主焦 beside 2SG.NOM (→ 2SG.NOM), *=ku* `1SG.` (→ 1SG.GEN), *imita* 1IPL.處格
beside 1IPL.POSS (→ 1PL.INCL.POSS), *isu* 處格-2SG.所有格 (→ 2SG.POSS); Kavalan *ta-usiq-an*, whose English glosses were
`LOCone-LOC` for three morphemes (→ LOC-one-LOC), *=na* 3複數.屬格 (→ 3PL.GEN), 3PL.NOM beside 3PL.屬格 (→ 3PL.GEN) and
`3.SG.GEN` (→ 3SG.GEN); Kanakanavu *=maku* `SG.GEN` (×2 → 1SG.GEN), *=musu* 2SG.屬格 beside 2SG.POSS and 2SG.屬於 beside
2SG.GEN (both → 2SG.POSS), *=mia* 1SG.屬格.排除 beside 1PL.GEN.EXCL (→ 1PL.GEN.EXCL), and the one *tamna* glossed
belong.to in English (→ POSS); and Seediq *=na* 3SG.領屬 (×2 → 3SG.GEN) and *=su* 2SG.主焦 beside 2SG.NOM (→ 2SG.NOM),
Sakizaya *isu* 3SG.屬格 beside 2SG.GEN (→ 2SG.GEN), Saisiyat *nisia* 3PL.屬格 and 2SG.屬格 beside 3SG.GEN (→ 3SG.GEN); and Tsou *titi-si*, whose Chinese gloss is written `3SG屬格` without the period (→ 3SG.POSS, as the rule below gives its English gloss). The largest group, 188 rows for 94 glosses in all ten languages, is one character: NTU's Chinese gloss has 主格 'nominative' where its English gloss of the same morpheme has actor voice (→ AV: *mi-*, *ma-*, *m-*, *<um>*), or 主焦 'actor voice' where the English has nominative (→ NOM: *ku*, *sua*, *ka*, pronouns), on morphemes that carry the other label in more than 95% of their uses. Seventy-one more rows, for 36 morphemes, are the same kind of slip in any of the three pairs 主格 / 主焦, 受格 / 受焦 and 處格 / 處焦, found from the kind of morpheme: a case label in the Chinese gloss of a voice affix or a verb stem where the English gloss has the voice (→ PV: Saisiyat *kita'-en* ×2, Atayal *baq-un*, Kanakanavu *rooimi-in*; → LV: Seediq *-an* ×2, Sakizaya *-an* ×4, Bunun *iskus-a=s*; → AV: 15 verbs such as Kanakanavu *mumʉkʉ* 烤.主格 beside roast.AF), or a voice label on a pronoun, case marker or demonstrative where the English has the case (→ NOM: Saisiyat *yami'*, Seediq *deheya*; → ACC: Saisiyat *ka* ×2; → OBL: Kanakanavu *kimia*; → LOC: Atayal *i*, Bunun *sia* and *sain*, Kanakanavu *na*, Saisiyat *ray*). Each row
names the element and the text it expects; if NTU's data no longer matches, the
build stops. The 7 Tsou nominative markers (*'o* ×5, *i'o*, *na*) that NTU
glosses NOM in English but 主焦 'actor focus' in Chinese get NOM from a rule in
the conversion table's rules file. Rules in the same file give two more sets of glosses a standard form of their own: the Tsou bound pronouns *-si*, *-he*, *-mza* and *-mu*, which NTU glosses GEN / 屬格 everywhere, are POSS on a word that is not an auxiliary and has no voice code (68 morphemes, e.g. *fnguu-si* 'head-3SG.POSS') and stay GEN on an auxiliary; and the Rukai modals NEC.MOD / 一定.情態 (*tara*), POSS.MOD / 可能.情態 (*law*, *lau*, *maka*; POSS here is 'possible') and WOD.MOD / WOU.MOD / 想要.情態 (*naw*, *nau*, *=mua*) are `MOD(NECESSARY)`, `MOD(POSSIBLE)` and `MOD(WANT)` in both gloss languages. No validator runs inside the build.

* The corpus is regenerable from NTU's public source data. [`CodeAndDocs/source_release.tsv`](CodeAndDocs/source_release.tsv) names the source: NTU's release of 2026-01-10 (the `gh-pages` branch of [github.com/liao961120/glossParser](https://github.com/liao961120/glossParser)), one row per source file. Three Saisiyat stories are taken from NTU's 2024-04-08 release instead, because the later releases shift their glosses by one word. Five upstream files are deliberately not used; the table gives the reason for each. `CodeAndDocs/refresh_source.sh` fetches the pinned release (`--check` compares the committed files with it). `CodeAndDocs/pipeline/build_subcorpora.sh` takes the 378 source JSONs (52 grammar, 139 sentence, 187 story) to the published XML: a builder per subcorpus, then repair steps and tier construction (alternate readings, morpheme pruning, id alignment, and the standard and phonemic tiers against Ortho94). Each subcorpus is built in a temporary directory and installed only on success. `CodeAndDocs/generate_xml.sh` wraps that build with the re-application of recorded hand edits and the standard gloss tier; `CodeAndDocs/validate.sh` runs the source-coverage audit, validation and a regression check against the recorded QA baseline. Every correction to NTU's data is stored as reviewed data rather than code, so it survives regeneration, and each one checks that the source still holds what it expects: if NTU's data changes, the build stops instead of silently repairing the wrong thing. Step-by-step documentation is in [CodeAndDocs/pipeline/README.md](CodeAndDocs/pipeline/README.md) and the corpus [README](#what-each-step-does).

The build needs a FormosanBank checkout (it uses the shared tools under `QC/`, the
conversion tables under `Orthographies/ConversionTables/` and `dialects.csv`) and
the Python packages in [CodeAndDocs/requirements.txt](CodeAndDocs/requirements.txt);
it reads no network resource. It writes `XML/Grammar`, `XML/Sentences` and
`XML/Stories`, and its reports go to `logs/` in the corpus folder, which git
ignores. The environment variables that redirect it (`PYTHON`, `CTABLES`,
`FB_DIALECTS`, `NTU_BUILD_OUT`, `NTU_BUILD_CHECKPOINT`) are listed in the header of
[CodeAndDocs/pipeline/build_subcorpora.sh](CodeAndDocs/pipeline/build_subcorpora.sh)
and in the pipeline README.

### What each step does

The build itself is
[CodeAndDocs/pipeline/build_subcorpora.sh](CodeAndDocs/pipeline/build_subcorpora.sh), which takes each
subcorpus from JSON to XML in four phases — a per-subcorpus **builder**
(`pipeline_grammar.py`, `pipeline_sentences.py`, `pipeline_stories.py`), a chain
of **repairs** (`QC/cleaning/clean_xml.py` plus the scripts in
`CodeAndDocs/scripts/` and some in `CodeAndDocs/pipeline/`), **tier construction** (alternate-reading
resolution, word/morpheme-tier rules (see the pipeline README's "Word and morpheme
tiers"), id alignment per POL-037, the parse register
(`Glossing/ParseRegister/NTUFormosanCorpus.tsv`, applied by `QC/glossing/apply_parse_register.py`; POLICIES.md,
"Changing how a word is cut into morphemes": it re-cuts the words it lists in the original tier and keeps what NTU
wrote in the word FORM's `notes`), then the standard
and PHON tiers against Ortho94), and **markers** (`mark_unclear.py`, then
`strip_word_punctuation.py`), followed by `translate_mandarin_speech.py` (Stories).
The grammar's appendix-2 word list is split off at the very end of
`generate_xml.sh`, after the standard gloss tier. Each subcorpus is built from scratch in a temp
directory and installed into `XML/` only on success, so rerunning is safe and
should reproduce the same bytes. The steps, the data tables that carry the
item-specific corrections, and the environment overrides are documented in
[CodeAndDocs/pipeline/README.md](CodeAndDocs/pipeline/README.md).

Note on serialization: the corpus has two serialization conventions — the
parsers' minidom style and the published lxml style (`<?xml version='1.0'
encoding='UTF-8'?>`) — and every repair script refuses to rewrite a file it
cannot first reproduce byte-for-byte (the "round-trip guard", which guarantees a
script never introduces incidental reformatting). `build_subcorpora.sh` normalizes to the
lxml convention right after `clean_xml.py` (and, for Sentences and Stories,
`restore_quote_exemptions.py`), before the first repair script, so the guard holds for the whole
repair chain.

#### 1. `CodeAndDocs/generate_xml.sh`

1. Finds the FormosanBank checkout two folders above the corpus and picks the
   Python interpreter: `$PYTHON`, else `<checkout>/.venv/bin/python`, else
   `python3`. Stops if `QC/cleaning/clean_xml.py` is missing.
2. Runs `pipeline/build_subcorpora.sh all` (step 2).
3. Runs `QC/cleaning/apply_manual_edits.py --corpus <corpus>` only if
   `CodeAndDocs/manual_edits.xml` exists. It does not, so this step does nothing.
4. Runs `QC/glossing/apply_gloss_standard.py` on `XML/` with
   `Glossing/ConversionTables/NTUFormosanCorpus.tsv` and its `.rules.tsv`, which
   writes the standard gloss tier (`TRANSL kindOf="standard"`) beside NTU's own
   glosses.
5. Runs `pipeline/apply_gloss_fixes.py`, which applies the 406 per-gloss fix rows in
   `CodeAndDocs/gloss_fixes.tsv` (see above) and stops if any no longer matches. Then runs the shared
   `QC/glossing/apply_gloss_items.py` on `Glossing/ItemRegistry/NTUFormosanCorpus.tsv` (5,828 rows): single standard
   glosses decided one at a time that are not typing slips. 4,776 rows make a genitive `POSS` where the
   free translation shows the word to be a possessor and not an argument of a verb; 596 put
   INCL / EXCL next to the person in Kanakanavu (`1PL.EXCL.GEN`); 440 gloss Sakizaya *nu* `POSS` and the
   pronoun `1SG` / `2SG` / `1PL.INCL` in *nu maku*, *nu misu*, *nu mita*; 16 are four Kanakanavu kin
   words (`father.1SG.POSS`). It also stops if any row no longer matches.
6. Runs `pipeline/split_word_list.py` on `XML/Grammar`, which moves the records of
   each grammar's appendix 2 (ids `A2_…`: 895 Kanakanavu, 500 Sakizaya, 641 Seediq),
   a vocabulary list, out of `<Language>.xml` into `<Language>_wordlist.xml`. The new
   file copies the grammar file's `TEXT` attributes, adds `_wordlist` to its id and
   carries `dictionary="yes"`. The records are cut out as text, after the gloss steps
   (which rewrite every file they change), so every record keeps its published bytes.
7. Runs `pipeline/move_misattributed_audio.py`, which takes each recording listed in
   `pipeline/misattributed_audio.tsv` off the record NTU wrongly gives it to and lists
   it directly under the file's `TEXT` as untranscribed audio (two Sakizaya recordings;
   see "Public audio").
8. Runs `untranscribed_companions.py --keep-attached`, which moves every recording
   directly under a `TEXT` into `<name>_untranscribed.xml` beside the file (an `AUDIO`
   under `TEXT` reads as a recording of the whole file): the same `TEXT` start tag with
   `_untranscribed` added to its id, holding only the `AUDIO` elements. Today that is
   the two Sakizaya recordings, into `Grammar/Sakizaya/Sakizaya_wordlist_untranscribed.xml`.
9. Reads the checkout's commit (`git rev-parse HEAD`). If
   [CodeAndDocs/provenance.json](CodeAndDocs/provenance.json) does not already name
   it, rewrites that file with the commit and today's date (UTC). Nothing compares
   against it.

#### 2. `CodeAndDocs/pipeline/build_subcorpora.sh all`

Builds Grammar, then Sentences, then Stories, each in a new temporary directory.
The script runs with `set -euo pipefail`, so a failing step stops the build before
anything is installed (two steps are exceptions: `mark_original_glosses.py` is run
"tolerated", and inside `run_standard_and_phon.sh` a failing `standardize.py` or
`add_phonology.py` does not stop the build). At the end of each subcorpus, `install_into` deletes
`XML/<Subcorpus>`, copies the temporary directory in, deletes every file that is
not `.xml` (report CSVs the cleaners leave behind), and prints the file count.

**Phase A, builder (JSON → XML).** `pipeline_grammar.py --json CodeAndDocs/grammar`,
`pipeline_sentences.py --json CodeAndDocs/sentence` or
`pipeline_stories.py --json CodeAndDocs/story`, each with a pinned `--steps` list.
The numbers are the builders' own (`--list-steps` prints them); the descriptions
below are the builders' own one-line descriptions.

| Step | What it does | Grammar | Sentences | Stories |
| --- | --- | --- | --- | --- |
| 0 | rebuild the sentence form from the gloss forms | | yes | yes |
| 1 | Grammar: remove constituent bracketing, role labels and coindex subscripts; Sentences/Stories: put the gloss columns in the right language slots | yes | yes | yes |
| 2 | Grammar: render A2 vocabulary lists as sentences with no word tier; Sentences/Stories: split a record that holds several sentences | yes | yes | yes |
| 3 | Grammar: apply pinned source-record repairs; Sentences/Stories: expand infix notation into its own morphemes | yes | yes | yes |
| 4 | Grammar: strip footnote markers from the sentence form; Sentences/Stories: drop sentences the source marks ungrammatical | yes | yes | yes |
| 5 | Grammar: emit no word tier for unglossed sentences; Sentences/Stories: strip transcription markup from forms | yes | yes | yes |
| 6 | join fixed English compound glosses with '.' | yes | | |
| 7 | Grammar: convert a gloss separator when it makes the morpheme counts match; Sentences/Stories: resolve POL-017 grammaticality parentheses (both tiers, before the form is rebuilt) | yes | yes | yes |
| 8 | Grammar: strip prompt prefixes from the sentence form; Sentences/Stories: canonicalize punctuation (POL-010/011/013) via clean_xml | yes | yes | yes |
| 9 | Grammar: strip role labels from the sentence form; Sentences/Stories: convert a gloss separator when it makes the morpheme counts match | yes | yes | yes |
| 10 | Grammar: move parenthesised source annotations out of the sentence form; Sentences/Stories: repair truncated free translations | yes | yes | yes |
| 11 | Grammar: canonicalize punctuation via clean_xml; Sentences/Stories: split an unglossed whole-word optional parenthetical into a second sentence | yes | yes | yes |
| 12 | Grammar: resolve POL-017 grammaticality parentheses in the sentence form | yes | not run | not run |
| 13 | Grammar: close the space before sentence-final punctuation | yes | not run | not run |
| 14 | Grammar: suppress sentence blocks recorded as irreconcilable; Sentences/Stories: record word-internal optional material as an alternate form | yes | yes | yes |
| 15 | Grammar: rebuild the sentence form from the word tier for cited excerpts; Sentences/Stories: drop rows that are transcription apparatus, not words | yes | yes | yes |
| 16 | Grammar: split an unglossed optional parenthetical into a second sentence; Stories: merge each s_end group of records into one sentence | yes | | yes |
| 17 | expand infix notation into its own morphemes | yes | | |
| 18 | Grammar: give an unsegmented word a single mirror morpheme (POL-023); Sentences/Stories: reassign glosses stranded on a form-less morpheme, then drop the shell | not run | yes | yes |
| 19 | Grammar: repair truncated free translations; Sentences/Stories: write x/xx/XX/XXX/XXXX glosses as X and fully capitalize a mis-cased label (rulings 2026-10-14) | yes | yes | yes |
| 20 | Grammar: withdraw a word or morpheme analysis the tiers do not support | not run | | |
| 21 | strip transcription markup from forms | yes | | |
| 22 | reassign glosses stranded on a form-less morpheme, then drop the shell | yes | | |
| 23 | write x/xx/XX/XXX/XXXX glosses as X; fully capitalize a mis-cased label (rulings 2026-10-14) | yes | | |
| 24 | drop the '_' English placeholder (ruling 2026-10-14) | yes | | |

The Sentences and Stories builders also define steps 12 (withdraw a word or
morpheme analysis the tiers do not support) and 13 (a single mirror morpheme for
an unsegmented word); the build does not run them. Inside the Sentences and
Stories builders, `pipeline/pol028.py` makes one sentence per reading of a record
with a glossed optional morpheme or an optional phrase, and the Stories builder applies
`pipeline/audio_timing_grafts.tsv` (see the note on stories that exist twice).
All three builders apply `pipeline/gloss_shift_repairs.tsv` (rows with status
`accepted`), `pipeline/p2_source_repairs.xml` and
`pipeline/gloss_cell_decisions.tsv` as they load the records; each repair is
pinned to the source record it expects, so a changed source stops the build. The
[pipeline README](CodeAndDocs/pipeline/README.md) describes these tables and the
word- and morpheme-tier rules.
`pipeline/gloss_cell_decisions.tsv` also corrects typing errors in a gloss
cell before the tiers are built, so the correction is in the original tier and
standardization starts from it. NTU's source glosses Tsou `i-si`
(`None-1_S_169`) `AʉX.NAF-3SG.GEN`, with the Tsou letter `ʉ` typed for `U` (its
Chinese gloss is `助動詞.非主焦-3SG.屬格`, auxiliary); the build writes
`AUX.NAF-3SG.GEN`, and `AUX.NAF` on its first morpheme `i`.
The same table corrects a boundary sign in four Bunun words where NTU joins a
morpheme differently from every other token of it: the voice suffixes of
`isnava=an` and `kalin-kusbai=un` are written with a hyphen (`isnava-an`,
`kalin-kusbai-un`), and the oblique clitic of `sadu-s` and `m-au-s` with `=`
(`sadu=s`, `m-au=s`); each word's glosses take the same sign. In Saisiyat
`SaiNr-flood_waon a boong_S_137` NTU's glosses of `mari' ka binsi'` sit one
word to the right behind an extra first gloss (`no.way`); the build moves them
one word left (`mari'` `AF-get`, `ka` `ACC`) and leaves `binsi'` unglossed.

**Phase B, repairs.** Grammar runs, in this order:

1. `QC/cleaning/clean_xml.py --corpora_path <temp dir>` (shared punctuation and
   character cleaning; canonicalizes null-morpheme glyphs to `∅`).
2. `scripts/normalize_serialization.py --style lxml` (rewrites the files in the
   published lxml style so the later scripts' round-trip guards hold).
3. `pipeline/repair_s_gloss_shift.py` (moves word glosses that sit one word too
   high back onto the words they gloss).
4. `pipeline/borrow_shift_blank_glosses.py --subcorpus grammar` (a word left bare
   by a gloss-shift repair may borrow a gloss from the same language; report
   `logs/gloss_shift_borrowed_Grammar.tsv`).
5. `scripts/convert_infix_notation.py` (morpheme-tier infixes `<X>` → `-X-`).
6. `scripts/split_optional_parentheticals.py` (a whole optional word with a
   parenthesized gloss → two sentences, without and with it, the second `-opt`).
7. `scripts/resolve_inline_parentheticals.py` (remaining balanced parentheses:
   in the sentence form, one sentence per reading, `-optN`; in the word/morpheme
   analysis only, the parentheses are stripped).
8. `scripts/remove_empty_translations.py` (deletes `TRANSL` elements with no text;
   skipped at the `pre-cleanup` checkpoint).
9. `scripts/propagate_clitic_boundaries.py` (gives each clitic morpheme the
   leading `=` its word has).

Sentences and Stories run, in this order:

1. `QC/cleaning/clean_xml.py --corpora_path <temp dir>`.
2. `pipeline/restore_quote_exemptions.py` (puts back glottal-stop `'` letters the
   shared quote cleaner took for quotation marks, listed in
   `pipeline/quote_cleaner_exemptions.tsv`; ruling 2026-10-16).
3. `scripts/normalize_serialization.py --style lxml`.
4. `scripts/repair_l2_markers.py` (malformed code-switch tags, from a token map).
5. `scripts/borrow_segmentation.py --source_dir CodeAndDocs` (an unsegmented
   word takes the segmentation of a segmented copy of it in the source JSONs).
6. `pipeline/repair_s_gloss_shift.py`.
7. `pipeline/borrow_shift_blank_glosses.py --subcorpus sentence|story` (report
   `logs/gloss_shift_borrowed_<Subcorpus>.tsv`).
8. `scripts/uniquify_sentence_ids.py` (the second sentence with a duplicated
   record id gets `-2`).
9. `scripts/remove_annotation_codes.py --source_dir CodeAndDocs` (bracketed
   annotation codes, overlap markers and fused example numbers; a `notes`
   breadcrumb on each sentence affected).
10. `scripts/fix_double_encoded_glosses.py` (`&amp;lt;` → `<`, one level).
11. `scripts/convert_infix_notation.py`.
12. `scripts/collapse_gloss_only_alternations.py` (a `/` alternation found only in
    the gloss row is collapsed to the form the sentence uses).
13. `scripts/resolve_residual_optional_parens.py` (the whole-word parentheticals
    left: split, strip or delete, by whether the word appears in the sentence).
14. `scripts/split_optional_parentheticals.py`.
15. `scripts/remove_empty_translations.py` (skipped at the `pre-cleanup`
    checkpoint).
16. `scripts/propagate_clitic_boundaries.py`.

The superseded chain at the end of this section describes most of these scripts
in more detail (with counts from the earlier build).

**Phase C, tiers** (all three subcorpora):

1. `pipeline/resolve_slash_alternatives.py`: a `/` in a word or morpheme FORM.
   Spelling variants keep the first reading as the base FORM and the others as
   `FORM[@kindOf="original" ver="alt"]`; competing words keep the first reading
   and record the others in `@notes`. The word's morphemes are regenerated from
   the form that remains.
2. `pipeline/drop_punctuation_morphemes.py` (punctuation-only morphemes; report
   `logs/punctuation_morpheme_escalations_<Subcorpus>.tsv`; ruling 2026-09-28).
3. `pipeline/drop_punctuation_words.py` (a word written only with punctuation,
   and its token in the sentence FORM; report `logs/punctuation_words_<Subcorpus>.tsv`;
   ruling 2026-10-18).
4. `pipeline/drop_speaker_label_words.py --source_dir CodeAndDocs` (multi-speaker
   labels such as `Y,M:`, after the words are numbered so no other id moves;
   report `logs/speaker_label_words_<Subcorpus>.tsv`; ruling 2026-10-18).
5. `pipeline/apply_prune_and_mirror.py`: withdraws a word tier that does not
   account for its sentence (ruling 2026-09-08) and rebuilds, unglossed, the
   morphemes of a word that cannot be reconciled with its form and gloss (ruling
   2026-09-09). A word whose gloss marks an infix (`<主焦>吃`) while its form
   shows none (`si'ael`) counts as one that cannot be reconciled (620 words, 597
   of them Saisiyat). Skipped at the `pre-cleanup` checkpoint.
6. `scripts/mark_original_glosses.py` (adds `kindOf="original"` to word and
   morpheme glosses, POL-036; attributes only; a failure does not stop the build).
7. `pipeline/align_ids.py` (renames `-opt1` to `-opt` so ids match those already
   published, POL-037).
8. `pipeline/run_standard_and_phon.sh <temp dir> <conversion tables>`: for each
   language folder, `QC/utilities/standardize.py --tsv_path
   Orthographies/ConversionTables/<Language>_94_113.tsv --corpus <Language>` (a
   language without a table is skipped with a message); then
   `pipeline/apply_standard_word_splits.py` (the word divisions in
   `pipeline/standard_word_splits.tsv`, standard sentence tier only); then
   `QC/utilities/add_phonology.py --orthography Ortho94`; then, for Kanakanavu
   only, `add_phonology.py --orthography Ortho113 --language Kanakanavu`; and
   finally deletes every `PHON` left with no text (a form with no letters has no
   phonology, and V073 forbids an empty PHON).

##### Orthography: the source is Ortho94

The NTU source documentation states its orthography, and it is **Ortho94** —
the standard released in ROC year 94, which Ortho113 later revised. The corpus
is therefore processed as Ortho94 throughout:

- `add_phonology.py --orthography Ortho94` generates the **original** PHON from
  Ortho94's letter-to-sound rules. The **standard** PHON continues to use
  Ortho113, which is FormosanBank's common orthography.
- `standardize.py --tsv_path Orthographies/ConversionTables/<Language>_94_113.tsv`
  produces the standard tier by converting 94 → 113 per language.

**This is a change.** Earlier processing declared the original tier to be
Ortho113 and produced the standard tier with `--remove_accents` — a copy with
accents stripped and no letter conversion. That mis-described the source: the
phonology generated for the original tier used the rules of an orthography the
source was not written in.

Eight of the corpus's ten languages have an **empty** conversion table
(headers only): **Atayal**, **Bunun**, **Kanakanavu**, **Kavalan**, **Rukai**,
**Saisiyat**, **Seediq** and **Tsou**; only the Amis and Sakizaya tables have
letter rows. Bunun and Tsou need no
letter conversion — their 94 and 113 spellings agree. Kanakanavu genuinely
differs, but is not convertible in this direction: Ortho113 introduced letters
Ortho94 did not have, so no mapping exists. An empty table is not a no-op:
`standardize` still resolves the source profile through the naming convention
(`<Language>_<Scheme>_113.tsv` → `Orthographies/Ortho94/<Language>.tsv`), so
**accents are still removed and capital variants still derived** in every case.
This repository does not record why the Atayal, Kavalan, Rukai, Saisiyat and
Seediq tables are empty.

**Kanakanavu is the exception** (ruling 2026-10-16). NTU writes it in Ortho113 spelling: `ʉ` 5,207
times — a letter Ortho94 does not give Kanakanavu (Ortho94.pdf p. 15 writes the central high vowel
for Tsou only) — and `r` 5,342 times against `l` 34 (28 words, mostly loans and names). Its original
PHON is therefore generated from **Ortho113**'s rules (`run_standard_and_phon.sh`); under Ortho94's,
every `ʉ` became `*` (2,193 of 3,981 sentences). The 34 `l`, which Ortho113 lacks, stay `*` in PHON.

**Phase D, markers.** For Sentences only, first
`pipeline/split_two_renderings.py` (a translation `A / B` → a translation plus an
alternative) and `pipeline/dedupe_bunun63.py` (report `logs/bunun63_dedupe.tsv`).
Then, for every subcorpus:

1. `pipeline/mark_unclear.py`
   (report `logs/unclear_<Subcorpus>.tsv`). It runs after the shared
   `standardize.py` and `add_phonology.py` because those read only `FORM.text` and
   would convert a FORM holding `<UNCLEAR/>` only up to the marker.
2. `pipeline/strip_word_punctuation.py --table CodeAndDocs/word_form_characters.tsv`
   (report `logs/word_punctuation_<Subcorpus>.tsv`). A character the table does not
   classify stops the build.
3. For Stories only, `pipeline/translate_mandarin_speech.py` gives each record of
   Mandarin speech that the builder split off (the records whose original FORM has the
   note "Mandarin speech (code-switch), split from the sentence it was transcribed
   in…") a `TRANSL xml:lang="zho"` holding the FORM's own text, `<UNCLEAR/>` included.

What these two steps decide, case by case:

* **Unknown content is written `<UNCLEAR/>` (rulings 2026-10-17).** NTU marks what it could not transcribe or gloss with its own placeholders; the corpus writes them as the schema's `<UNCLEAR/>` element ("we tried and failed"), as the last step of the build (`CodeAndDocs/pipeline/mark_unclear.py`; every change is listed in `logs/unclear_<Subcorpus>.tsv`). All of it is in the Stories subcorpus except 10 word and 24 morpheme glosses in Sentences.
  - *Untranscribed words* (`X`, `XX`, `XXX`, `XXXX`): 609 in the sentence text of 510 sentences, now `<UNCLEAR/>` in both sentence FORMs and both sentence PHONs, with the punctuation NTU wrote kept (`piala haca, <UNCLEAR/>, aku tuni kalitang, ...`). In the word tier, 582 such words have `<UNCLEAR/>` as FORM (without punctuation; ruling 2026-10-18), PHON and gloss (1,126 glosses that were `X`). **Removed:** the 563 morphemes (`M`) under those words, each a copy of the word (`XX` glossed `X`), because no analysis of an untranscribed word exists (POL-057). Three sentences are nothing but an untranscribed word; one of them had a word tier, and that word and its morpheme are **removed** too.
  - *Words written `X` that have a real gloss*: 13 words, glossed `FS` (3), `PART`, `NOM`, `father`, `after`, `is`, `gaksa`, `(Mandarin)` (2) and `??` (2). Their FORM is `<UNCLEAR/>` and their real gloss is kept (ruling 2026-10-18: "FORM → <UNCLEAR/>, keep the real gloss"); a `??` gloss is `<UNCLEAR/>` (3 glosses). **Removed:** the morpheme under each of them (13), a copy of the word written `X`, because a word whose FORM is only `<UNCLEAR/>` has no morphemes (POL-021; maintainer, 2026-11-11: "Drop their morphemes too").
  - *`X` as part of a word*: only the `X` part is `<UNCLEAR/>` (ruling 2026-10-18: "Convert the X part only"), in the word FORM of 7 words (`mi-XX,` → `mi-<UNCLEAR/>`, `kia-XXX=aku` → `kia-<UNCLEAR/>=aku`, ...) and in one Mandarin sentence, `我的XX在XX那邊` → `我的<UNCLEAR/>在<UNCLEAR/>那邊`. Their glosses (`AF-XX`), PHON and morphemes are unchanged.
  - *A gloss label in a word's form*: Kanakanavu Sentences `3_S_456`, where NTU typed `AV.` (the gloss) into the form column, `AV.kara-peen=kasu`. The record has no sentence text, and its gloss columns hold glosses, not a form, so nothing shows a form-for-gloss swap; the label is replaced by `<UNCLEAR/>` in the word, morpheme and sentence FORMs and PHONs (`<UNCLEAR/>kara-peen=kasu`; ruling 2026-10-18: "If it is just for that word, then the FORM should carry <UNCLEAR/>").
  - *A morpheme the transcriber could not write*: in five Rukai words NTU wrote `?` for it; the `?` is `<UNCLEAR/>` in their word and morpheme FORMs and, where it appears, the sentence FORM (`alupu-?=ini` → `alupu-<UNCLEAR/>=ini`, `?la-lasu` → `<UNCLEAR/>la-lasu`; ruling 2026-10-18: "Yes: <UNCLEAR/> for the ? piece"). Their glosses are unchanged. Three more Rukai words written the same way, `pa-pacay-?` and `palrayngi=?` (twice), were not part of that ruling and keep their `?`.
  - *Unknown glosses*: a word or morpheme gloss that is only `?`, `??` or `???` is `<UNCLEAR/>` (421 word glosses, 542 morpheme glosses), keeping its attributes. A `?` that is one piece of a longer word gloss is `<UNCLEAR/>` too (POL-061): `banana-??` → `banana-<UNCLEAR/>`, `?<PFV>` → `<UNCLEAR/><PFV>`; 127 glosses, 130 pieces. A `?` attached to a gloss NTU did give marks its doubt about that gloss: the `?` is removed and the gloss gets `notes="uncertain"` (POL-021; maintainer, 2026-11-11), for 9 distinct glosses: `他?` → `他`, `帥?` → `帥`, `MED.OBL?` / `中距.斜格?` → `MED.OBL` / `中距.斜格`, `可?.中距` → `可.中距`, `taniara?` → `taniara`. `一.?量詞` → `一.<UNCLEAR/>量詞` (maintainer: "treat as unclear"). `什?` on Seediq `maanu` (`sdqNr-frog_lubi 2020s_S_62_W7`) was `什麼` with its second character lost (the same word's English gloss is `what`) and is corrected to `什麼` (`pipeline/gloss_cell_decisions.tsv`; maintainer, 2026-11-12: "Fix maanu."). Still as written: the five Rukai words' `?P` glosses (ruling 2026-10-18) and `這是鹿角嗎?`, a question.
  - *Saisiyat `<完成>` on a word written without an infix*: in 156 Chinese gloss cells of the Saisiyat stories NTU writes the perfective label in infix brackets on a word that has no infix in its written form (`talek`, `<完成>煮`). The bracket is read as a label joined by a period: `完成.煮`, standard `PFV.煮` (`pipeline/gloss_cell_decisions.tsv`). The English cells, which carry no perfective label, are unchanged.
  - *`-` or `=` where word and gloss disagreed*: in 56 cells (53 words; Bunun, Sakizaya, Kanakanavu, Seediq, Rukai, Kavalan) NTU joins a piece with `-` on one line and `=` on the other (`mahtu=in`, `能夠-改變狀態`). The sign is the one the language's reference grammar uses for that piece (`能夠=改變狀態`); three of the cells are the word itself (`ma=tapul` → `ma-tapul`, `kamadha-li` → `kamadha=li`). In one more Bunun story (`bnNr-frog_Talum`) five Chinese cells are typed with `--` for `=` and `---` for the period (`孩子--遠距---主格`); they are read as the English cell and 13 other rows of the file write them (`孩子=遠距.主格`). And one Chinese cell that glosses the suffix of `islunghu-an` as a determiner (休息=中距.主格, English `rest-LF`) is 休息-處焦, as the word's seven other tokens are glossed. The rows are in `pipeline/gloss_cell_decisions.tsv`.
  - *Unknown sentence translations*: **removed**, 6 translations in 4 sentences that were only `?` (4, e.g. the English of `kkvNr-fishing_Muu_S_65`) or `XXX` (2, both translations of `sdqCon-dialog2_ciwas_tiwas 2021s_S_339`).
  - Word counts: `<UNCLEAR/>` is not a word, so the corpus's word count (`QC/corpus_counts.py`) falls by the 609 untranscribed words, from 146,531 to 145,922. A tool that reads only the text before a FORM's first child element would undercount further (142,615), dropping every word after the first `<UNCLEAR/>` of a sentence.

* **No punctuation in word and morpheme forms (ruling 2026-10-18).** NTU wrote each word's punctuation into its word and morpheme FORMs (`haca,`). "Punctuation shouldn't be in W FORMs or M FORMs anyway. Delete everywhere in NTU.": `CodeAndDocs/pipeline/strip_word_punctuation.py` deletes it, as the last build step, from every word and morpheme FORM (both tiers); sentence FORMs keep their punctuation. **Removed:** 79,048 characters (`,` 64,192; `.` 13,426; `?` 594; `"` 474; `!` 362), counted over both tiers and both levels. What counts as punctuation is set per language in `CodeAndDocs/word_form_characters.tsv`; `'` is a letter (the glottal stop) and `-` `=` `<` `>` `~` `∅` are morpheme markers, so they stay. Where a character is punctuation at the end of a word but not inside one, it is removed **only from the end of the FORM** (ruling 2026-10-18, "all approved."): `.` in Bunun, Rukai, Sakizaya, Atayal, Seediq, Tsou and Kanakanavu, `,` in Seediq and Tsou, `?` in Rukai and Kanakanavu, 54,624 characters in 54,600 FORMs. Dots inside a word stay (Tsou `Lao.Jia`, `zo.lu.shang.lai.a`, Rukai `tou.mu`: "attempts to write multimorphemic Chinese words. We don't wnat to remove those periods."), a `.` before a word-final hyphen goes and the hyphen stays (Sakizaya `umah.-` → `umah-`, `ma-hini.-` → `ma-hini-`; ruling 2026-10-18), and a Rukai `?` straight after `-` or `=`, which stands for an unknown morpheme (`pa-pacay-?`, `palrayngi=?`). Where a character is not clearly punctuation in a language it is **held**, left everywhere in that language until a ruling: Seediq `'` (`s'a`). Seediq `##` (`##sbsawan`) is deleted from the word and morpheme FORMs (ruling 2026-10-18); the sentence FORM keeps it. Kanakanavu `iisi／ramisi` (`3_S_512`) is read like `iisi/ramisi`: FORM `iisi`, with `ramisi` as its alternate FORM (ruling 2026-10-18). Kavalan `%`, written on two false starts (`s%`, `seme%`, glossed FS), is deleted from their word and morpheme FORMs (ruling 2026-10-18: "the % should be deleted."); the sentence FORMs keep it. Words written only with punctuation are deleted, with their morphemes and with that punctuation token in the sentence FORM, which keeps the rest of its punctuation (ruling 2026-10-18: "Delete these W" ... "But I'd delete those from those sentences, too."; `CodeAndDocs/pipeline/drop_punctuation_words.py`): five words, Bunun `.` (2, glossed (咳嗽)) and `,` (2) in `bnNr-frog_Ciang`, and Seediq `,` (glossed PART) in `sdqNr-childhood_micang 2020s`, e.g. `at mazasia, adiia, . a, Kulu hai` → `at mazasia, adiia, a, Kulu hai`.

The null-morpheme marker across the tiers, as the shared steps above treat it:

* In the Kanakanavu sentence subcorpus, "∅" appears 32 times (the source writes 2 of them as "Ø", which the sentence builder canonicalizes), marking a null morpheme (e.g. a phonologically empty REL). Pipeline treatment: the marker is kept in original/W/M FORMs, removed from S-level standard FORMs by `standardize.py`, and silent in PHON (an all-null M gets PHON `∅`); `clean_xml.py` canonicalizes the Grammar subcorpus's `ø`/`Ø` variants to `∅`. See step 7 under Processing.

#### 3. `CodeAndDocs/validate.sh` (the checks; not part of the build)

1. `scripts/audit_source_coverage.py --repo-root <corpus>`: checks that every
   tracked source record is represented in the generated XML.
2. `QC/validation/validate_text.py by_path --path XML --no-exit-on-hard --log_dir logs`.
3. `QC/validation/validate_glosses.py by_path --path XML --no-exit-on-hard --log_dir logs`.
4. The regression check: runs `qa/run_regression.sh` if it exists and is
   executable, and otherwise prints "qa/ harness not present in this checkout;
   skipped". There is no `qa/run_regression.sh` in `CodeAndDocs/qa/`, so this step
   is currently always skipped; run `qa/check_regressions.py` by hand (below).

HARD findings do not stop the script. `validate.sh` does not run
`QC/validation/validate_xml.py` (the XSD check).

##### Quality checks and regressions

The validators in `QC/validation/` decide whether this corpus's XML is *legal*.
A separate suite in [CodeAndDocs/qa/](CodeAndDocs/qa/) measures how well it holds
together as a **glossed** corpus — whether the word tier accounts for the
sentence, whether every morpheme a form implies has an `M`, whether the glosses
sit in the right language slots. A file can be perfectly valid and still score
badly there.

Because almost none of those tests can honestly reach 100% (the source has
sentences nobody segmented and words nobody glossed), the recorded score is the
specification: [CodeAndDocs/qa/baseline.tsv](CodeAndDocs/qa/baseline.tsv) holds
what each test achieves on the corpus as published, and a rebuild is compared
against it. See [CodeAndDocs/qa/README.md](CodeAndDocs/qa/README.md).

```bash
python CodeAndDocs/qa/check_regressions.py --subcorpus stories \
    --xml XML/Stories --json CodeAndDocs/story
```

#### Superseded: the earlier post-processing chain

The numbered steps below document the **previous** build, in which the parsers
under `scripts/` produced `Final_XML/` and a long chain of repair scripts was
applied to the installed `XML/`. `build_subcorpora.sh` replaces that path: it calls a
subset of the same repair scripts, but the parse and the tier construction are
different, and `Final_XML/` is no longer produced. The list is retained because
it is the reference for what each individual repair script does. Two scripts it names
are no longer in `CodeAndDocs/scripts/`: `repair_empty_morphemes.py` (step 4) and
`dedupe_sentence_ids.py` (step 6, whose job `uniquify_sentence_ids.py` now does in the
current build).

* **1. Parse original files**

```bash
    python scripts/run_parsers.py
```

These scripts do *a lot* of cleaning. The JSONs used in the backend of the NTU Formosan corpus are meant to result in something human-readable, not machine readable.

These scripts produce many error logs and warning logs, which are described in the "Notes" above. However, the `validation_results.csv` and `validation_m_mismatches.csv` are produced by running `validate_glossing.py` from FormosanBank QC/validation scripts library.

`run_parsers.py` ends with a normalization pass (2026-08-10): M ids are renamed
from the parsers' `<Wid>_M<j>_<k>` scheme to the corpus's canonical `<Wid>M<n>`
(1-based, document order — the scheme every published M id follows and that
`apply_manual_corrections.py`'s element-id-targeted entries depend on), and the
TEXT `dialect` attributes are pinned from a hard-coded table (per
subcorpus/language; single-dialect languages follow the dialects.csv convention
dialect == language name; `Sentences/Bunun` is Junqun per maintainer
determination although the source folder says Isbukun — Isbukun is recorded as
another name of Junqun in `docs/site/dialect_sources.yaml`).

* **2. Download the audio**

```bash
    python scripts/download_grammar_audio.py
    python scripts/download_stories_audio.py
```

Note that there is no audio associated with sentences. 

Note also that utterances in grammar and stories lack audio, and some of the audio that is supposed to exist does not. An error log reports missing audio.

AUDIO `file` attributes keep the **raw (URL-encoded) basename** of the source URL
(e.g. `Seediq_A1-3-1-6%20n.mp3`) — the published convention that the Hugging Face
audio archives are keyed on; do not decode them. `remove_no_audio_elements.py`
(run by the former `make.sh` right after parsing) deletes only the self-closing `<AUDIO/>`
placeholder elements whose filename is the NTU "no audio file" sentinel (沒有音檔,
matched in both its URL-encoded and decoded spellings); sentence content is never
touched.

* **3. Clean, standardize orthography, and add phonology**

First, some more punctuation cleaning. Since the 2026-08-09 null-morpheme spec this
also canonicalizes the null-morpheme marker glyphs (`ø`/`Ø` → `∅`, U+2205) in
morpheme position on **all** tiers, original included — the glyph is annotation, not
source spelling (see step 7):

```bash
    python ../FormosanBank/QC/cleaning/clean_xml.py --corpora_path Final_XML
```

According to the documentation, all data use Ortho94. In practice, though, we found that where there are differences between Ortho94 and Ortho113, the latter fit the data better. The only exception is Amis, which appears to have been influenced by Church. 

* Amis - Church
* Atayal - Ortho113 <-- though with an unexpected number of `v`s. Could be Ortho94.
* Bunun - Ortho113 <-- though a lot of `g`s (mainly not Ortho94 because Junqun in Orth94 didn't have glottal stops).
* Kanakanavu - Ortho113 <-- with a bunch of á and ú and ó
* Kavalan - Ortho113
* Rukai - Ortho113
* Saisiyat - Ortho113 (could be Ortho94, but no important differences)
* Sakizaya - Ortho113
* Seediq - Ortho113 (could be Ortho94)
* Tsou - Ortho113 (could be Ortho94)

```bash
    python scripts/remove_no_audio_elements.py
    python ../FormosanBank/QC/utilities/standardize.py --corpora_path Final_XML --remove_accents
    python ../FormosanBank/QC/utilities/add_phonology.py --corpora_path Final_XML --orthography Ortho113
```

`standardize.py --remove_accents` (2026-08-10) replaces the old `--copy` +
`remove_stress_accents.py` pair. It copies original → standard and then:

   - Strips combining acute/breve marks from the standard tier, including the
     necessarily-decomposed `ʉ́` (no precomposed codepoint exists; it is stored as
     `ʉ` + U+0301). The Grammar subcorpus (Kanakanavu and Sakizaya) marks stress in
     elicited examples (`Namásia`, `mʉ́rʉpʉ`, `Pánay`/`Panáy`); the same lexemes
     appear unaccented (with the same meanings) in the other subcorpora, so the
     accents are suprasegmental annotation, not orthography. They are kept in
     `original` and removed from `standard`. (Full evidence in
     `scripts/remove_stress_accents.py`, retained for reference — do **not** run it;
     standardize owns this now. Safe for this corpus because accent-bearing data is
     confined to Grammar Kanakanavu/Sakizaya and no NTU language uses an accented
     letter orthographically — a caution that matters for Rukai corpora generally,
     whose Ortho113 includes `é`.)
   - Removes null-morpheme units (`∅`, `∅-`, `-∅`) from **S-level** standard FORMs.
     W- and M-level standard FORMs keep them — see step 7.
   - Applies C012 to the S-level standard FORM of morpheme-segmented sentences:
     segmentation `-` (digit-aware, so `2020-07-31` survives) and clitic `=` are
     stripped. For Bunun, where `-` is an orthographic letter, hyphens are preserved
     and per-occurrence `c012` warnings are written to `standardize_warnings.csv`.

`add_phonology.py` now treats null morphemes as silent — no more `*` in PHON at null
sites — and an M whose FORM is entirely `∅` gets PHON `∅`; unmapped punctuation is
dropped from PHON output.

* **4. Repair empty-form morphemes**

Some morphemes were left with an empty `<FORM>` upstream: when a wordform and its gloss split into a different number of segments, the parsers pad the shorter side (`itertools.zip_longest`), producing `<M>` shells that carry a gloss but no form (or a form but no gloss). This step removes the empty-form shells in the cases where the misalignment is an unambiguous slot-ordering artifact, reattaching the existing glosses to the form-bearing morphemes.

```bash
    python CodeAndDocs/scripts/repair_empty_morphemes.py
```

**Notes**
   - Repairs only words where every gloss tier has exactly as many non-empty glosses as the word has form-bearing `<M>` elements (with an added bracket-alignment check for words containing infixes). No gloss text is re-derived — existing `<M>`-level glosses are only relocated — so FORM, PHON, and gloss content are preserved exactly; only empty shells are removed.
   - Words with a genuine count mismatch between form and gloss (the gloss has more/fewer morphemes than the form, regardless of `-`/`=` placement) are left untouched for manual/source review. They are listed in `empty_M_repair_partition.csv`.
   - Idempotent: re-running makes no further changes. Each file is rewritten only if its unmodified tree first round-trips byte-identically through the serializer, so the script can never introduce unrelated reformatting.

* **5. Borrow segmentation from duplicate instances**

Many remaining empty-form morphemes exist because the source writes a wordform unsegmented (e.g. `matineng`) while glossing it as several morphemes (`主事焦點-知道`). In many cases the same word appears properly segmented elsewhere in the source (`ma-tineng`). This step finds those duplicates in `CodeAndDocs/{grammar,sentence,story}` and applies the borrowed segmentation: the word-level FORM gains its boundary markers, each morpheme slot receives its form piece, and PHON is regenerated for the affected elements via the same Ortho113 mapping `add_phonology.py` uses.

```bash
    python CodeAndDocs/scripts/borrow_segmentation.py
```

**Notes**
   - A word is repaired only if all guards hold: a unique candidate piece-sequence among same-language source duplicates; letter fidelity (boundary markers are added, letters never change — verified); per-tier gloss counts equal to the piece count; and PHON reproducibility (converting the word's current FORM through `add_phonology.py`'s own `phonologize` must exactly regenerate its existing PHON before the mapping is trusted to produce the new per-morpheme PHONs — since 2026-08-10 this uses the real pipeline profile, so it passes on current-pipeline PHON and skips older vintages). Anything failing a guard is skipped and remains listed in `empty_M_repair_partition.csv`.
   - The former `make.sh` ran this step twice: here, and again as step 5b after the manual corrections (steps 11–12), because a word can become borrowable only after a correction repairs its FORM (e.g. Bunun `61_S_2` `nii＝ik` → `nii=ik`). On a fresh regeneration the two passes recover 122 words — 12 more than the published corpus, since the modernized guard 5 accepts words the old vintage check had to skip.
   - Background on `==`: the source uses `==`/`===` as a prosodic-lengthening marker, which the parsers strip. In a few words the stripped run also contained a real boundary (e.g. `izaw===tu` = `izaw==` + clitic `=tu`), fusing two morphemes; where a cleanly segmented duplicate exists this step recovers them. Spellings containing `==` are never used as the borrowed form.
   - Expects the corpus's current serialization (lxml with XML declaration, after the id-normalization pass); a file is rewritten only if it first round-trips byte-identically, so the script never reformats. Idempotent.

* **6. Disambiguate duplicate sentence ids**

Six sentence-subcorpus source JSONs assign the same record id to two different sentences (see Minor notes), which propagated into duplicate S/W/M ids in the XML. `parse_sentences.py` now disambiguates at generation time (the second occurrence gets a `-2` suffix). For already-published XML, the identical renaming is applied post-hoc:

```bash
    python CodeAndDocs/scripts/dedupe_sentence_ids.py
```

**Notes**
   - Renames only the second-and-later occurrences of a duplicated S id (document order), cascading the prefix into descendant W/M ids. Element content is never touched.
   - Audio safety: a duplicated sentence carrying an AUDIO descendant is skipped with a warning, since audio file names elsewhere embed sentence ids. (None exist today: all duplicates are in the Sentences subcorpus, which has no audio.)
   - Same conventions as steps 4-5: byte-identical round-trip guard, idempotent.

* **7. Remove null-morpheme symbols — RETIRED (2026-08-10)**

The Kanakanavu sentence subcorpus writes a null-morpheme placeholder inside words (e.g. `niarisinatʉ∅kee`; see Minor notes) and the Sakizaya grammar writes a null prefix slot (`ø-sitangah`). Handling is now owned by the shared pipeline (step 3), per the 2026-08-09 null-morpheme spec:

   - `clean_xml.py` canonicalizes the marker glyphs (`ø`/`Ø` → `∅`, morpheme position, all tiers).
   - `standardize.py` (non-`--copy` modes) removes null units from **S-level** standard FORMs only.
   - `add_phonology.py` renders nulls silent; an all-null M FORM gets PHON `∅` (previously the symbols were rendered `*`).
   - W- and M-level standard FORMs **retain** the `∅` marker. This is required by the validators: V069 (HARD — a null in a W FORM needs an M child whose FORM is `∅`) and the V124/V125 propagation rules (a null on the M tier must be witnessed by the parent W FORM and the S-level original FORM). So `ni-arisinatʉ-∅=kee` keeps its null on both W FORM tiers, with the null M's PHON being `∅`.

Do **not** run `CodeAndDocs/scripts/remove_null_symbols.py` (retained for reference only): its W-level stripping contradicts that policy, and it left orphaned boundary markers in the published corpus (`ni-arisinatʉ-=kee` where a rerun now yields `ni-arisinatʉ-∅=kee`).

* **8. Manual review: parentheses and slashes in W/M forms (V121)**

This step is **manual** and must be redone (or the edits re-applied) after any regeneration from source. `validate_text.py` rule V121 flags W/M FORMs containing parentheses or slashes; these are annotation conventions from the source that survive the parsers:

   - Parenthesized optional/elided material, e.g. W forms `(sua)`, `(i)`, `k(a)-u` (~259 W elements). Whether to realize, drop, or annotate these is a linguistic judgment made case by case.
   - Slash-delimited unresolved alternatives, e.g. `si/la`, `ma-lrigi/ma-elre-elrenge/ma-adraw` (~42 W elements; these are in languages where the Kanakanavu-style slash-variant expansion was not applied).

Run `python ../FormosanBank/QC/validation/validate_text.py by_path --path XML` and work through the V121 findings.

**Status (2026-08-10):** no edits have ever been committed under this step. From the from-scratch regeneration (`18868920e`) onward, every XML-touching commit maps to a scripted step or to an `apply_manual_corrections.py` table entry; the V121 work became steps 15–20, and the residue is documented in step 20's notes ("Still open in V121"). The only unscripted hand edits in the published XML were seven AUDIO boundary fixes in six Stories files (two Kavalan, four Seediq; commit `1817ae39e` — zero-duration/overlapping start–end boundaries nudged to valid values). As of 2026-08-10 these are recorded as attribute-targeted `AUDIO_FIXES` entries in `apply_manual_corrections.py` (step 11), so they now survive regeneration like every other one-off correction.

* **9. Remove source annotation codes and overlap markers**

The source embeds transcription machinery that the parsers fused into the published text: bracketed elicitation/annotation codes inside wordforms and translations (`na=unau[u1]`, `Tahail[u1][A2][A3] [TVH4]ran ...`), conversation-analysis overlap markers in the Kavalan dialogs (`[1aw1]`, `[3maiseng=ay3]`), and the Grammar books' example numbers fused to the final word (`cina.25` — fused in the source itself). This step removes them:

```bash
    python CodeAndDocs/scripts/remove_annotation_codes.py
```

**Notes**
   - FORM-side removals are source-driven: only exact fused variants derived from bracket-marked source tokens are replaced, so clean text cannot be affected. TRANSL-side bracketed codes are removed only for codes attested in the source inventory.
   - Removed codes are NOT preserved verbatim (per maintainer decision 2026-06-11); each affected sentence's S-level original FORM gains a `notes` breadcrumb (e.g. `annotation codes removed; consult the NTU Formosan Corpus source`).
   - PHON regenerated via the witness-gated Ortho113 mechanism. Round-trip guard; idempotent.

* **10. Fix swapped gloss languages**

Two sentence-subcorpus source files (`sentence/Bunun_Isbukun/63.json`, `64.json`) are zh-first while the parser assumes eng-first, inverting eng/zho for every W/M gloss in those stems (~16,400); ~170 isolated rows elsewhere have the same per-row inversion:

```bash
    python CodeAndDocs/scripts/fix_swapped_gloss_langs.py        # stems 63/64
    python CodeAndDocs/scripts/fix_swapped_gloss_langs.py --all  # corpus-wide sweep
```

**Notes**
   - Swap gate per element: eng text contains CJK and zho text does not — idempotent, and identical code pairs (DM, TOP) or single-tier elements are untouched. S-level free translations were never affected.
   - Remaining mixed-language cells that the gate cannot resolve are listed in `gloss_anomalies_review.csv` (with bare-code/code-in-form anomalies) for manual review.
   - Round-trip guard as in steps 4-9.

* **11. Apply one-off manual corrections**

Hand-verified single corrections that are too specific for a general rule live in tables inside the script. The tables have grown well beyond the original single entry and now cover: a stray `<` for `(` in a Bunun zho TRANSL (the 1129/1128 `<`/`>` imbalance in V132 counts); the three Grammar/Sakizaya citation sentences (step 11 notes below); fullwidth `＝` normalization; the gloss-table column-shift repairs (with element-id targeting, FILL and DELETE entries); L2-marker PHON residue; and the `AUDIO_FIXES` table — the seven invalid audio start/end boundaries originally hand-edited in commit `1817ae39e` (13 attributes across six Stories files), recorded here so they survive regeneration:

```bash
    python CodeAndDocs/scripts/apply_manual_corrections.py
```

Idempotent (applied corrections stop matching and are reported as no-match). New one-off fixes should be added to the table in the script rather than edited directly into the XML, so they survive regeneration. The table also repairs the three Grammar/Sakizaya sentences whose source records *cite* corpus examples instead of restating them (`13_S_38`, `13_S_39`, `13_S_48`): the IU numbers and pause durations fused to the first word of each intonation unit are stripped from the W/M forms, the S FORM is rebuilt from the cleaned words, the citation is preserved in a `notes` attribute on the S-level original FORM, and PHON is regenerated (witness-gated).

* **12. Repair code-switch (L2) markup**

The source marks code-switched words with tags like `<L2JjidenshaL2J>` (J/M/T/... = the language switched into). Well-formed tags are stripped by the parsers, but the source contains ~30 malformed spellings — transposed closers (`<L2MpiaocunLM2>`), missing `>` (`<L2JjidenshaL2J`), letterless tags (`<L2siyencL2>`, where the stripper previously ate the word's first letter: published `iyenc` for source `siyenc`; likewise `haiya`), square-bracket variants (`[L2JmaemotteL2J]`), and tags inside gloss strings (TRANSL), which were never stripped at all. This step applies a hand-audited token map (every contaminated token in the corpus → its correct form, derived from and verified against the source JSONs):

```bash
    python CodeAndDocs/scripts/repair_l2_markers.py
```

**Notes**
   - Tokens are replaced only on exact match, so clean text cannot be affected; gloss notation like `2SG`/`2PL` is untouched. A gloss that was only a marker becomes a properly empty TRANSL. A FORM is never emptied; the one known marker-only morpheme (`L2M-L2M` under Kanakanavu `kkvNr_dailylife_Angai_S_11_W0`, with its echo-gloss sibling) is left as-is and reported on every run — it needs a structural (manual) fix.
   - PHON of affected elements is regenerated through the Ortho113 mapping, gated by the pre-change original-tier witness check.
   - The parser-side stripper (`strip_l2m` in `scripts/utils.py`) is intentionally left unchanged: this post-step runs after parsing in the pipeline and converges the output regardless, without risking an over-eager regex in the parser (the eaten-letter bug came from exactly that).
   - Same conventions as steps 4-7: byte-identical round-trip guard, idempotent.

* **13. Decode double-encoded gloss entities**

The source JSONs are inconsistent about angle brackets in reduplication/infix notation: most store the real characters (`<RED>cook-LF`), but `sentence/Bunun_Isbukun/63.json` stores HTML-escaped strings (`&lt;RED&gt;`), which reached the XML writer verbatim and were escaped a second time on serialization (`&amp;lt;` in the published file — validate_text rule V132). This step decodes literal entity strings in element text and attribute values by exactly one level (1,109 TRANSL glosses + 3 TRANSL `notes` in `Sentences/Bunun/Bunun.xml`; nothing else in the corpus is affected):

```bash
    python CodeAndDocs/scripts/fix_double_encoded_glosses.py
```

Single non-iterating pass (one decode level only), so it can never over-decode; byte-identical round-trip guard; idempotent.

* **14. Convert M-tier infix notation to `-X-`**

FormosanBank reserves angle brackets for the W FORM (where `<X>` marks the surface position of an infix in its host) and for TRANSL glosses (`<AF>`, `<RED>`); at the morpheme tier an infix must be written `-X-` (validate_glosses rule V067 HARD). The NTU parsers copy source morpheme strings verbatim and the source writes M-level infixes with brackets (`<n>` under `m<n>nanang`), so the published corpus carried ~2,920 bracketed infix Ms across all three subcorpora. This step rewrites them:

```bash
    python CodeAndDocs/scripts/convert_infix_notation.py
```

An M's FORM and PHON (both tiers) are converted only when (a) the M's original FORM is exactly one bracket group `<X>`, (b) that group occurs literally inside the parent W FORM (so the brackets are genuine infix notation, not a word-level code-switch/noise marker), and (c) removing all bracket groups from the W FORM leaves host letters beyond clitic chunks. W FORMs and TRANSL glosses are never touched. The transformation is purely notational, so PHON needs no orthography mapping. Round-trip guard; idempotent.

**Notes / known residue (not converted)**
   - The conversion drops V067 from ~2,946 to **11**. The 11 are not single bracket groups: they are word-level markers (`<BREATH>`, `<jiuhaole>`, `P>`) and bracket groups the parsers split across a morpheme boundary on a dash inside the brackets (`la<in-i>haib-an` → `la<in` / `i>haib`). These need structural repair, not notation conversion, and are left for manual review (the same four sentences also account for the 4 V134 angle-bracket-in-S-FORM SOFT findings).
   - Converting to `-X-` activates **50 V062** (HARD: an infix M requires an angle-bracket gloss on its parent W). These are a pre-existing *source* gloss-completeness gap that the notation fix surfaces rather than creates: the infix morpheme is present at the M tier, but the source glossed the whole word holistically (`q<m>ita` → "then") and never bracketed the infix in the W gloss. The correct `<AF>`-style W gloss cannot be derived mechanically, so these are documented here rather than auto-filled.
   - Marker residue that this sweep exposed in the L2 token map (step 12) — half-eaten bracketed L2 variants (`>ciuru>`, `<gonense>`), prosody-span markers split across words (`<HIGH.PITCH … HIGH.PITCH>`, `<LOW.VOLUME … LOW.VOLUME>`), and stray span closers — was added to that step's token map and to `apply_manual_corrections.py` (for file-vintage PHON whose witness check refused regeneration). Re-run steps 11 and 12 after this step is in place; all three are idempotent.

* **15. Split optional-word parentheticals into two sentences**

In elicitation the source sometimes records a word as *optional* by wrapping it in parentheses — in the running sentence FORM, in the word/morpheme FORM, and in the matching gloss (also parenthesized) — while the free translation has no parentheses (the optional material is a linguist's note, not part of the uttered sentence):

```
S FORM : wavutha (nakuane) pangipalay.
W1     : FORM "(nakuane)"  gloss "(1S.FO)" / "(第一人稱單數.自由斜格)"
TRANSL : "He forced me to fly."          (no parentheses)
```

Parentheses are forbidden in W/M FORMs (validate_text V121 HARD). Rather than guess whether the optional word belongs in the form, this step materializes both readings as real, parenthesis-free sentences:

```bash
    python CodeAndDocs/scripts/split_optional_parentheticals.py
```

A sentence is split only when **all** hold: (1) its FORM has a parenthesis; (2) its free translation has none; (3) every parenthesis-bearing word is a *whole* parenthetical (FORM matches `^\([^()]*\)$`, so no parens are embedded in or split across other words); (4) each such word's gloss is itself fully parenthesized. The original element becomes the **without-optional** reading (the parenthetical word(s) deleted, the optional token removed from the S FORM/PHON, whitespace/punctuation tidied); a **with-optional** reading is inserted right after it (only the optional word's parens stripped, content kept), with id suffix `-opt` and descendant ids rewritten to match. 58 sentences split (39 Bunun, 16 Kanakanavu, 3 Rukai); V121 drops by 246.

**Notes**
   - **Audio**: the recording is of the shorter, actually-uttered sentence, so AUDIO stays on the without-optional reading and is removed from the with-optional one (5 sentences, all Kanakanavu Grammar).
   - **Only the optional word's parens are touched.** Unrelated parenthetical *gloss* annotations elsewhere in the same sentence — an optional gloss particle such as `去(了)`, `song(sing)`, or `(OBL)` — are preserved verbatim in both readings (those are V122 SOFT, not V121, and carry meaning). PHON needs no orthography mapping: removing parentheses never changes a letter.
   - **Duplication of pre-existing findings**: the with-optional reading is a near-copy, so any pre-existing validator finding in a split sentence is inherited by its `-opt` twin. This accounts for, and is confined to, the small post-step increases (V066 +40, V017/V073 +4 from one sentence's empty-M shells, V060 +3, V061 +2) — all in `-opt` ids, no new defect types.
   - Not handled (left for manual review): sentences with parentheses embedded in or split across words, or whose parenthetical word lacks a parenthesized gloss (133 split/intra-word + 61 gloss-mismatch candidates). Byte-identical round-trip guard; idempotent (the outputs contain no FORM parens to re-split).

* **16. Expand slash alternatives into one sentence per alternative**

The source sometimes records several acceptable forms of a word separated by `/` (in the word/morpheme FORM and the also-slashed gloss) while the free translation lists none. The slash scope is the *morpheme*: in `pua/mua/mu-lebe` (gloss `放/去/去-下` / `put/go/go-down`) only M1 (`pua/mua/mu`) alternates and M2 (`lebe`) is shared, so the readings are `pua-lebe` / `mua-lebe` / `mu-lebe` — not the naive split `pua` / `mua` / `mu-lebe`. Slashes are forbidden in W/M FORMs (validate_text V121 HARD). This step materializes each alternative as its own sentence:

```bash
    python CodeAndDocs/scripts/expand_slash_alternatives.py
```

A sentence is expanded only when **all** hold: exactly one word has `/` in its FORM and is `<M>`-segmented; every morpheme's FORM/PHON tiers and glosses split into 1 (shared) or the same N≥2 (alternation); the **word-level FORM splits into exactly N** (this rejects word-level alternation the parser mis-segmented at the morpheme tier — see below); each morpheme group occurs verbatim in the word- and sentence-level FORM/PHON; and the free translation has no `/`. The original element becomes alternative 1; alternatives 2..N are inserted after it with id suffix `-alt2`..`-altN`. Each reading takes its morpheme pieces, and the word/sentence FORM/PHON/gloss are rebuilt by replacing each morpheme group in place (preserving the word's own `-`/`=` separators), so no slash remains. PHON needs no mapping (choosing an alternative changes no letter). AUDIO stays on alternative 1, removed from the rest (no clean slash sentence currently has audio). Round-trip guard; idempotent. Currently expands 1 sentence (Rukai `20200529-FW-Ken-1_S_6`, N=3); V121 drops by 4.

**Not handled — other slash families (left for manual review)**
   - **Word-level alternation with a garbled morpheme tier** (e.g. Rukai `20200528-FW-Yongfu_S_7`, `ma-lrigi/ma-elre-elrenge/ma-adraw` = smart/tall/big): the parser split on `-` and `/` together, so the morphemes are nonsense (`lrigi/ma`, `elrenge/ma`) and the word-level `/`-count (3) disagrees with the morpheme N (2). Re-segmenting would mean inventing morphemes (the zh gloss isn't even `-`-segmented), so it is not auto-expanded.
   - **Trailing/empty-alternative slashes** (~36, mostly Bunun `63`): a stray `/` with an empty second alternative (`bunbun?/`, `ha?/`), not a real alternation — a cleanup, not an expansion.
   - **W/M-only alternation** (3: `si/la`, `ngu/mu-a-ta-tulru`) where the S FORM already collapsed to one alternative, and **slash+paren mixes** (1: `ngu-/mu-(a-)drusa`).

* **17. Strip stray trailing slashes**

A run of Bunun `63` records ends a word with a slash and an empty second alternative — `bunbun?/`, `ha?/`, `mai-babu=tan?/` — where the `?` is sentence-final punctuation kept on the last word and the `/` is a transcription artifact, not an alternation (the matching glosses carry no slash; the S-level FORM never has the stray slash). This step removes trailing `/` from W/M FORM/PHON only:

```bash
    python CodeAndDocs/scripts/strip_trailing_slash.py
```

A genuine alternation has `/` *between* forms, never at the end, so real `a/b` forms (step 16) are untouched. 36 words (144 FORM elements across W/M × both tiers); V121 drops by 144 (to 884). Round-trip guard; idempotent.

* **18. Expand word-level slash alternatives (mis-segmented at the morpheme tier)**

A few words list several *complete* alternative words separated by `/`, each itself multi-morpheme — e.g. Rukai `20200528-FW-Yongfu_S_7` `ma-lrigi/ma-elre-elrenge/ma-adraw` (smart/tall/big). The parser split on `-` and `/` together, garbling the morpheme tier (`lrigi/ma`, `elrenge/ma`), so its slash count disagrees with the word-level count and step 16 refuses it. The word-level FORM/PHON/gloss split cleanly into N on `/`, and each alternative re-segments cleanly on `-`, so the sentence is rebuilt one alternative per S:

```bash
    python CodeAndDocs/scripts/expand_word_level_alternatives.py
```

Because these cases need per-sentence judgement, each is described in the script's `CONFIG` rather than inferred; the `/`-split, `-` re-segmentation, and PHON (from the word's own slashed PHON, no mapping) are mechanical. PHON handling is best-effort by vintage (2026-08-10): when the file's PHON no longer carries the `/` alternation or `-` segmentation markers (the current `add_phonology.py` strips them), the FORMs and glosses are still expanded and PHON is left for the former `make.sh`'s final `add_phonology.py` refresh to regenerate. Two judgement points for S_7, both recorded in `CONFIG`: (a) the published free translation was **truncated** to the first alternative (source `free` is "Laucu is smart/tall/big"), so each reading's translation is restored from source — the zh `很` is taken to distribute (`Laucu很聰明/很高/很大`); (b) the source wrote `狀態.實現.聰明` with a `.` where the morpheme boundary `-` belongs (cf. the sibling `狀態.實現-大`), repaired so STAT.RLS/be.smart align. The original becomes alternative 1; alternatives 2..N follow with id suffix `-alt2`..`-altN`; mis-segmented morphemes are rebuilt from each alternative's own tiers; AUDIO stays on alternative 1. Expands 1 sentence (S_7 → 3); V121 drops by 6; the readings are clean under validate_glosses. Round-trip guard; idempotent.

* **19. Collapse gloss-only slash alternations**

For a few words the source's running sentence used a single form, but the word's lexical gloss row recorded an alternative with `/` — e.g. Rukai `20200531-FW-Yongfu-2_S_9` says `si` ("and") in the sentence while the gloss row is `si/la` (`and/then`). (Confirmed against the source JSON `ori` field, which carries one form for all three of these.) These must **not** be expanded — the alternative utterance was never made — so this step collapses the word to the alternative that actually appears in the sentence:

```bash
    python CodeAndDocs/scripts/collapse_gloss_only_alternations.py
```

A word is collapsed only if: exactly one slash-word with `<M>` segmentation and no parenthesis (slash+paren mixes left for manual); every morpheme tier/gloss splits into 1 or the same N≥2; the free translation has no `/`; and exactly one alternative's reconstructed surface (dashes/clitics removed) matches a whitespace token of the S-level FORM — the uttered form (0 or >1 ⇒ ambiguous, left for manual). The uttered alternative is kept across all tiers; the dropped alternative form(s) and glosses are recorded in a `notes` attribute on the word's original FORM. The S-level FORM/PHON are already collapsed and untouched. Collapses 3 words (`si/la` ×2, `ngu/mu-a-ta-tulru`); V121 drops by 12 (to 866). Round-trip guard; idempotent.

* **20. Resolve residual whole-word optional parentheticals**

Step 15 split only optional words whose gloss was also parenthesized. This step handles the remaining whole-word parentheticals (plain gloss, or word absent from the sentence) by routing each on whether its surface form appears in the S-level FORM:

```bash
    python CodeAndDocs/scripts/resolve_residual_optional_parens.py
```

- **split** — the parenthesized surface (`(sua)`, `(kumakʉʉn)`) is a token of the S FORM → produce without- and with-optional readings, reusing step 15's `make_without`/`make_with` (id `-opt`). 61 sentences.
- **strip** — the *bare* surface (`la`, `kavay`) is a token of the S FORM → the word is already in the sentence without parens; just remove them. 2 words.
- **delete** — the surface is absent from the S FORM → an optional addition not uttered (Seediq `(so)` glossed `(如此)`); remove the word and record it in a `notes` attribute on the sentence's original FORM. 1 word.

Surface matching strips infix/segmentation markers (`< > - =`) first, so `(k<um>a-kʉʉn)` matches the S-FORM token `(kumakʉʉn)`. V121 drops 866→580. The post-step V017/V073 +14 each are pre-existing empty-M shells duplicated into `-opt` clones (`make_with` is a pure deep copy — it creates no new empties), confined to `-opt` ids. Round-trip guard; idempotent.

   - **Still open in V121** after steps 15–20 (left as-is by maintainer decision): optional sub-morphemic segments inside a word (`k(a)-u`, `a(ʉ)lʉ`, `(=dau)`; ~152 elements), parenthetical asides split across words (`usa-bi(n` … `ma)s`; ~134), and the one slash+paren mix `ngu-/mu-(a-)drusa`. These need manual review.

**Standard gloss tier** (final step): `QC/glossing/apply_gloss_standard.py` adds `TRANSL kindOf="standard"` glosses beside every original gloss (POL-036 — the original tier is never changed), converting each gloss code according to this corpus's standardization list, [Glossing/ConversionTables/NTUFormosanCorpus.tsv](https://github.com/FormosanBank/FormosanBank/blob/main/Glossing/ConversionTables/NTUFormosanCorpus.tsv) (segmentation conventions in [NTUFormosanCorpus.rules.tsv](https://github.com/FormosanBank/FormosanBank/blob/main/Glossing/ConversionTables/NTUFormosanCorpus.rules.tsv)). Codes without a ruled mapping are copied verbatim, so the standard tier is always complete; the project-wide approach, vocabulary and per-language gloss dictionaries are documented in [Glossing/README.md](https://github.com/FormosanBank/FormosanBank/blob/main/Glossing/README.md).
