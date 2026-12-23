---
icon: arrows-split-up-and-left
---

# Expanded double-duty glosses

**Last updated: 2026-12-22.** This page is written by hand, **not** kept up to date
automatically; the counts below were measured between 2026-11-30 and that date and
may be stale. (The
site build does verify that every expansion rule in the conversion tables has an
entry on this page, so a missing *family* fails the build — but nothing re-checks
the *numbers*.) The conversion rules themselves (in
[`Glossing/ConversionTables/`](https://github.com/FormosanBank/FormosanBank/tree/main/Glossing/ConversionTables),
`*.rules.tsv`) are the source of truth and record the basis for each decision.

Some morphemes do **double duty**: besides their primary category (perfective aspect,
causative, stative), they also mark **voice**, even though the original source glossed
only the primary category. Where the reference grammars and the corpus evidence
establish this, FormosanBank's standard gloss tier *expands* the gloss — e.g. a
Kanakanavu morpheme the source glossed `PFV` becomes `PFV.PV`, a Saisiyat causative
glossed `CAUS` becomes `CAUS.AV` — so that voice-based searches and counts find these
words. Original glosses are never altered; only the standard tier is expanded.

## The bare-only rule

Every expansion below applies **only to words where no other morpheme supplies the
voice**: when another affix provides the voice, the double-duty morpheme does not.
So Kanakanavu *apa-kʉnʉ* "CAUS + eat" (no voice elsewhere in the word) becomes
`CAUS.AV + eat`, but *pa-kan-**en*** keeps plain `CAUS` because the *-en* already
carries `PV`. The conversion engine enforces this mechanically: these rules carry the
`+novoice` condition, which passes only when the word bears no voice code in any of
its original glosses (voice fused into a lexical gloss, like "eat(AV)", counts).

When two double-duty morphemes are both bare on one word, only one of them supplies
the voice: the one whose expansion is listed first in the corpus's rules file. The
one case in the bank today is a perfective plus a causative in Kanakanavu; see
[the causatives section](#bare-causatives-causav) below.

## The expansions

Counts are **words affected** (each word carries at most one expanded morpheme),
verified against the XML when each conversion ran, or (†) measured from the published
XML on the date above.

### Perfectives → `PFV.PV`

In these languages, the bare perfective infix/prefix (the ⟨in⟩ family) is patient
voice with the voice suffix covert, per the reference grammars — so a word whose only
voice-relevant morphology is the perfective is a patient-voice verb.

| Language | Morphemes | Source glosses | Corpora | Words |
| --- | --- | --- | --- | --- |
| Kanakanavu | *ni-*, ⟨in⟩ | PFV, Prf, 完成(貌) | NTUFormosanCorpus (267), ILCAA-Kanakanavu-Texts (192), Song-Kanakanavu-Grammar (77) | **536** |
| Paiwan | *in-*, ⟨in⟩ | perf | HundredPaiwanStories | **168**† |
| Kavalan | *ni-*, ⟨n⟩, ⟨en⟩ | PFV, PFT, 完成 | NTUFormosanCorpus (49), Kavalan-Chang-Reference-Grammar (1), Amis-Kavalan-Lin-Interrogative-Verbs (1) | **51** |
| Seediq | ⟨n⟩ | PFV, PERF, 完成(貌) | NTUFormosanCorpus (49), Seediq-Chang-Reference-Grammar (9) | **58** |
| Atayal | ⟨in⟩ | PFV, 完成 | NTUFormosanCorpus | **19** |

Scope notes: in Paiwan, ⟨in⟩ inside the *sini-* complex or inside an *in-…-an*
nominalization stays plain `PFV`. In Kavalan, the completive clitic *=ti* shares the
source gloss and is **excluded** — it stays plain `PFV`. From 2026-12-22 the perfective
is expanded only when no other piece of the word has a voice, the nominalizer *-an*
included: the 75 Kavalan *ni-…-an* words and one Atayal ⟨in⟩…*-an* word that used to be
counted here are now in the next section. Also from 2026-12-22, a Kanakanavu
perfective word that carries a nominative pronoun, or is the verb *ivatu* 'come', is an actor-voice clause by both
grammars (宋麗梅 2018: 59, 68; Zeitoun 2024: 19, 21) and is written plain `PFV` with `(AV)` on the stem (99 words, per
word in `Glossing/ItemRegistry/`): *ni-ivatu* is `PFV-come(AV)`.

### Relative and nominalizing circumfixes → `PFV.REL` … `PV.REL`, `LV.NMLZ`, `PV.NMLZ`, `LOC.NMLZ`, `#SA.NMLZ`

Where a perfective or other prefix and the suffix *-an* together form a nominalization
or relative-clause structure, both halves are marked (maintainer, 2026-12-22). The voice
written on the suffix is the one the grammar or the source gives that suffix. `REL` marks
a relative clause, which keeps its voice and stays in the voice analyses; `NMLZ` marks a
nominalization, which is left out of them.

| Language | Shape | Source glosses → standard | Corpora | Words |
| --- | --- | --- | --- | --- |
| Kavalan | *ni-…-an*, ⟨n⟩…*-an*, ⟨en⟩…*-an* | PFV-…-NMZ (75), NI-…-LF / NI-…-AN (6) → `PFV.REL-…-PV.REL` | NTUFormosanCorpus | **81** |
| Kavalan | *sa-duki-an*, *sa-luki-an* | SA-…-AN → `#SA.NMLZ-…-#SA.NMLZ` | NTUFormosanCorpus | **2** |
| Atayal | *in-…-an*, ⟨in⟩…*-an* | PFV-…-LF → `PFV-…-LV.NMLZ` (36); -…-PF → `PV.NMLZ` (1); -…-LOC → `LOC.NMLZ` (1) | NTUFormosanCorpus | **38** |

Kavalan: 謝富惠 (2018: 141) gives *ni-…(-an)* and *sa-…(-an)* together as the second way of
forming a relative clause and calls them the “-an 結構”. Her footnote 11 (p. 21), on the
*sa-…-an* word *sa-tabu-an* ‘wrapping cloth’, says that structure was long treated as
nominalization, “不過其實際功能比較接近關係子句結構” (but its actual function is closer to a
relative clause); the perfective half is written `PFV.REL` word by word in
`Glossing/ItemRegistry/NTUFormosanCorpus.tsv`. Atayal: Huang
(2024: 8) lists in-…-an, kin-…-an and ⟨(in)⟩…-an as nominalizing circumfixes; the
perfective keeps its source gloss. Words with `NMLZ` are left out of the non-AV detector.

### Bare causatives → `CAUS.AV`

A causative prefix with no other voice marking heads an actor-voice verb.
Voice-marked causatives — *pa-…-en*, *pa-…-an*, *Si-pa-* — keep plain `CAUS`, per the
bare-only rule above.

{% hint style="danger" %}
**A causative next to a bare perfective stays plain `CAUS`.** When a Kanakanavu word
has both a bare perfective (*ni-*, ⟨in⟩) and a bare causative, the perfective supplies
the voice and the causative does not: *ni-pa-pa-cʉvʉrʉ* "PFV + RED + CAUS + grow" is
`PFV.PV + RED + CAUS + grow`, not `… + CAUS.AV + …`. This follows the reference
grammar, which glosses *ni-pa-ara-kuracʉ* "made (her mother) angry" as
完成貌.受事焦點-使動-變-生氣: perfective-and-patient-voice, then a plain causative.
29 words have this shape (NTUFormosanCorpus 19, ILCAA-Kanakanavu-Texts 7,
Song-Kanakanavu-Grammar 3). They count under `PFV.PV` above, not in the
causative table below.
{% endhint %}

| Language | Morphemes | Source glosses | Corpora | Words |
| --- | --- | --- | --- | --- |
| Kanakanavu | *pa-/po-/pu-* and the *ap-* family | CAU(S), 使役, 使動, 使 | NTUFormosanCorpus (109), ILCAA-Kanakanavu-Texts (61), Song-Kanakanavu-Grammar (22), Wild-Lehmann-Kanakanavu (9) | **201** |
| Sakizaya | *pa-*, *pi-* | CAUS, 使役, 使動 | NTUFormosanCorpus (103), Sakizaya-Affixes (11) | **114** |
| Amis | *pa-* | CAU(S), 使役 | NTUFormosanCorpus (82), Amis-Pa-Verbs (8) | **90** |
| Saisiyat | *pa-*, *pak-* | CAUS, 使役 | NTUFormosanCorpus | **39** |
| Atayal | *p(a)-* | CAUS, 使役, 致使 | NTUFormosanCorpus | **4** |

Two deliberate exclusions: the six Sakizaya causatives in *-en* stay plain `CAUS`
(the form is ambiguous between a patient-voice imperative and a causative suffix), as
does the one Atayal *si-* causative token. From 2026-12-22 a Kanakanavu causative in a
word with the relative suffix *-a* (8 words) and a Sakizaya causative in a word with
*-ay* `NMLZ` (11 words) also stay plain `CAUS`.

### Statives → `STAT.AV` / `STAT.PV`

| Language | Rule | Corpus | Words |
| --- | --- | --- | --- |
| Kanakanavu | *ma-* glossed STA → `STAT.AV` | ILCAA-Kanakanavu-Texts | **108** |
| Yami | *ma-* statives glossed SV/靜態, split by verb: perception/experiencer verbs whose agent appears as a genitive clitic (*cita*, *sita*, *hap* roots) → `STAT.PV`; plain statives (*teneng*, *rahet*, *viay*, …) → `STAT.AV` | RauDong | **17** PV + **16** AV |

The Yami split follows the genitive-agent pattern: the `STAT.PV` verbs take a
genitive clitic adjacent to the verb (the patient-voice pattern), the `STAT.AV`
verbs do not.

### Future → `FUT.AV`

| Language | Rule | Corpus | Words |
| --- | --- | --- | --- |
| Thao | *ma-* glossed bare `F` (future) → `FUT.AV`, plus the lexicalized futures *malhinuna*, *mataqaz*. Applies only to this corpus's glossing. | Blust-Thao-Dictionary | **118**† |

### Change of state → `COS.AV`

| Language | Rule | Corpus | Words |
| --- | --- | --- | --- |
| Bunun | *min* glossed 變成 / become / 變 → `COS.AV`; the 郡群 (Isbukun) grammar writes it *m-in-*, glossed 主事焦點-變 | NTUFormosanCorpus | **92** |

**An exception to the bare-only rule**: this rule also applies when another morpheme
in the word carries voice (2 of the 92 words, e.g. *m-al-min-ataz*, where *m* is
glossed AF), by the maintainer's choice of 2026-12-14.

### Case on pronouns (HPS) → `1SG.GEN`, `INCL.GEN`, `EXCL.GEN`, `1SG.NOM`, `INCL.NOM`

These add **case**, not voice, to Paiwan pronouns that the source glosses by person
alone. The rule writes the case after the person-number (`INCL.GEN` on the
clusivity atom of *we(inc)* gives `1PL.INCL.GEN`). Only Central and Northern texts,
where a grammar of that dialect supports the label; which pronouns were left
unlabelled, and why, is in the corpus README.

| Language | Rule | Corpus | Words |
| --- | --- | --- | --- |
| Paiwan | *ku* glossed I → `1SG.GEN`, in every text and position (since 2026-12-20) | HundredPaiwanStories | **108** |
| Paiwan | *tja* glossed we(inc), same position → `INCL.GEN` (`1PL.INCL.GEN`) | HundredPaiwanStories | **62** |
| Paiwan | *nia* glossed we(exc), same position → `EXCL.GEN` (`1PL.EXCL.GEN`) | HundredPaiwanStories | **15** |
| Paiwan | *ke* glossed I after *sa* / *sa-na* (Northern; Whitehorn's sketch) → `1SG.NOM` | HundredPaiwanStories | **5** |
| Paiwan | *tje* glossed we(inc) after *sa* / *sa-na*, not before a non-actor-voice word (Northern) → `INCL.NOM` (`1PL.INCL.NOM`) | HundredPaiwanStories | **2** |

### Case on bound pronouns (Truku) → `1SG.NOM`, `1SG.GEN`, `3SG.GEN`

Nowbucyang-Truku-Thesis glosses the bound pronouns by person alone (*=ku* and *=mu* both 我, *=na* 他). Where the
form itself decides the case in the Truku grammar's pronoun table (太魯閣語語法概論, table 5.1: *=ku* nominative only;
*=mu* and *=na* genitive only), the standard gloss adds it. *=su*, *=ta*, *=nami* and *=namu* have the same form in
both cases and stay as the source has them. Counted 2026-12-20.

| Language | Rule | Corpus | Words |
| --- | --- | --- | --- |
| Truku | 我 on a word with the bound pronoun *=ku* → `1SG.NOM` | Nowbucyang-Truku-Thesis | **41** |
| Truku | 我 on a word with the bound pronoun *=mu* → `1SG.GEN` | Nowbucyang-Truku-Thesis | **32** |
| Truku | 他 on a word with the bound pronoun *=na* → `3SG.GEN` | Nowbucyang-Truku-Thesis | **11** |
| Truku | 主格 on the bound pronoun *=mu* (glossed 我.主格 once) → `GEN`, giving `1SG.GEN` | Truku-Lowking-Demonstratives | **1** |
| Truku | 他 on the bound pronoun *=dha* (glossed 他.屬格 once) → `3PL`, giving `3PL.GEN` | Truku-Lowking-Demonstratives | **1** |

### The bound pronoun *na* (Kavalan) → `3.GEN`, `3.POSS`

Kavalan-Chang-Reference-Grammar glosses the third-person bound pronoun *na* as 他, 他的 or 她的. The Kavalan grammars give
*=na* as the genitive bound pronoun for third person, singular and plural (噶瑪蘭語語法概論, table 5.2). On a word that
carries it, 他 becomes `3.GEN`; 他的 and 她的, which the source itself writes as possessives, become `3.POSS`. Counted
2026-12-20.

| Language | Rule | Corpus | Words |
| --- | --- | --- | --- |
| Kavalan | 他 on a word with the bound pronoun *na* → `3.GEN` | Kavalan-Chang-Reference-Grammar | **18** |
| Kavalan | 他的 on a word with the bound pronoun *na* → `3.POSS` | Kavalan-Chang-Reference-Grammar | **10** |
| Kavalan | 她的 on a word with the bound pronoun *na* → `3.POSS` | Kavalan-Chang-Reference-Grammar | **6** |

### Possessive words and pronoun case → `1SG.POSS`, `3SG.POSS`, `who.POSS`, `1SG.GEN`, `2PL.NOM` …

Some sources gloss a possessor with a word of the translation language (我的, his, whose) or with a label of their
own, and some leave the case off a bound pronoun. Where the word carries the morpheme named, the standard tier writes
the person and number with `POSS` (the source says possessive) or with the case the language's grammars give that
form. Counted 2026-12-21, in morphemes.

| Language | Rule | Corpus | Morphemes |
| --- | --- | --- | --- |
| Kavalan | 我的 on *ku* / *zaku* → `1SG.POSS`; 你的 on *su* → `2SG.POSS`; 我們的 on *niq* → `1PL.EXCL.POSS` | Kavalan-Chang-Reference-Grammar | **22**, **20**, **1** |
| Kavalan | 我 on *-ku*, 你 on *-su*, 我們 on *-niq*, attached to a voice-coded word → `1SG.GEN`, `2SG.GEN`, `1PL.GEN` | Kavalan-Chang-Reference-Grammar | **24**, **12**, **2** |
| Seediq | 我的 on *mu* / *naku* → `1SG.POSS`; 他的 / 它的 on *na* → `3SG.POSS`; 他們的 / 它們的 on *daha* → `3PL.POSS`; 誰的 on *nima* → `誰.POSS` | Seediq-Chang-Reference-Grammar | **21**, **3**, **2**, **4** |
| Truku | 他的 on *niya* → `3SG.POSS` | Nowbucyang-Truku-Thesis | **1** |
| Kanakanavu | =我的 on *maku* → `1SG.POSS` | Song-Kanakanavu-Grammar | **2** |
| Kanakanavu | 我的 on *maku* → `1SG.POSS` | NTUFormosanCorpus | **2** |
| Rukai | his / 他的 on *ini* → `3SG.POSS`; their / 他們的 on *lini* → `3PL.POSS` | NTUFormosanCorpus | **1**, **1** (each language) |
| Seediq, Sakizaya, Saisiyat | whose on *nima*, *hiya'*, *nihia'* → `who.POSS`; 誰的 → `誰.POSS` | NTUFormosanCorpus | **3** English, **7** Chinese |
| Kanakanavu | `POSS` on free *maku* → `1SG.POSS`; `POSS:3` on free *in* → `3.POSS`; `CLIT:3:AV` on free *in* → `3.AV` | Wild-Lehmann-Kanakanavu | **1**, **2**, **2** |
| Kanakanavu | `CLIT:1PE:AV` on *kim* → `1PL.EXCL.NOM`; `CLIT:2PL:AV` on *kamu* → `2PL.NOM` | Wild-Lehmann-Kanakanavu | **3**, **1** |
| Yami | my on *-ku* / *-u* → `1SG.POSS`; your on *-mu* / *-u* → `2SG.POSS`; his / her on *-na* / *-a* / *-ne* → `3SG.POSS`; their on *-da* / *-ta* → `3PL.POSS`; our on *-namen* / *-amen* → `1PL.POSS` | WakelinTexts | **15**, **5**, **41**, **15**, **2** |

## What is deliberately *not* expanded

- **Stacked perfectives**: a perfective on a word that already carries a voice affix
  stays plain `PFV` — the voice affix wins (bare-only rule).
- **Nominalizations**: voice-expanded perfectives inside nominalized words are excluded
  where the decision says so (Paiwan *sini-*/*in-…-an* above); and `NMLZ`-marked words
  are excluded from voice analyses regardless of gloss.
- **Rukai**: Rukai has no Philippine-type voice system; its 主動/被動 are standardized
  to `ACT`/`PASS` (a relabeling, not an expansion), and no voice is added.

## Related

- [Gloss standardization](glossing.md)
- [Gloss dictionary](gloss-dictionary.md)
