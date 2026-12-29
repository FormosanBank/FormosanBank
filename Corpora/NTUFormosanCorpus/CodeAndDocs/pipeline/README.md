# Rebuilding NTUFormosanCorpus from source

The JSON files under [`../grammar/`](../grammar/), [`../sentence/`](../sentence/)
and [`../story/`](../story/) are this corpus's starting point. Nothing is
scraped, so there is no refresh step — those JSONs *are* the source, and
everything in `../../XML/` is derived from them by this directory.

```bash
source ../../../../.venv/bin/activate
../generate_xml.sh                 # the corpus entry point (POL-047): all three subcorpora
./build_subcorpora.sh grammar      # or sentences | stories: one subcorpus only
```

`../generate_xml.sh` runs `build_subcorpora.sh all` (and would re-apply a
`../manual_edits.xml`; there is none, then writes the standard gloss tier and applies `../gloss_fixes.tsv` with `apply_gloss_fixes.py`). `build_subcorpora.sh` writes `../../XML/{Grammar,Sentences,Stories}` from scratch
(each subcorpus is built in a temp dir and installed only on success), and
is idempotent — rerunning it is safe and should produce byte-identical XML.

## What runs, in order

Each subcorpus goes through four phases.

**A. Builder — JSON → XML.** One script per subcorpus, sharing its helpers
with `pipeline_grammar.py`:

| subcorpus | builder | steps |
|---|---|---|
| Grammar | `pipeline_grammar.py` | 1–17, 19, 21, 22 |
| Sentences | `pipeline_sentences.py` | 0–5, 7–11, 14, 15, 18 |
| Stories | `pipeline_stories.py` | 0–5, 7–11, 14–16, 18 |

`--list-steps` on any builder prints the numbered step list with a one-line
description of each. The numbers are *creation* order, not application
order; `--steps` selects which run, and `build_subcorpora.sh` pins the sets above.

**Readings (POL-028, POL-026).** Inside the Sentences and Stories builders, `pol028.py` turns a record with
a glossed optional morpheme (`kangavas(=an)`) or an optional phrase (`(nau tu)`) into one sentence per
reading — base id, `-opt`, and `-opt3`/`-opt4` when a record has both — each with its own word and
morpheme tiers; per-reading translations and notes ruled by the maintainer are in `pol028_readings.tsv`.
Optional letters inside a morpheme stay one sentence with a `ver="alt"` FORM (step 14).

**Audio timing grafts.** `audio_timing_grafts.tsv` (written by `make_audio_timing_grafts.py`) gives three
stories whose text NTU publishes untimed the time spans of NTU's timed transcription of the same text;
the Stories builder applies it before the story's zero point is computed, and fails if a record
already has timing.

**B. Repairs.** `QC/cleaning/clean_xml.py` from the bank (for Sentences and
Stories followed by `restore_quote_exemptions.py`, which puts back glottal
letters the shared quote cleaner took for quotation marks, listed in
`quote_cleaner_exemptions.tsv`; ruling 2026-10-16), then the
per-subcorpus repair scripts in [`../scripts/`](../scripts/) — infix
notation, optional parentheticals, annotation codes, clitic boundaries, and so
on. Grammar and the two flat subcorpora use overlapping but not identical
chains; `build_subcorpora.sh` is the authority.

`repair_translation_parentheticals.py` is **not** run. It encodes a completed
human review of 453 candidate translations plus a SHA-256 of that population,
and no corpus state now yields it (the published corpus yields 0, this build
140), so it can never fire. Its job — moving transcriber and translator
commentary out of the translation text and into `@notes` — is done at build
time instead by `utils.extract_notes`, which handles every parenthetical span,
ASCII or fullwidth, anywhere in the string. The ~60 "naturalistic elaborations"
that review chose to keep inline are not preserved; that is accepted.

