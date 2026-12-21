# NonAVDetector

`QC/utilities/NonAVDetector.py` asks, for each verb in a list, whether the case marking around it looks like that of a non-Actor-Voice verb (PV, LV, OV and the like). Many Formosan grammars describe the agent of a non-AV verb as genitive; where a language's grammar does, a genitive in the right place near a verb is evidence that the verb is not AV, and each language uses only the tests chosen for it (table c). The tool reports two answers per verb, a strict one (**hard**) and a looser one (**soft**), and can summarise them by any grouping you supply.

{% hint style="warning" %}
**It is not accurate enough to be used for glossing.** It is a smell test for *groups* of verbs: for example, do verbs with no voice marking pattern with glossed AV verbs or with glossed non-AV verbs? Recall is mostly low (under 50% in every language except Amis and Kavalan: many non-AV verbs have no genitive where a test can see it), and the precision figures below are measured on the same words the tests were chosen on, so they are optimistic.
{% endhint %}

## a) The rules tested

### The tests

Each test looks only at the words *around* the verb, never at the verb's own voice label. A test that fires says "non-AV".

| Test | Fires when |
|---|---|
| A | a genitive pronoun is on the verb itself (or on an enclitic written as its own word right after it). Paiwan only: also a genitive pronoun word directly before the verb (the proclitic). In Seediq and Truku the fused pronouns *misu*, *saku*, *maku* (genitive actor + nominative undergoer) also count, on the verb or as the next word, when their gloss is a pronoun (a person code), whatever case it names. |
| B | a genitive pronoun is on the negator or auxiliary before the verb (up to two pronoun words may stand between). Tsou: the auxiliary may carry a voice label, and up to two particles may stand between auxiliary and verb. |
| C | the next word is a genitive pronoun. |
| D | the next word is a genitive case marker. Amis and Paiwan: also a genitive marker inside the next word (`n-i`, `nua-zua`). |
| F | Tsou only: the nearest auxiliary before the verb (up to 3 words back) is glossed NAF. |
| E | the next word carries a genitive, and a nominative follows before the next verb. |
| E′ | a genitive stands between the verb and the next verb or nominative (one of them must follow), with rule (b) below applied. |
| NB | Paiwan, Kavalan, Atayal, Bunun: the word after the verb is nominative (Atayal: or a bare content word), then a genitive follows within 3 words, with no verb and no oblique before it. |
| OB | Sakizaya, Tsou: the word after the verb is oblique, then a genitive follows within 3 words. |
| W1, W2 | any genitive within 1 (2) words on either side. |
| W1x, W2x | the same, with no oblique or accusative within 3 words. |
| P1, P2 | a genitive on the word just before the verb (within 2 words before). |
| PC | a genitive anywhere before the verb, back to the previous verb. |
| PA | a genitive anywhere before the verb. |
| SA | a genitive anywhere in the sentence. |
| SP | a genitive anywhere in a sentence with only one verb. |
| FW | a genitive pronoun on the sentence's first word, and the verb is the first verb after it. |
| KE | Kanakanavu: the third-person pronoun *=ke* / *=kee* is on the verb, or *ke* / *kee* is the next word. Read by spelling, glossed or not. Zeitoun 2024 (p.23): *=ke* "only attaches to uv-marked verbs". |

Not every test is used. Each language uses the ones chosen for it (table c). A pronoun counts as genitive only if its form is genitive-only in the language's grammar: forms that the grammar's pronoun table lists as nominative, or as both nominative and genitive, do not count even when glossed GEN, because the label is then the glosser's choice.

### What the tests read, and the adjustments made before they run

The tests read the **standard** gloss tier (English, or Chinese where a corpus has no English) at morpheme level, or word level where a word has no glossed morphemes. Before the tests run:

* **Uncased pronouns that are genitive-only in the grammar.** Some corpora gloss a pronoun with person only (`1SG`), no case. Such a pronoun is read as genitive if the grammar lists its form as genitive-only *and* at least 90% of that form's case-labelled glosses in the same language's corpora are GEN. The forms this currently applies to are in table b. Paiwan has no case-labelled glosses for these forms, so for Paiwan `tja` and `nia` are read as genitive throughout.
* **Bunun: every OBL is read as GEN.** In the Bunun corpus the glossers chose GEN or OBL for the same forms (`mas`, `=s`, `=cia`) according to the verb's voice. Reading their GEN label would score the glossers' voice decision against itself, so the two labels are merged; this avoids circularity.
* **HundredPaiwanStories: `ku` glossed `1SG.GEN` is read as `1SG`.** That corpus labels `ku` 'I' genitive exactly where the next word is a non-AV verb. Left in, "genitive before the verb means non-AV" would be true by construction when choosing the tests and measuring their accuracy (training). When the detector classifies a verb list, `ku` is read as glossed: a word glossed genitive counts as genitive.
* **Rule (a), possessors.** In Kavalan, Amis, Sakizaya, Yami, Seediq, Paiwan, Tsou and Kanakanavu (whose grammars put the possessor after the possessed noun), a genitive inside a word that is not a verb, after that word's content morpheme (`laqi=na` 'child 3SG.GEN'), is a possessor and no test reads it.
* **Rule (b)**, inside test E′ only: a genitive word right after a content word other than the verb is read as a possessor. Words next to the verb, and genitives carried by an auxiliary or negator, are exempt.
* **Truku filter.** If an oblique pronoun stands within 3 words after the verb (before the next verb), the verb is never flagged: the grammar's oblique pronouns go with AV.
* **Sakizaya `ma-`.** A verb whose voice morpheme is `ma-` is never flagged: the grammar uses `ma-` for both AV and PV.

