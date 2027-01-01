# Truku-Lowking-Demonstratives

The Truku example sentences, dialogues and texts of Lowking Wei-Cheng Hsu's 2019
doctoral dissertation on Truku demonstratives, with word and morpheme glosses
where the dissertation gives them and Mandarin (and some English) translations.

## Languages and dialects

Truku (`xml:lang="trv"`, `dialect="Truku"`), in one file:
`XML/Truku/lowking_2019_truku_demonstratives.xml`.

## Source

Hsu, Lowking Wei-Cheng. 2019. *Grammaticalization of Demonstratives in Truku*.
Doctoral dissertation, National Tsing Hua University. 298 pages.

The corpus holds every Truku example the dissertation prints: the numbered
examples and their dialogues, the examples in Table 1.1 and in prose, the Truku
abstract, and the appendix (transcripts of the game-design dialogues and of the
Pear and Frog stories). It has 773 sentences, 3,830 words and 4,384 morphemes.
There is no audio.

## Statistics

The table of word counts, audio, translations and glossing is generated from
`statistics/Truku-Lowking-Demonstratives_corpora_stats.csv` and appears on this corpus's page
on the [FormosanBank site](https://formosanbank.github.io/FormosanBank/).

## How to cite

If you use this corpus, or anything derived from it, in a publication, cite both
FormosanBank and:

Hsu, L. W. C. (2019). Grammaticalization of Demonstratives in Truku. Doctoral dissertation, National Tsing Hua University.

## License

**License:** CC BY-NC 4.0
**Rights source:** Lowking Wei-Cheng Hsu (author), 2025-04-16; evidence: ask maintainer

The author granted FormosanBank permission by email on 2025-04-16 to use the
dissertation's examples and language text. The maintainer holds the email.

## Notes and caveats

- The appendix (the game-design dialogues and the Pear and Frog stories) is a
  transcript the dissertation prints without gloss lines, so its 309 sentences
  have no word tier.
- Fifteen dialogue turns are in Mandarin only, and seven are a single Mandarin
  word written in Latin letters (`Haw.` ‹好›, `Cupyan.` ‹左邊›); they are kept as
  printed.
- Loanwords the dissertation marks (Mandarin, Japanese, Saisiyat, English) carry
  the word note "loanword (<language>)".
- For Table 1.1 and example (8) the dissertation prints only the segmented line;
  the sentence line is composed from it
  (`CodeAndDocs/original_sentence_decisions.tsv`, each row with the maintainer's
  ruling).

## Reproduction and processing

### How to reproduce

```bash
bash Corpora/Truku-Lowking-Demonstratives/CodeAndDocs/generate_xml.sh
```

The FormosanBank commit the published XML was last built with is recorded in
[CodeAndDocs/provenance.json](CodeAndDocs/provenance.json) (POL-052; provenance
only, a rebuild always runs the current tools).

`CodeAndDocs/generate_xml.sh` builds the XML from the tracked ledgers in
`CodeAndDocs/` and runs no checks. It uses the FormosanBank checkout it sits in
(`FORMOSANBANK_ROOT` overrides), never pins a FormosanBank commit, and rewrites
`provenance.json` only when the built XML changed, so a rerun on a clean
checkout leaves `git status` empty. `CodeAndDocs/refresh_source.sh` (optional;
needs the dissertation PDF, which is not published, and `pdftotext`)
re-extracts the ledgers; `generate_xml.sh` never calls it.
`CodeAndDocs/validate.sh` runs the checks (validators, source audits, the tests
in `CodeAndDocs/tests/`), with results in `logs/tests/`; the source audits
and `CodeAndDocs/tests/test_source_accounting.py` skip without the PDF.

**POL-047 deviation:** after `add_phonology.py` the build runs
`apply_gloss_standard.py` (POL-036) to add the standard gloss tier, using
`Glossing/ConversionTables/Truku-Lowking-Demonstratives.tsv` and its `.rules.tsv`.

### What each step does

1. **`CodeAndDocs/build_xml.py`** writes one S per source record from the
   tracked ledgers.
   - Appendix: every printed line is its own S, in printed order, repeats and
     turns that print only Mandarin included. A line that is not a repeat of an
     earlier one takes the next number (`appendix_s0180`); a repeated line or a
     Mandarin-only turn takes the number of the line before it plus a letter
     (`appendix_s0180a`, `appendix_s0180b`, ...).
     `CodeAndDocs/extraction_report.csv` lists every line with its id;
     `CodeAndDocs/rejected_lines.csv` lists the four lines that are not
     sentences (`m…`), which are left out. Lines keep the source's Chinese
     characters, ellipses and curly quotes; a run of three or more dots is
     written `…`; a `,` `;` `:` or `-` at the very end of a printed line is
     dropped.
   - Dissertation body: an example printed again later, and the three
     re-quoted passages, are written once
     (`CodeAndDocs/main_consolidated_occurrences.csv` lists the 21 later
     occurrences). Turns of dialogue examples are never folded.
   - `CodeAndDocs/added_examples.json` holds 16 examples the extractor does not
     reach, added on the maintainer's ruling, each with its reviewed form, word
     line, gloss line, translation, place in the file and the lines as the PDF
     prints them; their word and morpheme tiers are aligned by the extractor's
     own code. These S carry no `pdf_lines` in `source`.
   - A word whose alternatives are all starred (`(*ka)`, forbidden) is not
     written (POL-017). Alternate readings are `FORM kindOf="original" ver="alt"`
     (POL-028).
   - Morpheme tier: an infixed root is written with `-` at the infixation point
     (W `s<m>alu` gives M `s-alu`; POL-014). Morpheme glosses carry neither the
     boundary hyphen (`-去` is written `去`) nor the reduplication `~`
     (`~野橘子` is written `野橘子`); word glosses and `=` clitic marks are
     unchanged.
   - Reduplication is written with a hyphen. The dissertation writes `~` after
     the reduplicated piece in the word and in its gloss (`em-b~braw`
     主事焦點-重疊~海浪); the 33 such words have `-` in both (`em-b-braw`
     主事焦點-重疊-海浪). `CodeAndDocs/apply_sign_corrections.py` makes the
     change after `apply_review.py`, from the rows of
     `CodeAndDocs/gloss_sign_corrections.tsv` (one for each word and each gloss,
     with the text before and after and the maintainer's ruling); a row that
     does not match stops the build.
   - One host word and the clitic after it are one `W`, kept as two written
     words: `hici-un` 未來-受事焦點 followed by `ta` =咱們.屬格 (example 147) is
     the word `hici-un =ta` 未來-受事焦點=咱們.屬格, with the clitic's morpheme
     (`=ta`) after the host's. `CodeAndDocs/apply_clitic_merges.py` makes the
     change after `apply_sign_corrections.py`, from the row of
     `CodeAndDocs/clitic_merges.tsv` (with the texts before and after and the
     maintainer's ruling); a row that does not match stops the build. The other
     clitics of the corpus are words of their own (`=ta`).
2. **`CodeAndDocs/apply_review.py`** applies, to the original tiers only:
   - `CodeAndDocs/review/review_adjudication.tsv`, one row per record-specific
     change (450 rows): first the student proofreader's corrections that change
     the XML (207 rows, action `correct`; her own file is
     `CodeAndDocs/review/truku_updated.json`), then the maintainer's
     record-specific rulings (243 rows), each quoting the ruling. Each row
     carries the text it expects to find (`expected`); a row whose record no
     longer matches is refused and the build stops.
   - three rulings as rules, for every record they fit: a gloss that is only
     the dissertation's `X` or `?` marks (`XX`, `??`) becomes `<UNCLEAR/>`; a
     word written `<L2…L2>` or a gloss tagged `[日語]`/`[華語]`/`[賽夏語]`/`[英語]`
     loses the markup and the tag and the word gets the note
     "loanword (<language>)"; an appendix line the parser marked uncertain
     (`word(??)`, `word??`) gets a word tier without glosses and the note
     "uncertain" on that word.
   - **`CodeAndDocs/batch_rules.py`**, rules for every record: an appendix
     sentence (and its alternates) starting with a lower-case letter is
     capitalised, with the FORM note "The original left the sentence beginning
     uncapitalized."; where the sentence and the word line match word for word,
     each word takes the sentence's punctuation; an S holding several sentences
     becomes one S per sentence (`<id>_s1`, `<id>_s2`, ...) when every
     translation, alternate and the word line divide the same way (records with
     a `keep_one_s` row stay whole); capitalisation and punctuation run again
     on the new sentences.
3. The shared FormosanBank tools: `QC/cleaning/strip_word_punctuation.py --chars "," --ellipses --sentence-final "."`
   (word and morpheme FORMs lose a final comma, every ellipsis, and, on the last word of a sentence that ends
   with a period, that period; the sentence FORM keeps its punctuation), `apply_manual_edits.py` (no manual edits),
   the parse register (`Glossing/ParseRegister/Truku-Lowking-Demonstratives.tsv`, applied by `QC/glossing/apply_parse_register.py`; POLICIES.md, "Changing how a word is cut into morphemes"),
   `clean_xml.py`, `standardize.py` (`Seediq_94_113.tsv`, Truku column),
   `add_phonology.py` (Ortho94, Truku), then `apply_gloss_standard.py`.