**C. Tiers.** `resolve_slash_alternatives.py` (competing readings →
`kindOf="alternate"`), `drop_punctuation_morphemes.py`,
`drop_punctuation_words.py` (a word written only with punctuation is deleted,
with its token in the sentence FORM; ruling 2026-10-18), `drop_speaker_label_words.py`
(a multi-speaker label such as `Y,M:` likewise; it runs after the words are
numbered, so no other id moves) and
`apply_prune_and_mirror.py` (see "Word and morpheme tiers" below),
`join_clitic_words.py` (a clitic the source wrote as a word of its own is joined
to its host, `pan =a`; the pairs are rows of `clitic_word_joins.tsv`; the
clitic's W id is withdrawn and no other id moves; a row with sign `-` joins a
word NTU typed in two cells, `ta` + `-qanas-an`, in the sentence FORM too),
`remove_morpheme_glosses.py` (the words listed in `morpheme_glosses_removed.tsv`
keep their word gloss and lose their morpheme glosses),
`mark_original_glosses.py`, `align_ids.py` (keep ids stable against the
published corpus, per POL-037), then `run_standard_and_phon.sh`, which
builds the standard tier and both PHON tiers against **Ortho94** — the
orthography the NTU source documentation declares. (Earlier processing
declared Ortho113; see the header of that script.) Between the standard tier
and the PHON tiers it runs `apply_standard_word_splits.py`, which writes the
word divisions in `standard_word_splits.tsv` into the standard sentence tier
only (7 sentences where NTU's text joins two words its glosses separate;
ruling 2026-10-16).

**D. Unknown markers → `<UNCLEAR/>`.** Last of all (for Sentences, after
`split_two_renderings.py` and `dedupe_bunun63.py`), `mark_unclear.py` writes
NTU's own "unknown" markers as the schema's `<UNCLEAR/>` element (rulings
2026-10-17): an untranscribed word (`X`, `XX`, `XXX`, `XXXX`) in the sentence
FORM and PHON, and in the word's FORM, PHON and `X` gloss, with the word's `M`
removed; a word or morpheme gloss that is only `?`, `??` or `???`; a `?` piece
inside a longer gloss (`banana-??` → `banana-<UNCLEAR/>`, `?<PFV>` →
`<UNCLEAR/><PFV>`; POL-061); a sentence translation that is only `?` or `XXX` is
removed; and a sentence that is nothing but `<UNCLEAR/>` loses its word tier.
Rulings 2026-10-18: an untranscribed word's FORM is a bare `<UNCLEAR/>`, without
the punctuation NTU attached; a word written `X` whose gloss is something else
(`FS`, `PART`, `father`, ...; 13 words) gets `<UNCLEAR/>` as its FORM, keeps its
PHON and real glosses, has a `??` gloss written `<UNCLEAR/>`, and has no `M`
(POL-021; maintainer, 2026-11-11); and an `X` run that is part
of a word gets `<UNCLEAR/>` for that part only (`mi-XX,` → `mi-<UNCLEAR/>`, 7
words; the sentence token `我的XX在XX那邊` → `我的<UNCLEAR/>在<UNCLEAR/>那邊`). It
runs after `run_standard_and_phon.sh` because the
shared `standardize.py` and `add_phonology.py` read `FORM.text`: given a FORM
holding `<UNCLEAR/>` they would transliterate, or phonologize, only part of
it. Every change is listed in `logs/unclear_<Subcorpus>.tsv`.