### What counts as a verb

Several tests ask whether a *neighbouring* word is a verb (C and D: the next word must not be one; E, E′, PC, F and NB stop at the next or previous verb; rule (a) never masks a verb). When you give the tool a verb list, the answer is always "it is in the list". Without a list (training only), a verb is a word that carries a voice label, with small differences between tests (whether auxiliaries and nominalised words count) that are kept so retraining reproduces the published results.

## b) The training data

The stored model was chosen with a verb list: the twelve comprehensive verb lists of the austronesian-voice lemmatization pipeline (`results/stages/verb_lists/<Language>_comprehensive.csv`, commit `a0060ada`), joined into one CSV. The training words are the words on that list whose standard gloss carries a voice label and is either AV only or non-AV only (AV vs PV, LV, OV, UV, UV1, UV2, NAF, IV, BV); every other word on the list counts as a verb when a test asks about a neighbouring word. Left out: words glossed both AV and non-AV, auxiliaries, nominalised words (NMLZ), and sentences whose id ends in `-opt`. There is no held-out set: the tests were chosen on all of these words. "Training" here means choosing which tests a language uses, not fitting weights.

Thao has voice labels but is not covered: its genitive is fused with the PV/LV suffix, and its standard glosses carry no GEN or NOM label, so no test can fire. Rukai's standard glosses have no voice labels.

`--retrain --verbs` skips a listed word that is in its file but not in the training data (its sentence has no standard-tier gloss) and prints how many it skipped, per file; for the lists above that is 367 words from the Yedda Palemeq blog. A listed word that is not in its file at all stops the run.

<!-- nonav:meta:start -->
Trained on FormosanBank 7e52b3bc0 (2026-12-20); verbs: verb list.
<!-- nonav:meta:end -->

<!-- nonav:training:start -->
| Language | Corpora (sentences with at least one training word) |
|---|---|
| Seediq | NTUFormosanCorpus 1,713, Seediq-Chang-Reference-Grammar 234, Naomi-Tsukida-Correlative-Clauses-Seediq 21 |
| Truku | Truku-Lowking-Demonstratives 240, Nowbucyang-Truku-Thesis 136 |
| Amis | NTUFormosanCorpus 595, Amis-Kavalan-Lin-Interrogative-Verbs 28, Amis-Pa-Verbs 27 |
| Sakizaya | NTUFormosanCorpus 1,097, Sakizaya-Affixes 127 |
| Kavalan | NTUFormosanCorpus 1,343, Kavalan-Chang-Reference-Grammar 240, Amis-Kavalan-Lin-Interrogative-Verbs 28 |
| Atayal | NTUFormosanCorpus 395 |
| Kanakanavu | NTUFormosanCorpus 2,234, ILCAA-Kanakanavu-Texts 1,127, Song-Kanakanavu-Grammar 462, Wild-Lehmann-Kanakanavu 139 |
| Tsou | NTUFormosanCorpus 853 |
| Yami | RauDong 711 |
| Paiwan | HundredPaiwanStories 2,075 |
| Bunun | NTUFormosanCorpus 1,626 |
| Saisiyat | NTUFormosanCorpus 1,070 |
<!-- nonav:training:end -->

Forms read as genitive by the 90% rule (Paiwan: `tja` and `nia`, as above):

<!-- nonav:forms:start -->
| Language | Forms read as genitive |
|---|---|
| Atayal | mamu, mu |
| Kanakanavu | kee, maku, mia, mu, musu |
| Kavalan | ku, na, numi, su, ta |
| Paiwan | nia, tja |
| Seediq | daha, mu, na |
| Truku | mu, na |
| Tsou | he, si |
<!-- nonav:forms:end -->

## c) The tests chosen for each language, and how well they do

Voice-marked words = training words (AV + non-AV). Precision = non-AV words flagged ÷ all words flagged. Recall = non-AV words flagged ÷ all non-AV words. Both are measured on the training words themselves.

