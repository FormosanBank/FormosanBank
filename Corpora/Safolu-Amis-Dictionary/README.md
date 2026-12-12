# Safolu Amis Dictionary

The Safolu Amis Dictionary is a collection of 49,878 Amis example sentences with Mandarin (Chinese) translations and 42,930 headword entries, drawn from the dictionary compiled by Safolu Kacaw Lalanges / Tsai Chung-Han (蔡中涵). The data comes from the generated JSON of the [g0v Amis Moedict](https://github.com/g0v/amis-moedict) project (`docs/s`; see [amis.moedict.tw](https://amis.moedict.tw/)), checked against the dictionary's printed text.
Safolu Kacaw Lalanges (Tsai Chung-Han) dictionary examples, distributed by
the g0v Amis Moedict project. Virginia Fey and Poinsot are separate corpora.

## Languages and dialects

Amis (`ami`), Coastal provenance. The corpus has two files: the example sentences,
[XML/Amis/Safolu/amis_safolu_examples.xml](XML/Amis/Safolu/amis_safolu_examples.xml),
and the headword entries,
[XML/Amis/Safolu/amis_safolu_headwords.xml](XML/Amis/Safolu/amis_safolu_headwords.xml).
Both `TEXT`s carry `xml:lang="ami"`, `glottocode="amis1246"` and
`dialect="Coastal"`.

`Coastal` is a source-provenance label: it records the author's documented
community (Madawdaw, Chenggong) and its language variety, not a dialect
classification of each of the 49,000-plus examples. The evidence is in
[docs/dialect_evidence.md](docs/dialect_evidence.md).

## Source

Each sentence carries the source text (`original` tier), a copy in the FormosanBank standard orthography (`standard` tier, Ortho113), and an IPA transcription of each. The corpus stops at the sentence level: it has no audio and no word or morpheme segmentation, because the dictionary's examples carry none.
No source W/M annotation or audio.

The headword file is a dictionary file (`dictionary="yes"` on its `TEXT`). Each headword entry is one `S` per
headword: the headword (original and standard `FORM`, `PHON`) and one Chinese `TRANSL` per sense, senses after the
first as `ver="alt"`. A part-of-speech or borrowing label printed with a sense is on that `TRANSL`'s `notes` (e.g.
`notes="語氣助詞"`, `notes="日語借詞"`); the reduplication tag the dictionary prints after the headword is on the
`FORM`'s `notes` (`Tag: [疊 2]`). The stem the dictionary prints after the headword is the entry's root
(`original_root`, `standard_root`, `root_id`); see "Roots" under "Notes and caveats". Words spelled alike get one `S` each where the dictionary prints them as separate
entries or with different capitalisation (`faridaw` 小米 / `Faridaw` 平埔人).