Then `strip_word_punctuation.py` deletes punctuation from every word and
morpheme FORM (ruling 2026-10-18: "Punctuation shouldn't be in W FORMs or M
FORMs anyway. Delete everywhere in NTU."). Sentence FORMs keep theirs. What
counts as punctuation is decided per language in `../word_form_characters.tsv`,
which lists every character other than a letter or digit found in a word or
morpheme FORM: `delete` (`,` `.` `!` `?` `"`), `keep` (`'`, the glottal stop in
every NTU language's Ortho94/Ortho113 table but Seediq's, and the markers `-`
`=` `<` `>` `~` `∅`), `final`, punctuation removed only at the end of a FORM
because the same character inside a word is not (`.` in Atayal `asi.ki.na` or
Tsou `Lao.Jia`; ruling 2026-10-18, "all approved."; a `?` straight after `-` or
`=` is a Rukai unknown morpheme, `pa-pacay-?`, and stays), or `hold`, where the
character is not clearly punctuation in that language (Seediq `#` and `'`,
Kanakanavu `／`). Held characters stay, every occurrence, until the maintainer
rules. A character
the table does not list stops the build. A FORM that would be left empty (a
Bunun word written only `,`) is left as it is. Changes are listed in
`logs/word_punctuation_<Subcorpus>.tsv`.

**E. Mandarin speech.** After the markers, for Stories,
`translate_mandarin_speech.py` gives each record of Mandarin speech the
builder split off (original FORM noted "Mandarin speech (code-switch), split from the
sentence it was transcribed in…"; 44 records, all in dialog5) a `TRANSL
xml:lang="zho"` holding its own text, `<UNCLEAR/>` included, inserted as text so the
rest of the file is unchanged. It is idempotent.

**After the build: the grammar's word list.** `../generate_xml.sh` runs
`split_word_list.py` on `XML/Grammar` as its last step, after the standard gloss
tier. It moves the records of each grammar's appendix 2 (ids `A2_…`, a vocabulary
list) out of `<Language>.xml` into `<Language>_wordlist.xml`, which copies the grammar
file's `TEXT` attributes, adds `_wordlist` to its id and carries `dictionary="yes"`.
The records are cut out as text from the files as published (the gloss steps rewrite
every file they change, and these records have no glosses), so every record keeps its
bytes. It is idempotent.

Then `move_misattributed_audio.py` reads `misattributed_audio.tsv`: recordings NTU gives
to two different words (two in Sakizaya's appendix 2). It removes the `AUDIO` from the
record the clip numbering says is wrong, and lists the recording directly under the
file's `TEXT` as untranscribed audio. The edits are made as text; it is idempotent.

## Word and morpheme tiers

What the build does when the word or morpheme tier cannot stand, and why. All
three rules are maintainer rulings, recorded in the decision log.

- **Punctuation-only morphemes** (`drop_punctuation_morphemes.py`, ruling
  2026-09-28). A false start written with its punctuation (`ta-,`) splits into a
  morpheme whose form is `,`. In a multimorphemic word, an unglossed
  punctuation-only morpheme is deleted. A glossed one, when fewer segments are
  glossed than there are segments, is deleted and its gloss shifted onto the
  segment after it. If no segment follows it, or no unglossed segment follows to
  absorb the shift, it is left and reported in
  `logs/punctuation_morpheme_escalations_<subcorpus>.tsv`. The word's FORM keeps
  its punctuation: that is source text. A `=` in front of the deleted piece stays
  in the morpheme tier, on the morpheme before it: `na=,` (a clitic whose host
  was cut off) keeps the morpheme `na=`, as the corpus writes such a clitic, and
  V066 (a W's `=` must reach one of its Ms) holds.
- **Word tier withdrawn** (`apply_prune_and_mirror.py`, ruling 2026-09-08). A
  sentence whose word tier does not account for its sentence form loses its W
  elements.
- **Unreconcilable morphemes rebuilt, unglossed** (`apply_prune_and_mirror.py`,
  ruling 2026-09-09: "regenerate the Ms from the W's segmentation and do not
  include glosses in the Ms"). This is judged word by word. A word whose
  morphemes cannot be reconciled with its form and gloss gets one M per piece of
  its own segmented FORM, with no glosses: the segmentation is real data, but no
  confirmed morphosyntactic glossing exists. A word of one piece gets no M ("a
  lack of Ms indicates no clear segmentation"). Every other word keeps its Ms; a
  glossed one-morpheme word keeps its own single M. **No morpheme is ever copied
  from another word.** Until 2026-09-28 this step, and the separate
  `borrow_missing_morphemes.py` (now deleted), copied glossed morphemes from the
  first occurrence of the same word form anywhere in the subcorpus, in any
  language. That was never ruled.
- **A word left bare by a gloss-shift repair** (`borrow_shift_blank_glosses.py`,
  ruling 2026-09-28) may borrow a gloss. It does so only from the same language,
  only when at least 5 other occurrences exist and one gloss accounts for at
  least 90% of them (placeholders such as `FIL` and `XX` don't count), and it
  marks the gloss with a `notes` attribute. Words that were already bare in the
  source are never filled. Declined cases are reported in
  `logs/gloss_shift_borrowed_<subcorpus>.tsv`. The same step also takes the
  English slot of a word whose source writes the same Chinese gloss in both
  slots, which step 1 empties (ruling 2026-09-30: "Drop the English. This
  becomes a potential target for gloss-borrowing.").
- **Which gloss is English and which Chinese** (step 1,
  `pipeline_grammar.step1_realign_sentence`). The source does not keep the two in
  fixed columns, so step 1 decides per sentence. A line's majority column order
  is followed. A word written in the opposite order (a reversal) goes to the
  slots its own glosses say only if it is in a run of 3+ reversals or neither of
  its glosses mixes the two languages; otherwise it follows its line (ruling
  2026-09-30). One crossed piece is exchanged only when that leaves no Chinese in
  the English gloss and no English word in the Chinese one. A Latin label in a
  Chinese gloss (3SG, 1IPL, FS: any run with a capital or a digit) is not mixing
  (ruling 2026-09-30); an all-lower-case run (`that`) is. The same English word
  gloss written in both slots (`say` / `say`) empties the Chinese slot (ruling
  2026-09-30: "drop the copy"); labels (`NOM` / `NOM`), placeholders and copies
  of the word itself are left as they are.
- **A non-verbal event written across two rows** (`((CLEARS` + `THROAT))`,
  `(PHONE` + `RINGS)._`; `pipeline_stories.drop_split_events`) is one
  transcription mark: both rows are dropped with any gloss on them, and so are
  the two tokens when a transcript line writes the event the same way (ruling
  2026-09-30: "treat both halves as a mark"). Punctuation after the closing
  bracket is kept. NTU has 9 such events in gloss rows and 3 in transcript
  lines, all in the stories.
- **Gloss-cell rulings of 2026-10-14** (`pipeline_grammar.normalize_gloss_cell`;
  step 19 in Stories/Sentences, 23 in Grammar). A gloss that is solely `x`, `xx`,
  `XX`, `XXX` or `XXXX` is written `X`, in both languages; so are runs of five or
  more X and `[XXXX]` (card xlong, 2026-10-14: "yes, all of them"). A gloss with at least
  one capital letter is fully capitalized when the capitalized form is a gloss
  attested at least 20 times in NTU's source (`FIl` → `FIL`, `Part` → `PART`);
  `Han` (Rukai payrange, 漢人, the ethnonym) stays `Han` (card han, 2026-10-14: "keep").
- **Grammar's `_`** (step 24): the grammar books put `_` in the English column; it
  is no longer published as an English gloss (ruling 2026-10-14: "drop").
- **Per-cell decisions** (`gloss_cell_decisions.tsv`): the maintainer's answers
  on the review page that set a word's cells (which cell is English, a label in
  both slots, a sentence's glosses removed) and typing errors in a single cell
  (`AʉX` for `AUX`), applied after the shift repairs and
  pinned to the value each cell must hold. All three builders apply them (the
  Grammar builder since round 6 of the review page).
- **A stray punctuation token** in the sentence form (`chuanzhe .`) is joined to
  the word before it when, and only when, that lets the word tier account for
  the sentence (`pipeline_grammar.aligned_or_joined`; ruling 2026-10-14: "join").
- **Borrowing for the same English in both slots**: the emptied Chinese slot may
  borrow, counting only the uses of the word with the same English gloss
  (ruling 2026-10-14: "pair").
- **An infix bracket holding a hyphen** (`la<in-i>haib`, glossed `<PFV-PFV>`) is
  that many infixes, `-in-` and `-i-`, each with its own gloss (ruling
  2026-09-30). Every step that counts or cuts morphemes reads it that way: the
  builder's cut at `-`/`=` skips hyphens inside brackets, the separator vote and
  the prune count two morphemes (`qa/sentence_xml_tests.split_joined_infixes`),
  and `convert_infix_notation.py` converts both.

The policy behind the morpheme rules is "the M tier is evidence, never
manufactured": POL-057 on the unmerged `policy/m-tier-is-evidence` branch. It
was numbered POL-054 before 2026-09-10; POL-054 on `main` is now the waivers
policy.

## Data tables

Per POL-039, item-specific corrections live in data files, not in code:

- `free_translation_repairs.tsv` — free-translation fixes keyed by sentence id,
  or by `*` for a whole story (`unwrap`: the four Saisiyat stories whose
  translator wrapped every English translation in quotation marks, and
  holiday's Chinese)
- `same_english_rulings.tsv` — the Chinese gloss the maintainer chose for a word
  whose source wrote the same English gloss in both slots, where the borrowing
  rule's evidence was too thin (review page, 2026-10-14: "write"); read by
  `borrow_shift_blank_glosses.py`
- `audio_overrides.tsv` — AUDIO suppression beyond the `沒有音檔` sentinel
- `p2_source_repairs.xml` — recorded whole-record source repairs, each pinned to
  a SHA-256 of the record it replaces so a drifting source fails the build. Read
  by all three builders (Sentences since round 6 of the review page: Rukai
  20200529-FW-Ludwig record 15).
- `bc_restorations.tsv` — gloss cells set back to `BC` (ruling 2026-09-29): NTU's
  2026 release replaced the backchannel gloss `BC` with the sound in capitals
  (`M`, `OH`, `HAY`), 404 cells. Each row names the value it expects to find.
- `gloss_shift_repairs.tsv` — gloss-shift corrections (see below), applied at
  load time by all three builders; only rows with status `accepted` take effect
- `../word_form_characters.tsv` — every character other than a letter or digit
  in a word or morpheme FORM, per language (`lang`, `char`, `codepoint`,
  `class`, `action`, `note`), read by `strip_word_punctuation.py`: `delete`,
  `final` (deleted only at the end of a FORM), `keep` (a letter or a morpheme
  marker) or `hold` (not clearly punctuation in that language; awaiting a
  ruling).

## Gloss shifts

Some source records carry their word glosses one word away from the words they
belong to: a gloss went missing (or was fused with a separately written
clitic's), every later gloss in the intonation unit slid one word left, and the
unit's last word was left bare. In Atayal `hunting3_Takun` record 15 the case
marker `ku` carries `climb-LF=1SG.GEN` and the verb `rakiyas-an=mu` has nothing.
The displacement is in NTU's JSON itself, not introduced by this build.

The source JSONs are never edited. A correction is a row in
`gloss_shift_repairs.tsv`, pinned to the SHA-256 of the record(s) it targets,
naming one of a closed set of operations — `shift_right` (a cell is missing),
`shift_left` (a spurious blank), `split` (two glosses fused into one cell; a
`=` stays with the clitic it marks, a `-` is dropped),
`merge` (one gloss cut in two), `swap` (the two gloss columns exchanged), and
`fill` (the only operation that writes text, refused without a named
reviewer). Every operation except `fill` is checked mechanically to have moved
cells without changing their content. See `gloss_shift.py`.

```bash
# propose repairs (nothing is applied; output is for review)
python find_gloss_shifts.py --language Atayal --out-dir /tmp/shifts
# trial the proposals in a scratch build and check the blast radius
../qa/try_gloss_shift_repairs.sh stories accepted,proposed /tmp/blast.md
```

`find_gloss_shifts.py` scores each candidate against the rest of the language,
leave-one-out. A repair is proposed only if it raises the number of
(word, gloss) pairs attested elsewhere (placeholder glosses such as `XX`, `??`,
`FIL`, `FS` and `BC` are not evidence). It must also not lower morpheme-count
agreement (checked per gloss language), plain-text reconstruction, the number
of uncontradicted glosses, or the number of words whose English and Chinese
glosses are a pair seen elsewhere. Words a repair leaves bare are reported, not
refused. For each one the report shows how the same word is glossed elsewhere
*in the same language*, as a suggestion for a reviewer to turn into a `fill`
row. Apparatus never receives a gloss: pauses, punctuation, `(LAUGH)`-style
notes, lone `<L2J` tags, one-letter bracket markers (`<A` … `A>`: dropped with their letter by step 5, ruling 2026-09-29) and speaker labels with a colon (`F:`, `S,G,W:`). The
patterns are `pipeline_stories.py` step 15's own. A lone capital with no colon
(`E==`, `X`) is a word slot, because the builder keeps it once it is glossed.
Grammar and Sentences are scanned one sentence per record, as their builders
publish them. Where equally good windows compete, the detector picks the
*shortest*, so the start of a span may be too late. The report lists the
competing windows, and every row needs a reader of the language before it is
accepted.

`../qa/try_gloss_shift_repairs.sh` builds the subcorpus twice into scratch
directories (never `XML/`): once without the repairs and once with them. Both
builds stop at `build_subcorpora.sh`'s pre-cleanup checkpoint (`NTU_BUILD_CHECKPOINT`).
The clean-up steps (prune and empty-translation removal) deal with what
could not be fixed, so they count neither for nor against a fix. Measured after
them, the 245 Stories proposals of 2026-09-28 appeared to change 26 unrelated
sentences, all through prune's donor morphemes (since removed), and 6 targets disappeared
because prune withdrew their word tier. `../qa/gloss_shift_blast_radius.py`
compares the two builds by (language, sentence id) and fails if anything
outside the targets changed.

## Which source JSONs

The JSONs are NTU's own published output. `liao961120/glossParser` builds them
from the linguists' gloss files and publishes every release to its public
`gh-pages` branch, served at https://yongfu.name/glossParser/. NTU's corpus
site (https://corpus.linguistics.ntu.edu.tw/) reads the same store.

This corpus builds from **NTU's release of 2026-01-10** (gh-pages `48b9e0b`),
adopted 2026-09-28 by maintainer ruling. `../source_release.tsv` maps every
local file to the upstream file it comes from. NTU renames files between
releases (54 are now `*_revised`/`*_edited`), and re-published its edits of two
Atayal stories under names ending in a space. Five upstream files are
deliberately excluded, each with its reason: two superseded old names, and three
alternative transcriptions of texts we already have (open questions).
Three Saisiyat stories (`SaiNr-election`, `SaiNr-life`, `SaiNr-holiday`) are
pinned to NTU's release of 2024-04-08 instead (ruling 2026-09-29; a row's
`commit` column in `source_release.tsv`): NTU's 2025 and 2026 releases slide
their glosses one word, so that 57.9% of the 2024 word-gloss pairs recur in the
other Saisiyat stories against 9.9% in 2026. The 20 small transcription fixes
NTU made to them in 2026 (mostly `=` → `==` on fillers) are ported at load time
by `p2_source_repairs.xml`, as are the glosses of 5 records that the 2026
release moved onto one-letter bracket markers.
`../refresh_source.sh` fetches exactly that release and verifies every file's
SHA-256 (`--check` compares, `--latest` reports whether NTU has released since).
It also rewrites `../source_snapshot.json`, which
`../scripts/verify_source_snapshot.py` checks.

History: until 2026-09-28 the corpus built from NTU's release of 2024-04-08
(`3571fd6`). Six of those files carried unrecorded hand edits: four Sakizaya
stories with their backspace characters deleted (the builders strip those
anyway), Kanakanavu `05.json` record 4, and `ap1.json` record 78. The last two
are also fixed, better, by the pinned replacements in `p2_source_repairs.xml`,
which are now re-pinned to NTU's own records. PR #161 had adopted the 2026
release on 2026-08-22, and `2b738f947` reverted it as "unauditable". It is in
fact auditable against NTU's gh-pages history.

Note that the QA suite in [`../qa/`](../qa/) **cannot detect this**. Its tests
measure structural completeness (both glosses present, morpheme counts
matching), so a gloss shifted onto the wrong word passes all of them. A higher
QA score is not evidence of better glossing.

## Environment

| variable | default | why you'd set it |
|---|---|---|
| `PYTHON` | `<bank>/.venv/bin/python` | building from a git worktree, which has no `.venv` |
| `CTABLES` | `<bank>/Orthographies/ConversionTables` | testing an unmerged conversion table |
| `FB_DIALECTS` | `<bank>/dialects.csv` | testing an unmerged dialect row (other names of a dialect are read from `docs/site/dialect_sources.yaml` in the same checkout) |
| `NTU_BUILD_OUT` | `../../XML` | installing a trial build somewhere else (XML/ untouched) |
| `NTU_BUILD_CHECKPOINT` | unset | `pre-cleanup` skips prune and empty-translation removal, for trialling a fix; never publish it |
| `NTU_GLOSS_SHIFT_STATUSES` | `accepted` | `accepted,proposed` trials proposed gloss-shift rows |
| `NTU_GLOSS_SHIFT_TABLE` | `gloss_shift_repairs.tsv` | trialling another repairs table |

## Audio clip names are keyed by span, not by sentence id

Stories `AUDIO/@url` names the whole-story recording and `@start`/`@end` give
the sentence's span within it; `@file` names the per-sentence clip that
[`../scripts/download_stories_audio.py`](../scripts/download_stories_audio.py)
slices out of that recording and that is published on Hugging Face.

A clip is identified by the span it covers, **not** by the sentence that
happens to contain it. Naming it after the sentence id — which this build did
at first — means that renumbering sentences renames every clip, invalidating
thousands of already-published files for no reason: reusing the id-based names
would have left 6,806 references pointing at clips that do not exist and 6,758
published clips unreferenced, when 99.1% of the audio had not changed at all.

So `clip_name()` looks the span up in
[`audio_clip_names.tsv`](audio_clip_names.tsv), which records every clip name
already published together with the span it covers. A span that is already
published keeps its name whatever the sentence is now called. A span that is
new gets a name built from the span itself
(`<story>_<start>-<end>.mp3`), which cannot collide with the id-based names
already in use — 28 of the 96 new spans in this build would have collided had
they been named after their sentence — and which stays stable if the sentences
are renumbered again.

The result is that a rebuild only ever needs the audio it actually changed.
This build: **10,796 clips keep their published name, 96 spans are new and need
slicing, 49 published clips are no longer referenced.**

### What still needs doing by hand

The 96 new clips must be sliced and uploaded before `hf-audio-parity` passes;
nothing in this repository can publish to Hugging Face. Run
`../scripts/download_stories_audio.py` against the rebuilt XML and publish the
96, then optionally delete the 49 orphans.

### Why any span moves at all

Of 187 story files, 162 have an identical span sequence to the published
corpus. The 25 that differ break down as:

- **12 files** where this build keeps (or drops) an audio-bearing sentence the
  earlier one did not. The spans themselves are unchanged; only which sentences
  exist differs.
- **the rest** are single spans that genuinely differ. A sentence's span runs
  from the first intonation unit's start to the last one's end, in document
  order. It is tempting to take `[min, max]` over all the endpoints instead,
  and that is wrong: 40 of the source's 31,756 units carry an **inverted**
  span, the end before the start (e.g. `[217.3, 215.84]`), and on those the
  minimum reaches back behind the previous sentence's end. That widens the clip
  without capturing a single extra word — the extra audio is the preceding
  sentence's, and 28 sentences overlapped their predecessor that way. Seven
  sentences reduce to `end <= start` in document order; all seven are
  single-unit sentences whose own span is degenerate, and the AUDIO guard
  already drops them.

  The story's zero point is taken from the source units **before** merging, for
  the same reason: computing it from the merged sentences makes it depend on
  the reduction rule, and changing the rule silently re-timed ten Kavalan
  stories by up to 7.8 seconds.

## Checking a rebuild

[`../qa/`](../qa/) holds the regression harness: it re-scores a rebuilt tree
against the recorded baseline and reports any test that moved. Run it after
any change here — see `../qa/README.md`.
