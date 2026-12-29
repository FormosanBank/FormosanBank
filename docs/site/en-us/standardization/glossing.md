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

## Where the standard tier reanalyses the source

{% hint style="info" %}
Counts in this section are from the same snapshot as the next one: counted on 22 December 2026, FormosanBank commit `55f6bd93a`. Not updated automatically.
{% endhint %}

Most of what standardization does is respell a label (`AF` → `AV`). In a few places the standard tier instead says something different from the source about what a morpheme *is*. Those are reanalyses. The source's own label is always still there, in the original gloss tier; each reanalysis below rests on the reference grammars of that language and on an explicit ruling recorded in the conversion table named.

| What the source writes | What the standard tier writes | Why | Glosses | Where the rule is |
| --- | --- | --- | ---: | --- |
| **Kavalan** `LF` / 處焦 / 處所焦點 (locative focus) on the suffix *-an*, the label the NTU corpus uses for the Kavalan undergoer voice | `PV` | Most other sources call this voice patient voice (Chang's Kavalan grammar: `PF`), and `PV` is used for the sake of standardization. Kavalan has two voices. The old locative form *-an* now marks patient voice: 謝富惠 (2018: 68) “在功能上只剩下主事焦點和受事焦點，在形式上則是用處所焦點的 -an 形來當作受事焦點的詞綴”; Hsieh (2024: 21); 張永利 (2000: 108–109). | 1,224 | `NTUFormosanCorpus.tsv`, `Kavalan-Chang-Reference-Grammar.tsv` (language override) |
| **Kavalan** *ni-…-an* and ⟨n⟩…*-an*, which NTU glosses `PFV-…-NMZ` | `PFV.REL-…-PV.REL` | A relative-clause structure with a genitive doer, long analysed as nominalization. 謝富惠 (2018: 141) gives *ni-…(-an)* and *sa-…(-an)* together as the second way of forming a relative clause (“另一種關係子句的形式則是用 ni-...(-an) 或是 sa-...(-an)（合稱 -an 結構）”, the other form of relative clause uses ni-…(-an) or sa-…(-an), together called the -an structure). Her footnote 11 (p. 21), attached to the *sa-…-an* word *sa-tabu-an* ‘wrapping cloth’, says of that structure: “這個 -an 結構，在以往的研究中，往往被視為名物化結構，不過其實際功能比較接近關係子句結構” (usually treated in earlier research as nominalization, but its actual function is closer to a relative clause). Both halves are marked as one relative-clause pattern, and the suffix as patient voice (張永利 2000 glosses it `PF`). As a relative clause it keeps its voice and stays in the voice analyses. | 81 words | `NTUFormosanCorpus.rules.tsv` for the suffix; per-word rows in `Glossing/ItemRegistry/NTUFormosanCorpus.tsv` for the prefix |
| **Atayal** *-an* in a word with *in-* / ⟨in⟩, which NTU glosses `LF` | `LV.NMLZ` (the perfective stays plain `PFV`) | Huang (2024: 8): “three circumfixes (i.e., in-…-an, kin-…-an, and ⟨(in)⟩…-an), all of which are nominalizers”. Most of these words follow a case marker and are translated as nouns. | 38 words | `NTUFormosanCorpus.rules.tsv` |
| **Kanakanavu** perfective *ni-* / ⟨in⟩ on a word with a nominative pronoun, or on *ivatu* 'come' | plain `PFV`, with `(AV)` on the stem | Both grammars treat these as actor-voice clauses with no actor-voice affix: Zeitoun (2024: 21) *ni-ivatu=kasu* `pfv-come[av]=2sg.nom`; 宋麗梅 (2018: 68) lists zero among the actor-voice affixes, and nominative pronouns mark the actor of an actor-voice clause (p. 59). The bare-perfective rule had made them `PFV.PV`. | 99 words | per-word rows in `Glossing/ItemRegistry/` |
| **Bunun** 狀態 (elsewhere → `STAT`) | `DUR` | The Bunun grammar (黃慧娟、施朝凱 2018, 持續貌) describes *al-* as a durative aspect, like Mandarin 著. | 45 | `NTUFormosanCorpus.tsv` |
| **Kanakanavu** `REC` / 重現 / 再現 (elsewhere `REC` → `RECP`) | `MULT` | In Kanakanavu the label sits on the numeral multiplicative, the tens circumfix *ma-…-n* (宋麗梅 2018, 表3.12), not on a reciprocal. | 66 | `NTUFormosanCorpus.tsv` |
| **Genitive used for a possessor** | `POSS` | One form often marks both the possessor of a noun and the actor of a non-actor-voice verb. The standard tier writes `POSS` where the form is a possessor by the grammar of the language, by the source's own wording (*my*, 我的), or by the sentence's free translation. | 4,034 `GEN` → `POSS` (5,922 label changes in all) | conversion rules and `Glossing/ItemRegistry/`; counted in [its own section](#genitive-and-possessive-how-many-glosses-changed-label) below |
| **Perfective** on a verb with no voice affix (`PFV`, 完成貌) | `PFV.PV` | In these languages the bare perfective also carries patient voice, e.g. 宋麗梅 (2018: 78) for Kanakanavu: “ni-/&lt;in&gt; 往往同時兼具受事焦點及完成貌之功能”. Not applied when another piece of the word has a voice. | Kanakanavu 707, Paiwan 168, Kavalan 100, Seediq 83, Atayal 38 | each corpus's `.rules.tsv`; reasoning on [Expanded double-duty glosses](double-duty-glosses.md) |
| **Causative** on a verb with no voice affix (`CAUS`, 使役) | `CAUS.AV` | A bare causative verb is actor voice. From 22 December 2026 a Kanakanavu causative with the relative suffix *-a* keeps plain `CAUS`. | Kanakanavu 288, Sakizaya 175, Amis 168, Saisiyat 78, Atayal 8 | each corpus's `.rules.tsv`; [Expanded double-duty glosses](double-duty-glosses.md) |
| **A verb the source glossed with no voice** | the voice the same word form carries elsewhere, e.g. `go` → `go(AV)` | Added only when the stem is voice-glossed at least three times and at least twice as often as not. | 1,356 | `CONTEXT-ADD` lines of each `.rules.tsv` |

Relabelings of 22 December 2026 that touch the same words, though they are not reanalyses: the Kanakanavu suffix *-a* is `REL` in every corpus (Song's 關係詞 and 41 ILCAA words glossed `NMLZ` now match NTU's `REL`), and 關係詞 is `REL` in Chang's Kavalan grammar. Words glossed `NMLZ` are left out of the non-AV detector and of the voice analyses; words glossed `REL` are kept (relative clauses keep their voice).

How these are counted below: the Kavalan locative-focus, Bunun and Kanakanavu rows are the “Reanalysis” kind; the Kavalan *ni-…-an* and Atayal rows are counted wherever the classifier puts each changed label, since it has no ruling for them yet; genitive → possessive is counted under “Standardization” and separately in its own section; the perfective, causative and added-voice rows are counted under “Elaboration”.

## How much standardization changed the glosses

{% hint style="info" %}
**A snapshot, counted on 29 December 2026.** These numbers were counted once, from the FormosanBank data at commit `41c9f3053`. They are not updated automatically: later changes to the corpora or to the conversion tables are not reflected here until the count is run again.
{% endhint %}

The standard gloss tier differs from the original glosses in different ways, and they matter differently for research. Renaming `AF` to `AV` loses nothing; merging two categories a source kept apart does. To show how much of each kind there is, we compared every original gloss with its standard gloss and sorted each difference into one of the kinds below.

One change is one gloss code changed on one morpheme (or on a word that is not split into morphemes), in one gloss language. Corpora that gloss in both English and Chinese count each language separately. A code changed twice (for example by the conversion table and then by a correction) counts once per step.

Altogether, **184,160** changes in **19** corpora.

| Kind | What it means | Changes | Share |
| --- | --- | ---: | ---: |
| Standardization | The same category under the project's code: a different name, spelling or language for one category (`AF` → `AV`, 主事焦點 → `AV`, *he*/*she* → `3SG`), or a formatting change. | 162,628 | 88.3% |
| Collapsing | Two or more categories the source keeps apart become one standard code, so a distinction the source made is no longer visible in the standard tier (it is still in the original tier). | 10,236 | 5.6% |
| Splitting | One source label becomes different standard codes depending on the word it is on. | 2,435 | 1.3% |
| Elaboration | A code is added that the source did not write, for example the voice a morpheme also marks (see [Expanded double-duty glosses](double-duty-glosses.md)). | 4,765 | 2.6% |
| Reanalysis | The category itself is re-identified, on an explicit ruling (for example Kavalan 處所焦點 → `PV`). | 1,336 | 0.7% |
| Typo correction | The source gloss was a slip and the standard tier corrects it (how slips are recognized is listed below). | 2,624 | 1.4% |
| Not classified | A change none of the tests could sort. | 136 | 0.1% |

### Most frequent changes of each kind

The five most frequent source label → standard code changes of each kind (counted per language and gloss language). For elaboration, where the added code has no source label, the whole source and standard glosses are shown.

**Standardization**

| Language | Gloss language | Source | Standard | Changes |
| --- | --- | --- | --- | ---: |
| Kanakanavu | Chinese | 主格 | NOM | 2,519 |
| Seediq | English | AF | AV | 2,462 |
| Seediq | Chinese | 主焦 | AV | 2,460 |
| Kavalan | Chinese | 屬格 | GEN | 2,194 |
| Tsou | Chinese | 主焦 | AV | 2,178 |

**Collapsing**

| Language | Gloss language | Source | Standard | Changes |
| --- | --- | --- | --- | ---: |
| Rukai | Chinese | 斜格 | OBL | 1,166 |
| Sakizaya | Chinese | 完成貌 | PFV | 501 |
| Rukai | English | BN | NOM | 490 |
| Rukai | English | BG | GEN | 424 |
| Rukai | Chinese | 附著屬格 | GEN | 418 |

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
| Kanakanavu | English | PFV | PFV.PV | 317 |
| Paiwan | English | leave | leave(AV) | 240 |
| Paiwan | English | perf | PFV.PV | 168 |
| Kanakanavu | Chinese | 完成 | PFV.PV | 145 |

**Reanalysis**

| Language | Gloss language | Source | Standard | Changes |
| --- | --- | --- | --- | ---: |
| Kavalan | Chinese | 處焦 | PV | 612 |
| Kavalan | English | LF | PV | 612 |
| Bunun | Chinese | 狀態 | DUR | 46 |
| Kanakanavu | English | REC | MULT | 34 |
| Kanakanavu | Chinese | 重現 | MULT | 32 |

**Typo correction**

| Language | Gloss language | Source | Standard | Changes |
| --- | --- | --- | --- | ---: |
| Saisiyat | Chinese | <主焦>看 | 看 | 68 |
| Bunun | English | ACC | OBL | 51 |
| Bunun | Chinese | 受格 | OBL | 50 |
| Saisiyat | Chinese | <主焦>叫 | 叫 | 44 |
| Kavalan | Chinese | M | BC | 38 |

**Not classified**

| Language | Gloss language | Source | Standard | Changes |
| --- | --- | --- | --- | ---: |
| Kanakanavu | English | GEN | POSS | 48 |
| Kanakanavu | English | NMLZ | REL | 41 |
| Kanakanavu | Chinese | GEN | POSS | 22 |
| Bunun | Chinese | GEN | POSS | 3 |
| Bunun | English | GEN | POSS | 3 |

### By corpus

| Corpus | Standardization | Collapsing | Splitting | Elaboration | Reanalysis | Typo correction | Not classified | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [100 Paiwan Texts](../the-bank-architecture/corpora/HundredPaiwanTexts.md) | 13,960 | 264 | 1,053 | 1,140 | 0 | 0 | 1 | 16,418 |
| [Akiw (2012) Sakizaya Affixes](../the-bank-architecture/corpora/sakizaya-affixes.md) | 994 | 0 | 0 | 10 | 0 | 0 | 0 | 1,004 |
| [Asai et al. (2026) Kanakanavu Texts](../the-bank-architecture/corpora/ilcaa-kanakanavu-texts.md) | 929 | 165 | 470 | 363 | 0 | 16 | 77 | 2,020 |
| [Blust (2003) Thao Dictionary](../the-bank-architecture/corpora/blust-thao-dictionary.md) | 69 | 0 | 0 | 5 | 0 | 86 | 0 | 160 |
| [Chang (2000) Kavalan Reference Grammar](../the-bank-architecture/corpora/kavalan-chang-reference-grammar.md) | 1,210 | 0 | 26 | 125 | 0 | 2 | 0 | 1,363 |
| [Chang (2000) Seediq Reference Grammar](../the-bank-architecture/corpora/seediq-chang-reference-grammar.md) | 874 | 0 | 4 | 39 | 0 | 0 | 0 | 917 |
| [Hsu (2019) Truku Demonstratives](../the-bank-architecture/corpora/truku-lowking-demonstratives.md) | 2,401 | 65 | 0 | 0 | 0 | 74 | 2 | 2,542 |
| [Huteson (2003) Rukai Survey](../the-bank-architecture/corpora/huteson-rukai-survey.md) | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 16 |
| [Li (2014) Conjunction in Thao](../the-bank-architecture/corpora/li-conjunction-thao.md) | 65 | 0 | 0 | 0 | 0 | 0 | 0 | 65 |
| [Lin (2015) Amis and Kavalan Interrogative Verbs](../the-bank-architecture/corpora/amis-kavalan-lin-interrogative-verbs.md) | 92 | 34 | 0 | 1 | 0 | 0 | 0 | 127 |
| [NTU Corpus of Formosan Languages](../the-bank-architecture/corpora/NTUFormosanCorpus.md) | 118,617 | 9,413 | 597 | 2,577 | 1,336 | 2,017 | 45 | 134,602 |
| [Rau-Dong](../the-bank-architecture/corpora/RauDong.md) | 19,216 | 121 | 0 | 66 | 0 | 149 | 0 | 19,552 |
| [Sung (2018) Kanakanavu Grammar](../the-bank-architecture/corpora/song-kanakanavu-grammar.md) | 2,747 | 172 | 34 | 101 | 0 | 17 | 5 | 3,076 |
| [The Wakelin Texts](../the-bank-architecture/corpora/WakelinTexts.md) | 226 | 0 | 74 | 131 | 0 | 88 | 4 | 523 |
| [Truku Word Formation (Hsu Thesis)](../the-bank-architecture/corpora/nowbucyang-truku-thesis.md) | 541 | 0 | 0 | 87 | 0 | 99 | 0 | 727 |
| [Tsukida (2014) Seediq Correlative Clauses](../the-bank-architecture/corpora/naomi-tsukida-correlative-clauses-seediq.md) | 34 | 0 | 0 | 0 | 0 | 11 | 0 | 45 |
| [Wild-Lehmann (2018) Kanakanavu Texts](../the-bank-architecture/corpora/wild-lehmann-kanakanavu.md) | 203 | 2 | 177 | 112 | 0 | 10 | 2 | 506 |
| [Wu: Amis Pa-Verbs](../the-bank-architecture/corpora/wu-amis-pa-verbs.md) | 131 | 0 | 0 | 8 | 0 | 1 | 0 | 140 |
| [Yedda Palemeq Blog](../the-bank-architecture/corpora/YeddaPalemeqBlog.md) | 303 | 0 | 0 | 0 | 0 | 54 | 0 | 357 |
| **All** | **162,628** | **10,236** | **2,435** | **4,765** | **1,336** | **2,624** | **136** | **184,160** |

### How typos were recognized

A change counts as a typo correction if it meets any of these conditions (tested in this order, before any other kind):

| Condition | Changes |
| --- | ---: |
| The conversion table records the label as a misspelling of a code (`NMLLZ` → `NMLZ`, 煮格 → 主格). | 28 |
| The label is rare for this morpheme (at most 10% of its other uses, with 5 or more uses) while the new code is common (over 30%), and the gloss in the other gloss language for the same morpheme disagrees with it and already has the new code. | 556 |
| The same rarity test, with no gloss in the other language to compare, and the two labels are spelled alike (they differ only in capitals, or share all but a few letters). | 9 |
| The source left the code out where this morpheme has it at least 90% of the time elsewhere. | 36 |
| A correction recorded in the corpus's correction file, or a change ruled to be a typo. | 131 |
| The source file itself had a slip that was repaired in the original tier (only counted for corpora whose source is a digital text, where a difference cannot be a scanning error). This includes a `-` or `=` corrected to the sign the language's reference grammar writes for that piece, in a gloss or in the word above it, counted once per gloss (in any corpus). | 1,864 |

### Not counted

Some glosses are deliberately given no standard gloss, so they are not in the counts: 2,517 in [Blust (2003) Thao Dictionary](../the-bank-architecture/corpora/blust-thao-dictionary.md), 106 in [Ferrell Paiwan Dictionary](../the-bank-architecture/corpora/ferrell-paiwan-dictionary.md), 974 in [Yedda Palemeq Blog](../the-bank-architecture/corpora/YeddaPalemeqBlog.md).
Changes made only to the layout of a gloss (moving it to the right morpheme, re-cutting words) are alignment fixes, not changes to the gloss, and are not counted either.

## Genitive and possessive: how many glosses changed label

{% hint style="info" %}
**A snapshot, counted on 29 December 2026**, from the FormosanBank data at commit `41c9f3053`. Not updated automatically.
{% endhint %}

In many Formosan languages one form marks both the possessor of a noun and the actor of a non-actor-voice verb, and sources label it genitive in both uses. The standard tier writes `POSS` where a form is a possessor by the grammar of the language, by the source's own wording (*my*, 我的), or by the sentence's free translation, and keeps `GEN` otherwise. This section counts the glosses whose `GEN` / `POSS` label the standard tier changed after the conversion table had translated the source's label, whatever made the change. A gloss is one morpheme (or a word that is not split into morphemes) in one gloss language.

Altogether **5,900** glosses: **4,013** went from `GEN` to `POSS` and **1** from `POSS` to `GEN`; **1,152** gained `POSS` and **616** gained `GEN` where the source had a word or a bare person.

| GEN → POSS | POSS → GEN | POSS added | GEN added | GEN removed | POSS removed | Total |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4,013 | 1 | 1,152 | 616 | 8 | 110 | 5,900 |

Not in these counts: [Blust (2003) Thao Dictionary](../the-bank-architecture/corpora/blust-thao-dictionary.md) (Thao), whose source glosses are prose and whose own table wrote `POSS` on 15 glosses and `GEN` on 0; [Yedda Palemeq Blog](../the-bank-architecture/corpora/YeddaPalemeqBlog.md) (Paiwan), whose source glosses are prose and whose own table wrote `POSS` on 151 glosses and `GEN` on 162.

The free-translation rows were judged sentence by sentence by a reader: is the genitive-marked word the possessor that the free translation names, and is it not an argument of a verb in that translation. Only verdicts the reader marked as confident were applied. The original tier keeps every source label.

## Related

- [Orthography standardization](orthography.md)
- [apply_gloss_standard.py](../the-bank-architecture/developers/qc-pipeline/apply-gloss-standard.md)
- [validate_glosses.py](../the-bank-architecture/developers/qc-pipeline/validate-glosses.md)
- [FormosanBank XML Format](../the-bank-architecture/formosanbank-xml-format.md)
