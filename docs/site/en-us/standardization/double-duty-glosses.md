---
icon: arrows-split-up-and-left
---

# Expanded double-duty glosses

**Last updated: 2026-11-30.** This page is written by hand, **not** kept up to date
automatically; the counts below were measured on that date and may be stale. The
conversion rules themselves (in
[`Glossing/ConversionTables/`](https://github.com/FormosanBank/FormosanBank/tree/main/Glossing/ConversionTables),
`*.rules.tsv`) are the source of truth and carry the maintainer's ruling verbatim in
their `description` column.

Some morphemes do **double duty**: besides their primary category (perfective aspect,
causative, stative), they also mark **voice**, even though the original source glossed
only the primary category. Where the reference grammars and the corpus evidence
establish this, FormosanBank's standard gloss tier *expands* the gloss — e.g. a
Kanakanavu morpheme the source glossed `PFV` becomes `PFV.PV`, a Saisiyat causative
glossed `CAUS` becomes `CAUS.AV` — so that voice-based searches and counts find these
words. Original glosses are never altered; only the standard tier is expanded.

## The bare-only rule

Every expansion below applies **only to words where no other morpheme supplies the
voice**. Maintainer, 2026-11-30: *"if another affix provides voice, the causal affix
doesn't."* So Kanakanavu *apa-kʉnʉ* "CAUS + eat" (no voice elsewhere) becomes
`CAUS.AV + eat`, but *pa-kan-**en*** keeps plain `CAUS` because the *-en* already
carries `PV`. The conversion engine enforces this mechanically: these rules carry the
`+novoice` condition, which passes only when the word bears no voice code in any of
its original glosses (voice fused into a lexical gloss, like "eat(AV)", counts).

## The expansions

Counts are **words affected** (each word carries at most one expanded morpheme),
verified against the XML when each conversion ran, or (†) measured from the published
XML on the date above.

### Perfectives → `PFV.PV`

In these languages, the bare perfective infix/prefix (⟨in⟩ family) is patient voice
with the voice suffix covert — e.g. for Kavalan the maintainer's ruling records:
*"Count as PV (both grammars: bare ni-/⟨n⟩ = PV with the suffix covert). In fact,
gloss with `.PV`."* Each was decided separately, per language, on grammar plus corpus
evidence (2026-11-25 – 2026-11-30).

| Language | Morphemes | Source glosses | Corpora | Words |
| --- | --- | --- | --- | --- |
| Kanakanavu | *ni-*, ⟨in⟩ | PFV, Prf, 完成(貌) | NTUFormosanCorpus (332), ILCAA-Kanakanavu-Texts (213), Song-Kanakanavu-Grammar (90) | **635** |
| Paiwan | *in-*, ⟨in⟩ | perf | HundredPaiwanStories | **168**† |
| Kavalan | *ni-*, ⟨n⟩, ⟨en⟩ | PFV, PFT, 完成 | NTUFormosanCorpus (124), Kavalan-Chang-Reference-Grammar (1), Amis-Kavalan-Lin-Interrogative-Verbs (1) | **126** |
| Seediq | ⟨n⟩ | PFV, PERF, 完成(貌) | NTUFormosanCorpus (49), Seediq-Chang-Reference-Grammar (9) | **58** |
| Atayal | ⟨in⟩ | PFV, 完成 | NTUFormosanCorpus | **20** |

Scope notes: in Paiwan, ⟨in⟩ inside the *sini-* complex or inside an *in-…-an*
nominalization stays plain `PFV` (ruling of 2026-11-28). In Kavalan, the completive
clitic *=ti* shares the source gloss and is **excluded** — it stays plain `PFV`.

### Bare causatives → `CAUS.AV`

A causative prefix with no other voice marking heads an actor-voice verb (ruling per
language, 2026-11-30, e.g. Kanakanavu: *"For the ap-family tokens, CAUS→CAUS.AV in
gloss standardization."*). Voice-marked causatives — *pa-…-en*, *pa-…-an*, *Si-pa-* —
keep plain `CAUS`, per the bare-only rule above.

| Language | Morphemes | Source glosses | Corpora | Words |
| --- | --- | --- | --- | --- |
| Kanakanavu | *pa-/po-/pu-* and the *ap-* family | CAU(S), 使役, 使動, 使 | NTUFormosanCorpus (135), ILCAA-Kanakanavu-Texts (69), Song-Kanakanavu-Grammar (25), Wild-Lehmann-Kanakanavu (9) | **238** |
| Sakizaya | *pa-*, *pi-* | CAUS, 使役, 使動 | NTUFormosanCorpus (114), Sakizaya-Affixes (11) | **125** |
| Amis | *pa-* | CAU(S), 使役 | NTUFormosanCorpus (82), Amis-Pa-Verbs (8) | **90** |
| Saisiyat | *pa-*, *pak-* | CAUS, 使役 | NTUFormosanCorpus | **39** |
| Atayal | *p(a)-* | CAUS, 使役, 致使 | NTUFormosanCorpus | **4** |

Two deliberate exclusions, pending expert confirmation: the six Sakizaya causatives in
*-en* stay plain `CAUS` (ambiguous between PV imperative and a causative suffix), and
the one Atayal *si-* causative token stays voiceless.

### Statives → `STAT.AV` / `STAT.PV`

| Language | Rule | Corpus | Words |
| --- | --- | --- | --- |
| Kanakanavu | *ma-* glossed STA → `STAT.AV` (ruling 2026-11-26: *"`ma-`/STAT in ILCAA → STAT.AV"*) | ILCAA-Kanakanavu-Texts | **108** |
| Yami | *ma-* statives glossed SV/靜態, split by ruled word list: perception/experiencer verbs whose agent is a genitive clitic (*cita*, *sita*, *hap* roots) → `STAT.PV`; plain statives (*teneng*, *rahet*, *viay*, …) → `STAT.AV` | RauDong | **17** PV + **16** AV |

The Yami split follows the genitive-agent test run on the decision page: the PV set
takes a genitive clitic adjacent to the verb (the patient-voice pattern), the AV set
does not.

### Future → `FUT.AV`

| Language | Rule | Corpus | Words |
| --- | --- | --- | --- |
| Thao | *ma-* glossed bare `F` (future) → `FUT.AV` (ruling 2026-11-26: *"standardize the gloss to FUT.AV. Only for Blust, and only for `ma-` when glossed as bare `F`"*), plus the lexicalized futures *malhinuna*, *mataqaz* | Blust-Thao-Dictionary | **118**† |

## What is deliberately *not* expanded

- **Stacked perfectives**: a perfective on a word that already carries a voice affix
  stays plain `PFV` — the voice affix wins (bare-only rule).
- **Nominalizations**: voice-expanded perfectives inside nominalized words are excluded
  where the ruling says so (Paiwan *sini-*/*in-…-an* above); and `NMLZ`-marked words are
  excluded from voice analyses regardless of gloss.
- **Rukai**: Rukai has no Philippine-type voice system; its 主動/被動 are standardized
  to `ACT`/`PASS` (a relabeling, not an expansion), and no voice is added.

## Related

- [Gloss standardization](glossing.md)
- [Gloss dictionary](gloss-dictionary.md)