[The source manifest](CodeAndDocs/source_manifest.json) identifies the pinned
`g0v/amis-moedict` `docs/s` input: 42,273 lexical files, 57,361 definitions and
49,419 example fields. The committed compressed snapshot retains each complete
raw example, definition, title and stable source locator. The examples the
dictionary editors added upstream after that snapshot are held, in the same raw
form, in [CodeAndDocs/upstream_additions.json](CodeAndDocs/upstream_additions.json)
(914 examples at `g0v/amis-moedict` commit `4cb82539d`). The g0v project
files every example in `docs/s` under 蔡中涵大辭典 (Tsai Chung-Han's dictionary),
including the examples its dictionary editors have added since the 2022 import,
and this corpus follows that labelling. Headwords and
definitions provide context; there is no word segmentation or glossing, so the
corpus has no W or M tier. The headword entries come from the same `docs/s`, with the text of the editors' version
(`4cb82539d`): [CodeAndDocs/headwords/headword_manifest.json](CodeAndDocs/headwords/headword_manifest.json)
identifies the committed snapshot (42,345 headword files, 57,267 senses, in the examples' source order).

The build emits 50,444 records: 49,522 from the 49,419 snapshot fields (20 fields
are excluded and recorded; some fields yield two sentences), 4 examples added
from the printed book, 918 from the editors' 914 added examples (1 is
excluded and recorded; some yield two sentences), and 158 example sentences that the source has in a headword's
definition field ([CodeAndDocs/definition_examples.json](CodeAndDocs/definition_examples.json)). 153 pairs of
sentences with the same standard text but different translations are then combined
([CodeAndDocs/same_sentence_merges.tsv](CodeAndDocs/same_sentence_merges.tsv)), and shared dictionary dedup
removes 118 exact duplicates; 4 more, which differ from the sentence they repeat only by a spelling difference that
standardization removes, become that sentence's alternative `FORM`. The dictionary-format step takes 449 one-word and miswritten records out of the sentence file (see "Notes and caveats"), leaving **49,878 sentences**. Published ids stay fixed, except the 153 retired by
those combinations (the `drop_id` column); a second
reading of a source example keeps the base id and adds `-opt`, `-opt3`, etc.

#### Audio

None.

## Statistics

The table of word counts, audio, translations and glossing is generated from
`statistics/Safolu-Amis-Dictionary_corpora_stats.csv` and appears on this corpus's page
on the [FormosanBank site](https://formosanbank.github.io/FormosanBank/).

## How to cite

If you use this corpus, or anything derived from it, in a publication, cite both
FormosanBank and:

Tsai, Chung-Han (Safolu Kacaw Lalanges). (n.d.). *Amis dictionary*. Provided to the g0v Amis Moedict project. https://amis.moedict.tw/

## License

**License:** CC BY-NC-SA 3.0 TW
**Rights source:** Tsai Chung-Han (蔡中涵), date not recorded in this repository; evidence: ask maintainer

**CC BY-NC-SA 3.0 TW**, the licence as granted by Tsai Chung-Han; the grant is held in FormosanBank's records.

The licence is the version as granted (CC BY-NC-SA 3.0 Taiwan), kept as granted
by maintainer ruling 2026-10-16 rather than mapped to 4.0 (POL-042). Until
2026-10-16 each `TEXT/@copyright` held the prose "CC BY-NC according to the
frozen amis-safolu README; current data source is g0v/amis-moedict docs/s.";
POL-042 allows only a vocabulary value there, so that statement is preserved
here. The grant itself (CC BY-NC-SA 3.0 Taiwan, from Tsai Chung-Han) is held in
FormosanBank's records; ask the maintainer for it. For comparison, the frozen
[miaoski/amis-safolu](https://github.com/miaoski/amis-safolu) README's licence line
reads 蔡中涵委員 g0v 阿美語萌典計劃使用本字典，以 CC BY-NC 授權宣告。 (CC BY-NC, no version);
the grant held by FormosanBank is the authority.

The frozen upstream README says CC BY-NC without a version. The
[publisher README](https://github.com/g0v/amis-moedict-new/blob/20d9718b362e046c8a79454d3710efa4fe404afe/README.md#license-授權)
identifies Tsai Chung-Han's dictionary as CC BY-NC-SA 3.0 TW and links his
[signed licence deed](https://drive.google.com/file/d/1IQykXGWtaWAL0pH0xlE0pi5My0Onlji2/view),
which names that licence. Its printed footer says 2015/4/9; this does not establish
the signature or grant date.

## Notes and caveats

- **204 sentences follow the dictionary editors' later revision, not the
  printed book** (their entries in
  [`safolu_source_overrides.json`](CodeAndDocs/safolu_source_overrides.json)
  have reasons beginning "Upstream editors' edit").
- **About 18,300 sentences (36%) are examples the dictionary's editors added
  after 2022; the printed book does not have them.** Nothing in the source marks
  which ones, so the XML does not either.
- The source history includes both PDF-to-TXT and DOCX conversion. A clean JSON
  file does not establish that it is free of earlier extraction errors.
- **Roots.** The dictionary's stem for a headword is its root. Every root points to a record: the headword of that
  spelling, or, where the dictionary has no headword spelled like the stem, a record with the stem and no
  translation. A headword the dictionary gives no stem is its own root when other entries name it as their stem, and
  has no root otherwise. Capitals count: *cawi'* is not the place name *Cawi'*.

  | Entries in the headword file | Count |
  | --- | --- |
  | stem is a headword | 32,683 |
  | stem differs from a headword only by `'` or `^`, judged the same word, and points to it | 362 |
  | stem has no headword of its own and points to a record with no translation | 1,129 |
  | its own stem | 46 |
  | its own root because other entries name it | 4,179 |
  | no root: the stem is spelled like two or three headwords, and the dictionary does not say which | 557 |
  | no root: the stem has a space inside it and matches no headword | 10 |
  | no root: no stem, and the stem of no other entry | 3,564 |
  | records with no translation, made for a stem | 434 |

  The 557 keep the stem in the `FORM`'s note. The check of the root against its entry ignores `'` and `^`
  ([CodeAndDocs/qc_settings.json](CodeAndDocs/qc_settings.json)), because the dictionary writes some stems without
  the glottal letter their headword has.
- **Headwords that differ only by `'` or `^`** are one entry where their meanings are the same (220 entries merged
  into others): the less-used spelling is an alternative `FORM`, and the translations are combined without repeating
  one ([dictionary_format/glottal_merges.tsv](CodeAndDocs/dictionary_format/glottal_merges.tsv)).
- The original source sometimes lists two headwords that are the same word with the same definition but spelled
  differently, but where the spelling differences disappear after standardization (especially o/u differences). These
  are listed as a single headword with variant spellings on the original tier.
- **One-word records of the sentence file.** A word with a gloss that the dictionary lists among another headword's
  examples is a headword entry: 157 become entries, 256 are left out because their headword has the meaning, and 37
  add their meaning to their headword
  ([dictionary_format/one_word_records.tsv](CodeAndDocs/dictionary_format/one_word_records.tsv)).
- 57 items appeared to Claude to have had single definitions split into two. These have been repaired, but not all
  have been checked by a human. See a list at
  [CodeAndDocs/headwords/repaired_breaks_unchecked.tsv](CodeAndDocs/headwords/repaired_breaks_unchecked.tsv).

## Reproduction and processing

The build reads a committed snapshot of the source (49,419 example fields at `g0v/amis-moedict` commit `e7c6976`, 2026-05-08) and never fetches anything. Its steps, all in the repository:

* **Parsing** into one sentence per example. Where a source field holds two readings (a parenthesised or slashed alternative), it becomes either one sentence with an alternative form or two sentences, as decided example by example in a maintainer review.
* **Per-sentence decisions** from that review (2026-10-16/17), each recorded with its reason: full translations from the printed text where the digitised source cut them short, and decisions on 48 parenthesis and slash examples.
* **The dictionary editors' later corrections.** The editors have kept revising the dictionary upstream since our snapshot. 204 of their edits are adopted (pinned at `g0v/amis-moedict` commit `4cb82539d`, 2026-10-16), so **these 204 sentences follow the editors' revision, not the printed book**. Four examples printed in the book but missing from the source are added.
* **The dictionary editors' added examples.** At the same pin the editors have added 914 examples that the printed book does not have; they are published as 916 sentences, `S49424`–`S50337` (one empty field is excluded and recorded; 2 are exact duplicates).
* **Spacing:** no space before `?` or `!`, and a space after them before the next word.
* **Standard tier** via the Church-to-Ortho113 conversion table (Coastal), and **pronunciation** from the Church orthography table.
* **Example sentences in the definition field.** 158 example sentences that the source has in a headword's definition field are added as `S50338`–`S50495`; where the source document broke one across paragraphs it is rebuilt from the pieces. Three more are already published with a different translation; theirs is added to the published sentence as `ver="alt"` (POL-025: S02224, S19851, S20552).
* **Headword entries** from a committed snapshot of the headword fields (editors' version `4cb82539d`), with the decisions listed under "Headword entries" below.
* **The same sentence with different translations** (153 pairs, [same_sentence_merges.tsv](CodeAndDocs/same_sentence_merges.tsv)): two real translations become one sentence with the second as `ver="alt"` (131; where the two print the Amis differently, the second spelling is kept as an alternative `FORM`); a typo is deleted (2); a translation that is a strict substring of the other is deleted (17); a sentence with no translation is deleted (3). Maintainer: "two real translations -> use the ver="alt" option", "A typo variant -> delete the typo", "delete the fragment", "delete the one with the empty translation".
* **Duplicates** are removed only when both the standard text and the translations are identical (118 example sentences, 6 headword entries). Where the original spellings of such a pair differ, the second spelling is kept as an alternative `FORM` of the first record instead (4 example sentences, 25 headword entries).

The [README](https://github.com/FormosanBank/FormosanBank/blob/main/Corpora/Safolu-Amis-Dictionary/README.md) gives the details, the full list of decisions, and how to reproduce the corpus.
(This page is that README; the details follow.)

### How to reproduce

```bash
bash Corpora/Safolu-Amis-Dictionary/CodeAndDocs/generate_xml.sh
```

The FormosanBank commit the published XML was last built with is recorded in
[CodeAndDocs/provenance.json](CodeAndDocs/provenance.json) (POL-052; provenance
only, a rebuild always runs the current tools).

From the corpus folder, with an explicit FormosanBank checkout and the corpus's
own tests:

```sh
PYTHON=python3 CodeAndDocs/generate_xml.sh /path/to/FormosanBank
FORMOSANBANK_ROOT=/path/to/FormosanBank python3 -m pytest Corpora/Safolu-Amis-Dictionary/tests
```

`generate_xml.sh` finds FormosanBank from `FORMOSANBANK_ROOT`, else its first
argument, else the checkout two folders up, else a sibling `../FormosanBank`. It
needs Python with the FormosanBank requirements, and it stops (exit 2) if
`Orthographies/Church/Amis.tsv` or
`Orthographies/ConversionTables/Amis_Church_113.tsv` is missing. There is no
`validate.sh`; the build runs no validators.

Generation, shared cleaning, standardization, PHON and dedup run in temporary
staging; only a completed build installs XML and its
[provenance record](CodeAndDocs/provenance.json) (the FormosanBank commit whose
tools built it; recorded, never used to gate a build, per POL-052). The build never
fetches a source. To refresh the source deliberately, run
`python3 CodeAndDocs/source_snapshot.py /path/to/clean/amis-moedict` and review
the new manifest and every change; overrides whose expected text no longer
matches stop the build.

**POL-047 deviation:** shared dictionary dedup runs after derived tiers.

### What each step does

In order (`CodeAndDocs/generate_xml.sh`), all inside a temporary staging folder
`CodeAndDocs/.build-XXXXXX/` that is deleted when the script exits:

1. `CodeAndDocs/generate_xml.py` parses the snapshot and applies the
   per-sentence decisions in
   [`safolu_source_overrides.json`](CodeAndDocs/safolu_source_overrides.json)
   and [`printed_additions.json`](CodeAndDocs/printed_additions.json) (below),
   then the spacing rule: no space before `?` or `!`, and a space after them
   when a letter, digit or opening quote follows. Maintainer: "There should be
   no space before a ? or a ! and there should be space between any ! or ? and a
   following Amis character."
   In detail (run as `generate_xml.py --xml-out-dir <staging>/XML`):
   - It reads `CodeAndDocs/source_examples.jsonl.gz` and refuses to run if its
     SHA-256 differs from `source_manifest.json` or if the source ordinals are
     not exactly 1 to 49,419 ([source_snapshot.py](CodeAndDocs/source_snapshot.py)).
   - Each example field is split at the Moedict markers U+FFF9 / U+FFFA /
     U+FFFB into the Amis form, a middle translation and the Chinese
     translation; Moedict link markup (`` ` `` and `~`) is removed. A middle
     translation would be published as English unless it reads `undefined`;
     the published XML has no English translation.
   - A stray `)` / `）` at the start of a form is dropped.
   - Where an override exists for the field, the cleaned form and translation
     must equal the override's `expected_cleaned_*` text or the build stops;
     the override's `emitted` list then gives the sentence(s), translation(s),
     any alternative FORMs (`ver="alt"`) and any note on the FORM (`notes`).
   - Where the form is empty, the Amis is recovered from the start of the
     Chinese field (a leading loanword note such as `(閩南語借詞)` stays with the
     translation), or from a single `` `…~ ``-marked Amis phrase inside it.
     Otherwise the field is excluded (`empty_form`).
   - Where the form contains Chinese, it is split into Amis + Chinese pairs
     (one sentence each); if it cannot be split cleanly the field is excluded
     (`cjk_in_form_unsplittable`).
   - Sentence ids are `S` + the five-digit source ordinal; ids given to extra
     sentences by earlier builds are kept from
     [legacy_expansion_ids.json](CodeAndDocs/legacy_expansion_ids.json), new
     ones get `-opt`, `-opt3`, ….
   - The 4 printed additions are appended as `S49420`–`S49423`, then the
     editors' added examples from `upstream_additions.json`, whose ordinals
     continue from 49424 (so their ids are `S49424`–`S50337`); they go through
     the same parsing, overrides and exclusions as the snapshot's fields. Last
     come the 158 example sentences from definition fields
     ([`definition_examples.json`](CodeAndDocs/definition_examples.json)),
     `S50338`–`S50495`; the 3 already published with a different translation add it to that sentence as `ver="alt"`.
     Finally the 153 pairs in
     [`same_sentence_merges.tsv`](CodeAndDocs/same_sentence_merges.tsv) are combined as that file's `action`
     column says; the build stops if a pair's translation no longer matches the file.
   - It writes `XML/Amis/Safolu/amis_safolu_examples.xml` (original FORM and
     TRANSL only) with the `TEXT` attributes above. The excluded fields are
     written out only when `--report-dir <folder outside the repository>` is
     passed (`excluded-fields.json`); `generate_xml.sh` does not pass it.
2. `CodeAndDocs/headwords/generate_headwords.py` writes
   `XML/Amis/Safolu/amis_safolu_headwords.xml` (original FORM and TRANSL only) from the committed snapshot and the
   lists described under "Headword entries" below; `generate_xml.sh` passes the switches the maintainer's
   decisions chose.
3. `QC/cleaning/clean_xml.py` (shared cleaning: quote style, stray spaces).
   Run as `--corpora_path <staging>/XML`. It also strips zero-width
   characters, decodes leftover HTML entities, normalizes caret variants to
   `^`, converts full-width punctuation to ASCII in FORM (Chinese translations
   keep their punctuation), collapses whitespace and trims repeated `!`, `?`
   and `-`.
   Then [`dictionary_format.py`](CodeAndDocs/dictionary_format.py) puts the headword file into the dictionary
   format, with the decisions in [`CodeAndDocs/dictionary_format/`](CodeAndDocs/dictionary_format/): record fixes
   (two letter descriptions removed from the sentence file, two records holding several words split, two
   definitions moved to the untranslated example they translate, labels and references moved from translations to
   notes, nine affix entries removed, one stray space in a headword removed); the one-word records above; the
   merges above; and the roots, from each entry's stem, with a record with no translation for a stem that has no
   headword. Every row names the record and the text it expects; a row that no longer matches stops the build.
   It marks the headword file `dictionary="yes"`.
4. `QC/utilities/standardize.py` with `Orthographies/ConversionTables/Amis_Church_113.tsv`,
   column `Coastal`, makes the standard tier (it also turns `u` into `o` and
   `g` into `ng`).
   Alternative FORMs get a standard copy too (in the published XML, 28 in the sentence file and 245 in the headword file).
5. `QC/utilities/add_phonology.py --orthography Church` writes PHON. Maintainer:
   original PHON from "Church/Amis.tsv as is — And then use the Church_113
   converter to make the standard tier."
   Original PHON comes from `Orthographies/Church/Amis.tsv`; standard PHON
   comes from the Ortho113 Amis table, column resolved from the dialect.
6. [`spelling_variants.py`](CodeAndDocs/spelling_variants.py) keeps the spellings the next step would delete. It asks
   the duplicate remover which records it would delete; a record whose original `FORM` differs from the record kept
   (e.g. `cincu` and `cinco` 珍珠, `pusi` and `posi` 貓, `'Afosaway a nanum.` and `'Afosaway a nanom.` 溫水) is folded into
   the kept record: its original `FORM` becomes a `kindOf="original" ver="alt"` FORM and its standard `FORM` a
   `kindOf="standard" ver="alt"` FORM; a note it carries is added to the kept record unless a note there already says
   it (`cinco`'s translation note becomes `閩南語借詞 | 國語借詞`); a `root_id` naming it is pointed at the kept record;
   and the record is deleted. 4 example sentences and 25 headword entries in this build. Maintainer: "These spelling
   variants that end up being identical on the standard tier should end up as spelling variants on the original
   tier". Run as `--path <staging>/XML --bank <FormosanBank>`.
7. `QC/cleaning/remove_duplicate_sentences.py` removes a sentence only when its
   standard FORM **and** its translations equal another's (sentences with the same standard FORM and different
   translations were already combined by `generate_xml.py`, above). Maintainer: "Don't dedup based on
   the original tier. Dedup if standard tiers are identical."
   Run as `by_path --path <staging>/XML --apply` (defaults `--scope file`,
   `--tier standard`): it compares the base standard FORM (never a `ver="alt"`
   one) plus all translations, keeps the first sentence by id and deletes the
   rest (118 example sentences and 6 headword entries in this build; the headword entries removed have the same
   headword and the same senses as another, e.g. the third `'edox` 穀子，種子。, `H00614-3`).
8. An inline Python step writes `provenance.json` with the FormosanBank
   checkout's `git rev-parse HEAD` (without Git metadata it keeps the previous
   file and prints a warning).
9. The staged XML is copied to `XML/Amis/Safolu/amis_safolu_examples.xml` and
   `XML/Amis/Safolu/amis_safolu_headwords.xml`, and the provenance to `CodeAndDocs/provenance.json`.

#### Per-sentence decisions

`generate_xml.py` reads every per-sentence decision from these files; each
entry gives its reason.

- [`safolu_source_overrides.json`](CodeAndDocs/safolu_source_overrides.json):
  343 source fields that are repaired or decided. Each entry names the cleaned
  source text it expects (the build stops if upstream no longer matches) and
  what is published (`emitted`). The rules used for whole groups of entries are
  in the file's `description`.
- [`printed_additions.json`](CodeAndDocs/printed_additions.json): the 4
  examples the book prints but the source lacks, with where the book prints
  each.
- [`upstream_additions.json`](CodeAndDocs/upstream_additions.json): the 914
  examples the editors added after the snapshot, captured by
  [`upstream_additions.py`](CodeAndDocs/upstream_additions.py), whose header
  gives the rule that tells an addition from an edit.
- [`legacy_expansion_ids.json`](CodeAndDocs/legacy_expansion_ids.json): ids
  that earlier builds gave to extra sentences, kept fixed.
- [`definition_examples.json`](CodeAndDocs/definition_examples.json): the 161
  example sentences from definition fields, each with the text it came from;
  a sentence already published with the same translation is not added again,
  and one published with a different translation adds it to that sentence as
  `ver="alt"` (`alt_translation_of`; 3).

#### Headword entries

`generate_headwords.py` reads
[`headword_source.jsonl.gz`](CodeAndDocs/headwords/headword_source.jsonl.gz) (refreshed only by
[`headword_snapshot.py`](CodeAndDocs/headwords/headword_snapshot.py)) and these lists, all in
`CodeAndDocs/headwords/`:

- [`pos_labels.tsv`](CodeAndDocs/headwords/pos_labels.tsv): every bracketed label that opens a sense, and whether it
  counts as a part of speech. Those that do go to the sense's `TRANSL/@notes`, as in ILRDF_Dicts; a label standing
  alone applies to the senses after it in the same upstream entry. The others stay in the text.
- [`borrow_labels.tsv`](CodeAndDocs/headwords/borrow_labels.tsv): every borrowing label as printed (〈日語借詞〉,
  (閩南語借詞), …) and its note text. A label inside a sense goes to that `TRANSL/@notes`; a sense that is only a label
  goes to the `FORM`'s notes.
- [`repaired_breaks.tsv`](CodeAndDocs/headwords/repaired_breaks.tsv): 152 translations that the converter broke in
  two (at a paragraph break in the source document, or after a 。 inside brackets), each pair checked against the
  converter's own input and against the 2015 conversion of the printed manuscript. They are rejoined; where the
  2015 text has characters the converter's input lost at the break (5), those are restored.
  [`repaired_breaks_unchecked.tsv`](CodeAndDocs/headwords/repaired_breaks_unchecked.tsv) lists the 57 that the
  2015 text cannot check.
- [`example_pieces_removed.tsv`](CodeAndDocs/headwords/example_pieces_removed.tsv): headword translations that are
  only a piece of an example sentence (now in the examples file); they are not published as translations.
- [`homophone_split.tsv`](CodeAndDocs/headwords/homophone_split.tsv): headwords whose upstream entries share no
  meaning; each entry gets its own `S` (entries joined by a repaired break stay together).
- [`missed_headwords.tsv`](CodeAndDocs/headwords/missed_headwords.tsv): 29 headword lines the converter did not
  recognise, so their senses were filed under the headword before; 18 are split out (or joined to their own
  headword where upstream has one), and
  [`lost_headwords.tsv`](CodeAndDocs/headwords/lost_headwords.tsv) restores 7 that upstream lost, from the
  converter's input.
- [`restored_senses.tsv`](CodeAndDocs/headwords/restored_senses.tsv) and
  [`corrected_senses.tsv`](CodeAndDocs/headwords/corrected_senses.tsv): senses the converter's input lost or
  broke, from the 2015 text (each row cites the line).

Also left out of the headword translations: a sense that is only a cross-reference (同 X) or has no Chinese; a
heading such as 主要表示：; senses marked as an affix (前綴, 後綴, including when written without brackets) and
headwords with no sense left; affix headwords written with `-` or `…`; the sound descriptions of the letter
entries (`'`, `c`, … `y`; `a`, `i` and `o` keep their word senses). A reduplication tag left behind as a sense
(〔疊 2〕) becomes the `FORM`'s `Tag:` note. How the lists were derived from the converter's database and the 2015
text is in [`headwords/derivation/`](CodeAndDocs/headwords/derivation/).
