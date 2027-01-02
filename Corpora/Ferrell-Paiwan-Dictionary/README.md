# Ferrell (1982) Paiwan Dictionary

Raleigh Ferrell's *Paiwan dictionary* (1982) as structured data: the entries of
the Paiwan-English dictionary with their roots, the phrases and sentences
printed among them, and the example sentences of the grammar sketch.

## Languages and dialects

- **Language:** Paiwan, ISO 639-3 `pwn`
- **Dialects:** Central, Southern, Eastern, Northern, and unknown

The base variety is Kulalao (古樓, Laiyi Township, Pingtung). There is one
dictionary file per FormosanBank dialect label. Ferrell marks each line with
the source it comes from:

| Ferrell's mark | What it is (Plan and Abbreviations, p. x) | File (`dialect`) | `subdialect` |
| --- | --- | --- | --- |
| none | "elicited and checked by myself in the Kulalao dialect" | Central | not used: the file has this one source |
| Q | "southern Paiwan forms, especially from Tjua-qatsiɫay, as reported by Ogawa" | Southern | not used |
| T | "Tjuabar dialect" (土坂, Daren Township, Taitung) | Eastern | not used |
| W | "western Paiwan forms; supplied by Reverend John Whitehorn" | unknown | `W` |
| OD | "forms from dialects other than Kulalao" | unknown | `OD` |

Four W entries whose definition names Tjimul (三地), a Northern village, are in
a file of their own with `dialect="Northern"`
(`CodeAndDocs/source/dialect_overrides.tsv`).

A margin word printed with no mark and no meaning of its own (no definition,
or only a pointer such as `(= OD {pitsuq})`), under which every line carries
one and the same other mark, is filed under that mark: Ferrell prints it to
hold that source's derived forms, and the mark is on each line under it.
`pitseq (= OD pitsuq)`, with only `W ma-pitse-pitseq` "jointed" under it, is a
W record. 449 margin words are filed this way (W 336, Q 110, T 2, OD 1).

`subdialect` is used only where one file holds several sources: in
the two unknown-dialect files, on every FORM and TRANSL. A line printed with
two marks (`T/Q`, `W-OD`) is one record per mark.

The nine files under `XML/Paiwan/`:

| File | `dialect` | What it holds |
| --- | --- | --- |
| `Ferrell_Dictionary_Central.xml` | Central | dictionary entries (`dictionary="yes"`) |
| `Ferrell_Dictionary_Southern.xml` | Southern | dictionary entries (`dictionary="yes"`) |
| `Ferrell_Dictionary_Eastern.xml` | Eastern | dictionary entries (`dictionary="yes"`) |
| `Ferrell_Dictionary_Northern.xml` | Northern | dictionary entries (`dictionary="yes"`) |
| `Ferrell_Dictionary_Unknown.xml` | unknown | dictionary entries (`dictionary="yes"`) |
| `Ferrell_Dictionary_Phrases_Central.xml` | Central | phrases and sentences printed in the dictionary |
| `Ferrell_Dictionary_Phrases_Southern.xml` | Southern | phrases and sentences printed in the dictionary |
| `Ferrell_Dictionary_Phrases_Unknown.xml` | unknown | phrases and sentences printed in the dictionary |
| `Ferrell_Sketch_Sentences.xml` | Central | phrases and sentences of the grammar sketch |

The evidence behind each dialect label is in
[CodeAndDocs/dialect_provenance.md](CodeAndDocs/dialect_provenance.md).

## Source

Ferrell, Raleigh. 1982. *Paiwan dictionary*. Pacific Linguistics, Series C,
No. 73. Canberra: The Australian National University. DOI `10.15144/PL-C73`.
The book is x + 513 pages: a grammar sketch (printed pp. 1-48), the
Paiwan-English dictionary (pp. 53-364), an English-Paiwan index, and a page of
addenda (p. 503). The scanned PDF of the online edition is in
`CodeAndDocs/Ferrell_1982_Paiwan_Dictionary_PL-C73.pdf` (514 pages, SHA-256
`92ad7e17139a9caae8e9ef3be3ebec25fe862da0c02ed17fc735018da91a2474`).

Published here:

- **The Paiwan-English dictionary and the addenda**: every printed line (11,781),
  as a dictionary entry or, for multi-word lines, as a phrase.
- **The grammar sketch**: its phrases and sentences, and its single words where
  they are glossed (these are in the Central dictionary file).

