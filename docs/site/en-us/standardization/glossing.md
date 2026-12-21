---
icon: tags
---

# Gloss standardization

Morphological gloss codes vary across sources just as spellings do: one source writes `AF`, another 主事焦點, a third `AV` — for the same category. FormosanBank therefore attempts to standardize glosses across sources, into a single vocabulary based on the [Leipzig Glossing Rules](https://www.eva.mpg.de/lingua/resources/glossing-rules.php) plus a small registry of project codes. The standardized glosses live in the **STANDARD tier** of the XMLs — beside every original gloss (`TRANSL kindOf="original"`, never altered) sits a `TRANSL kindOf="standard"` with the converted codes; codes whose mapping is not yet decided are copied verbatim, so the standard tier is always complete.

- The per-corpus conversion documents — one standardization list per source, recording every decided and still-open code — live in [`Glossing/ConversionTables/`](https://github.com/FormosanBank/FormosanBank/tree/main/Glossing/ConversionTables), and the project-wide approach is described in [`Glossing/README.md`](https://github.com/FormosanBank/FormosanBank/blob/main/Glossing/README.md).
- The **gloss dictionary** — the ruled vocabulary per language, with a definition for every code the standard tier uses — is in [`Glossing/GlossDictionaries/`](https://github.com/FormosanBank/FormosanBank/tree/main/Glossing/GlossDictionaries); the [combined gloss dictionary](gloss-dictionary.md) on this site lists every registered code with its meaning and the languages that use it, and each [language page](../languages/README.md) also renders its language's dictionary ("Ruled gloss codes").
- Some morphemes mark voice **in addition to** the category the source glossed (perfective, causative, stative); where that is established, the standard tier *expands* the gloss (`PFV` → `PFV.PV`, `CAUS` → `CAUS.AV`). Every such case, with its reasoning and counts, is on [Expanded double-duty glosses](double-duty-glosses.md).
- The tool that builds the standard gloss tier is `QC/glossing/apply_gloss_standard.py`; see [its documentation](../the-bank-architecture/developers/qc-pipeline/apply-gloss-standard.md#related).

## Person and number

Person codes without a number mean different things in different languages. Most standard tiers write person and number together (`3SG`, `1PL.EXCL`), with person-number before case (`1SG.GEN`). Two languages also have a bare person code:

- **Paiwan** (One Hundred Paiwan Texts): singular is assumed unless a plural morpheme is present. *ti-madju* `NOM-3` is "he/she"; *ti-a-madju* `NOM-PL-3` (with plural *a*) is "they". All four Paiwan grammars we use list *timadju, nimadju, tjaimadju* as third person singular and *tiamadju, niamadju, tjaiamadju* as plural (the 來義 reference grammar 表5.2, Ng 2024 Table 50.6, Chang 2006 Table 7.4, Whitehorn's sketch in One Hundred Paiwan Texts); they describe Central and Northern Paiwan.
- **Kanakanavu** (ILCAA-Kanakanavu-Texts, Wild-Lehmann-Kanakanavu): a bare `3` covers singular and plural. Zeitoun (2024) finds no number distinction in the third person; 宋麗梅's 語法概論 distinguishes singular and plural for some forms (*=in*/*=ni*, *nguain*/*nguani*) but not for *=kee* or *'inia*.

Do not read a bare `3` as singular in any other language.

## How much standardization changed the glosses

{% hint style="info" %}
**A snapshot, counted on 21 December 2026.** These numbers were counted once, from the FormosanBank data at commit `d3b643083`. They are not updated automatically: later changes to the corpora or to the conversion tables are not reflected here until the count is run again.
{% endhint %}

The standard gloss tier differs from the original glosses in different ways, and they matter differently for research. Renaming `AF` to `AV` loses nothing; merging two categories a source kept apart does. To show how much of each kind there is, we compared every original gloss with its standard gloss and sorted each difference into one of the kinds below.

One change is one gloss code changed on one morpheme (or on a word that is not split into morphemes), in one gloss language. Corpora that gloss in both English and Chinese count each language separately. A code changed twice (for example by the conversion table and then by a correction) counts once per step.

Altogether, **181,991** changes in **19** corpora.

| Kind | What it means | Changes | Share |
| --- | --- | ---: | ---: |
| Standardization | The same category under the project's code: a different name, spelling or language for one category (`AF` → `AV`, 主事焦點 → `AV`, *he*/*she* → `3SG`), or a formatting change. | 161,887 | 89.0% |
| Collapsing | Two or more categories the source keeps apart become one standard code, so a distinction the source made is no longer visible in the standard tier (it is still in the original tier). | 10,219 | 5.6% |
| Splitting | One source label becomes different standard codes depending on the word it is on. | 2,264 | 1.2% |
| Elaboration | A code is added that the source did not write, for example the voice a morpheme also marks (see [Expanded double-duty glosses](double-duty-glosses.md)). | 4,560 | 2.5% |
| Reanalysis | The category itself is re-identified, on an explicit ruling (for example Kavalan 處所焦點 → `PV`). | 1,335 | 0.7% |
| Typo correction | The source gloss was a slip and the standard tier corrects it (how slips are recognized is listed below). | 1,633 | 0.9% |
| Not classified | A change none of the tests could sort. | 93 | 0.1% |

### Most frequent changes of each kind

The five most frequent source label → standard code changes of each kind (counted per language and gloss language). For elaboration, where the added code has no source label, the whole source and standard glosses are shown.

**Standardization**

| Language | Gloss language | Source | Standard | Changes |
| --- | --- | --- | --- | ---: |
| Kanakanavu | Chinese | 主格 | NOM | 2,518 |
| Seediq | English | AF | AV | 2,465 |
| Seediq | Chinese | 主焦 | AV | 2,460 |
| Kavalan | Chinese | 屬格 | GEN | 2,194 |
| Tsou | Chinese | 主焦 | AV | 2,178 |

**Collapsing**

| Language | Gloss language | Source | Standard | Changes |
| --- | --- | --- | --- | ---: |
| Rukai | Chinese | 斜格 | OBL | 1,166 |
| Sakizaya | Chinese | 完成貌 | PFV | 501 |
| Rukai | English | BN | NOM | 491 |
| Rukai | English | BG | GEN | 424 |
| Rukai | English | 1S | 1SG | 419 |

**Splitting**

| Language | Gloss language | Source | Standard | Changes |
| --- | --- | --- | --- | ---: |
| Paiwan | English | c | LNK | 527 |
| Kanakanavu | English | GEN | POSS | 503 |
| Paiwan | English | of | POSS | 382 |
| Kanakanavu | Chinese | GEN | POSS | 171 |
| Paiwan | English | more | CMPR | 144 |

**Elaboration**

| Language | Gloss language | Source gloss | Standard gloss | Changes |
| --- | --- | --- | --- | ---: |
| Paiwan | English | say | say(AV) | 540 |
| Kanakanavu | English | PFV | PFV.PV | 393 |
| Paiwan | English | leave | leave(AV) | 240 |
| Kanakanavu | Chinese | 完成 | PFV.PV | 198 |
| Paiwan | English | perf | PFV.PV | 168 |

**Reanalysis**

| Language | Gloss language | Source | Standard | Changes |
| --- | --- | --- | --- | ---: |
| Kavalan | Chinese | 處焦 | PV | 612 |
| Kavalan | English | LF | PV | 612 |
| Bunun | Chinese | 狀態 | DUR | 45 |
| Kanakanavu | English | REC | MULT | 34 |
| Kanakanavu | Chinese | 重現 | MULT | 32 |

**Typo correction**

| Language | Gloss language | Source | Standard | Changes |
| --- | --- | --- | --- | ---: |
| Bunun | English | ACC | OBL | 51 |
| Bunun | Chinese | 受格 | OBL | 50 |
| Kavalan | Chinese | M | BC | 38 |
| Kavalan | English | M | BC | 38 |
| Yami | English | UNAN | unan | 37 |

**Not classified**

| Language | Gloss language | Source | Standard | Changes |
| --- | --- | --- | --- | ---: |
| Kanakanavu | English | GEN | POSS | 48 |
| Kanakanavu | Chinese | GEN | POSS | 22 |
| Bunun | Chinese | GEN | POSS | 3 |
| Bunun | English | GEN | POSS | 3 |
| Kanakanavu | English | CLIT:3:AV | 3 | 2 |

### By corpus

| Corpus | Standardization | Collapsing | Splitting | Elaboration | Reanalysis | Typo correction | Not classified | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [100 Paiwan Texts](../the-bank-architecture/corpora/HundredPaiwanTexts.md) | 13,961 | 264 | 1,053 | 1,140 | 0 | 0 | 1 | 16,419 |
| [Akiw (2012) Sakizaya Affixes](../the-bank-architecture/corpora/sakizaya-affixes.md) | 980 | 0 | 0 | 11 | 0 | 0 | 0 | 991 |
| [Asai et al. (2026) Kanakanavu Texts](../the-bank-architecture/corpora/ilcaa-kanakanavu-texts.md) | 903 | 165 | 470 | 385 | 0 | 15 | 36 | 1,974 |
| [Blust (2003) Thao Dictionary](../the-bank-architecture/corpora/blust-thao-dictionary.md) | 69 | 0 | 0 | 5 | 0 | 86 | 0 | 160 |
| [Chang (2000) Kavalan Reference Grammar](../the-bank-architecture/corpora/kavalan-chang-reference-grammar.md) | 1,173 | 0 | 26 | 125 | 0 | 0 | 0 | 1,324 |
| [Chang (2000) Seediq Reference Grammar](../the-bank-architecture/corpora/seediq-chang-reference-grammar.md) | 874 | 0 | 4 | 39 | 0 | 0 | 0 | 917 |
| [Hsu (2019) Truku Demonstratives](../the-bank-architecture/corpora/truku-lowking-demonstratives.md) | 2,393 | 65 | 0 | 0 | 0 | 8 | 2 | 2,468 |
| [Huteson (2003) Rukai Survey](../the-bank-architecture/corpora/huteson-rukai-survey.md) | 17 | 0 | 0 | 0 | 0 | 0 | 0 | 17 |
| [Li (2014) Conjunction in Thao](../the-bank-architecture/corpora/li-conjunction-thao.md) | 65 | 0 | 0 | 0 | 0 | 0 | 0 | 65 |
| [Lin (2015) Amis and Kavalan Interrogative Verbs](../the-bank-architecture/corpora/amis-kavalan-lin-interrogative-verbs.md) | 88 | 34 | 0 | 2 | 0 | 0 | 0 | 124 |
| [NTU Corpus of Formosan Languages](../the-bank-architecture/corpora/NTUFormosanCorpus.md) | 118,110 | 9,396 | 426 | 2,331 | 1,335 | 1,355 | 43 | 132,996 |
| [Rau-Dong](../the-bank-architecture/corpora/RauDong.md) | 19,192 | 121 | 0 | 70 | 0 | 16 | 0 | 19,399 |
| [Sung (2018) Kanakanavu Grammar](../the-bank-architecture/corpora/song-kanakanavu-grammar.md) | 2,648 | 172 | 34 | 115 | 0 | 0 | 5 | 2,974 |
| [The Wakelin Texts](../the-bank-architecture/corpora/WakelinTexts.md) | 226 | 0 | 74 | 131 | 0 | 88 | 4 | 523 |
| [Truku Word Formation (Hsu Thesis)](../the-bank-architecture/corpora/nowbucyang-truku-thesis.md) | 525 | 0 | 0 | 86 | 0 | 0 | 0 | 611 |
| [Tsukida (2014) Seediq Correlative Clauses](../the-bank-architecture/corpora/naomi-tsukida-correlative-clauses-seediq.md) | 34 | 0 | 0 | 0 | 0 | 0 | 0 | 34 |
| [Wild-Lehmann (2018) Kanakanavu Texts](../the-bank-architecture/corpora/wild-lehmann-kanakanavu.md) | 203 | 2 | 177 | 112 | 0 | 10 | 2 | 506 |
| [Wu: Amis Pa-Verbs](../the-bank-architecture/corpora/wu-amis-pa-verbs.md) | 131 | 0 | 0 | 8 | 0 | 1 | 0 | 140 |
| [Yedda Palemeq Blog](../the-bank-architecture/corpora/YeddaPalemeqBlog.md) | 295 | 0 | 0 | 0 | 0 | 54 | 0 | 349 |
| **All** | **161,887** | **10,219** | **2,264** | **4,560** | **1,335** | **1,633** | **93** | **181,991** |

### How typos were recognized

A change counts as a typo correction if it meets any of these conditions (tested in this order, before any other kind):

| Condition | Changes |
| --- | ---: |
| The conversion table records the label as a misspelling of a code (`NMLLZ` → `NMLZ`, 煮格 → 主格). | 28 |
| The label is rare for this morpheme (at most 10% of its other uses, with 5 or more uses) while the new code is common (over 30%), and the gloss in the other gloss language for the same morpheme disagrees with it and already has the new code. | 530 |
| The same rarity test, with no gloss in the other language to compare, and the two labels are spelled alike (they differ only in capitals, or share all but a few letters). | 9 |
| The source left the code out where this morpheme has it at least 90% of the time elsewhere. | 37 |
| A correction recorded in the corpus's correction file, or a change ruled to be a typo. | 135 |
| The source file itself had a slip that was repaired in the original tier (only counted for corpora whose source is a digital text, where a difference cannot be a scanning error). | 894 |

### Not counted

Some glosses are deliberately given no standard gloss, so they are not in the counts: 2,517 in [Blust (2003) Thao Dictionary](../the-bank-architecture/corpora/blust-thao-dictionary.md), 106 in [Ferrell Paiwan Dictionary](../the-bank-architecture/corpora/ferrell-paiwan-dictionary.md), 974 in [Yedda Palemeq Blog](../the-bank-architecture/corpora/YeddaPalemeqBlog.md).
Changes made only to the layout of a gloss (moving it to the right morpheme, re-cutting words) are alignment fixes, not changes to the gloss, and are not counted either.

## Genitive and possessive: how many glosses changed label

{% hint style="info" %}
**A snapshot, counted on 21 December 2026**, from the FormosanBank data at commit `d3b643083`. Not updated automatically.
{% endhint %}

In many Formosan languages one form marks both the possessor of a noun and the actor of a non-actor-voice verb, and sources label it genitive in both uses. The standard tier writes `POSS` where a form is a possessor by the grammar of the language, by the source's own wording (*my*, 我的), or by the sentence's free translation, and keeps `GEN` otherwise. This section counts the glosses whose `GEN` / `POSS` label the standard tier changed after the conversion table had translated the source's label, whatever made the change. A gloss is one morpheme (or a word that is not split into morphemes) in one gloss language.

Altogether **5,904** glosses: **4,020** went from `GEN` to `POSS` and **1** from `POSS` to `GEN`; **1,151** gained `POSS` and **614** gained `GEN` where the source had a word or a bare person.

### By what made the change

| Made by | GEN → POSS | POSS → GEN | POSS added | GEN added | GEN removed | POSS removed | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| item registry: the free translation shows a possessor, not an argument of a verb | 2,987 | 0 | 2 | 0 | 0 | 0 | 2,989 |
| rules file (context or whole-gloss rule) | 906 | 0 | 1,136 | 593 | 0 | 0 | 2,635 |
| item registry: Sakizaya *nu* + *maku* / *misu* / *mita* | 115 | 0 | 0 | 0 | 5 | 110 | 230 |
| per-gloss fix table (`gloss_fixes.tsv`) | 3 | 0 | 5 | 11 | 3 | 0 | 22 |
| item registry: a slip in one gloss | 0 | 1 | 0 | 10 | 0 | 0 | 11 |
| item registry: a possessor-only form a rule cannot reach | 9 | 0 | 0 | 0 | 0 | 0 | 9 |
| item registry: a fused kin word | 0 | 0 | 8 | 0 | 0 | 0 | 8 |
| **All** | **4,020** | **1** | **1,151** | **614** | **8** | **110** | **5,904** |

### By language

| Language | GEN → POSS | POSS → GEN | POSS added | GEN added | GEN removed | POSS removed | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Kanakanavu | 1,085 | 0 | 205 | 35 | 0 | 0 | 1,325 |
| Paiwan | 2 | 0 | 760 | 449 | 0 | 0 | 1,211 |
| Kavalan | 702 | 0 | 59 | 65 | 0 | 0 | 826 |
| Seediq | 639 | 0 | 34 | 5 | 0 | 0 | 678 |
| Yami | 353 | 1 | 79 | 10 | 0 | 0 | 443 |
| Rukai | 402 | 0 | 4 | 1 | 2 | 0 | 409 |
| Sakizaya | 232 | 0 | 2 | 1 | 5 | 110 | 350 |
| Amis | 170 | 0 | 1 | 0 | 0 | 0 | 171 |
| Tsou | 152 | 0 | 0 | 2 | 1 | 0 | 155 |
| Atayal | 132 | 0 | 0 | 0 | 0 | 0 | 132 |
| Truku | 64 | 0 | 1 | 45 | 0 | 0 | 110 |
| Saisiyat | 64 | 0 | 4 | 0 | 0 | 0 | 68 |
| Bunun | 23 | 0 | 1 | 1 | 0 | 0 | 25 |
| Thao | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| **All** | **4,020** | **1** | **1,151** | **614** | **8** | **110** | **5,904** |

### By corpus

| Corpus | GEN → POSS | POSS → GEN | POSS added | GEN added | GEN removed | POSS removed | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [NTU Corpus of Formosan Languages](../the-bank-architecture/corpora/NTUFormosanCorpus.md) | 2,927 | 0 | 160 | 11 | 3 | 110 | 3,211 |
| [100 Paiwan Texts](../the-bank-architecture/corpora/HundredPaiwanTexts.md) | 2 | 0 | 760 | 449 | 0 | 0 | 1,211 |
| [Asai et al. (2026) Kanakanavu Texts](../the-bank-architecture/corpora/ilcaa-kanakanavu-texts.md) | 537 | 0 | 0 | 0 | 0 | 0 | 537 |
| [Rau-Dong](../the-bank-architecture/corpora/RauDong.md) | 353 | 1 | 1 | 10 | 0 | 0 | 365 |
| [Chang (2000) Kavalan Reference Grammar](../the-bank-architecture/corpora/kavalan-chang-reference-grammar.md) | 7 | 0 | 59 | 64 | 0 | 0 | 130 |
| [Sung (2018) Kanakanavu Grammar](../the-bank-architecture/corpora/song-kanakanavu-grammar.md) | 64 | 0 | 61 | 0 | 0 | 0 | 125 |
| [The Wakelin Texts](../the-bank-architecture/corpora/WakelinTexts.md) | 0 | 0 | 78 | 0 | 0 | 0 | 78 |
| [Truku Word Formation (Hsu Thesis)](../the-bank-architecture/corpora/nowbucyang-truku-thesis.md) | 12 | 0 | 1 | 44 | 0 | 0 | 57 |
| [Hsu (2019) Truku Demonstratives](../the-bank-architecture/corpora/truku-lowking-demonstratives.md) | 52 | 0 | 0 | 1 | 0 | 0 | 53 |
| [Akiw (2012) Sakizaya Affixes](../the-bank-architecture/corpora/sakizaya-affixes.md) | 48 | 0 | 0 | 0 | 5 | 0 | 53 |
| [Wild-Lehmann (2018) Kanakanavu Texts](../the-bank-architecture/corpora/wild-lehmann-kanakanavu.md) | 0 | 0 | 0 | 35 | 0 | 0 | 35 |
| [Chang (2000) Seediq Reference Grammar](../the-bank-architecture/corpora/seediq-chang-reference-grammar.md) | 0 | 0 | 30 | 0 | 0 | 0 | 30 |
| [Lin (2015) Amis and Kavalan Interrogative Verbs](../the-bank-architecture/corpora/amis-kavalan-lin-interrogative-verbs.md) | 11 | 0 | 0 | 0 | 0 | 0 | 11 |
| [Tsukida (2014) Seediq Correlative Clauses](../the-bank-architecture/corpora/naomi-tsukida-correlative-clauses-seediq.md) | 5 | 0 | 0 | 0 | 0 | 0 | 5 |
| [Huteson (2003) Rukai Survey](../the-bank-architecture/corpora/huteson-rukai-survey.md) | 2 | 0 | 0 | 0 | 0 | 0 | 2 |
| [Li (2014) Conjunction in Thao](../the-bank-architecture/corpora/li-conjunction-thao.md) | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| **All** | **4,020** | **1** | **1,151** | **614** | **8** | **110** | **5,904** |

### Corpora with their own table

These glosses are prose in the source and get a standard gloss only for genitive and possessive words, from a table kept with the corpus, so there is no earlier label to compare with.

| Corpus | Language | `POSS` written | `GEN` written |
| --- | --- | ---: | ---: |
| [Blust (2003) Thao Dictionary](../the-bank-architecture/corpora/blust-thao-dictionary.md) | Thao | 15 | 0 |
| [Yedda Palemeq Blog](../the-bank-architecture/corpora/YeddaPalemeqBlog.md) | Paiwan | 19 | 294 |

The free-translation rows were judged sentence by sentence by a reader: is the genitive-marked word the possessor that the free translation names, and is it not an argument of a verb in that translation. Only verdicts the reader marked as confident were applied. The original tier keeps every source label.

## Related

- [Orthography standardization](orthography.md)
- [apply_gloss_standard.py](../the-bank-architecture/developers/qc-pipeline/apply-gloss-standard.md)
- [validate_glosses.py](../the-bank-architecture/developers/qc-pipeline/validate-glosses.md)
- [FormosanBank XML Format](../the-bank-architecture/formosanbank-xml-format.md)
