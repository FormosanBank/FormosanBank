# FormosanBank Policies

One entry per project-wide ruling. When an audit, skill, script, or review
touches one of these questions, **cite the entry (e.g. POL-012) instead of
re-deciding it**. Open questions carry status UNRESOLVED — ask the maintainer
once, record the answer here, and the question is closed everywhere.

Most entries restate a decision already made in code, in a spec, in the
GitBook, or in an audit sign-off; the later ones record a maintainer ruling
directly, and each says which. **Anything the maintainer has not actually
ruled on is marked UNRESOLVED with a recommendation — those entries are
proposals awaiting review, not rules.**

## Highlights

If you read nothing else, read these ten. They have the broadest reach, and
almost every review question that gets re-litigated is settled by one of them.

**The data**

| Policy | The rule |
| --- | --- |
| **POL-001** | The `original` tier is the **actual source text**, not a raw scrape. Fixing an OCR misread or a dropped period makes it *more* faithful; changing the source's spelling is the error to catch. |
| **POL-002** | The `standard` tier is the same content in FormosanBank's one common orthography. It is derived, never hand-edited. |
| **POL-037** | Published identifiers are **stable**. `TEXT/@id` is never reused; S/W/M ids are never renumbered once published. External users cite them. |
| **POL-038** | XML and raw scrape files change **only via committed code** — a pipeline script, `manual_edits.xml`, or a one-off script in `CodeAndDocs/`. Never a hand edit, not even during an audit. |

**Rights**

| Policy | The rule |
| --- | --- |
| **POL-042** | Every `TEXT/@copyright` is exactly one value from `rights_vocabulary.csv`. No exceptions, no free text. |
| **POL-043** | An existing rights claim is **never weakened because a reviewer could not find its evidence.** The evidence lives with the maintainer, not in this repository. Escalate; do not downgrade. |

**Building and reviewing**

| Policy | The rule |
| --- | --- |
| **POL-031** | New corpora are built in per-corpus dev repos and ported into `Corpora/` only after QC. |
| **POL-046** | **Shared tools first.** Extend a shared tool before writing a corpus-specific one. Corpus-specific processing code is a last resort and a fork risk. |
| **POL-047** | One entry point, one step order: `generate_xml.sh` runs generate → manual edits → clean → standardize → add_phonology. Deviation is allowed but must be justified at merge. |
| **POL-048** | A published corpus rebuilds from a **FormosanBank checkout alone.** Dev repos are permanently private and are never a build input. |

**How the file is organised**

| Section | Governs |
| --- | --- |
| 1. Tier semantics | what each tier means |
| 2. Characters and typography | which characters may appear, and how |
| 3. Structure | how S/W/M and their children are arranged |
| 4. Process | what may be done to the data |
| 5. Rights | licensing and permission |
| 6. Development | the code that does all of the above, and how changes to it are reviewed |

Entries carry status **RULED** (decided) or **UNRESOLVED** (open, with a
recommendation). Cite the ID rather than re-deciding the question.

---

## Where this file lives and how it syncs