Not published: the English-Paiwan index, which is an index to the dictionary;
affixes (see Notes and caveats); and the sketch's forms that are printed with
no gloss, belong to another language or to the dialect-comparison table, or are
reconstructions. Every source line that has no record of its own is listed with
its reason in `CodeAndDocs/rejected.tsv`.

There is no audio.

## Statistics

The table of word counts, audio, translations and glossing is generated from
`statistics/Ferrell-Paiwan-Dictionary_corpora_stats.csv` and appears on this corpus's page
on the [FormosanBank site](https://formosanbank.github.io/FormosanBank/).

## How to cite

If you use this corpus, or anything derived from it, in a publication, cite both
FormosanBank and:

Ferrell, Raleigh. 1982. Paiwan dictionary. Pacific Linguistics, Series C, No. 73. Canberra: Pacific Linguistics, The Australian National University.

## License

**License:** CC BY-SA 4.0
**Rights source:** Pacific Linguistics, 2015-05-20; evidence: ask maintainer

The cover page of the online edition reads: "©1982 Pacific Linguistics and/or
the author(s). Online edition licensed 2015 CC BY-SA 4.0, with permission of
PL."

## Notes and caveats

- **Roots.** A dictionary record that has a root names it in `original_root` (and `standard_root`) and the id of the root's own record in `root_id`. A line printed under a margin heading has that heading as its root. A heading the book cross-lists under another root (`naw : djanaw`) has that root; cross-listed under several roots, it lists them all, separated by commas. Any other heading is its own root where another record has it as its root (2,946 records), and has no root attributes where none does (1,344). A root the book prints with no definition, or only as the left side of a cross-listing, has a record with a FORM and no TRANSL.
- **Numbered homograph headings.** `abar (1)` and `abar (2)` are both `original_root="abar"`; `root_id` says which one a line is printed under.
- **Morphemes come from Ferrell's hyphens and infix marks, and are not glossed.** Every record has a W tier; a word gets Ms only where Ferrell marks its morpheme boundaries, so a word without Ms may still have several morphemes. The book glosses whole entries, not morphemes, so neither the Ms nor the Ws of a dictionary record have a TRANSL (the record's translation is on the S).
- **Affixes have no record.** The book's affix headings (`ka-`, `-an`, `/m/`) and the affixes cited in the grammar sketch are left out. A short bound form glossed in plain words (`ru-` "to do habitually", `ke-` "to eat, consume, drink") is left out where it was judged an affix and kept where it was judged a bound root; the list is `CodeAndDocs/source/affix_rulings.tsv`. A bound form that is kept (`ki-` "get, obtain (thing)", `-maza` "here") carries `bound="yes"` on its record. A word printed under an affix heading has no root, unless the line itself prints one in parentheses.
- **How far a source mark inside a definition reaches.** The book does not say. This corpus reads a mark as covering every sense after it, up to the next mark. 29 definitions have an unmarked sense after a marked one: in `to grab someone, grapple with; W to grapple to the ground; rape`, both "to grapple to the ground" and "rape" are in the W record. The unmarked sense may in fact be Ferrell's own Kulalao.
- **Cross-listings with the longer word at the margin** (`mapu : apu (to chew betelnut)`, 60 lines): the margin word is not the record's root and gets no record. No other record has one of these as its root, so they have no root attributes.
- **One headword is written without its printed punctuation:** the book prints `tju !` ("I don't believe you!; You're lying!"); the entry is `tju` (`headword_rulings.tsv`).
- **One headword has its infix notation corrected:** the book prints `ts/maɫeqiɫ-an` ("to be stubborn, hard-headed", p. 306) with one slash, where an infix is written between two; the entry is `ts<m>aɫeqiɫ-an`, with the printed form in its note (`headword_rulings.tsv`).
- **The W forms are in Whitehorn's cross-dialect spelling.** Whitehorn wrote one spelling for all dialects: by his own account he took "the commonest combination - i.e. velar (k) and uvular (q) - ... as standard", and "where the north-west dialects have the fricative in final position, other dialects have the continuant". So a W form, and the PHON generated from it, shows that standard spelling (q, final w) and not how his north-western speakers pronounced the word (glottal stop, final v). The conversion to the standard orthography changes Ferrell's letters only and does not undo this.
- **References to other entries are notes, not translation.** A bracketed pointer after a definition (`prison (cf. qatsang pigpen)`, `to lick (= djilaq)`, `flag, banner (see laya)`) is the FORM's note, and the translation is the English definition alone. A line that prints only such a pointer (`aqup (see pinaqup wash face)`) has no translation. Paiwan words used inside English text or an English comment stay in the translation.
- **Four words are both Central and W.** The grammar sketch is taken to describe Kulalao, so its single words are Central records. Four of them, `ɫakev`, `laub`, `retjretj` and `rezrez`, are also dictionary margin words printed with no mark of their own and only W lines under them, which are filed W. The corpus therefore takes both Central and W to have these forms, and each has a record in both files.