<!-- nonav:table:start -->
| Language | Voice-marked words | Hard tests | Hard precision | Hard recall | Soft tests | Soft precision | Soft recall |
|---|---|---|---|---|---|---|---|
| Seediq | 4,505 (3,146 AV, 1,359 non-AV) | A + B | 97.5% | 37.7% | A + B + D | 96.7% | 40.8% |
| Truku | 606 (455 AV, 151 non-AV) | A | 100.0% | 40.4% | A | 100.0% | 40.4% |
| Amis | 1,116 (809 AV, 307 non-AV) | E + C | 96.9% | 60.9% | E + C | 96.9% | 60.9% |
| Sakizaya | 1,826 (1,302 AV, 524 non-AV) | none | — | — | E + D + C | 90.9% | 39.9% |
| Kavalan | 2,108 (1,290 AV, 818 non-AV) | A + D | 99.6% | 83.4% | A + D | 99.6% | 83.4% |
| Atayal | 966 (539 AV, 427 non-AV) | B + A | 96.6% | 26.9% | B + A + D | 95.3% | 33.5% |
| Kanakanavu | 6,429 (4,498 AV, 1,931 non-AV) | B + KE | 95.5% | 11.1% | B + KE + A | 94.5% | 30.4% |
| Tsou | 2,379 (1,447 AV, 932 non-AV) | F + P1 | 96.3% | 39.4% | F + P1 + P2 | 95.7% | 45.3% |
| Yami | 1,476 (763 AV, 713 non-AV) | B + E | 98.6% | 29.5% | B + E + C | 96.0% | 47.5% |
| Paiwan | 3,473 (2,077 AV, 1,396 non-AV) | A + NB + D | 98.4% | 22.3% | A + NB + D | 98.4% | 22.3% |
| Bunun | 2,856 (1,832 AV, 1,024 non-AV) | none | — | — | E + A | 85.7% | 14.1% |
| Saisiyat | 2,192 (1,703 AV, 489 non-AV) | none | — | — | none | — | — |
<!-- nonav:table:end -->

### How the tests are chosen

1. **Pool.** A test is considered for a language if the language's grammar licenses it, or if on its own it correctly flags at least 5% of the language's non-AV words. Licensed: Seediq A, B, D; Truku A, B; Amis A, C; Sakizaya C, D; Kavalan A, C, D; Atayal A, B; Kanakanavu A, B; Tsou B, C, F; Yami B, C; Paiwan A, NB.
2. **One at a time.** Take the pool test with the highest precision (ties: more non-AV words flagged, then name), provided it flags at least 5 non-AV words. Remove the words it flags, recompute every remaining test's precision on the words left, and repeat.
3. **Stop.** The **hard** suite is the tests added while each one's precision on the remaining words is above 95%; the **soft** suite continues while it is above 80%.

A verb is flagged by the hard (soft) suite if any test in it fires.

## Running it

```
python QC/utilities/NonAVDetector.py --verbs verbs.csv --out results.csv --summary-by group
```

**Input**: a CSV (UTF-8, comma-separated, header row) with the columns `path` (the file, relative to the FormosanBank folder, e.g. `Corpora/NTUFormosanCorpus/XML/Grammar/Seediq/Seediq.xml`) and `w_id` (the W element's `id`). Every other column is copied to the output unchanged. The run stops, listing the rows, if a word is not found or a `(path, w_id)` pair appears twice. One file may mix languages; the language comes from the XML file.

**The list is also the definition of "verb"** (see above), so list *every* verb in the sentences you care about, and mark the groups you want to compare in a column rather than leaving verbs out.

**Output**: the input rows, in order, plus

| Column | Holds |
|---|---|
| `language` | from the file's `xml:lang` (and dialect for Seediq/Truku) |
| `glossed_voice` | the word's own voice label: `AV`, `non-AV`, `both` or `none` |
| `hard`, `soft` | 1 if the suite flags the verb, 0 if not, `NA` if the language has no such suite |
| `na_reason` | why a value is `NA` (no hard test, no test, language not covered) |
| `tests_fired` | the language's chosen tests that fired |

`--summary-by <column>` prints, for each value of that column and each language within it, the number of rows and flagged / tested for hard and for soft (`NA` rows are not counted as tested), with an "all languages" line per value; `--summary-out` also saves it as CSV.

**Retraining**: `--retrain` chooses the tests again on all glossed data in the current checkout (including the 90% survey of pronoun forms) and prints the old and new choices side by side; nothing is saved unless you add `--write`, which updates `QC/utilities/nonav_detector_model.json` and the tables on this page. `--retrain --verbs <csv>` uses a verb list as the definition of "verb" while choosing.