This file (`FormosanBank/POLICIES.md`) is **canonical** — it versions together
with the code that implements the rulings, and entries cite rule IDs and
scripts by name. The documentation site renders it as a page
([FormosanBank Policies](https://formosanbank.github.io/FormosanBank/the-bank-architecture/policies/)) every time
the site is built, so there is no copy to drift. The site's
[FormosanBank XML Format](https://formosanbank.github.io/FormosanBank/the-bank-architecture/formosanbank-xml-format/)
page remains the narrative description of the format; where it states a
convention, the matching POL entry cites it rather than duplicating prose.

Entry format: **ID · Status · Date · Applies to** — ruling, rationale,
implemented-by.

---

## 1. Tier semantics

### POL-001 · RULED · long-standing · original FORM tier
The `original` tier represents the **actual original source** (the printed
book, the web page), not the raw scrape or OCR pass. Correcting OCR/scraping
errors to match what the source prints makes the tier *more* faithful and is
expected; punctuation may be normalized (POL-010/011). The source's
**spelling** — its orthographic letter choices — must be preserved.
Implemented by: convention; enforced through audits (`audit-dev-repo`,
`audit-gloss-scrape`).

### POL-002 · RULED · 2026-08-09 · standard FORM tier
The `standard` tier is **derived and machine-owned**: `standardize.py`
regenerates it from the original tier on every run (`create_standard`
replaces existing content before applying any conversion). Consequences:
never hand-edit a standard FORM — the edit is clobbered on the next run.
The manual-edits tooling encodes this: `capture_manual_edits.py` records
each edited `<S>` whole but first *deletes* every `FORM[@kindOf="standard"]`
and every `PHON` from the record (at S, W, and M level) before storing or
comparing, because those tiers are regenerated downstream and recording
them would only capture churn; `apply_manual_edits.py` likewise replaces an
edited sentence with the stripped record and lets standardize/add_phonology
rebuild the derived tiers. Net effect: an edit made *only* to a standard
FORM or PHON is invisible to capture and futile anyway — edit the original
and let regeneration propagate. All standard-tier cleaning lives in
`standardize.py`, none in `clean_xml.py`.

### POL-003 · RULED · 2026-08-09 · PHON tier
PHON is derived and machine-owned (`add_phonology.py` regenerates it;
hand edits are stripped from manual-edit records). It is **marker-free**:
segmentation markers (`-`, `=`, infix brackets) are not represented; infix
*content* is, since it is pronounced. Unmapped punctuation is dropped;
unmapped letters surface as `*`. Standard PHON uses the language's designated
standard orthography per `standards.csv` (blank entry = standard PHON
deliberately skipped). Source: GitBook XML-format page §PHON.

### POL-004 · RULED · long-standing · cross-corpus comparison
Cross-corpus/orthographic statistics use `kindOf="standard"`; token counting
uses the standard sentence-level FORM with original fallback
(`QC/corpus_counts.py` is the single source of truth for counting rules).

---

## 2. Characters and typography

### POL-010 · RULED (recorded 2026-08-10) · all Formosan-text tiers
**Typographic apostrophes and quotes canonicalize to ASCII** `'` and `"`:
U+2018/U+2019 curly singles, U+02BC modifier apostrophe, U+02BB, backtick,
and U+02C8 stress mark all → `'`; curly doubles → `"`. Rationale: the glottal
stop's canonical *spelling* in Formosan orthographies is the straight
apostrophe; curly variants in print are typography, not orthography, so this
does not violate POL-001. Chinese TRANSL text follows Chinese conventions
instead (fullwidth quotes retained/canonicalized; title marks 《》
untouched). Implemented by: `clean_xml.py` `swap_punctuation` (C001/C002).
*Audit note: U+2019→U+0027 in a dev repo's build script is conforming
behavior — cite this entry instead of flagging it.* Companion ruling:
single quotes never serve as quotation marks (POL-018).

### POL-011 · RULED · 2026-08 · all tiers
**All dash/hyphen look-alikes canonicalize to ASCII `-`** (U+2010…U+2015,
U+2212, U+FE58, U+FE63, U+FF0D). Much corpus text is OCRed, so a source's
hyphen-vs-dash choice cannot be trusted as principled. Downstream, C012 in
`standardize.py` strips `-` from S-level standard FORMs only in
morpheme-segmented sentences, preserving digit-flanked `-` (dates, verse
ranges). Implemented by: `swap_punctuation`; C012.

### POL-012 · RULED · 2026-08-09 · null morphemes, all tiers
The canonical null-morpheme marker is **`∅` U+2205**. In morpheme position
(neighbors are edge/whitespace/`-`), `ø` U+00F8 and `Ø` U+00D8 normalize to
`∅` on every tier including original — the null marker is analytic notation,
not source spelling, so POL-001 is not violated; letter-adjacent `ø`
(Danish loanwords) is never touched. Null units (`∅` plus one bridging
hyphen) are removed from S-level **standard** FORMs in TSV/remove-accents
modes; `--copy` keeps them (V120 SOFT = "re-standardize when convenient").
A null in a W FORM requires a null M child (V069 HARD). Null morphemes are
silent in PHON; a whole-null FORM gets PHON `∅`. A dev repo may keep the
source's glyph (`ø`/`Ø`) while work is in progress — two 2026-08 audits
chose to — but that choice does not survive publication: `clean_xml`
canonicalizes the glyph the first time the corpus runs through the
pipeline, so there is no per-corpus opt-out of `∅` in published data.

### POL-013 · RULED · 2026-09-03 · the tilde
1. **Semantics — RULED (2026-08-10).** Phonemic variants on the PHON tier
   (and in orthography-profile IPA cells, which flow verbatim into PHON)
   are written **`[x|y]`** — two or more pipe-separated alternatives in
   square brackets (`[b|v]`, `[ɬ|ɮ|l]`, multi-char fine: `[l|ll]`). A bare
   tilde (`b~v`) is not a variant notation: it has no grouping scope and
   is the Leipzig reduplication marker, so `~` is used for reduplication
   (FORM tiers) only. The two `Bunun.rules.tsv` context-resolution patterns
   carry the regex-escaped form `\[ʦ\|ʨ\](?=i)`. Guards: V154 (tilde
   notation in a profile), V146 (malformed group in PHON), V147 (`~` in
   PHON — regenerate).
2. **Codepoint — RULED (2026-08-10).** Tilde look-alikes canonicalize to
   ASCII `~` U+007E: U+223C TILDE OPERATOR (what LaTeX-typeset PDFs emit
   for the reduplication tilde — e.g. Bril 2024's `RED∼stem`) and U+301C
   WAVE DASH. Implemented in `clean_xml`'s `swap_punctuation` (C029),
   pure typography per the POL-010 rationale. Chinese TRANSL is
   unaffected (that branch never calls `swap_punctuation`).
3. **CJK context — RULED (2026-09-03).** A `~` **between two CJK
   characters** is not gloss notation and carries no morphological
   meaning. Chinese glosses and translations use it for an open semantic
   argument (`把~抓住`, "catch ~"), for prosodic lengthening after an
   interjection (`哇~真漂亮`), and for numeric ranges (`五~六`). The
   gloss-scrape rules therefore strip it before parsing morpheme
   structure, so it neither contributes a morpheme slot nor enters a
   marker skeleton. The exception requires CJK on *both* sides, which
   leaves Leipzig-style `CAU~walk` untouched. Implemented in
   `gloss_scrape._gloss_notation_text` (consumed by G001, G002, G007).

### POL-014 · RULED · GitBook · infixes on W/M tiers
W-tier FORMs mark an infix with ASCII angle brackets (`k<um>a'en`); S-level
original FORMs may keep the source's typography (e.g. guillemets `k‹um›a'en`).
At M level the infixed root is **one** morpheme FORM, written with `-` at
the infixation point, and the infix is `-b-`. Worked example: `t<um>a-taŋi`
(root `ta`, infix `um`, plus morpheme `taŋi`) → three M FORMs `t-a`, `-um-`,
`taŋi` — this is the conformant shape (Kanakanavu's practice conforms).
What deviates, and gets flagged at audit time: writing the root *rejoined*
with no hyphen (`ta`), or splitting it into two separate M elements (`t-`
and `a-`). Circumfixes are analogous, unless the source glosses them as
prefix + suffix. Source: GitBook XML-format page §Special Rules.

### POL-015 · RULED · GitBook · clitics
M-level clitic FORMs retain the `=` marker whether or not the source wrote
the clitic attached. Source: GitBook XML-format page §Special Rules.

### POL-016 · RULED · 2026-08-10 · ungrammatical/marginal examples
**Exclude them.** Elicited examples the source marks ungrammatical (`*`) or
questionable/marginal (`?`) are not ingested into FormosanBank corpora —
neither with the marker inline nor with the marker stripped. `*` and `?`
examples are treated the same way. If a collection of ungrammatical
examples is ever wanted, it will be a different, purpose-built corpus.
Enforcement: V129 HARD (`*` in any FORM) and V142 SOFT (leading `? ` in
FORM, or ungrammaticality/marginality asserted only in `@source`/`@notes`
free text) both now read as "this sentence should have been excluded — or
the marker is stray punctuation to clean; review and remove one or the
other." Applies at intake (dev-repo build scripts); existing published
hits are the V142/V129 review worklist. Raised by:
Lin-Interrogative-Verbs, Puyuma-Teng, Sakizaya audits; NTU `*(malra)`
incident.

### POL-017 · RULED · 2026-08-10 · obligatory/forbidden parentheses
In source notation, `*(X)` means X is **obligatory** (keep X, unstarred) and
`(*X)` means X is **forbidden** (drop X). Parsers must distinguish the two;
treating them identically published an ungrammatical sentence (NTU Rukai
`*(malra)`, parser fixed 149537a10). Audits sweep for both patterns.

### POL-018 · RULED · 2026-08-10 · quotation marks
**Single quotes are never used as quotation marks** in Formosan text — on
any tier, in any language. The straight apostrophe/single quote is
confusable with the glottal-stop letter, and this holds even for languages
whose orthography lacks a glottal stop, because loanwords carrying the
letter are rampant. Quotations use double quotes (`"`). Consequences: a
`'…'` pair functioning as quotation marks is an intake bug to fix (rewrap
in `"` or drop), never something to preserve as source typography; cleaners
and validators treat `'` as a letter, not as paired punctuation
(`clean_xml`'s c002 warning on single-quote variants in Chinese TRANSL
exists for exactly this reason). Cross-ref POL-010.

### POL-063 · RULED · 2026-11-08 · final punctuation
**In most cases, every sentence and every sentence-level translation ends in its script's sentence-final mark.** A Formosan FORM ends in `.`, `?` or `!`; a Chinese translation in `。`, `？` or `！`; an English one in `.`, `?` or `!`. Where the source prints none, the period is added: `.` in Latin script, `。` in Chinese. The sentence-final mark for the sentence and translation should match (e.g., both being script-appropriate periods). Maintainer (2026-11-06, Chang Kavalan grammar): *"sentences and their translations should end in periods appropriate to the script being used."*

- **Word lists.** For word lists, the S FORM does not typically end in sentence-final punctuation. 
- **Songs and partial utterances** Where the source ends a translation with a comma, semicolon, or colon because the text goes on (a line of a song), the comma is retained. 
- **Scope.** Sentence-level FORM and TRANSL only. Word and morpheme glosses are not sentences (POL-062).
- **Where it is applied.** In the Chang Kavalan grammar's build today. A shared step that applies it when other corpora are rebuilt is future work (POL-046).

---

## 3. Structure

### POL-020 · RULED · 2026-06-01 · sibling order
Sibling order of FORM/PHON/TRANSL/AUDIO/W within S (and within W) is **not
schema-enforced**; W/M-at-end is a soft documentation convention. Rationale:
AUDIO must be positionable anywhere; XSD 1.0 cannot express the mixed
constraint without UPA violations.

### POL-021 · RULED · 2026-10-17 · untranscribable content
`<UNCLEAR/>` marks content actively reviewed but unrecoverable (distinct
from a missing FORM = never transcribed). Not counted as a token.
`standardize.py` preserves it when duplicating original → standard.

`<UNCLEAR/>` is the bank's one marker for this, at
every level (S, W and M FORM, and PHON). A source's own marker for an
untranscribed word (NTU's `X` / `XX`) is replaced by `<UNCLEAR/>`. A FORM that
is nothing but `<UNCLEAR/>` has no lower tiers: an S whose FORM is only
`<UNCLEAR/>` has no W, and a W whose FORM is only `<UNCLEAR/>` has no M. Word
counts read the whole FORM, so words after an inline `<UNCLEAR/>` are counted
and the gap is not. A sentence translation that is wholly unknown is not
emitted (no TRANSL); a word or morpheme gloss that is wholly unknown (as POL-061 defines
it) is `<TRANSL><UNCLEAR/></TRANSL>`. Inside a gloss, an unknown piece is
`<UNCLEAR/>` (`if-main-<UNCLEAR/>-outsider-nom`). A source's mark of
uncertainty about a gloss it did give (`COND(?)`, `go?`, `LIG?`, `他?`) is
removed from the gloss, and that TRANSL gets `notes="uncertain"`
(`COND(?)` → `COND` with `notes="uncertain"`); POL-036's and POL-062's "kept as
written" do not apply to these marks. Not followed yet by YeddaPalemeqBlog
(`right?`, `ligature?`, `after? I am actually not sure.` and other short glosses
not yet reviewed); tracked in [#343](https://github.com/FormosanBank/FormosanBank/issues/343).
Maintainer (2026-11-11, Wild-Lehmann-Kanakanavu): *"They mark uncertainty.
Remove them from the gloss and put "uncertain" in the note for that TRANSL."*;
on making that this policy: *"Yes, update."*
Maintainer (2026-10-17, Unknown-Content Markers review): NTU's untranscribed
words → *"A. All tiers"*; *"Keep the tag"* (not a text marker); *"if the
translation is unknown (? or ?? etc), we shouldn't use <UNCLEAR/> but actually
just not emit a translation. Similarly <UNCLEAR /> FORM text should not result
in lower tiers. So if the S FORM is simply <UNCLEAR/>, no Ws. If the W FORM is
<UNCLEAR />, no Ms under it."*, read as *"B. Glosses UNCLEAR; sentence
translations omitted"*; wording approved.

### POL-022 · RULED · 2026-08-10 · duplicate sentences
**Narratives may repeat; reference resources may not.** In narrative and
spontaneous-speech corpora, exact duplicate sentences are *fine* — natural
repetition is part of the text. In dictionaries, wordlists, and grammar
example collections, repeats should be excluded — a reference resource
gains nothing from the same entry twice. Nuance from the Latham 2026-08
call: a wordlist repeat with *distinct provenance* (attested from a
different source variety or page) is informative attestation, not a
repeat, and may be kept deliberately.
**Mechanism (ruled 2026-08-11 — deliberately no corpus-type registry):**
whether a corpus should be duplicate-free is that corpus's own choice,
expressed in its pipeline — reference resources include a dedup step
(`remove_duplicate_sentences.py`) in their `CodeAndDocs/` reproduction
pipeline; narratives don't. `validate_duplicate_sentences` reports every
duplicate as **SOFT** (maintainer decides), *upgrading to HARD only when
the corpus's CodeAndDocs declares a dedup step* — a leftover duplicate
then signals a pipeline defect, not a content question. The within-file
vs cross-file distinction survives as the finding's `scope`.
**Dictionary roots with no definition are never duplicates of each other.**
In a `dictionary="yes"` file (POL-065), an `S` with no TRANSL whose `root_id`
is its own id is the record of a root. Two of them with the same FORM are two
roots (a source's numbered homographs), so the check does not report them and
the dedup step does not remove them. Maintainer (2026-12-10): *"Change the
shared duplicate check (I approve the change)"*.

### POL-023 · RULED · 2026-10-17 · M-tier presence

**The unit of morphological analysis is the sentence, not the file.** A
sentence that carries **no** parsing carries **no M at
all** — the author may simply never have analyzed it, and requiring an M
there would fake an analysis it does not have. The same holds of a whole
corpus: with no morpheme segmentation there is **no M level at all**, since
an all-single-M mirror tier adds no information. Inside a parsed sentence,
a W with no M means its segmentation is unknown, which is legitimate, and a W
with exactly one M is read as "analyzed as monomorphemic" (POL-057).

A sentence "carries some parsing" when either (a) some W in it has two or
more M children, or (b) some M's FORM differs from its parent W's FORM (an
infix split, or an M that shows a segmentation the W FORM does not).

**Why per sentence:** a file-level rule cannot express
"this sentence is unanalyzed". Corpora that parse some sentences and leave
others alone are the normal, honest case (YeddaPalemeqBlog: 494 parsed
sentences, 161 unparsed), and a file-level rule would turn every unparsed
sentence in such a file into a finding.

Enforced in `validate_xml.py`:
- **V144** (SOFT) — M-less W inside a *parsed sentence* (per sentence);
  a prompt to confirm the word is deliberately unsegmented, not a defect.
- **V145** (HARD) — an M level in a file where **no**
  sentence carries any parsing
  (per **file**, deliberately). "Every M mirrors its W" is evidence of a
  fake tier only in bulk: one short sentence whose words really are
  monomorphemic looks identical to a mirror tier, and single-M Ws are
  explicitly legal, so sentence-scoping V145 would manufacture false
  positives. A whole file with no multi-morphemic word anywhere is the
  reliable signal.

### POL-057 · RULED · 2026-10-17 · an M records a morphological analysis
**M elements record parsing that was actually done.** A W with two or more Ms
was segmented. A W with exactly **one** M asserts that the word is
**monomorphemic**. A W with **no** M means its segmentation is unknown. So a W
gets a single M only "if the source told us it was monomorphemic, or we have
some other good reason to believe so (ie evidence from data for the same
dialect)". An M is never created just so that a word has one.

**For maintainers:** build code must not insert a single M for any reason
other than such an analysis. No validator checks this. Whether a single M is justified is a linguistic
judgement, reviewed in the reproduction code.

Two POL-023 checks apply: **V144** (SOFT) reports M-less Ws in a
parsed sentence so the reviewer can confirm they are deliberate, and **V145**
(HARD) rejects a file that has an M tier but no segmented word anywhere.

Maintainer (2026-10-15): *"a W with a single M is assumed to be monomorphemic.
So we should only have a W with a single M if the source told us it was
monomorphemic, or we have some other good reason to believe so (ie evidence
from data for the same dialect). … we leave open having no M in order to
indicate unknown segmentation."* Maintainer (2026-10-17): *"… a policy (with no
validator attached) saying that Ms indicate parsing, so a single M means
monomorphemic."* On the checks: *"V144 as providing SOFT
warnings can be kept. It's good to be aware that there are missing Ms and
confirm that's intentional. V145 can be retained. That's a HARD validator,
please. Formosan languages are not monomorphemic, so if there is an M tier but
no split words anywhere, that's weird."*

### POL-060 · RULED · 2026-10-14 · words that share one gloss
**Words the source glosses as one unit are one `W`.** When a source prints a
single gloss under two or more words, those words form a single `W`: its FORM
is the words as printed, space-separated, and it carries the gloss once.
Chang's Seediq grammar, for example, glosses `ani naq` as 雖然, `di ge` as
的時候 and `kiya ka` as 所以 — each is one `W`. The words are not split into a
`W` apiece with the gloss on the first and a `∅` placeholder on the rest.

**Why:** the gloss is the source's unit of analysis. Splitting asserts a word
boundary the analysis does not draw, and the `∅` placeholder looks exactly
like a word the source leaves unglossed, so a reader cannot tell "this word
has no gloss" from "this word's gloss is on its neighbour". Maintainer
(2026-10-14): *"when two words share the same gloss, they get a single <W>
block. That's a general rule."*

**Consequences.** Its `M` children, if any, follow the segmentation the source
prints inside the unit (POL-057).
**V060** (`W_count_matches_word_count`, SOFT) compares the number of `W` with
the number of whitespace-delimited words in the sentence, so it reports every
multi-word `W`. That is intended: the SOFT finding asks whoever reviews the
corpus to confirm each multi-word `W` is deliberate. Raised by: the 2026-10 student review of the Chang 2000 Seediq
grammar dev repo, where 40 such units had been split.

### POL-061 · RULED · 2026-11-09 · a word with no gloss
**`<UNCLEAR/>` is used for glosses when the gloss is reported by the original
source as unknown or unclear.** A source's own unknown-gloss marker (`?`, `??`,
`X`) becomes `<UNCLEAR/>` (POL-021), as the whole gloss or, where the marker is
one piece of a longer gloss, inside it (`<UNCLEAR/>-what`); POL-036's "kept as
written" does not apply to these markers. This is distinct from a gloss being
missing without an explanation, or from glosses and segmentation that do not
match up one-to-one: in those cases the gloss is left blank (no TRANSL). When
the source glosses no word of a sentence, its words carry no gloss either: the
author is not glossing that sentence. A missing gloss is never `∅`, which is the
null-morpheme marker (POL-012) and asserts a silent morpheme.

Maintainer (2026-11-09): *"<UNCLEAR/> is used for glosses when the gloss is
reported by the original source as unknown or unclear. This is distinct from a
gloss being missing without an explanation or when the glosses and segmentations
do not match up one-to-one, in which case the gloss is left blank."* Maintainer
(2026-10-18): *"It's different when the source doesn't gloss an entire sentence.
In that case, the author simply isn't glossing that sentence."*

Not followed yet by Seediq-Chang-Reference-Grammar (18 `<UNCLEAR/>` glosses for
words the book leaves unglossed) or Nowbucyang-Truku-Thesis (21 `<UNCLEAR/>`
morpheme glosses where gloss pieces and morphemes do not line up); no change to
their data is planned now (maintainer, 2026-11-08: *"No additional task or
standardization is required at this time."*). Tracked in [#344](https://github.com/FormosanBank/FormosanBank/issues/344).

### POL-024 · RULED · 2026-08-10 · parentheticals in translations
Two different things, treated differently:
- **Literal translations / analytic paraphrases** (`(Lit. the money that
  Utay took is how much?)`) belong in a `ver="alt"` TRANSL or a `notes`
  attribute, not inline in the primary TRANSL text.
- **Naturalistic elaboration** (`Sally went to Porto (a town in
  Portugal).`) MAY stay inline: a human translator might really produce
  that parenthetical, and one may *want* MT to learn to produce it.
  Moving it to `notes` is permitted but optional — a judgment call, not a
  cleanup target. Auditors should not flag inline naturalistic
  parentheticals as defects.
- **Dictionaries and word lists** (`dictionary="yes"`, POL-065): the source's
  parenthesised notes stay in the TRANSL. Moving them to a `notes` attribute
  is not preferred there, unlike in sentences and texts. V122 does not flag
  parentheses in the TRANSLs of a dictionary file. Maintainer (2026-11-30):
  *"for dictionaries and word lists, moving translation notes to a notes
  attribute is NOT preferred. This is different from sentences and texts."*
  One exception, per source: where the source's own notation uses the
  parentheses for something other than a note (Ferrell's cross-listings put a
  gloss in parentheses to say "more under the main entry"), the build may
  drop them.

### POL-025 · RULED · 2026-11-07 · alternative translations
When a source gives more than one translation of a sentence into the same
language, they all live **in the same `<S>` block** as multiple TRANSL
elements, with all but one carrying `ver="alt"`. V085 enforces this and V084
restricts the value; the XSD does not and cannot express either. Do not drop
the extra readings (Puyuma-Teng audit found 7 lost) and do not create
duplicate S blocks for them.

`ver="alt"` is **not** confined to the S level — MontgomeryTexts, RauDong and
WakelinTexts use it on W and M, which is correct.

**`kindOf` on a TRANSL is a different axis and is not interchangeable with
`ver`.** It is meaningful only at W and M level, where a TRANSL carries a
gloss: `original` is the source's own gloss, `standard` a standardized one.
On an S-level TRANSL — a free translation — there is no such axis and the
attribute carries no information (V151). Glosbe currently carries 4,157
such S-level `kindOf` attributes; V151 ships SOFT rather than HARD until
they are remediated.

In a dictionary headword entry, each sense after the first is a `ver="alt"` TRANSL.

Alternatives written with a slash inside one translation (`s/he`, `a/the`,
`if/when`) are alternative translations too: one TRANSL per reading, all but
the first `ver="alt"`. A slash can also be ordinary text (a list, a fraction,
a URL), so the check stays SOFT (V122) and each split is made case by case.
Maintainer ruling, 2026-11-07: *"There should not be slash alternatives in a
translation. Any test has to be soft rule (slashes might appear for other
reasons). But generally this should result in alternative translations."*

### POL-026 · RULED · 2026-08-10 · optional material in examples
A source sentence with optional words — `x y (z)` — becomes **two S
blocks**: `x y` and `x y z`. Care at conversion time: the gloss tier of
the `x y` block must not contain z's gloss (and its W/M tier must not
contain z), and each block's translation must match its own variant.

### POL-027 · RULED · 2026-08-10 · alternatives in examples
A source sentence offering alternatives — `Sally likes x / y / z` —
becomes **one S block per option**, never a single block with the slashes
retained. Same care as POL-026: each block's glosses, W/M tier, and
translation reflect only its own option. (V121/V122 flag leftover
parens/slashes; unresolved slash alternatives in published FORMs are the
symptom of skipping this rule.)

### POL-028 · RULED · 2026-10-16 · variant FORMs

A **variant reading** is written `ver="alt"` on a FORM
whose `kindOf` names its tier — `kindOf="original" ver="alt"` is a variant of
the original tier, `kindOf="standard" ver="alt"` of the standard. This is the
same shape TRANSL has used since POL-025, and the allowed values share one
allowlist (V084 for TRANSL, V156 for FORM). `kindOf="alternate"` is
deprecated: it names no tier, so a variant written that way cannot say which
base it varies from and cannot be transliterated. It stays schema-valid only
until the published FORMs using it are migrated, and V157 (SOFT) flags it.

- A tier carrying any variant must carry **exactly one FORM of that `kindOf`
  without `ver`** — the base the variants vary from (V149 HARD). **A tier may
  carry several variants**; it may not carry several bases, because then no
  variant knows what it varies from. Each variant must satisfy two independent
  conditions against its own tier's base (V150 SOFT):
  1. **Overlap** — it must overlap the sibling highly, or, where both forms
     are too short for overlap to be measurable, simply be short.
  2. **Proportion** — neither form may be more than twice the length of the
     other. A spelling variant does not double a word's length.

  Proportion is a separate test because overlap alone cannot catch it: a
  short form paired with a long one shares a short member, and a short-form
  exemption written against the shorter string would wave it through.
  Proportion catches *disproportionate* pairs specifically — it does not
  close every hole the short-form exemption opens. Very short pairs (the
  shorter form at or under 2 characters, the longer at most twice that) are
  exempt from both conditions by design and rely on review, not on either
  test, to catch a mismatched pair. The operative thresholds live in V150,
  deliberately not here, so they can be tuned from evidence without a
  re-ruling.
- **Variants are derived along with their tier.** `standardize.py` produces the
  standard tier's base from the original tier's base and each standard variant
  from the corresponding original variant, so a variant is machine-owned on the
  standard side exactly as the base is (POL-002).
- **The variation may span the whole form.** A one-letter word alternating
  `a`/`u` (WakelinTexts `Kwaway/S2W3`) is as valid a variant as a letter
  changing inside a longer word. Nothing requires the variation to be
  word-internal.
- A competing **lexeme** for the same meaning, or a different gloss, is not
  a variant; per POL-027 it becomes its own `S` block, named the same way
  as the optional-material case below. Latham-1862 carries 5 such cases,
  all Babuza-Favorlang; they are tracked for remediation.

  **Whether a second reading is a competing lexeme is a judgement about
  the source, not a string-similarity test** (maintainer, 2026-09-10).
  V150 measures overlap and proportion, and it is a useful prompt — it
  flagged exactly the six Latham pairs a human then classified, and none
  of the two it left alone — but it decides nothing. Two readings a source
  offers as alternative pronunciations of one word stay a variant however
  little they overlap; two words for one meaning become separate blocks
  however much they do.
- Variants may sit at S, W or M, and belong on the node that actually
  varies. A word-list corpus whose `S` is a word is the S-level case.
- **Optional material is resolved by scope.** What forces a separate `S`
  block is not whether the variation sits inside a word, but whether the
  **sentence's word inventory changes, or the glossing does**. A whole
  optional *word* — `x y (z)` — changes the W tier and the gloss alignment,
  so it becomes two `S` blocks (POL-026), the second taking the first's id
  plus `-opt`. An optional *morpheme* becomes separate `S` blocks **when the
  source glosses it, so the two readings would be glossed differently**:
  Seediq-Chang's `h-(um)-uwa` is `huwa` 怎樣 or `h-um-uwa` 怎樣-AF, and NTU
  Bunun's `kangavas(=an)` is `kangavas` 'mango' or `kangavas=an`
  'mango=MED.NOM'. A variant FORM has no W or M tier of its own, so it
  cannot carry the second gloss. In the maintainer's words (2026-10-15):
  *"differences in morphemes necessitate different sentence blocks only if
  they are glossed and would result in different glossing. Basically, I
  want the glossing to be clear."* Everything else — optional letters inside
  a single morpheme, a whole short word alternating `a`/`u`, and an optional
  morpheme in data whose words carry no glosses (Blust's Thao dictionary
  examples, the Utrecht word list) — becomes a `ver="alt"` variant FORM on
  the node that varies, never a second sentence. Neither mechanism leaves
  parentheses in a published FORM, except as below.

  **WakelinTexts' parentheses are not optional material** (maintainer,
  2026-10-15). The article's key defines `( )` only as "in data, probable
  discrepancy", so `puken-(en)`, `manuyung-(e)`, `(u)m-lavi` and the rest
  are neither split nor variants: *"The parentheses should be retained in
  the original tier, removed in the standard tier. ... The reason is that
  while the author was uncertain, we do not have anything else to go on."*
  Retained in the **sentence FORM only**: *"sentence FORM only, not the Ws
  or Ms."* Words, morphemes and the standard tier keep the bracketed
  letters without the brackets. This is the one exception to the rule that
  no published FORM keeps parentheses.
- **Naming the extra blocks.** Wherever one source cell or sentence yields
  more than one `S` — optional material above, or a competing lexeme — the
  first block keeps its published id and the second takes that id plus
  `-opt`. A **third** reading and beyond carry their reading number:
  `-opt3`, `-opt4`, and so on (maintainer, 2026-09-10). There is no
  `-opt2`: the second block is the common case and stays unnumbered, so
  the ids already published do not move. One convention covers both
  mechanisms because the question a reader asks of the id is the same —
  *which block of a split is this?* — and not *why was it split?*, which
  the FORMs and glosses answer.

  These are published identifiers the moment they merge, so POL-037
  applies to them: an `-opt` id is never renumbered afterwards, and a
  later-discovered third reading takes `-opt3` rather than shifting
  anything.
- ILRDF_Dicts: where the source prints an alternative in parentheses in both the
  sentence and its translation, the sentence MAY be kept as printed (maintainer ruling 2026-10-16).

### POL-065 · RULED · 2026-11-30 · dictionaries and word lists
**A file that is a word list or dictionary list carries `dictionary="yes"` on
its `TEXT`, and each entry names its root in three optional `S` attributes:
`original_root`, `standard_root` and `root_id`.**

- `TEXT/@dictionary` has one allowed value, `yes`. It is present when the file's
  `S` elements are dictionary entries (headwords and derived forms with their
  definitions) and absent on every other file.
- `S/@original_root` is the root, as printed in the source: the orthography of
  the `original` FORM (POL-001).
- `S/@standard_root` is that same root in FormosanBank's common standard
  orthography: the orthography of the `standard` FORM (POL-002). Like the
  standard FORM it is derived from the original, never written by hand.
- `S/@root_id` is the `id` of the `S` that is the root's own entry.
- **Every root has an `S`.** If the root is a headword, `root_id` is that
  headword's id. If the source prints the root with no entry of its own, the
  root still gets an `S`, with a FORM and no TRANSL.
- **A root's own entry may have a root that points elsewhere.** An entry the
  source gives no root to but which is the root of other entries is its own
  root: its `original_root` and `standard_root` are its own FORMs and its
  `root_id` is its own id. An entry the source gives no root to and which is
  the root of no other entry has no root attributes. Maintainer (2026-12-11):
  *"An entry the source gives no root to but which is the root of other entires
  is its own root."*
- **Several roots** for one word are listed in each attribute, separated by
  commas, in the same order.
- **Homographs are not each other's root.** Entries with the same form
  (including entries made by splitting out the senses of one form) each have
  something else as their root or are their own root.
- **Affixes do not get entries.** An affix that the source names as the root of
  other entries keeps its entry.
- **A bound form that has an entry carries `bound="yes"` on its `S`.** A bound
  form is one that does not occur as a word by itself: a bound root, or another
  bound form the dictionary gives an entry. The attribute is for dictionary
  files only and has one value, `yes`. An entry whose FORM begins or ends with
  a hyphen, or is wholly in angle brackets, must carry it (V170); a bound form
  the source marks some other way (Blust prints a bound root between bars)
  carries it with no hyphen added. Maintainer (2026-12-11): *"Let's add a
  "bound" attribute specifically for dictionary XMLs. ... This also means our
  validator can be updated: - and <> are allowed in headwords only if they are
  tagged as bound."*
- **Set phrases are allowed as headwords in dictionaries.** An entry of several
  words that the source lists as an entry is an entry like any other, with
  root attributes (maintainer, 2026-12-10: *"Rules: set phrases are allowed as
  headwords in dictionaries."*).
- **A source's example sentences and its word list go in separate files.** A
  dictionary that also prints example sentences (in its entries or in an
  accompanying grammar sketch) is published as one or more `dictionary="yes"`
  files for the entries and separate files, without the attribute, for the
  sentences.

Maintainer (2026-11-30): *"for dictionary corpora (the word lists themselves),
we are going to add a two new optional XML properties to the S, which are
original_root and standard_root. It should be obvious what goes in here. We are
also adding a new optional property to the XML root ("TEXT"), which is
"dictionary" and has the value "yes" when the XML is a word list / dictionary
list, rather than example sentences. (This also means that example sentences and
word / dictionary lists should go in separate XMLs)."*

Maintainer (2026-12-01): *"We have optional attributes in dictionary XMLs:
original_root: the root, as printed in the source; standard_root: the root,
standardized; root_id: the S id for the root entry itself. If the root is a
headword already, then it is straightforward to enter the root_id. Note that for
that headword (the one that is the root), it may have its own root, pointing
elsewhere. That's fine. However, if that headword was not given a root in the
source, its root should be set to itself (it's own original and standard FORM
text, and its own id). If there is no headword, there should still be an S, it
just won't have a TRANSL. Its root should be set to itself. Where the dictionary
provides multiple roots for the same word, these will be listed separated by
commas within the attributes. That should elicit a soft validator warning so
that we are aware. Having a few of these in a dictionary is just what it is.
Having a lot of them would result in some concern."* And (2026-11-30): *"Ruled
for dictionaries, including this one: Affixes do not get entries."*

The attributes are declared in `QC/validation/xml_template.xsd` (POL-053).
`standardize.py` derives `standard_root` from `original_root` on every run, by
the same steps as the entry's standard FORM. The rules, all for
`dictionary="yes"` files only:

- V165 (HARD): a root attribute or `bound` outside a `dictionary="yes"` file;
  a `standard_root` or `root_id` with no `original_root`.
- V167 (HARD): the root exists. Every id in `root_id` is the id of an `S` in
  a dictionary file of the same corpus (any file with `dictionary="yes"` under
  the corpus's `XML/` folder; a record in a file of sentences or phrases is
  never a root, and never counts as the root's exact spelling), that `S`'s
  original FORM is the matching root in `original_root`, and the two lists
  have the same length. A root never has a space: a multi-word phrase is
  never a root (the space after the comma between two roots is not part of
  either). The root and the FORM are compared without
  segmentation markup (`-`, `<`, `>`); capitals count. A corpus whose source
  writes ordinary words with a capital can set
  `V167_root_match_ignores_capitals`, with a reason, in its
  `CodeAndDocs/qc_settings.json` (first case: the ILRDF dictionaries, Truku):
  a root that differs from its entry only in capitals then passes, except
  that a capital the language's orthography lists as a letter of its own
  (Kavalan `R`, Saisiyat `S`) is never ignored, and that capitals decide
  when both spellings are entries of the same language. A corpus whose
  source names a root with or without a glottal mark its entry has can set
  `V167_root_match_ignores_glottal_marks`, with a reason, in the same file
  (first case: the ILRDF dictionaries): a root that differs from its entry
  only in `'` or `^` then passes, except that the exact spelling decides
  when both spellings are entries of the same language. Which entry such a
  root is linked to is decided in the corpus's build, by meaning; the check
  does not judge it.
- V168 (SOFT): the root is not inside the form. Compared after removing
  hyphens, stress accents and infixes in angle brackets; the message says
  whether the root is within one letter (inserted, deleted or replaced) of a
  substring of the form.
  A root also counts as inside the form when it breaks into two pieces that
  are both in the form, in order, with no more than two letters between them
  (an infix). Maintainer (2026-12-16): *"So if the root is a substring of the
  headword OR the root can be broken into two pieces, each of which are
  substrings of the headword with no more than two letters between them, the
  pass."*
- V169 (SOFT): an entry with several roots.
- V170 (HARD): an entry that has the markup of a bound form (an original FORM
  that begins or ends with a hyphen, or is wholly in angle brackets) and is
  not tagged `bound="yes"`.
- V171 (HARD): a homograph as root: an id in `root_id` that names a different
  `S` with the same original FORM as the entry.

Maintainer (2026-12-01), on homographs: *"homographs (which includes entries
created by splitting out different senses of the same form) should either have
something else as their root or themselves as the root. They should not have
*each other* as a root. That's something to put in a validator"*.

Maintainer (2026-12-01), on these rules: *"proposing this be new validators for
dictionaries, with a) being hard, and b) being soft"*, where a) is *"does the
root actually exist in the dictionary"* and b) is *"is the root a (not
necesarily proper) substring of the form? If not, is it within one character
edit of being a substring?"*

Not followed yet by the dictionaries already published: none carries
`dictionary="yes"` or a root attribute. Extending the rule to them is a to-do
(maintainer, 2026-11-30: *"a todo is extend this to other dictionaries in our
corpus"*).

### POL-066 · RULED · 2026-11-30 · voice on a word
**A word's FORM may carry an optional `voice` attribute**: the FORM of a `W`,
or the FORM of an `S` that is a single word and has no `W` tier (a dictionary
entry). On the
`kindOf="original"` FORM it is the voice (focus) code the source itself gives
the word (`AF`, `pf`, `OF` …). On the `kindOf="standard"` FORM it is one of
`AV`, `PV`, `LV`, `OV`.

- **Where the source gives the word more than one voice, the whole cluster is
  written.** On the standard FORM the voices are joined by `/` when they are
  alternative readings of the word (`AV/PV`: one or the other) and by `.` when
  they all apply to the one word (`AV.LV`), the same two signs as in the
  standard gloss tier. A reading that names no voice contributes nothing.
  The original FORM writes the source's codes with the same two signs
  (`AF/PF`, `AF.LF`), and `apply_gloss_standard.py` converts each code and
  joins them the same way. A label in a cluster that the table does not convert
  to one of the four is kept as the source has it, beside the voices
  (`使役.受事` becomes `使役.PV`); a value with no voice in it gets no standard
  `voice`.
  Maintainer (2026-12-10), on labels that do not name a single voice:
  *"Standardize and then write the whole voice cluster."* and *"we'll have to
  have the validator accept slash alternatives and ; alternatives."*

- It is set **only where the source glosses or labels the word's voice**. It is
  never inferred from an affix or from the word's shape. Maintainer
  (2026-11-30): *"Only explicitly add focus when the entry has focus glossed by
  author. Don't infer."*
- The standard value is derived, not written by hand: `apply_gloss_standard.py`
  looks the original code up in the corpus's gloss conversion table (the same
  rows that convert the code inside a gloss) and writes the result on the
  standard FORM. A code the table does not convert to one of the four leaves the
  standard FORM without the attribute.
- The mapping is per source. The same letters mean different things in
  different sources (`RF` is the `-an` voice, LV, in Ferrell's Paiwan and the
  fourth voice, OV, in the NTU corpus), so a code is never mapped by its name
  alone.
- V166 (HARD): `voice` only on the FORM of a `W` or of a single-word `S` with no
  `W`; on a standard FORM only `AV`, `PV`, `LV` or `OV`, or a cluster joined by
  `/` or `.` of at least one of them and labels that the original FORM's
  `voice` has at the same place.

Maintainer (2026-11-30): *"Ws have an optional `voice` attribute that can be set
to the voice code as in the original (if kindOf="original") or to one of AV, PV,
LV, or OV (if kindOf="standard"). Standardization of glossing will need to
standardize that attribute, too. XML documentation and tests and shared tooling
will need to be updated accordingly."* Asked where the attribute sits, since a W
has no `kindOf`: *"Agreed, put it on FORM."* And, when a W inside each
single-word dictionary entry made its file look partly word-segmented (V148):
*"Let's have the attribute on the S's FORM instead."*

### POL-067 · RULED · 2026-11-30 · subdialect on FORM and TRANSL
**A FORM or TRANSL may carry an optional `subdialect` attribute**: the variety,
within the file's dialect, that the form or translation is from.

- `TEXT/@dialect` still names the file's FormosanBank dialect. `subdialect`
  names something narrower inside it: a village's speech, or one of the named
  sources a dictionary draws on.
- **It is used only where the same dialect has several subdialects.** A file
  whose dialect has a single source carries no `subdialect`.
- The value is the source's own name or mark for that variety, defined in the
  corpus's README. There is no controlled list.
- A dictionary that draws on several dialects is published as **one file per
  FormosanBank dialect**. Alternative forms and translations inside one record
  are all from that file's dialect; `subdialect` says which variety each is from.
- A file that uses the attribute writes it on **every** FORM and TRANSL.
  `standardize.py` gives each standard FORM the `subdialect` of the original FORM
  it is derived from.
- An S that the source gives to two or more varieties of the file's dialect is
  one S whose subdialect lists them all, comma-separated
  (`subdialect="太巴塱,馬太鞍"`).
- An S that the source gives to no single variety (for example a term it marks
  as general to several dialects) carries no `subdialect`, even in a file that
  uses the attribute.

Maintainer (2026-11-30): *"We can add an optional 'subdialect' attribute that
specifies what subdialect a particular alternative is from (optional in general,
required for the Ferrell dictionary)."* Choosing one file per dialect label:
*"Alternatives within a single file should be from the same FormosanBank
dialect. So only Central subdialects within Central. And we label the subdialect
on every FORM and TRANSL."* And on where it is used: *"Subdialects are only used
when the same dialect has multiple subdialects."* On an S from two varieties
(2026-12-15): *"If separate dialects, then one S each. For same-dialect, they
should just specify both subdialects in their subdialect attribute."* On an S
that the source gives to no single variety (2026-12-15): *"B. No subdialect, and
amend POL-067"*; for unmarked entries: *"B. No subdialect on unmarked entries"*.

The attribute is declared in `QC/validation/xml_template.xsd` (POL-053). No
validator rule checks it.

### POL-068 · RULED · 2026-12-14 · recordings directly under TEXT
**An `AUDIO` directly under `TEXT` is a recording of the whole file.** It may
sit beside sentences when it is their recording, i.e. the file's `S` are its
transcript (e.g. Wild-Lehmann-Kanakanavu's stories); they may also carry clips of
their own, which is why V173 is SOFT. A recording that belongs to no sentence (a leftover clip, or the clip
of a sentence that was removed or split) goes in a file of its own beside its
source file, `<name>_untranscribed.xml`: its `TEXT` copies the source file's
attributes, its `id` adds `_untranscribed`, and it holds only `AUDIO` elements.

Maintainer, 2026-12-14: *"well then they should be in different files. We
previously had files that just contained untranscribed audio. An <AUDIO>
attached to the XML root is assumed to cover the whole file. That's a thing to
fix."*

Enforced as SOFT finding **V173** (`file_audio_beside_sentence_audio`) in
`validate_xml.py`.

### POL-069 · RULED · 2026-12-15 · items that are the same across languages
**An S or W that is the same item as an S or W in another language, dialect or
corpus carries an optional `swadesh_id`, and every one of those items carries
the same value.** A word-list slot recorded in 42 dialects, or a sentence of a
text translated into several languages, is one item with one identifier,
whatever the files' own `id`s are.

- **The identifier records the source's own claim.** It goes only on items that
  the creator of a resource explicitly marked as equivalents across languages or
  dialects: the same slot of a word list, the same item of a lesson, a
  dictionary's own cross-reference. FormosanBank never assigns one by matching
  items itself, and never links items of one source to those of another: each
  set comes from one source.
- Values are `<set>:<key>`, where the key is the source's own key wherever the
  source has one (e.g. `epark-vocabulary:05-07`, the item code in the ePark
  vocabulary's audio URLs).
- Every value is a row of `QC/validation/swadesh_registry.tsv` (`swadesh_id`,
  `set`, `label`), listed once; each set is a row of
  `QC/validation/swadesh_sets.tsv` (`set`, `corpora`, `key_source`,
  `description`). A new set, or a new item in one, is added there first.
- Several items in one file may share a value (e.g. the alternatives of one
  vocabulary entry, split into separate S). A dialect that lacks an item simply
  has no S carrying its value.
- An item the source makes the equivalent of different items under different
  meanings carries one value for each meaning, comma-separated (as the roots of
  POL-065), so that the items of one meaning are not joined to those of
  another. Each value is registered and checked on its own.
- The translations of the items sharing a value should agree: in at least one
  language, at least 80% overlap with that language's most common translation.
  Each language is compared only with itself; text in Chinese, Japanese or
  Korean script counts characters, other text counts words; English leaves out
  to/a/an/the/be/of and anything in parentheses; the shared units are divided
  by the shorter of the two translations.

Maintainer (2026-12-13): *"Let's start a bankwide-mechanism for parallel
corpora. There will need to be a registry in FormosanBank QC: a list of unique
identifiers. We'll need an optional attribute for any S or W that can contain
an identifier. All items in any language that are undestood to be
cross-linguistic/-dialect equivalents should share the same value for that
identifier."* *"We will obviously need validators on uniqueness."* *"Mandarin
or English translations of parallel items should be highly similar (>80%
overlap). This is a soft warning."* He approved the design (registry, sets
list, `set:key` values, the three checks below) on 2026-12-13, and named the
attribute on 2026-12-15: *"OK, let's use `swadesh_id`. Go ahead and build
it."* On what it claims (2026-12-15): *"The swadesh_id is a claim that the
creator of some resource explicitly marked two or more items as being
cross-language/dialect equivalents. We make no assumptions about whether these
match other items in other source!"* On the measure (2026-12-15, decision
page): chose *"B. Divide by the shorter translation"*, note *"But drop
to/a/an/the/be/of and parentheses from English."*; and *"Every translation
language, each compared with itself"*.

Enforced as HARD **V174** (`swadesh_id_registered`) in `validate_xml.py`, and by
`validate_swadesh.py`: HARD **V175** (`swadesh_registry_valid`, each id listed
once as `<set>:<key>` with a known set and a label) and SOFT **V176**
(`swadesh_translations_agree`, an item none of whose translations reaches
80%). V176 compares items across the whole bank.

### POL-070 · RULED · 2026-12-30 · changing how a word is cut into morphemes
**When FormosanBank should carry a word cut into morphemes differently from how
the source writes it (uncut where the same word is cut elsewhere, or cut in a
different place), the change is made by a row in the corpus's parse register
and by nothing else**: not by a table of source cells, a gloss-fix table or a
hand edit.

- The register is one tab-separated file per corpus,
  `Glossing/ParseRegister/<Corpus>.tsv`. The shared tool
  `QC/glossing/apply_parse_register.py` applies it as a step of the corpus's
  build, before standardization. A row changes the original tier: the word's
  FORM, the word's glosses and its morphemes. The standard tier follows through
  the usual tools.
- Each row gives the file, the word's id, the word and glosses it expects to
  find, the word and glosses it writes, and its basis (the maintainer's words,
  or the counts of the cut twin). The build stops if a row no longer matches
  what it expects.
- The source's uncut spelling is recorded in the word's FORM `notes`.
- **This is an interim arrangement.** The layout cannot yet let the standard
  tier differ from the original in how a word is cut; see the GitHub issue
  "The standard tier cannot differ from the original tier in how a word is cut
  into morphemes".

Maintainer, 2026-12-30: *"for now we're going to have to edit the original tier
and then let it percolate through standardization. This should be through a
separate register. This mechanism needs to be documented with a policy (the
policy to use this special register when changing the parse itself). However,
this is a short-term solution. I want a github issue describing this problem,
and noting that we want to be able to preserve the original source as much as
possible (other than typos) and our current layout doesn't allow the
standardized form to drift too much from the original form."* The wording above
is the draft he approved the same day (decision page, card "The policy
wording": *"Use this wording"*; the register's place: *"Glossing/ParseRegister/
&lt;Corpus&gt;.tsv and QC/glossing/apply_parse_register.py"*).

For an uncut word whose cut twin is found by search, the test he set
(2026-12-30): *"the cut form must be at least 3 tokens and at least 5x more
common than the uncut form"*, counting only cut tokens whose gloss matches the
uncut word's, with the meanings judged and not matched by spelling; where the
cut twins are cut in different places under the same gloss, *"simply use the
more common split"*.

---

## 4. Process

### POL-030 · RULED · 2026-06-15 · reproducible hand edits
Every hand edit to published XML must be reproducible: recorded in
`CodeAndDocs/manual_edits.xml` (via `capture_manual_edits.py`, re-applied
first in the pipeline by `apply_manual_edits.py`) or by a committed script.
Direct XML edits without a record are not acceptable — they are lost on
regeneration. Standard-FORM/PHON tiers are never hand-edited (POL-002/003).
Records that no-op at apply time are **kept** with a salient warning;
`apply_manual_edits.py --prune` removes them — an explicit maintenance
action for when the upstream build has genuinely absorbed the fix
(ruling 2026-08-10).

### POL-031 · RULED · long-standing · corpus development
New corpora are developed in per-corpus dev repos and ported into
`Corpora/` only after QC. See CLAUDE.md §Development workflow.

### POL-032 · RULED · 2026-06 · audio statistics
`statistics/audio_durations.csv` is the source of truth for audio seconds;
CI only reads it. Refresh on demand via `refresh_audio_stats.py` /
`update_audio_stats.py`.

### POL-033 · RULED · 2026-08-10 · warnings sidecars
`cleaner_warnings.csv` / `standardize_warnings.csv` are **per-run reports**,
not stable artifacts: they are rewritten by each run, never committed, and
never treated as cumulative logs. (Requires the append-mode fix in
`CleanerWarnings.write_csv`; see 2026-08-10 QC test plan, Task 1.)

### POL-034 · RULED · 2026-08 · registry consistency findings
Cross-file registry checks (`standards.csv`, `dialects.csv`, orthography
profiles, conversion-table headers) report **SOFT** findings, not HARD
failures — registries may be legitimately out of sync mid-migration. Only
structural unreadability (file missing/unparseable) is HARD.

### POL-035 · RULED · 2026-08-10 · pre-correction baselines
When automated corrections first touch a corpus's published XML, what
guarantees we can still see (and reproduce) the uncorrected state depends
on the corpus type:
- **Regenerable corpora** (a reproduction pipeline exists in
  `CodeAndDocs/` — e.g. Glosbe): nothing extra. Each pipeline run
  self-corrects from source; the pipeline *is* the baseline.
- **Non-regenerable corpora**: before corrections are **first** applied,
  snapshot the pristine pre-correction XML into that corpus's
  `CodeAndDocs/` as the reproduction baseline, and document the snapshot
  in the corpus README.
No real corpus data has been corrected yet, so this is a per-corpus step
at the time the pipeline actually runs (i.e. during the regeneration
sweep). Backstops either way: git history, and a committed correction
log. Source ruling: `feature/quote-glottal-classifier`'s
quote-glottal-correction spec (its `'`→`"` rewrite is the first
non-self-correcting mutation of the original tier). Companion to
POL-030, which covers *hand* edits; this covers *automated* corrections.
**Reconciled at merge (2026-08-10):** original-tier rewrites are logged
as `c031` (corrected `'`→`"`) and `c032` (stranded-repair) rows in a
dedicated, durable **`quote_corrections.csv`** (append-only across runs;
commit it after correcting runs) — distinct from `cleaner_warnings.csv`,
which stays an ephemeral per-run report per POL-033 and carries only the
`c030` ambiguity flags.

### POL-036 · RULED · 2026-08-11 · gloss standardization is additive
Original source glosses are **preserved as written** (in
`TRANSL[@kindOf="original"]` at M/W level). Standardizing a gloss — e.g.
normalizing a source's idiosyncratic label to a Leipzig-style code — never
overwrites the original: it is recorded as a *separate*
`TRANSL[@kindOf="standard"]` alongside it. Made explicit from the GitBook
XML-format page's long-standing instruction ("Original source glosses
should be preserved. A standardized gloss can be added as a separate
kindOf='standard' translation"); companion to POL-001's source-fidelity
guarantee, applied to the gloss tier.

### POL-062 · RULED · 2026-08-12 · W/M-level translations are not cleaned
`clean_xml` normalizes S-level `TRANSL` text but deliberately leaves
**word- and morpheme-level `TRANSL` (gloss) content alone**. Rationale:
those tiers are not used for machine translation — they are read by
humans — so the extra material a source packs into a gloss (etymology,
root notes, dialect comments, alternative spellings, parenthetical
asides) is *information to keep*, not noise to strip. A gloss that reads
`"bring, AV. The root is kacu 'bring'."` stays exactly as the source
wrote it. Consequences: parentheses, slashes and prose inside W/M
glosses are not defects (V121/V122-style findings on gloss text are
review material at most), and gloss standardization remains additive
(POL-036) — a normalized code is added as a separate
`TRANSL[@kindOf="standard"]`, never by rewriting the original gloss.
Raised by: the 2026-08-12 Yedda review, where `clean_xml` was observed
to skip W/M TRANSL repo-wide; that behavior is intended, not a bug.
*(Numbered 2026-10-15. Ruled 2026-08-12 and drafted as POL-041 on branch `work/b3-yedda`, which never
reached main; POL-041 was later assigned to W-tier presence.)*

### POL-037 · RULED · 2026-08-12 · stable public identifiers
Published identifiers are **stable**: a `TEXT/@id` must never collide with
(or be reused from) an already-published `TEXT/@id`, and S/W/M ids —
unique within their file — are not renumbered once published. Rationale:
external users cite and align against these ids, and the manual-edits
mechanism (POL-030) keys its records by sentence id — renumbering
silently orphans both. Regeneration pipelines must therefore produce the
same ids run over run; an id scheme change is a breaking change to
announce, not a cleanup. Made explicit from the id rules implicit in the
GitBook XML-format page.

**The rule is not** "ids never
change" — it is **do not change them without a compelling reason, and if
you do, be very careful about what the change breaks.** Tidiness is not a
compelling reason: when reworking a published sentence, **keeping the
original numbering with gaps is preferred over renumbering** (e.g. a
sentence that loses two words keeps `W1 W2 W5 W8` rather than being
resequenced `W1…W4`). Beyond external citation, the concrete breakage is
internal:
`manual_edits.xml` records are keyed by id (S id, and the W/M ids inside
the recorded block), so an *upstream* id change — a parser tweak that
renumbers words, a re-split sentence, an intake script that reorders —
silently invalidates the matching hand edits. `apply_manual_edits.py`
will then either no-op (the record's id no longer exists) or apply to
the wrong sentence, and because the pipeline's step 0 legitimately
no-ops on already-edited XML (POL-030), a broken record is **hard to
distinguish from a healthy one**. When an id change is genuinely
warranted: state the reason, list every changed id in the corpus README,
re-capture any affected `manual_edits.xml` records against the new ids,
and verify `apply_manual_edits.py` still reports the expected edit count
(not a silent rise in no-ops).

### POL-038 · RULED · 2026-08-11 · data files change only via code
XML files and raw scrape files are **only ever modified by committed
code** — a pipeline script, a recorded `manual_edits.xml` applied by
`apply_manual_edits.py` (POL-030), or a one-off script committed to
`CodeAndDocs/`. Never by hand and never ad hoc (including "quick"
interactive edits during audits or reviews): a non-code edit is not
reproducible and is silently destroyed on regeneration. This applies to
published `XML/`, to raw scrapes under `CodeAndDocs/`, and to POL-035
pre-correction snapshots alike (a snapshot defect is fixed by a committed
script run against the snapshot, not by editing it). Raised by: the
2026-08-11 Group 1 sweep review.

### POL-039 · RULED · 2026-08-11 · no data tables hidden in code
Lookup tables and other data that critical steps depend on are **never
hardcoded inside a python file**. Expose them as human-readable CSV/TSV/
XML in a prominent, documented place (repo-root registries —
`languages.csv`, `dialects.csv`, `standards.csv` — or `Orthographies/`)
and load them from there, through exactly one loader. Raised by the ISO
639-3 map drift: four separate hardcoded copies of the code→language
table had diverged (`bzg` present in one, `pzh` in another).
Implemented by: `languages.csv` + `QC/corpus_counts.load_language_codes`
(the other three copies now import from it).

### POL-040 · RULED · 2026-08-12 · language identity registry
`languages.csv` (repo root) is the canonical registry of ISO 639-3 code →
language name; every consumer loads it through
`QC/corpus_counts.load_language_codes` (POL-039). Its `Language` values
use the same spellings as `dialects.csv` and `standards.csv` — the three
registries name languages identically. Consistency is checked by
`validate_registries.py` (V150: every language has a standards.csv row;
V155: dialects.csv↔languages.csv naming, unique lowercase ISO codes;
SOFT per POL-034). Adding a language = one `languages.csv` row, plus a
`standards.csv` row (blank scheme until a standard is designated) and
`dialects.csv` rows if multi-dialect. Documented for end users on the
GitBook "Formosan Dialects" page.

### POL-041 · RULED · 2026-09-03 · W-tier presence
The W tier asks the same question as the M tier (POL-023) one level up,
and gets the same answer at the level of the file: a corpus with **no**
word segmentation has **no W level at all**, which is the normal state
for most of the bank and never a finding. But a file where *some*
sentences carry a W tier and others do not is an **incomplete
segmentation pass**, and the unsegmented sentences are reported.

An `S` with no `FORM` is never counted: an untranscribed-audio shell has
no text to segment, and V010 already reports it.

**Why the file, not the sentence** — the opposite of the POL-023
amendment, deliberately. V144 can be per sentence because a parsed
sentence announces itself (a W with two or more M children, or an M FORM
differing from its parent W FORM). A sentence with **no W announces
nothing at all**: there is no per-sentence signal that distinguishes
"not segmented yet" from "not segmented, by design". Only the presence
of segmented siblings in the same file makes the omission legible, so
the file is the unit of judgement.

Enforced as SOFT finding **V148** (`v148_W_less_S_in_segmented_file`) in
`validate_xml.py`, aggregated per file. SOFT because a partly segmented
file is a work-in-progress, not a defect in what it does contain.

Scope consequence for **V060** (W-count vs word-count, `validate_glosses.py`):
V060 compares counts, so it now applies only where a W tier exists — it
skips a file with no W anywhere, and skips an individual `S` with no W
inside a partially segmented file. Whether a sentence *ought* to have a W
tier is this policy's question, not V060's. Previously V060 fired once per
sentence on every sentence-only corpus, reporting a missing tier as a
count mismatch "due to normalization or spelling". Raised by:
`codex/qc-sentence-only-gloss-noise` (2026-06-25), which fixed the
sentence-only half but not the partially segmented half.

---

## 5. Rights

### POL-042 · RULED · 2026-09-05 · every published TEXT
Every published `TEXT/@copyright` is **exactly one of the values in
`rights_vocabulary.csv`** (repo root, joining `languages.csv`, `dialects.csv`
and `standards.csv` as a registry per POL-039): a Creative Commons licence, or
`public domain`. Exact match, not a pattern — a sentence that *mentions* a
licence is not a licence declaration, and free text admits errors no reader
catches (`CC NC-BY` shipped in RauDong across 20 files). Where a value names no
version it is 4.0.

**Granted versions are kept (2026-10-16).** Where a rights holder granted a
specific earlier or ported licence version, that version is kept as granted and
added to the vocabulary rather than mapped to 4.0 (Virginia_Fey_Dictionary:
`CC BY-NC 3.0`; Safolu-Amis-Dictionary: `CC BY-NC-SA 3.0 TW`). The "no version
means 4.0" rule applies only when the grant names no version.

**No exceptions.** A corpus whose rights cannot be expressed as one of these
values is not published in FormosanBank, however genuine the permission behind
it. Permission that does not amount to a licence is recorded in the corpus
README (POL-044), not in `@copyright`.

**One licence per corpus.** Per-item rights variation within a corpus is not
representable and is deliberately not designed for; the case does not exist
today. Implemented by: V160 (`copyright_present`) and V161
(`copyright_in_vocabulary`), both HARD, in `QC/validation/rules/rights.py`.

### POL-043 · RULED · 2026-09-05 · existing rights claims
An existing rights claim in published XML is **never removed or weakened on the
grounds that the reviewer could not find its evidence.** Permission evidence is
held by the maintainer, not in this repository, so its absence here proves
nothing. A reviewer who doubts a claim escalates to the maintainer; only a
*positive* finding — the source says otherwise, or the grant is known not to
exist — justifies a change.

Rationale: in the August 2026 RE-PORT batch five pull requests replaced a
Creative Commons licence with bespoke permission prose, each reasoning from an
absence (#165, #167, #174, #179, #181). #167 was overturned by the maintainer,
who held the correspondence the reviewer could not see. A single cautious
judgement propagates to every `TEXT` in the corpus — 100 files for #167, 16 for
#179 — and is expensive to reverse.

### POL-044 · RULED · 2026-10-18 · rights documentation and merge review
**Documented.** Each corpus README carries a `## License` section (layout in
POL-055) with two structured lines and prose beneath:

```
**License:** CC BY-NC 4.0
**Rights source:** <grantor>, <YYYY-MM-DD>; evidence: ask maintainer
```

The licence must equal the corpus's `@copyright`; the date is when permission
was granted or last confirmed. `evidence: ask maintainer` rather than naming a
system — the evidence store may change, the instruction to a reader will not.
The prose explains where the right came from and is required but unchecked.

**Interrogated at merge.** Any change to a corpus's licence, in either
direction, fails `.github/workflows/rights-comparison.yaml`, which compares the
head against the base ref exactly as `token-comparison.yaml` does. There is no
committed baseline — a baseline is redundant state that can itself drift, and a
merge check already has both sides available. A legitimate change lands by
explicit maintainer override, which is deliberately the hardest step in the
mechanism. There is no label-based bypass; the friction is the control
(maintainer, 2026-09-05).
Implemented by: `QC/validation/rights_delta.py`,
`tests/corpora/test_readme_sections.py` (the `rights` check, using
`docs/tools/readme_layout.py`), and `docs/tools/manage_corpus_pages.py check --strict`.

### POL-045 · RULED · 2026-09-05 · audio rights
**Audio inherits the XML licence.** Audio published for a corpus carries that
corpus's `@copyright`; audio for a corpus that is not published in
`Corpora/` is not licensed for reuse. The licence is therefore **never recorded
separately**: `audio_permissions.json` stores only what cannot be derived —
repositories, `access`, `status`, corpus mapping, and the approval pointer —
and a loader resolves the licence from the corpus XML and the Hugging Face slug
from `rights_vocabulary.csv`.

Rationale: the rule was already stated in two places (`AUDIO-PERMISSIONS.md`,
and `publication_rule` in the JSON) and already true in fact — all 22 audio
sources matched their corpus XML, the only exceptions being the two private
development repositories, which correctly carry no licence. Storing the derived
value meant every rights change had to be made twice, and
`validate_hf_audio.py` needed a `license_family()` helper to paper over the two
spellings.

---

## 6. Development

Section 4 governs what may be done to the data. This section governs **the code
that does it, and how changes to that code are reviewed.** Its recurring theme
is that thirty-odd corpora built thirty-odd different ways cost more than they
save: every fork of a shared behaviour is a rule that has to be re-audited,
re-explained, and re-fixed once per corpus.

Rights entries with a development bearing live in section 5 and are not
repeated here: **POL-043** (never weaken an existing rights claim from absence
of evidence) and **POL-044** (licence changes are interrogated at merge).

### POL-046 · RULED · 2026-09-05 · processing code
**Shared tools first; corpus-specific processing code is a last resort.**
The order of preference for any cleaning, standardization, phonology, or
repair step is:

1. **Use the existing shared tool as it is** (`QC/cleaning/*`,
   `QC/utilities/*`). If an existing flag does the job, use the flag.
2. **Extend the shared tool.** If the behaviour is right for the bank but the
   tool cannot yet express it, change the tool — and add the test. A behaviour
   that one corpus needs, several usually need.
3. **Write corpus-specific code only when the behaviour is genuinely unique to
   that corpus.**

**Initial parsing is the standing exception.** Turning a particular PDF, DOCX,
scrape, or database dump into the original tier is inherently
source-specific; `generate_xml.py` is expected to be corpus-local and needs no
justification. Everything downstream of it does.

Rationale — this is a guard against forking, not a style preference. The
2026-09-05 pipeline audit found the same downstream behaviours reimplemented
per corpus: five mutually incompatible ways of invoking `standardize.py`, three
ways of passing an orthography to `add_phonology.py` (including omitting it),
and corpus-local reimplementations of cleaning that the shared cleaner already
performs. Each fork is a place where a bank-wide ruling silently fails to apply.

**At merge**, corpus-specific code that duplicates shared behaviour is a
review finding: either fold it into the shared tool, or record in the corpus
README why the shared tool cannot serve.

### POL-047 · RULED · 2026-09-05 · reproduction pipeline
Every published corpus has **one entry point, with one name and one canonical
step order.**

```
CodeAndDocs/
  refresh_source.sh     # optional — scrapes/fetches source into CodeAndDocs/.
                        #   Only where the source can be re-fetched. Never
                        #   invoked by generate_xml.sh.
  generate_xml.sh       # THE entry point: source -> published XML/.
    1. generate_xml.py            # corpus-local; builds the original tier
    2. QC/cleaning/apply_manual_edits.py   # optional; no-op when absent
    3. QC/cleaning/clean_xml.py
    4. QC/utilities/standardize.py
    5. QC/utilities/add_phonology.py
```

**Where manual edits sit relative to the cleaner is not forced** (maintainer,
2026-09-05). Both orders are in use and both are fine; before is mildly
preferable, because the cleaner then normalizes the hand-entered text along with
everything else. Two things about step 2 *are* constraints, and they are what the
order has to respect:

- **It runs on fresh pre-manual build output.** `apply_manual_edits.py` is not
  idempotent — re-run over already-applied XML it prunes its own records as
  no-ops (`QC/README.md`, "Discipline"). Whatever the position, nothing before
  it may have already applied the edits.
- **It runs before `standardize.py` and `add_phonology.py`.** An edit record
  carries no standard FORM and no PHON, so both are regenerated from the edited
  original. A corpus that repairs the original tier late must re-run steps 4 and
  5 afterwards, as NTUFormosanCorpus does.

`apply_manual_edits.py` (shared, POL-030) is for one-off human judgement; a
corpus-local `apply_manual_corrections.py` is for *systematic, source-derived*
rules and belongs after step 5, not in place of it.

Four properties the entry point must have:

- **Idempotent.** Re-running over a clean checkout leaves `git status` empty.
  Achieve it by restoring a POL-035 snapshot or by building into a staging
  directory and installing — never by mutating published `XML/` in place with
  no baseline. This is also what lets a non-idempotent step like
  `apply_manual_edits.py` sit inside an idempotent pipeline: it never sees its
  own previous output, because the run starts from a fresh baseline.
- **Self-contained** — see POL-048, and POL-052 for recording which
  tool version built the published bytes.
- **Build only.** Validators do not run inside `generate_xml.sh`. Put them in a
  separate `validate.sh` if the corpus wants a committed QC run; a build that
  cannot complete because a validator fails cannot be used to investigate the
  failure.
- **Complete.** A corpus whose XML changes but which ships no script that
  produces that XML violates POL-038.

**Deviation is permitted, but is not silent.** Extra steps, a missing step, or
a different order are all legitimate for real reasons — several corpora
correctly have no `standard` tier and therefore no steps 4–5. The requirement is
that the deviation is **stated in the corpus README and interrogated at merge**,
not discovered later by an auditor. State it with a line beginning
`**POL-047 deviation:**` so it is findable; `Corpora/HundredPaiwanStories` is
the worked example (its QC reports are published artifacts and its build gates
on them, so its validators stay inside the build by design).

**Enforced, in part**, by `tests/corpora/test_generate_xml.py`: the entry point
exists under the canonical name and is executable, no older entry point survives
beside it, it is self-contained (POL-048, no deviation clause), it runs no
`QC/validation/`, and the shared steps it does call are in canonical relative
order — all static, all cheap. Corpora that predate this entry are listed in
`generate_xml_pending.txt` at the repo root (tracked in [#345](https://github.com/FormosanBank/FormosanBank/issues/345)); the list
only shrinks, and a new or re-ported corpus is never added to it. **Idempotency is not covered** — that
needs the build actually run, which is too expensive for every corpus on every
pull request, so for now it is a reviewer's job.

Raised by the 2026-09-05 pipeline audit: across 33 corpora on `main` and in open
PRs there were eight entry-point conventions (`make_xml.sh` ×16,
`reproduce.sh` ×11, two corpora with no build script at all) and twelve
distinct step orderings, with nothing in this file, in `QC/README.md`, or in CI
constraining any of it. The shape above is the existing plurality, not a new
invention.

### POL-048 · RULED · 2026-09-03 · reproduction inputs
**A published corpus rebuilds from a FormosanBank checkout alone.**
Dev repos are permanently private and inaccessible to everyone but the
maintainer, so a build that reads one is not reproducible by anybody who has the
published data. The pinned `Formosan-*` dev-repo commit is **provenance
metadata, never a build input.**

Concretely, `generate_xml.sh` must not require: a second clone pinned to a
particular commit, a private reference repository, a gitignored `Private/`
directory, or environment variables naming any of those. Everything the build
reads is committed under that corpus's `CodeAndDocs/` or in the shared repo.

Maintainer ruling, 2026-09-03: *"We want to retain the reproducibility **within**
the main FormosanBank repo. Dev repos are permanently private so not accessible
to others."* Raised by the RE-PORT batch, where builds required
`FORMOSANBANK_AUTHORITY` pinned to a specific commit, `VALIDATOR_ROOT`,
`FORMOSANBANK_QC_ROOT`, and in one case a private reference repository — and by
a build that hard-exited without a `CodeAndDocs/Private/` source file.
A commit pin also self-invalidates: it refuses to run against the repository it
lives in as soon as `main` advances.

**Recording a commit is not the same as depending on one.** POL-052 requires
every corpus to record the FormosanBank commit its published XML was built
against; what this entry forbids is treating that record as a build input.

### POL-049 · RULED · 2026-09-05 · pull-request scope
A pull request that ports or reworks one corpus **does not change shared
code.** Changes to `QC/`, `tests/`, `POLICIES.md`, repo-root
registries, `requirements.txt`, or `.github/workflows/` belong in their own pull
request, reviewed on their own merits and merged first.

Rationale: a shared-code change buried in a 3,000-file corpus diff is not
reviewed, and it silently couples merge order. In the RE-PORT batch one PR was
the sole carrier of a new `standardize.py` flag that its own build script
depended on; another was the sole carrier of a `corpus_counts.py` change; a
third carried a policy entry, a data-loss fix, its test, and a dependency pin
that would all have been lost had the competing PR for the same corpus landed
instead. Repo-wide edits were bundled into single-corpus PRs at least five times.

**This does not conflict with POL-046 step 2.** Extending a shared tool because
one corpus needs it is encouraged — it just happens in its own pull request,
merged first, so the extension is reviewed as a shared-tool change and the
corpus PR that depends on it cannot become its sole carrier.

### POL-050 · RULED · 2026-11-09 · superseding a ruling
A merged decision is reversed **explicitly or not at all.**
A change that undoes something previously ruled and merged must say so in its
commit message and pull request (and in the maintainer's decision log), cite
the commit or POL entry it supersedes, and give the reason. This file itself
states only the current policy (POL-064). Rediscovering the
old behaviour and reinstating it as though it were new is not a reversal, it is
drift.

Rationale: two pull requests reintroduced `standard` tiers that merged commits
had deliberately removed, neither mentioning the earlier decision. Separately,
two merged rulings on where `apply_manual_edits.py` runs contradicted each
other for three weeks, and five corpora implemented one and two the other —
resolved only by POL-047 above.

### POL-064 · RULED · 2026-11-09 · policies state only the current rule
**This file states what each policy is now.** It keeps no historical
information about old versions of a policy: no amendment notes, no superseded
wording, no "formerly" or "until" passages. When a policy changes, its text is
rewritten to the new rule and its date becomes the date of the new ruling; what
changed and why is recorded in the commit message and pull request, as POL-050
requires. Maintainer quotes that ground the current rule stay; quotes about
earlier versions go.

Maintainer (2026-11-09): *"New policy: do not retain historical information
about old versions of policies. Policies should only state what the policy is
now."* On recording reversals in the commit, the pull request and the decision
log instead of here: *"Agreed."* On keeping the quotes that ground the current
rule: *"Sure."*

### POL-051 · RULED · 2026-09-05 · removing published content
Removing published content — sentences, words, morphemes, translations, audio
elements — is **disclosed in the pull request with a count and a reason**, and is
interrogated at merge. Silence is the finding, not the
deletion: deletions are often correct, and several were.

The mechanism already half exists. `.github/workflows/token-comparison.yaml`
compares token counts across a merge and `rights-comparison.yaml` compares
licences (POL-044); the same shape extended to element counts would make this
checkable rather than a review convention. In the RE-PORT batch one PR removed
144,436 `AUDIO` elements, 126,239 `W` elements, and every original `PHON` tier;
another removed 1,968 translations. Three of the batch's twenty-four PRs
disclosed their removals.

In force now as a review convention; extending the comparison workflows to
element counts is the mechanism that would make it checkable rather than
remembered.

### POL-052 · RULED · 2026-10-18 · tool provenance
**Record which tools built the published XML; rebuild with the current ones.**

**Never pin.** A build always uses the current FormosanBank checkout and only *records* the commit; it never checks, enforces or refuses on a FormosanBank commit or on the checkout's state. A pin found anywhere is deleted, not moved to a newer commit. Maintainer, 2026-11-29: *"The builds should ALWAYS use the most recent FormosanBank checkout. The should NEVER EVER EVER EVER EVER EVER run on an old version. Why on Earth is still still coming up? We only record what was used to build. That's it. Nothing else. We do not pin. Ever ever ever ever ever. Write that anywhere and everywhere you can so it never happens again."*

Each corpus records the FormosanBank commit its published `XML/` was last built
against, in **`CodeAndDocs/provenance.json`** — one fixed path, one fixed shape,
so the record is machine-readable and can be checked:

```json
{
  "_note": "The FormosanBank commit this corpus was built against. Provenance only — the build does not read this file.",
  "formosanbank_commit": "3a3c47c220520113f747e6a2d441494000e13c4b",
  "built": "2026-09-05"
}
```

`formosanbank_commit` (a full 40-character SHA) is required; `_note` and `built`
are optional. The corpus README's **`## Reproduction and processing`** section
(under `### How to reproduce`) **links to the file** rather than repeating the
SHA, so there is one copy to keep current. A SHA transcribed into prose is a
second copy that drifts.

**Enforced** by `tests/corpora/test_provenance.py`: the file must exist, parse,
and carry a well-formed commit, and the README must link it. Corpora that
predate this entry are listed in `provenance_pending.txt` at the repo root
(tracked in [#346](https://github.com/FormosanBank/FormosanBank/issues/346)) — a list that only ever shrinks, and that a new or rebuilt corpus is never added to.

**The record is documentation, never a gate.** `generate_xml.sh` runs with the
tools in the checkout it is invoked from — normally `main` at HEAD — not with
the recorded commit. On a mismatch it **notes the difference and continues**;
it does not refuse to run, and it does not go looking for another checkout.
A build that exits because the surrounding repository is not at the recorded
commit violates this entry and POL-048, and self-invalidates the moment `main`
advances. `Corpora/Song-Kanakanavu-Grammar` has the intended shape — one
`git rev-parse HEAD`, one note to stderr, and the build proceeds. A build script
that reads `provenance.json` to compare against, rather than hard-coding the SHA
a second time, is better still.

**Why record it at all, if it does not constrain the build.** Because it is what
makes a rerun's diff readable. Shared tools change, and when they do, every
corpus built before the change will produce a diff on its next rebuild that has
nothing to do with why it was rebuilt. The 2026-09-04 `add_phonology.py` stress-
accent fold left **9,355 committed PHON tiers across nine corpora** that no
longer match what a rebuild produces; nothing is wrong with any of them, but the
next person to rerun one of those pipelines meets a large unexplained diff. The
recorded commit answers the question that diff raises — *did I cause this, or did
the tools move underneath me?* — and turns it into a `git log` on `QC/`.

**Reproducing the exact published bytes** at the tool version that produced them
is always possible by checking out the recorded commit; that is the record's
other use. It is deliberately not the default, because pinning corpora to the
tool versions they were born with is how a bank of thirty-odd corpora ends up
with thirty-odd behaviours (POL-046).

**Consequence for review:** `provenance.json` is updated in the same pull
request that rebuilds the corpus. A rebuild that leaves the old commit in place
is a stale record, which is worse than none — it asserts a correspondence
between the tools and the bytes that no longer holds.

### POL-053 · RULED · 2026-09-08 · XML attributes are a closed, documented set
Every attribute a FormosanBank XML file may carry is declared in
`QC/validation/xml_template.xsd` and carries an `xs:annotation/xs:documentation`
stating its meaning and allowed values.

The schema declares no `anyAttribute`, so an undeclared attribute already
fails `validate_xml.py`. This policy names that as a deliberate guarantee
rather than an accident of the schema: **the attribute set is a whitelist.**

`QC/validation/ATTRIBUTES.md` is generated from the XSD by
`attributes_catalogue.py` and is never hand-edited, on the same terms as
`RULES.md` (POL-039 — derived, not retyped).

**Adding an attribute requires four things:** an XSD declaration, an
`xs:documentation` annotation, a regenerated catalogue, and a policy entry.
`tests/validators/test_attributes_catalogue.py` enforces the first three;
review enforces the fourth. No attribute is added ad hoc.

### POL-054 · RULED · 2026-11-07 · waiving a HARD finding
A HARD finding that a human has read and accepted is recorded in the
corpus's **`CodeAndDocs/qc_waivers.tsv`** — one fixed path, tab-separated,
columns `rule_id`, `file` (relative to the corpus `XML/`), `location`,
`reason`. A waiver reclassifies the finding HARD → **WAIVED**: it stays in
the findings CSV and in the printed summary, and stops failing the build.
Nothing is ever hidden.

Four constraints, and they are the entry:

- **A reason is mandatory.** Empty, whitespace, or a leftover `TODO` is
  rejected. The reason is the only part a tool cannot generate, which is
  exactly why it is the part that counts.
- **A waiver that matches nothing does not fail the run.** Fixing a finding
  must never cost a second edit to the waiver file: the risk this mechanism
  guards against is a *new* HARD finding, not a disappearing one, and a check
  that fails the build when you repair data is a barrier pointed the wrong
  way (maintainer, 2026-09-09). Spent rows are tidied on request with
  `waivers.py prune`, the POL-030 `--prune` shape — an explicit human action,
  never a gate. The residual risk is narrow and accepted: a spent waiver
  would silently cover a *different* finding arriving later at the same
  `(rule, file, location)`.
- **No wildcards.** Exact `(rule_id, file, location)` only.
- **Only judgement rules may be waived** — `WAIVABLE_RULES` in
  `QC/validation/_waivers.py`, today `{G001, V129, V145, V172}`. A structural finding (schema,
  ids, tier relationships) states a fact about the XML that is fixable by
  definition, so a waiver there is always the wrong tool. Adding an id to
  that set is a policy decision made in its own pull request.
  V145 is waivable because it stays HARD and each waiver covers one file and
  states its reason (maintainer, 2026-11-07: *"add V145 to the waivable
  rules"*). V172 (frequent hyphens with no M tier) is waivable because a
  hyphen can be the source's spelling or a syllable divider; it was made
  waivable inside the pull request that adds it (maintainer, 2026-12-12,
  asked whether to do it there or in a separate pull request: *"Inside the
  V172 PR"*). G001 (the signs `- = ~ < >` of a word must match those of
  its gloss) is waivable because a source may gloss a segmented word in prose
  that carries no signs; it was made waivable when the gloss validator began
  to run it (maintainer, 2026-12-25: *"For Yedda's blog, they are all
  waived."*).

`python QC/validation/waivers.py propose --csv <findings.csv>` appends the
mechanical half (rule, file, location) as `TODO` rows for a human to justify;
there is deliberately no flag that supplies a reason. `waivers.py prune`
drops rows whose finding is gone, scoped to the files the run covered.
`waivers.py report` prints every waiver in the bank, because waivers scattered
across thirty `CodeAndDocs/` directories are invisible in aggregate.

**Adopting waivers blocks nothing.** A corpus with no `qc_waivers.tsv` is
untouched: same findings, same severities, same exit code. Waivers are opt-in
per corpus and only ever move a finding *out* of HARD, so merging the
mechanism cannot turn an existing pull request red.

**Why this rather than a smarter rule.** The founding case is V129: POL-016
excludes source-ungrammatical examples at intake, so a `*` surviving into a
published FORM is notation — usually a Neogrammarian reconstruction label.
Teaching the validator to tell the two apart was considered and rejected: the
only available signal is position, and a reconstructed *word* (`*qaCay`) is
shaped exactly like the ungrammaticality marker in the NTU Rukai `*(malra)`
incident (POL-017). Only a human reading the source can separate them, so the
mechanism records the human's decision instead of guessing at it.

**Relationship to `compare_findings.py`.** That gate is relative — on a pull
request it blocks only HARD fingerprints absent from the changed file's base
version, so a pre-existing finding is invisible forever with no record that
anyone looked. Waivers are the absolute complement: they say *why* a finding
is accepted. As corpora adopt them, the "block only new" scoping can give way
to "block anything unwaived", which is the goal stated in that workflow's own
header.
Implemented by: `QC/validation/_waivers.py` (applied in `_report.py`, so all
finding-based validators get it), `QC/validation/waivers.py`,
`tests/validators/test_waivers.py`. First user: `Corpora/SEALS33`, whose
corpus-local `check_hard_findings.py` this replaces (POL-046).

### POL-055 · RULED · 2026-11-09 · corpus documentation
**One document per corpus: its README.** Each corpus is described once, in
`Corpora/<corpus>/README.md`; the documentation site renders that file as the
corpus page (registered in `docs/site/corpus_pages.csv`). Its sections, each
once, in this order (maintainer, 2026-10-18):

```
# <Corpus name>
## Languages and dialects       (say so when the source does not record the dialect)
## Source                       (brief description of the source; audio here)
## Statistics                   (the site inserts the generated table here)
## How to cite
## License                      (POL-044's two lines, then the evidence or where to find it)
## Notes and caveats
## Reproduction and processing
### How to reproduce            (usually two .sh files; links provenance.json, POL-052)
### What each step does         (blow by blow through the scripts)
```

**Notes and caveats** holds the known limitations, source defects, unresolved
data problems and caveats a user needs *before* using the corpus — OCR artifacts
left in place, missing audio, hand edits, orthography assumptions, and import
decisions not everyone would agree with. It does not include descriptions of
bank-general rules, the decision-making process, standard OCR-correction
processes, etc. In general, nothing should be added automatically without
clearing it with the maintainer. Notes and caveats are only updated when
requested by the maintainer or suggested by an agent and approved by the
maintainer. Most corpora should have fewer than 5 notes and caveats; updates to
a corpus that have more than 5 notes and caveats should result in a discussion
of why it has so many. Write `None known.` when there are none; the section is
never simply absent.

**What it is not.** Not process history, not a changelog, not the QC findings
list. It is the short set of things that would mislead someone who compared this
corpus with another without knowing them. `Corpora/Huteson-Rukai-Survey` is the
worked example: a dialect whose source does not record schwa, and a source that
writes word-final vowels double.

Maintainer, on the layout (2026-10-18): clicked "Approve these headings and the
three amendments"; on this section (2026-11-08): *"Notes & Caveats is really
meant to tell the user about decisions we made that they might disagree with, or
decisions that if they don't know about might result in their misinterpreting
what they are looking at."* The paragraph above is the maintainer's wording
(2026-11-08 and 2026-11-09).

Implemented by: `docs/tools/readme_layout.py` (the layout),
`tests/corpora/test_readme_sections.py` (the `structure` check; legacy READMEs
in `readme_sections_pending.txt`, tracked in [#347](https://github.com/FormosanBank/FormosanBank/issues/347)), `docs/tools/manage_corpus_pages.py check
--strict` (in `tests.yaml`), and the `port-corpus-in` `README.template.md`.

### POL-056 · RULED · 2026-09-09 · conversion tables
A conversion table (`Orthographies/ConversionTables/<Language>_<Scheme>_113.tsv`)
is a **set** of rules, not a sequence. `standardize.py` stages every rule through
a placeholder, longest source first, so **the order of rows does not matter** and
**a rule's output is never matched by another rule.**

This is what makes the digraph-first idiom hold: `Puyuma_MinEd` writes
`ll → ll` to shield `ll` from `l → lr`, and that works whichever row comes
first.

**Shield; do not hop.** A table that wants `g → ng` without turning `ng` into
`nng` writes the shield (`ng → ng` ahead of `g → ng`). Routing through a spare
symbol (`ng → ɟ`, `g → ng`, `ɟ → ng`) is neither needed nor available, since a
rule's output is never revisited.

**Two cell values are read specially and mean different things.** `NA` means the
letter does not occur in that dialect and is **not a rule**; an **empty** cell is
a rule that **deletes** the matched string (Bunun `w`/`j`, Saisiyat `’`,
Tsou `w`, Wakelin `?`).

**Both consumers read an empty cell the same way** (ruled 2026-09-09).
`validate_conversion_table.py` reports each rule that deletes a letter as a
`deletion`, and distinguishes the two cases
that matter: a deletion the target orthography **cannot** write is the only
answer available, while one it **could** have written is a real loss to review.
The distinction found one — `Yami_Wakelin_113` deletes `?`, and Ortho113 Yami
writes that phoneme as `'`. Deletions never block, and
`run_conversion_table_checks.py` surfaces the reviewable ones in its
phoneme-level section so a deletion is not invisible in aggregate.

Enforced by `tests/utilities/test_standardize_rule_application.py`, which asserts
that **every rule in every committed table produces exactly its own
replacement** — the sweep that found the 17. Documented for users on the
documentation site's `standardize.py` page under "How rules are applied".

### POL-058 · RULED · 2026-09-11 · orthography checks need a standard
**A language with no standard orthography gets no orthography check.** Where
`standards.csv` leaves `standard_orthography` blank, a build neither extracts an
orthography profile nor compares one, and a corpus README says so instead.

Three languages are blank today — **Babuza-Favorlang, Pazeh and Siraya** — and
they are exactly the three with no inventory under `QC/validation/reference/`,
which holds the other sixteen. That is not a coincidence to be fixed: there is
nothing to compare these varieties against, because the project has not
standardized them. `validate_orthography.py` already behaves correctly, skipping
each with `WARNING: No reference orthographic info found ... Skipping`, and
producing no findings.

What the rule removes is the step before it. Extraction still runs, writing an
`orthographic_info` pickle and six PNGs per dialect that nothing then reads —
cost with no verdict at the end of it, and a QC report whose "orthography"
section means only that the question was not asked.

**This is a judgement about the language, not about the tooling**, which is why
it lives here and not in a build convention: whoever ports a historical variety
already knows there is no standard to check against, and the answer should not
depend on their remembering to omit a step. A corpus that skips the check states
it in its `Notes and Issues` section (POL-055), because a user comparing corpora
needs to know the difference between *checked and clean* and *not checked*.

The rule follows the registry, so it needs no maintenance: give a language a
standard orthography in `standards.csv` and build its reference inventory, and
its corpora start being checked. Raised by Latham-1862, whose build ran
extraction for both its varieties and got two skips for it.

### POL-059 · RULED · 2026-09-11 · published corpus layout
**Published XML lives under `XML/` at the corpus root, in a directory named for
its language.**

```
Corpora/<CorpusName>/
  XML/                      <- the only place published data lives
    <Language>/             <- the languages.csv `Language` value, not the ISO code
      *.xml
```

Two rules, and both are about being findable:

- **`XML/` is a directory at the corpus root.** Everything else under the corpus
  — scripts, raw scrapes, POL-035 snapshots — is `CodeAndDocs/`, which no tool
  reading published data may enter (POL-035, and
  `corpus_counts.is_reproduction_path`).
- **Every published XML has a directory named for its language somewhere on its
  path below `XML/`.** The name is the `Language` column of `languages.csv`
  (POL-040) — `Babuza-Favorlang`, not `bzg`; `Truku` and `Seediq` as separate
  directories, since the ISO code `trv` does not distinguish them.

**Extra levels are fine, above or below.** A corpus with sub-corpora puts them
above — `ePark/XML/qing_jing_zu_yu.../Saaroa/`, `NTUFormosanCorpus/XML/Stories/`
— and a corpus that subdivides a language puts that below —
`Safolu-Amis-Dictionary/XML/Amis/Safolu/`, `Siraya_Gospels/XML/Siraya/Matthew/`.
What is required is that the language directory is *on the path*, not that it is
the immediate child of `XML/` or the immediate parent of the files.

**Why a convention and not just a preference.** `orthography_extract` selects
files by matching the language name against the **directory path**, so the
layout is already load-bearing: a corpus that departs from it is silently
skipped rather than reported. The convention is otherwise kept exactly — across
all 14,571 published files, every path that names a language agrees with that
file's `xml:lang` and `dialect`, with no exceptions.

**Every published corpus conforms.** Two did not when this was written, and
both were corrected in the same pull request — 108 pure renames, no file
content touched:

| corpus | files | how it departed | now |
|---|---:|---|---|
| `HundredPaiwanStories` | 100 | XML sat directly in `XML/`, no language directory | `XML/Paiwan/` |
| `Glosbe` | 8 | ISO codes — `XML/{ami,tay,trv,xsy}/` | `XML/{Amis,Atayal,Truku,Saisiyat}/` |

Note `trv` → `Truku`, not `Seediq`: the ISO code covers both and the `dialect`
attribute on that file says Truku. Reading the code alone would have filed it
wrongly.

There is no pending list here, unlike POL-047 and POL-052, because the rule
costs a `mkdir` and a `git mv`. **Glosbe's open re-port, PR #180, still carries
the ISO-code layout and must be rebased onto this.**