## Reproduction and processing

### How to reproduce

```bash
bash Corpora/Ferrell-Paiwan-Dictionary/CodeAndDocs/generate_xml.sh
```

The FormosanBank commit the published XML was last built with is recorded in
[CodeAndDocs/provenance.json](CodeAndDocs/provenance.json) (provenance
only, a rebuild always runs the current tools).

The build needs the FormosanBank Python environment and the checkout around the
corpus, whose `QC/` tools, `Orthographies/ConversionTables/Paiwan_Ferrell_113.tsv`
and `Glossing/ConversionTables/Ferrell-Paiwan-Dictionary.tsv` it uses. It needs
no network and does not read the PDF: it starts from the transcription tables
in `CodeAndDocs/source/`. It builds in a temporary directory and replaces
`XML/Paiwan/` only when every step has succeeded. There is no `validate.sh`;
the corpus's own check is

```bash
python -m pytest Corpora/Ferrell-Paiwan-Dictionary/CodeAndDocs/tests -q
```

which verifies that every row of the two transcription tables is either a
record in the XML or listed in `rejected.tsv` with a reason.

### What each step does

The inputs, all in `CodeAndDocs/source/`:

| File | What it is |
| --- | --- |
| `ferrell_dictionary.tsv` | one row per printed line of the Paiwan-English dictionary and the addenda (11,781 rows): page, line, indent level, form, source marks, definition, and how the row was checked against the scan. Paiwan words cited inside a definition are in braces. |
| `ferrell_sketch.jsonl` | the Paiwan material of the grammar sketch (1,536 items), each with its page, its kind, and, where it is not published, the reason |
| `scan_review_rulings.tsv` | forms and definitions settled by reading the scan, line by line |
| `english_corrections.tsv` | printed English misspellings and their corrections (45) |
| `bracket_corrections.tsv` | definitions printed with an unbalanced bracket, mended (10) |
| `headword_rulings.tsv` | headwords written otherwise than printed (2) |
| `supplied_forms.tsv` | a form the book leaves unprinted, supplied (1) |
| `alternate_spellings.tsv` | printed alternate spellings, written as `ver="alt"` FORMs (4) |
| `dialect_overrides.tsv` | records filed under a dialect other than their mark's (4) |
| `affix_rulings.tsv` | short bound forms judged an affix or an entry, one by one |
| `swadesh_rulings.tsv` | Ferrell's equivalence statements decided one by one: a pair kept or left out, or the record a word means (7) |

Every correction table is checked against the text it was made on: the build
stops if a row no longer matches.

`generate_xml.sh` runs, in order:

1. **`generate_xml.py`** (tables to original-tier XML). Every count below is
   from `build_report.json`, which also lists the lines behind it.

   *Corrections to the transcribed text*, each a row of a table that the build
   checks against the text it was made on:
   - 45 printed English misspellings (`english_corrections.tsv`);
   - 10 definitions printed with an unbalanced bracket
     (`bracket_corrections.tsv`);
   - 5 forms and 4 definitions settled by reading the scan
     (`scan_review_rulings.tsv`; the other 129 rows confirm the transcription,
     and 3 lines that could not be decided from the scan are left as
     transcribed);
   - 2 headwords written otherwise than printed (`headword_rulings.tsv`, see
     Notes and caveats);
   - 1 form supplied for a line printed without one: `ka`, "when (in past)",
     p. 104 (`supplied_forms.tsv`).

   *Notation.*
   - Ferrell's infix notation `k/m/an` is written `k<m>an`.
   - The braces that mark cited Paiwan words in the table are removed.
   - Sense numbers are removed: `(1) a; (2) b` becomes two translations of one
     record (141 definitions); a single leftover number is dropped (66).
   - A focus mark (`to eat [AF]`) is taken out of the translation and written
     as the `voice` attribute of the word's W FORM (37 dictionary entries, 23
     words of the sketch's gloss lines). For a phrase it is a note on the
     record's FORM (`voice: AF`, 2 phrases).
   - A bracketed pointer to another entry (`cf. X`, `= X`, `see X`) is moved
     from the translation to the FORM's `notes` (574). A line that prints only
     a pointer has no translation (160).
   - An equivalent, `kuḍemel W (= keḍemel thick)`, is written with its gloss
     first: `thick (= keḍemel)` (4). Where the line prints only the reference
     and the word referred to has exactly one definition, that definition is
     copied in before the reference (5); otherwise the line is left as printed
     (32).

   *From lines to records.*
   - A margin line is a heading; an indented line is a sub-entry of the
     heading above it.
   - A heading printed with no definition is a record with a FORM and no
     TRANSL (873).
   - A cross-listing `x : y (gloss)` gives a record for `y` (866 lines; 44 of
     them list several forms, one record each). `x` gets a record with no
     TRANSL where it has none of its own (797).
   - Printed alternatives of a form (`au / ?au`) are one record each (3
     lines); the 4 spellings in `alternate_spellings.tsv` are a second FORM
     (`ver="alt"`) on one record.
   - Optional material (`mar(e)-aɫak`) gives two records, without and with it
     (14 lines).
   - A sense marked for another source (`small bird (sp.); W puppy`) is a
     record of its own in that source's file (494 definitions, 500 records). A
     sense that is that source's word with a gloss of its own (`mayar :
     saɫumayar crayfish; Q taɫumayar small shrimp or lobster`) is a record
     of that word; where the book also prints the word as an entry of its own,
     in the same source with the same definition, the two are one record, the
     entry, with the root of the line the word was cited on (1). A
     line printed with two source marks (`T/Q`) is one record per mark (8).
   - Each record is filed by its source mark (see Languages and dialects); 4
     records are filed by `dialect_overrides.tsv`, and the records of 449
     unmarked margin words by the one mark of the lines under them (with the
     record made for the left side of `zanay : tjuzanay`).
   - A line of more than one word goes to the phrase file of its dialect
     (733). The phrase files are not `dictionary="yes"` and carry no root.
   - Numbered homograph headings (`abar (1)`, `abar (2)`) keep their number as
     a note on the FORM (`Homograph 1 of abar`, 162).

   *Affixes.* A form written with a hyphen at either edge, or an infix alone,
   gets no record when it is 3 letters or fewer and glossed only with a
   bracketed description of its function (`-an "(specific location in time or
   space ...)"`), when it is a combination of affixes (`pa-sa-`), or when its
   meaning consists only of pronouns (`-aken "I, me"`). Short bound forms
   glossed in plain words are listed one by one in `affix_rulings.tsv`. In all,
   80 dictionary lines and 57 sketch words are left out; 43 bound forms are
   entries. Every record of the dictionary files whose form has a hyphen at
   either edge, or is an infix alone, gets `bound="yes"`.

   *Words and morphemes.*
   - Every record has a W tier, one W per word of its form (15,049 W in
     13,352 records). A token with no letter (`...`) is not a word.
   - A word Ferrell writes with morpheme boundaries gets an M tier from them
     (7,626 words, 19,024 M): `ri-adam-an` gives `ri`, `adam`, `an`; an infix
     gives the host with `-` where the infix goes, then the infix:
     `s<m>an-adam` gives `s-an`, `-m-`, `adam`. In 7 words Ferrell writes a
     single consonant between hyphens (`q<m>uzi-m-uzip`); it is a morpheme of
     its own here (`q-uzi`, `-m-`, `m`, `uzip`).
   - A word with no boundary marks has no M: Ferrell does not say it is a
     single morpheme. Neither does a bound form that is one morpheme
     (`-anan`, `ki-`, `<ar>`: 57 words).
   - 16 records have no W tier because a word holds optional material or a
     slash (`ki-san(e)-paveli`, `ḍ/alemḍem`, `ḍusa (a) puluq`), which a W
     FORM may not contain.
   - W and M ids are the record's id plus `.W1`, `.M1`; the words of the
     sketch's glossed sentences keep their ids (`_W1`).

   *Roots* (`original_root`, `root_id`).
   - A sub-entry's root is its heading. A heading that is the root of another
     record is its own root (2,946); a heading that is the root of no other
     record has no root attributes (1,344).
   - The record made from a cross-listing `x : y` has root `x`; so does `y`'s
     own entry, where it has one. Cross-listed under several roots, an entry
     lists them all (71 records). Where the margin word is the longer one
     (`mapu : apu`, 60 lines), the margin word is not the record's root.
   - A line with the same spelling as its heading does not have the heading
     as its root (6).
   - These 66 records are the root of no other record, so they have no root
     attributes.
   - A phrase is never a root: the lines under the multi-word heading
     `ɫaku a` have no root (3 records).
   - A line under an affix heading has no root (125), unless the line prints
     one in parentheses (10).
   - A word printed under an affix heading and again under its root is one
     record, with the root: 16 with the same definition, 67 where the two
     wordings differ and both are kept as translations.

   *The grammar sketch* (1,536 items).
   - Its phrases and sentences are `Ferrell_Sketch_Sentences.xml` (117); 27
     have the word-by-word gloss line the sketch prints, as glosses of their
     W tier. The others have a W tier without glosses.
   - Its glossed single words join the Central dictionary file: 156 that
     repeat an entry's form and translation are dropped; 317 add their
     translation to the entry with the same form
     (`notes="grammar sketch, printed p. N"`); 260 are entries of their own,
     with no root. Where a form has several entries, the word goes to the one
     with that meaning (12) or becomes a new entry (8).
   - Not included: 335 forms listed without a gloss and 133 with no gloss or
     translation printed; 46 reconstructions (marked PAN) and 56 forms the
     sketch marks for another language or another Paiwan village; 31 rows of
     the dialect-comparison table; 14 analysis formulas; 10 starred forms; 4
     words given only as "in various dialects".

   *Cross-dialect equivalents* (`swadesh_id`, POL-069). Where Ferrell states
   that a word of one source is another source's word for the same thing, the
   records of both get one `swadesh_id`, `ferrell-paiwan:<line>` (the printed
   line of the set's first statement). The statements counted:
   `(= {X})`, a source mark before the word (`(W {X})`, `(OD variant {X})`),
   `(cf. {X} ibid.)`, `(other dialects {X})`, `(see variants T {X}, W {Y})`,
   and `; W {X}` outside brackets; a bare `(cf. {X})` is not counted. The
   other word's source is the mark printed before it, else the marks it is
   printed with. A word with several records is matched by the source named,
   then by meaning (English words in common, plurals folded); the pairs
   decided one by one are in `swadesh_rulings.tsv`. Statements chain into sets.
   No other source is consulted: the identifier records only Ferrell's own
   claim. 145 statements name a word of another source; 133 are used, giving
   102 sets of 2 to 5 records (248 records). Left out: 8 with no record at one
   end, 1 whose two words are from one source once filed, and 3 by
   `swadesh_rulings.tsv`. The sets and their
   labels are listed in `build_report.json` (`swadesh sets`); the labels go to
   `QC/validation/swadesh_registry.tsv`.

   It writes `rejected.tsv` (every source line with no record of its own, and
   why: 1,321) and `build_report.json`.

   Then the parse register (`Glossing/ParseRegister/Ferrell-Paiwan-Dictionary.tsv`, applied by
   `QC/glossing/apply_parse_register.py`; POLICIES.md, "Changing how a word is cut into morphemes") re-cuts the
   one word it lists: the sketch's `<m>-adjuq` is written `m-adjuq`, a prefix, as the record's own form `madjuq`
   has it. The word FORM's `notes` keeps what the source wrote. It changes the original tier, so it runs before
   the cleaner.
2. **`QC/cleaning/clean_xml.py`**: the shared cleaning. Its report is kept out
   of `XML/`.
3. **`QC/utilities/standardize.py --tsv_path Orthographies/ConversionTables/Paiwan_Ferrell_113.tsv --segmented-without-m-tier`**:
   writes the standard FORM of every record, word and morpheme (`ts` to `c`,
   `ḍ` to `dr`, `ɫ` to `lj`, `?` to `'`, stress accents removed) and derives
   `standard_root` from `original_root`. The record's standard FORM has no
   morpheme boundaries (`s<m>an-adam` becomes `smanadam`); the W and M
   standard FORMs keep them.
4. **`QC/glossing/apply_gloss_standard.py --voice-attribute-only`** with
   `Glossing/ConversionTables/Ferrell-Paiwan-Dictionary.tsv`: writes the
   standard FORM's `voice` from the original's (AF to AV, OF to PV, RF to LV,
   IF to OV). No standard gloss tier is written.
5. **`QC/utilities/add_phonology.py --orthography Ferrell`**: adds PHON.
6. Installs the result as `XML/Paiwan/` and records the FormosanBank commit in
   `provenance.json`.

There is no manual-edits step: every correction is a row of a table.
