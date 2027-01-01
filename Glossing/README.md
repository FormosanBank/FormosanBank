# Glossing

Standardization of morphological glosses across FormosanBank corpora. The
standard glosses live in the published XML as `TRANSL[@kindOf="standard"]` at
W/M level, added **alongside** the source's own glosses, which are never
modified (POL-036, POL-062).

## The standard

- **Base**: the Leipzig Glossing Rules — [Leipzig-Glossing-Rules.pdf](Leipzig-Glossing-Rules.pdf).
  Where Leipzig is silent (voice-label inventories, discourse codes, …) we add
  our own supplementary rules, recorded in the conversion tables' `basis`
  column and in the scoping reviews.
- **Codes are Latin-only in every standard tier**, including Chinese-language
  gloss tiers; the lexical part of a gloss stays in its tier's language,
  marked by `xml:lang`.
- **Voice names**: `AV` (actor), `PV` (patient), `LV` (locative), and `OV`
  ("other voice") for the cross-linguistically variable fourth voice
  (instrumental / benefactive / referential / reason), so comparison across
  languages does not depend on taking a stand on its characterization.
- **Kavalan has two voices, `AV` and `PV`, in every corpus.** The NTU corpus labels the Kavalan undergoer voice `LF` /
  處焦 (locative focus), where most other sources call it patient voice (Chang's Kavalan grammar: `PF`). The suffix is
  the old locative form *-an*, which the Kavalan grammars say now marks patient voice. For the sake of standardization
  both become `PV`; `LV` is not used for Kavalan. The rule is the `language_overrides` column of the `LF` / 處焦 /
  處所焦點 rows in `ConversionTables/NTUFormosanCorpus.tsv`.
- **Language-specific codes** default to the usage of the language's reference
  grammar, overridable in favor of cross-language consistency where feasible.
- **`.` means "both"; `/` means "or".** A dot joins categories that all hold of
  the form: `PV.COMPL` is patient voice *and* completive. A slash joins
  alternatives the gloss does not decide between: `PV/LV` where a mood merges
  two voices, `PST/PFV` where one source code covers both, `AV/FUT` where a
  source gives two readings of the same word. Such forms are still glossed,
  never left blank.
- **A dot does not mean one morpheme.** Where a source labels a whole word
  without segmenting it (Blust's Thao dictionary), the word's codes are
  dot-joined in its word-level gloss, however many affixes carry them.
- **Person codes without a number mean different things in different
  languages.** Most standard tiers write person and number together (`3SG`,
  `1PL.EXCL`). Two languages also have a bare person code:
  - **Paiwan** (One Hundred Paiwan Texts): singular is assumed unless a plural
    morpheme is present. *ti-madju* `NOM-3` is "he/she"; *ti-a-madju*
    `NOM-PL-3` (with plural *a*) is "they". All four Paiwan grammars we use
    list *timadju, nimadju, tjaimadju* as third person singular and
    *tiamadju, niamadju, tjaiamadju* as plural (the 來義 reference grammar
    表5.2, Ng 2024 Table 50.6, Chang 2006 Table 7.4, Whitehorn's sketch in One
    Hundred Paiwan Texts); they describe Central and Northern Paiwan.
  - **Kanakanavu** (ILCAA-Kanakanavu-Texts, Wild-Lehmann-Kanakanavu): a bare
    `3` covers singular and plural. Zeitoun (2024) finds no number
    distinction in the third person; 宋麗梅's 語法概論 distinguishes singular
    and plural for some forms (*=in*/*=ni*, *nguain*/*nguani*) but not for
    *=kee* or *'inia*.

  Do not read a bare `3` as singular in any other language. (Maintainer
  2026-12-12, HPS bound-pronoun page: "our docs on glossing should say
  prominently that in Paiwan, singular is assumed unless a plural morpheme is
  added. Worth checking if that's true for other languages."; this text
  approved on the same page, round 3.)
- **Person-number usually comes before case**: `1SG.GEN`, `1PL.INCL.NOM`,
  `2SG.POSS`. One Hundred Paiwan Texts was switched to this order on
  2026-12-12 (maintainer, HPS bound-pronoun page round 3: chose "Person-number
  first, and also flip HPS's existing 737 nominatives (NOM.1SG → 1SG.NOM)").
  Two corpora still write some codes case first, as their sources do; see
  `OutstandingIssues.md`.

## Voice on forms with no voice affix (Leipzig Rule 7)

Ruled by the maintainer on 2026-11-15 (unvoiced-verbs audit, https://claude.ai/artifact/HLiGFJQqfFCxAbFAZm8CDy):
"Rule 7 (see(AV))", in FormosanBank, for "All 12,001 with a lexical gloss; the 3,684 on affixes/auxiliaries stay
as they are".

- When a gloss fuses one voice code with a lexical gloss (Leipzig Rule 4, `AV.see`, `say.AF`), the standard tier
  writes it as an inherent category in round brackets (Leipzig Rule 7): `see(AV)`, `say(AV)`, `FUT.go(AV)`.
  A group whose other pieces are all codes (an affix or auxiliary such as `AUX.AV`, `PV.IMP`) keeps the period.
- Exception to the 2026-11-11 ruling "parens/brackets shouldn't be in glosses": a parenthesis attached to a gloss
  and holding only codes (`die(AV)`, `打（AF）`) is a Rule 7 category; it is converted (`打(AV)`) instead of being
  copied as residue. Every other parenthesis is still flagged (rules files: `RULE7-PARENS`).
  `RULE7-PARENS-SPACED` also accepts a space between the gloss and the parentheses and drops it
  (`go (AV)` → `go(AV)`); it is set per corpus (Wild-Lehmann only), because prose glosses define codes the same
  way (Yedda `conjunction (CONJ)`). It replaced the earlier `KEEP-PARENS` (maintainer, 2026-11-17: "Bracket fold:
  Approved.").
- Any other parenthesis no longer stops the conversion. In a gloss that would be residue only because of round or
  full-width parentheses, the codes convert on both sides of the parentheses and inside them, and the parentheses
  and every word stay as written: `主事焦點-完成貌-爬(山)` → `AV-PFV-爬(山)`, `（主格）` → `（NOM）`. The gloss is listed
  in the run's "parentheses kept" report (maintainer, 2026-12-16: "what i meant was to fix the converter to handle
  codes in parentheses"; "Yes, but not in YeddaPalemeqBlog"). Square brackets still make a gloss residue.
  `PARENS-RESIDUE-WHOLE` in a rules file copies such glosses whole instead (YeddaPalemeqBlog, whose parenthesised
  glosses are prose).
- Self-glossed voice affixes (`<form>@<Language>  TWIN-VOICE`, NTU): when a morpheme's gloss only repeats its
  form in one gloss language (`<m>`) and is a voice code in the other (`<AV>`), the voice code replaces the
  self-gloss, for forms that are often voice-glossed (maintainer, 2026-11-17: "If a verb has an affix that is
  self-glossed in one language but glossed as a voice marker in the other language AND its form is one that often
  appears voice-glossed, replace the self-gloss with the voice gloss."). Rows: Seediq m; Kanakanavu um, ʉm, vm;
  Atayal um (175 glosses). Not Kavalan an, Amis sa, Seediq mg (voice-glossed about half the time or rarely).
- Infixes (LGR Rule 9): with `INFIX-GLOSS-BRACKETS` in a corpus's rules file, the gloss of each morpheme whose
  original FORM is written `-X-` (POL-014) is put in angle brackets in the word's standard gloss: `AV-talk` →
  `<AV>talk` for r-em-eŋaw. Set for Naomi-Tsukida only, whose source writes these with hyphens; the other
  corpora's sources already bracket them.
- A rules file may also replace one exact whole gloss: `<exact gloss>  WHOLE-GLOSS→<CODE>` (maintainer,
  2026-11-16: "Yes"). Only a gloss, or one piece of a gloss between separators, that is exactly that text converts
  (pieces since 2026-11-28, maintainer: "Approve the shared-tool change; rebuild HPS (2 word glosses change)":
  `go<perf>-(place)-nom` → `go<PFV>-PN-NMLZ`); the pattern is literal, not a regular expression. In use: HundredPaiwanStories `(name)` and `(place)` → `PN` ("A: standard tier → PN; original
  unchanged"); YeddaPalemeqBlog `ligature (LIG)` → `LNK` ("LNK, as ruled on 2026-11-11 (no new code)").
- A rule can be limited to dialects with the condition `+dialect=A|B`: on a context rule
  (`I&ku&+free&+dialect=Central|Northern  CONTEXT-CONVERT→…`) or as the only condition on a whole-gloss line
  (`my&+dialect=Central|Northern  WHOLE-GLOSS→…`). It holds when the sentence's `dialect` attribute (or, if the
  sentence has none, the TEXT's) is one of those listed; text without a dialect never matches. Use it for a ruling
  that rests on grammars of some dialects only (maintainer, 2026-12-12: "please apply these rules ONLY to dialects
  where we have a grammar for that dialect that justifies them"; the tool change: "Agreed.").
- `validate_text` rule V122 (parentheses and slashes) skips these brackets (maintainer, 2026-11-16: "exempt any
  gloss registered gloss code (including Leipzig codes) found inside parentheses when there is also other content
  in the gloss"): in a word or morpheme gloss, a parenthesis whose content is only codes from
  `leipzig_codes.tsv` or RULED rows of `supplementary_codes.tsv`, joined by periods, is not flagged when the gloss
  has other text. A gloss that is only `(OBL)`, or a parenthesis holding an undecided code such as `他(屬格)`, is
  still flagged.
- Bare forms the sources leave without a voice gloss get one only by an explicit rule,
  `<gloss>&=<stem>  CONTEXT-ADD→<VOICE>` in the corpus's rules file: on a word whose form (lower case, `=` clitics
  removed) is `<stem>` and which carries no voice code at all, the morpheme glossed `<gloss>` gets `(<VOICE>)`,
  and so does that morpheme's piece of the word-level standard gloss (`see=PFV` → `see(AV)=PFV`).
  A word whose morphemes carry no gloss, or which has no morpheme elements, is found through its own word-level
  gloss: the piece that reads exactly `<gloss>` gets the voice.
  The rules come from the audit's rulings: HundredPaiwanStories bare aya/vaik ("Add them as AV (780 words)");
  NTU Bunun bare tupa/ta'aza/huud ("Those plus huud (74)"); and, in six corpora, stems voice-glossed elsewhere
  ("Only when the stem is voice-glossed at least 3 times AND at least twice as often as it is not
  voice-glossed."). The stems that did not qualify are listed in `ScopingReview/bare_forms_not_given_voice.tsv`
  (see OutstandingIssues.md).
- **Per-item registry** (maintainer 2026-12-21: "per-item but not a typo fix. It should be done with a tsv registry and
  apply after all other gloss standardizations"). `ItemRegistry/<Corpus>.tsv` lists single standard glosses that no
  table row or rule can decide, one row per element and language: `file · element · language · find · replace ·
  kind · basis`. `QC/glossing/apply_gloss_items.py --path <XML> --registry <tsv> --write` applies it as the last
  gloss step of the corpus's `generate_xml.sh` and stops, writing nothing, if any row no longer matches. `kind`
  names the family of decisions: `free-translation` (a GEN the free translation shows to be a possessor and not an
  argument of a verb, judged sentence by sentence by a reader); `typo` (a slip in one gloss, for a corpus with no fix
  table of its own); `clusivity-order` (NTU Kanakanavu: INCL / EXCL next to the person); `nu-possessive` (Sakizaya
  *nu* + *maku / misu / mita*); `fused-kin-term` (NTU Kanakanavu *coomaku* “my father”); `possessor-only-form` (nine
  ILCAA words a context rule cannot reach). Only the per-word reading of a `free-translation` row is not
  re-derivable from the repository: the readers' verdict is quoted in its `basis`.
- **Parse register** (POL-070; maintainer 2026-12-30: "This should be through a separate register"). `ParseRegister/<Corpus>.tsv`
  lists the words whose cut into morphemes differs from the source's, one row per word: `file · element ·
  form_expected · form · gloss_expected_eng · gloss_eng · gloss_expected_zho · gloss_zho · basis`.
  `QC/glossing/apply_parse_register.py --path <XML> --registry <tsv> --write` applies it in the corpus's build
  before standardization: it changes the original tier (the word, its glosses, its morphemes), records the source's
  spelling in the FORM's `notes`, and stops, writing nothing, if any row no longer matches. It is an interim
  arrangement: the layout cannot yet let the standard tier differ from the original in how a word is cut.
- `QC/glossing/apply_gloss_standard.py --redo-changed` re-derives existing standard glosses under these rules,
  replacing one only if it is exactly what the tool produced before (hand-made standards are left alone).

## The files

- **`ConversionTables/<Corpus>.tsv`** — one row per atomic gloss code:
  `source_code · count · status · standard · basis · notes`. Status is
  `CONVERT` (mapped), `KEEP` (decided: no change), or `UNDECIDED` (copied
  verbatim into the standard tier until decided). The UNDECIDED rows of a
  table are exactly what remains to investigate for that corpus. Lexical
  glosses get no rows and are copied verbatim.
- **`ConversionTables/<Corpus>.rules.tsv`** — the corpus's structural
  conventions (separators, parentheses, brackets), as ordered rules, on the
  model of `Orthographies/Ortho113/<Language>.rules.tsv`. Strings these rules
  cannot segment are copied verbatim and surface in the conversion run's
  residue report.
- **`supplementary_codes.tsv`** — the vocabulary of all non-Leipzig codes we
  standardize to (RULED vs PROPOSED, each with its basis). Grows as rulings
  land; nothing enters a conversion table's `standard` column unless it is
  Leipzig-listed or in this file.
- **`leipzig_codes.tsv`** — the 83 standard abbreviations of the Leipzig
  Glossing Rules (`code · meaning`), copied from the appendix "List of
  Standard Abbreviations" of `Leipzig-Glossing-Rules.pdf` (PDF pages 8–10).
  Read by `validate_text` rule V122.
- **`ScopingReview/<Corpus>.md`** — the corpus's scoping findings: its
  documented glossing conventions (with sources), code inventory, internal
  inconsistencies, and deviations from Leipzig.
- **`GlossDictionaries/<Language>.tsv`** — the language's ruled gloss codes:
  two columns, `gloss · definition`, one row for every code the conversion
  tables map onto for that language. A code that is not in the table is an
  original source gloss whose meaning is still to be decided.
  `GlossDictionaries/corpus_languages.tsv` records which languages each
  corpus covers. `tests/glossing/test_gloss_dictionaries.py` enforces that
  every mapped-to code of every corpus/language pair is defined here, and
  the documentation site renders each language's table directly from its
  TSV (`docs/tools/language_pages.py`), so there is nothing to sync by hand.

### Cross-source flagging (single-source codes)

Run when a corpus's table is seeded:
1. If a smaller source has a code that a larger one (at least 1,000 glossed
   words) does not, flag it for inspection.
2. If two sources each have at least 1,000 glossed words and one uses a gloss
   code that the other does not, flag it.
3. For a single-source gloss code, check the other corpora for that language
   for the same word; if it appears, flag it, counting how many times it
   appears and with what gloss. Step 3 is performed regardless of the outcome
   of steps 1 and 2.

Definitions come from the corpus's own documentation and original sources
first; project-wide design decisions are recorded in
`claudeplans/2026-11-11-gloss-standardization-design.md`.

## Ruled: do not change

`RuledNoChange.tsv` lists source glosses that look like grammatical labels and that the maintainer has ruled are to stay
as written (for example a Chinese word that is a real word in one language and a code in another). One row per corpus,
language and gloss, with the twin gloss that settled it and the maintainer's words. Check it before proposing a code for
an unmapped gloss, so that a settled question is not asked again. Nothing reads the file automatically.
