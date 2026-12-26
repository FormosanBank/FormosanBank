# Source-to-XML Mapping

## Scope and record boundaries

The source is the complete 298-page Lowking dissertation. One XML `<S>`
represents one source sentence, phrase-paradigm entry, grammatical schema, or
speaker turn. Numbered examples preserve the printed example and subexample
labels. Line-numbered discourse preserves the speaker and turn boundary.
Appendix narratives are split only at source sentence boundaries; Appendix C
dialogue uses one `<S>` per speaker turn.

Aggregate analytical and frequency tables are inventoried but are not turned
into artificial sentences. Tables with Truku forms, paradigms, or example
sentences are represented. Table 3-11 contributes its six attested fusion
forms; Table 3-7 remains an inventoried semantic matrix rather than a false
interlinear sentence. Non-Truku comparison examples 55, 107, and 109 and the
English analysis label inside example 177 are excluded from Truku sentence
output.

## Sentence tiers

- `<S id>` is stable and source-derived: `table1_1_*`, `abstract_*`,
  `exNNN_*`, or `appendix_sNNNN`.
- `<S source>` records the source kind, PDF page, printed page, PDF line
  locator, example/subexample, and speaker when present.
- Sentence `<FORM kindOf="original">` contains the natural source form. Line
  wraps are joined without changing source punctuation.
- The 21 table, phrase-paradigm, and infix cases requiring a surface decision
  use exact records in `original_sentence_decisions.tsv`. Each record binds the
  decision to an ID, PDF page, and expected source form. Fourteen values differ
  from their source analysis. No generic rule deletes marker characters or
  splits a clitic merely because an equals sign is present. The exact printed
  analysis remains in W segmentation and the extraction reports.
- The canonical QC pipeline adds `<FORM kindOf="standard">` and corresponding
  original/standard `<PHON>` tiers. These are generated from the source form;
  they are not manually invented.
- Source-initial ungrammatical examples are excluded. Asterisked alternatives
  inside an otherwise grammatical example are omitted from the natural
  surface while remaining verbatim in the raw source block.
- Printed slash and optional variants are expanded into a coherent primary
  sentence FORM and one or more `<FORM kindOf="alternate">` siblings. The
  source display notation remains in the raw extraction report.
- Source `??`/`???` becomes inline `<UNCLEAR/>`. A tentative reading such as
  `word(??)` retains the reading and adds a FORM note.

## Translations and glosses

- Chinese free translations use sentence `<TRANSL xml:lang="zho">`.
- English free translations use sentence `<TRANSL xml:lang="eng">`.
- A second translation in the same language receives `ver="alt"`.
- A source word gloss uses child `<W><TRANSL>`; its W parent identifies it as
  a word gloss.
- A morpheme gloss uses child `<M><TRANSL>`; its M parent identifies it as a
  morpheme gloss.
- No TRANSL receives `kindOf`. That attribute is a legacy pattern and FORM
  tiers already carry the original/standard distinction.
- Chinese explanatory prose is not treated as a free translation unless it is
  positioned as the source example translation.
- Appendix B/C passages have no aligned source translation, so none is
  invented.

## Word and morpheme tiers

Natural sentence tokens become `<W>` elements. W original FORM contains the
source segmented word, retaining `-`, `=` and `<infix>` notation; reduplication,
which the source marks with `~`, is written with `-`
(`CodeAndDocs/gloss_sign_corrections.tsv`).
Aligned source morphemes produce `<M>` children; no M is emitted when the
source does not support a one-morpheme/one-gloss mapping.

Word alignment uses source order plus normalized form similarity so an omitted
or optional token does not shift every later gloss to the wrong word. Source
clitics may expand into separate natural words where the natural line writes
them separately. Horizontally aligned source rows are matched by token starts,
with standalone footnote numbers removed before gloss alignment.

When segmentation and gloss rows have unequal token counts, the generator does
not guess. It retains safely aligned natural/segmented words, adds only a
concise source-backed sentence note, and lists the exact full tiers in
`linguistic_records.csv` and `interlinear_alignment_review.csv`. This preserves
the source information without placing source dumps or unsupported alignments
in XML.

## Mixed-language and analytical notation

Source `<L2...L2>` wrappers are normalized by the QC tools while the associated
source gloss identifies the loan language. Mixed Chinese/Truku natural lines
remain source-faithful and are distinguished from Chinese speaker
translations by script proportion and layout. Prosodic arrows, pauses,
ellipses, and source infix notation remain in their appropriate source-backed
tiers. Optional and slash display notation is represented through primary and
alternate sentence forms rather than copied into one non-coherent S FORM.

## Consolidation

In the dissertation body, an example sentence printed again later, and the
three re-quoted passages, are represented once in XML. Every later occurrence
remains mapped to its canonical ID with page, line, speaker, tiers,
translations, and notes in `main_consolidated_occurrences.csv`. Turns of
multi-turn dialogue examples are not folded.

Texts and dialogues (Appendix B/C) are not folded: every printed line, repeats
and Mandarin-only turns included, is its own S and its own row of
`extraction_report.csv`, in printed order, with its S id.

## Provenance and exclusions

The pre-consolidation main model is `linguistic_records.csv`; Appendix records
are in `extraction_report.csv`. The page inventory records pages that contain
relevant analytical material but do not produce sentence XML. The four
appendix lines that are not sentences (`m…`) are in `rejected_lines.csv` with
their disposition.

No private page image, OCR image, or permission attachment is generated into a
tracked public artifact. All OCR comparisons are local and the committed OCR
report contains only locators and token-coverage evidence.
