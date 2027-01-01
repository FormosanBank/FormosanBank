# Blust (2003) Thao Dictionary

Robert Blust's *Thao Dictionary* (2003), the standard reference work for Thao,
as structured data: the dictionary's entries and definitions, its example
sentences, and the five interlinear texts printed in the book.

## Languages and dialects

- **Primary language:** Thao, ISO 639-3 `ssf`
- **Dialect:** Thao

All 22 XML files under `XML/Thao/` declare the same values on `<TEXT>`:
`xml:lang="ssf"`, `dialect="Thao"` and `glottocode="thao1240"`.

## Source

- **Source:** Robert Blust's 2003 *Thao Dictionary*, official Academia Sinica open-access PDF
- **Basecamp card:** [7012450955](https://app.basecamp.com/3340659/buckets/31258415/card_tables/cards/7012450955)
- **Published:** 2026-09-11. Developed in a private dev repo and ported here
  once it passed QC; see "Canonical XML regeneration" for how to rebuild it.

#### Overview

Robert Blust's *Thao Dictionary* (2003) is the standard reference work for Thao, a Formosan language of central Taiwan spoken around Sun-Moon Lake. Published by the Institute of Linguistics (Preparatory Office), Academia Sinica, it runs to over a thousand pages and records the language in far more depth than any other source: headwords and the forms derived from them, grammatical labels, definitions, etymologies reaching back to Proto-Austronesian, and thousands of example sentences collected from speakers.

This corpus is the whole of that linguistic material. It contains the dictionary itself — 7,650 entries (headwords, derived forms and set phrases), each with its English definition and the root Blust files it under, and a record for each of the 565 roots that have no entry of their own — alongside 8,591 example sentences, and the five interlinear texts printed on pages 244–274, which are narrative rather than lexical and carry word-by-word glosses. Every sentence records the printed page it came from, the entry it belongs to, and its sense number, so anything here can be traced back to the book.

Thao is severely endangered, with very few remaining first-language speakers. Blust's dictionary is the most substantial record of it that exists, and this is the first time it has been available as structured, searchable data.

#### Corpus scope

The authorization from the Institute of Linguistics covers **the linguistic
material in the book**, not a named list of sections (maintainer's ruling,
2026-09-11). That is the five interlinear texts on printed pages 244-274 and
the Thao-English dictionary on printed pages 280-1068 -- its headwords, derived
forms, grammatical labels, definitions, etymologies, notes and
cross-references, as well as its example sentences. Front matter, the
expository chapters and the English-Thao index are not corpus source material
and are excluded.

The published XML is 7 files:

| files | what they hold | sentences |
|---|---|---|
| `blust_2003_thao_entries_0280_1068.xml` | the word list: entries and derived forms, one per published sense (7,650, of which 354 are set phrases of more than one word), and a record for each root that has no entry of its own (565). `dictionary="yes"` (see "The word list and its roots") | 8,215 |
| `blust_2003_thao_examples_0280_1068.xml` | the example sentences, one per example reading | 8,591 |
| 5 `blust_2003_thao_text_*.xml` | the five interlinear texts | 167 |

#### Audio

There is no audio. The XML carries no `AUDIO` element.

## Statistics

The table of word counts, audio, translations and glossing is generated from
`statistics/Blust-Thao-Dictionary_corpora_stats.csv` and appears on this corpus's page
on the [FormosanBank site](https://formosanbank.github.io/FormosanBank/).

## How to cite

If you use this corpus, or anything derived from it, in a publication, cite both
FormosanBank and:

Blust, R. (2003). *Thao dictionary*. Institute of Linguistics (Preparatory Office), Academia Sinica.

## License

**License:** CC BY-NC 4.0
**Rights source:** Institute of Linguistics, Academia Sinica, 2024-01-30; evidence: ask maintainer

CC BY-NC 4.0.

The Institute of Linguistics (Preparatory Office), Academia Sinica — the publisher and economic rights holder of the *Thao Dictionary* — authorized FormosanBank to reprint, reproduce and adapt the linguistic material in the book under this licence.

The Institute of Linguistics (Preparatory Office), Academia Sinica — the
publisher and economic rights holder of Blust's 2003 *Thao Dictionary* —
authorized FormosanBank to reprint, reproduce and adapt **the linguistic
material in the book** under CC BY-NC. That wording is the grant's own, and is
what puts the dictionary's headwords and definitions in scope alongside the
interlinear texts and example sentences (maintainer's ruling, 2026-09-11). The operative terms and the
checksum of the authorization document are recorded in
`CodeAndDocs/rights-evidence.json`; the document itself stays in ignored
`Private/` storage. Per POL-042 the XML's `@copyright` carries the licence
value alone — the permission behind it is documented here and nowhere else.

## The word list and its roots

The `entries` file is a word list (`dictionary="yes"` on `<TEXT>`).
Each `<S>` is one word with its definition. An entry Blust files under a root,
and an entry that is the root of others, names its root:

```xml
<S id="blust-entry-p0280-s011" source="printed p. 280; entry 'acay'; sense 6; bound root marked with bars"
   original_root="acay" standard_root="athay" root_id="blust-entry-p0280-r001">
    <FORM kindOf="original" notes="Grammatical label: [LF1s]">ka-ma-p-acay-ak</FORM>
    <FORM kindOf="standard">ka-ma-p-athay-ak</FORM>
    <TRANSL xml:lang="eng">I killed</TRANSL>
    <W id="blust-entry-p0280-s011-w001">
        <FORM kindOf="original" voice="LF">ka-ma-p-acay-ak</FORM>
        <FORM kindOf="standard" voice="LV">ka-ma-p-athay-ak</FORM>
        ...
```

- **`original_root`** is the root in Blust's spelling, **`standard_root`** the
  same root in the standard orthography, and **`root_id`** the id of the
  root's own `<S>`. The dictionary states the root of every form, in one of
  two ways, and nothing is inferred from a word's shape:
  - a form listed as a numbered sense of a root's entry has that entry's
    headword as its root (*ka-ma-p-acay-ak*, sense 6 of *acay*);
  - a form listed at its own place in the alphabet carries Blust's
    cross-reference to its root (*ag-qulha* → `qulha:2`), and has the root the
    cross-reference names.

  A word that heads an entry of its own with no cross-reference is filed
  under no root. If other entries name it as their root, it is its own root
  and its `root_id` is its own id (1,354 entries, *ina* "mother"). If no
  entry names it, it has none of the three attributes (776 entries,
  *Abish*). Blust never files a root under another root.
  One root's entry has a second sense spelt like the root itself (*ina*
  "mother"; *ina* + a name, "aunt"): that sense is not filed under the
  first, because two entries with the same spelling are never each other's
  root, and it is the root of nothing, so it has no root attributes.
- **Every root has an `<S>`.** A root with no entry of its own gets a record
  with a FORM and no translation, whose id ends `-rNNN`
  (`blust-entry-p0280-r001`, *acay*): 565 records. 563 are bound roots, which
  Blust prints between bars or before a colon, and they carry `bound="yes"`
  (no hyphen is added: the book does not say which side takes an affix); the
  other two are *taku* and
  *tunu*, which the book lists only inside a phrase.
- **Several roots.** One entry is listed under two roots, *kan qca-k* "I
  stepped on it" (under *kan* 2 and *qca* 2). Its three root attributes hold
  both, separated by a comma, in the same order.
- **Homograph roots.** Blust prints 98 root spellings more than once, with a
  number (*ara* 1, *ara* 2). Their `original_root` is the same and their
  `root_id` differs. The number itself is in `FORM/@notes`
  (`Homograph 1 of ara`), on the root's record and on the forms listed in its
  entry. Two numbered roots that are both bound (*utu* 1, *utu* 2) are two
  records with the same FORM and no translation (10 spellings, 22 records).
- **`voice`** is on the word's FORM (the `<W>` inside the entry) where Blust's
  grammatical label names a focus: `AF`, `PF` or `LF` on the original FORM,
  `AV`, `PV` or `LV` on the standard FORM. It is read off the label only, with
  one exception: *fanuz*, whose focus Blust names inside the definition. Where
  the label names two focuses, both are written: `/` between alternative
  readings (*b-in-iqsir* `[AFc; PFc]`: `AF/PF`, `AV/PV`) and `.` where both
  apply to the word (*k-m-atqtu-ak* `[AF/LF1s]`: `AF.LF`, `AV.LV`). A reading
  with no focus adds nothing (*malhinuna* `[AF; F]`: `AF`). `[AF?]` and
  `[LF2c]` (2 entries) get no `voice`, and neither does a set phrase; the
  label itself is always in `FORM/@notes`. Example sentences carry no `voice`.
- **The other labels** (`[I]` imperative, `[S]` stative, `[C]` causative,
  `[IC]` inchoative, `[IT]` iterative ...) are in `FORM/@notes` as
  `Grammatical label: [...]`, as printed.
- **Definitions keep their parentheses**: *aliwa-k* "I ask for something out of
  asserted need; I don't have enough (said in begging for something)".
- **No affix has an entry.** The dictionary lists none.
- **Set phrases** (*kay tunu-an*, *m-in-acay a buqan*) are entries like any
  other, with the root Blust files them under.
- **References to another Thao word** that Blust attaches to a definition are
  in `FORM/@notes`, not in the translation: *pat*, whose whole definition is
  "(see shpat)", has no translation.
- **Senses glossed `(don't) ...`** are imperatives that Blust glosses for both
  polarities; the gloss is as printed (*ag-ka-kakalay* "(don't) shiver").
- **Example sentences** name the entry and sense they are printed under, and
  the word they illustrate, in `S/@source`:
  `printed p. 280; entry 'acay'; sense 3; ...; illustrates 'k–acay'`.

## Notes and caveats

**Blust labels whole words, not morphemes.** His grammatical labels (e.g. `[PF1s/c]`, `[C/PF]`) describe a whole word and do not say which affix carries which category. In each example sentence, the word the example illustrates carries his label as a word-level gloss, with the codes joined by `.`: `[PF1s/c]` → `PF.1s.c`, `[C/PF]` → `C.PF`. **The `.` does not mean the categories sit in one morpheme**: *k–in–alawa–ik* `PF.1s.c` "was made by me" has two affixes (*-in-*, *-ik*). Where Blust gives a word two alternative readings with a semicolon, the gloss writes them with `/`, which means "or" (`[AF; F]` → `AF/F`, *malhinuna* "speak; will speak"). The morphemes (M tier, from his hyphens) carry no glosses. His label as printed is kept in the gloss's `notes`.

**Morpheme boundaries are part of the text.** Blust prints morpheme boundaries in the dictionary examples but not in the interlinear texts, and those hyphens are carried through into the standardized tier. This corpus therefore tokenizes differently from the other Thao material in FormosanBank, and word counts are not directly comparable. The sentences are also segmented into word and morpheme tiers.

**Two of Blust's glosses are corrected on the standard tier.** In text 2, Blust glosses *izaháy* as "was-seen" twice (sentences 25 and 26), which seems very unlikely given its structure and how it is glossed elsewhere ("that", "those", "there"). In context it is almost certainly "those", and it is corrected to "those" on the standard gloss tier. One of those "was-seen"s (sentence 26) appears to belong to the preceding word *riqazan*, which Blust glosses "(when)"; that seems unlikely given the word's construction and that it is glossed "seen" elsewhere, so on the standard tier *riqazan* is glossed "was-seen". The original tier keeps Blust's glosses as printed.

**One name is moved out of the entry it is printed under.** On p. 448 the book prints *Kansuaz* "male name (brother of Kilash)" as sub-sense 1a of the herb *kandash*. Every other personal name in the dictionary is a headword of its own, so here *Kansuaz* is an entry with no root, not a form of *kandash*.

**One record stands for two entries *Pita*.** The book has *Pita* 2 "male name (son of Qaitan)" and *Pita* 3 "a dog name (for male or female dogs)" (p. 725). The English for a name is the name, so both would be the same record; one is published, and its notes give both uses.

FormosanBank's standard tier also drops Blust's stress accents. These sometimes distinguish homographs with different meanings. They remain on the original tier.

## Reproduction and processing

### How to reproduce

From the FormosanBank repository root:

```bash
bash Corpora/Blust-Thao-Dictionary/CodeAndDocs/generate_xml.sh
```

The build needs Python with the packages in `requirements.txt` (PyMuPDF and
lxml) and a FormosanBank checkout around the corpus, whose `QC/` tools and
`Orthographies/` tables it uses. It does not read the source PDF and needs no
network: it starts from the JSON intermediates committed in `CodeAndDocs/`
(see "What each step does"). It replaces `XML/Thao/`. There is no
`validate.sh` for this corpus; the checks are the `unittest` commands below.

#### Reproducible source acquisition

```bash
python3 CodeAndDocs/download_source.py
python3 CodeAndDocs/download_source.py --check
python3 -m unittest CodeAndDocs/test_source_lock.py -v
python3 CodeAndDocs/extract_source.py --check
python3 -m unittest CodeAndDocs/test_extraction.py -v
python3 CodeAndDocs/expand_source.py --check
python3 -m unittest CodeAndDocs/test_expansion.py -v
```

The exact 1,117-page PDF is locked by byte count and SHA-256 in
`CodeAndDocs/source-lock.json`. The PDF and authorization document remain in
ignored `Private/` storage. Their hashes and operative provenance are recorded
without committing private evidence.

`download_source.py` fetches the PDF from the official Academia Sinica URL
recorded in `source-lock.json` into `Private/` when it is not already there,
and verifies its size and SHA-256; with `--check` it only verifies. The
`--check` modes of `extract_source.py` and `expand_source.py` re-derive their
JSON from the PDF and compare it with the committed file.

#### Canonical XML regeneration

One entry point (POL-047), run with whatever FormosanBank tools are in the
checkout — never a pinned one (POL-048):

Run from this directory. The surrounding FormosanBank checkout is found
automatically, so there is nothing to point at:

```bash
python3 -m pip install -r requirements.txt
./CodeAndDocs/generate_xml.sh
./CodeAndDocs/generate_xml.sh --check
python3 -m unittest CodeAndDocs/test_xml.py -v
```

The build emits the raw source tiers, applies the canonical cleaner once,
creates standard FORM with the reviewed Blust-to-Ortho113 table, and creates
original and standard PHON with the recorded orthography profiles. `--check`
rebuilds in a temporary directory and requires byte-identical XML. The
canonical output is 7 files under `XML/Thao`; no `Final_XML/` tree is used.

The FormosanBank commit the published XML was built against is recorded in
[CodeAndDocs/provenance.json](CodeAndDocs/provenance.json) (POL-052). It is
provenance, not a gate: a mismatch is noted on stderr and the build proceeds.

**No POL-047 deviation.** Every step is the shared tool, unwrapped. The two
orthography tables this corpus needs are registered in FormosanBank's own
`Orthographies/` and read from there like any other corpus's:

| file | what it is |
|---|---|
| [Orthographies/Blust2003/Thao.tsv](../../Orthographies/Blust2003/Thao.tsv) | the source orthography profile, for `add_phonology.py --orthography Blust2003` |
| [Orthographies/ConversionTables/Thao_Blust2003_113.tsv](../../Orthographies/ConversionTables/Thao_Blust2003_113.tsv) | Blust's spelling to Ortho113, for `standardize.py` |

Keeping them there rather than under `CodeAndDocs/` is deliberate: a
corpus-local conversion table escapes the repo-wide symbol sweep, which is
what POL-056 exists to prevent.

### What each step does

#### Before the build: extraction and parsing (committed intermediates)

These scripts read the locked PDF in `Private/`. `generate_xml.sh` does not run
them; it reads their committed output.

- `CodeAndDocs/extract_source.py` (with `CodeAndDocs/pdf_text.py`) streams the
  pages and writes `CodeAndDocs/extracted-records.json`: the five texts and the
  dictionary's example sentences.
- `CodeAndDocs/expand_source.py` reads `extracted-records.json`,
  `slash-alternatives.json` and `slash-translations.json` and writes
  `CodeAndDocs/expanded-records.json`, with optional material and slash
  alternatives expanded.
- `CodeAndDocs/parse_entries.py` parses the dictionary against a declared
  schema and writes `CodeAndDocs/entry-records.json`.

The deterministic extraction contains five texts with 166 sentences and 2,543
raw aligned word positions, plus 8,368 dictionary examples. Explicitly optional
material and slash alternatives are expanded mechanically into complete
records, producing 167 text sentences with 2,554 aligned word positions and
8,630 dictionary sentences. In the texts, a visible gap (over 0.6 pt) inside what
the PDF sets as one run of letters is a word boundary, in the Thao line and,
where the later piece starts under a Thao word, in the gloss line (*makiara sa*,
*Shlilitun* "little-people" + *miku* "want"); the small-capitals Thao word *A*
is read as a word. Custom PDF glyphs, line-break hyphenation,
dictionary column order, and inline italic terms are handled explicitly in
`CodeAndDocs/pdf_text.py` and `CodeAndDocs/extract_source.py`. The recorded
visual review is in `CodeAndDocs/source-fidelity-review.json`.

The entry apparatus is parsed separately by `CodeAndDocs/parse_entries.py` into
`entry-records.json` -- 6,505 entries and 12,062 senses -- and built into XML by
`CodeAndDocs/build_entry_xml.py`. The two are kept in separate files because
they are different kinds of text, not for any rights reason: one S per sense in
`blust_2003_thao_entries_0280_1068.xml` (one-word forms) and
`blust_2003_thao_entry_phrases.xml` (forms of more than one word), one S per
example in `blust_2003_thao_examples_0280_1068.xml`.

#### The build, step by step

`CodeAndDocs/generate_xml.sh` passes its arguments to
`CodeAndDocs/regenerate.py` (`--check`; `--formosanbank <path>` or
`$FORMOSANBANK_PATH`, used only when no surrounding checkout is found;
`--python`). `regenerate.py` finds the FormosanBank checkout (the first parent
folder containing `QC/utilities/standardize.py`), prints whether its HEAD
matches the commit in `provenance.json`, and builds everything in a temporary
folder, in this order:

1. **`build_xml.py --output-dir <tmp>/XML/Thao --texts-only`** (corpus-local).
   Reads `expanded-records.json` and stops unless it holds the reviewed total
   of 8,797 sentences. Writes only the five `blust_2003_thao_text_NN.xml` files
   (167 S, ids `blust-text-tNN-sNNN`): an original FORM per sentence (Blust's
   quotation glyphs normalized), English TRANSLs with editorial parentheticals
   moved to `TRANSL/@notes` by `QC/utilities/parentheticals.py`, and a W tier
   whose words carry their printed glosses (a printed footnote becomes
   `Source footnote:` in the gloss's `@notes`). A W FORM, here and in the
   examples, carries no comma and no sentence punctuation, quotation mark or
   bracket at its edges; the sentence FORM keeps them as printed. The
   apostrophe stays (it is the glottal-stop letter), and so does the final dot
   of Blust's abbreviation *lh.a.q.* "deer". Every `<TEXT>` gets the
   citation, BibTeX citation, `copyright="CC BY-NC 4.0"`, `xml:lang="ssf"`,
   `glottocode="thao1240"` and `dialect="Thao"`. It replaces its output folder
   wholesale, which is why it runs first.
2. **`build_entry_xml.py --output-dir <tmp>/XML/Thao`** (corpus-local, adds
   files). Reads `entry-records.json`, `curated-readings.json` and
   `slash-translations.json`, and writes the entries file, the examples file
   and the phrases file (the numbers in the first two names are the printed
   pages the dictionary covers, 280-1068).
   - Entries (ids `blust-entry-pPPPP-sNNN`): one S per sense; FORM is the
     headword or derived form, TRANSL the English definition. The etymology
     (first sense only), grammatical label, homograph number and an inferred
     sense number go in `FORM/@notes`.
   - Roots: each sense gets the root Blust files it under. A sense with a
     cross-reference (`kakalay:2`, `ara1:2` with a homograph number) takes the
     headword the cross-reference names; any other sense takes its own
     entry's headword. The root is written in the spelling of the original
     FORM tier (Blust's quote convention, then the shared cleaner's
     `clean_text`); a root printed with an optional final letter (`bizu(h)`,
     5 roots) is written without it, as its own entry's FORM is. Eight
     cross-references do not lead to exactly one entry holding the form at
     the sense they name; the root is still the one printed, and
     `--report <file>` lists them.
   - Root records: for each root that some entry is filed under and that has
     no line of its own among the entries, an S with the root as FORM and no
     TRANSL, id `blust-entry-pPPPP-rNNN` (the page its entry opens on). These
     go to a working file, `blust_2003_thao_root_records.xml`, which the
     build holds aside after step 6 and merges in at step 9.
   - Every reading, of one word or several, goes to the entries file, with
     `original_root` on its S and `dictionary="yes"` on the file; its
     definition is published as printed, parentheses included. Where the two listings of a form name different roots,
     `original_root` holds both, separated by a comma.
   - `source-corrections.json` is applied to the parse first. Each row is
     checked against the parse and stops the build if it no longer matches:
     11 headwords of several words of which the parse kept only the first
     (*masizaq a bukay*); 6 definitions (three references moved to the FORM's
     notes, the focus of *fanuz*, the definition of *lhupish-in*, a stray
     bracket before the definition of *shupilh-in*); *Kansuaz*, made an entry
     of its own; the two entries *Pita*, published as one record whose notes
     give both uses; and 33
     English words (26 compounds the book hyphenates at a line end, which the
     parse ran together; the name *Günther*; 6 misspellings the book prints).
   - Senses glossed `(don't) ...` are numbered after the other entries of
     their page (they were added later, and no published id was to move).
   - Voice: where the label names `AF`, `PF` or `LF`, the entry's W FORM gets
     `voice` (several focuses: joined by `/` for alternative readings and `.`
     where both apply). A set phrase and an example get none.
     Skipped: a bound root's own definition-less header line; senses glossed
     `GLOSS?`; a bar-marked root when its entry also carries derived forms;
     forms with no letter or digit. For a
     capitalised name whose gloss describes what kind of name it is, the
     English becomes the name itself and the description moves to `@notes`.
   - Examples (ids `blust-ex-pPPPP-eNNN`): one S per example reading; a
     source note goes in `FORM/@notes`; a Thao question quoted inside an
     "answer to" parenthetical becomes its own S (`...-qNN`).
   - Readings, in this order: a curated reading from `curated-readings.json`;
     a phonemic shape between slashes (`/.../`) taken as one form; a bracket
     inside a word, kept as one S with a `ver="alt"` FORM; a slash, expanded
     with `QC/utilities/slash_alternatives.py` (with `slash-translations.json`
     for the English); an optional `(x)` token, expanded into two S, the
     English splitting in step only when it pairs.
   - A W tier (and an M tier where a word carries `-` boundaries) is added only
     when the FORM contains none of `( ) / ~ [ ]`. A token with no letter or
     digit gets no W. Blust's em dash, which separates words, is written with
     a space on each side, so the cleaner's dash-to-hyphen change cannot join
     two words into one.
   - The word an example illustrates gets Blust's grammatical label as its
     original-tier gloss (a W-level `TRANSL`), when that word is the labelled
     form itself: the codes are joined with `.`, a semicolon becomes `/`, and
     the label as printed goes in `TRANSL/@notes` (`[PF1s/c]` → `PF.1s.c`).
     The label is the example's own where Blust prints one after the example
     (six on p. 376), otherwise its sense's. No other W, and no M, has a gloss.
   Before the shared steps, **`QC/cleaning/strip_word_punctuation.py --corpora_path <tmp>/XML --sentence-final "."`**
   takes the sentence's closing period off the last word of each text sentence and off that word's gloss
   (Blust's word line prints it there: `kawi` 'wood.'). The sentence FORM keeps it.
3. **`QC/cleaning/apply_manual_edits.py --corpora_path <tmp>/XML --manual_file
   CodeAndDocs/manual_edits.xml`.** Re-applies the hand edits recorded there
   (by `QC/utilities/capture_manual_edits.py`), all word glosses in the texts:
   - text 1, sentence 6: *palhaushin'* "make swing'" is glossed "make.swing";
   - text 5, sentence 85: Blust prints "gather-*tuktuku*, -*tunaway*, -shrimp,"
     and ", be-cooked"; *kintunaway* is glossed "gather-tunaway", *kigkucun*
     "gather-shrimp", *pimpania'anin* "be-cooked".
   - words Blust glosses with one gloss become one W (the S-level FORM keeps
     every printed word): *kay pacayin* "be-killed" (text 2 s18); *kman tup*
     "follow" (text 2 s19 and s22; Blust prints "following" in s22);
     *kman tutup* / *kman tutúp* "follow" (text 5 s13, s14); *Kagi a pruq.*
     "Chia-yi." (text 5 s1, both readings); *Alisan a pruq.* "Mt.-Ali." (s6); *lhqaribush a qnuan* "deer"
     (text 5 s12; "deer." in s27, "deer'." in s87); *iza muqca* "again" (s19); *munsáy puzi* "White-Mountain"
     (s26);
   - text 5, sentence 92: Blust prints "attack" under *munay* and nothing under
     *kmay*; *munay* is glossed "come.MV" and *kmay* "attack.AV".
4. **`QC/cleaning/clean_xml.py --corpora_path <tmp>/XML --reference_dir
   QC/validation/reference`.** The shared cleaner, run once over all 7 files.
5. **`QC/utilities/standardize.py --tsv_path
   Orthographies/ConversionTables/Thao_Blust2003_113.tsv --corpora_path
   <tmp>/XML --ortho-path Orthographies/Ortho113`.** Writes the standard FORM
   in Ortho113. Ortho113 lists `-` as a Thao letter, so the hyphens are kept
   in the standard tier (with a warning for each). It also writes
   `S/@standard_root` from `S/@original_root`, by the same steps.
6. **`QC/utilities/add_phonology.py --corpora_path <tmp>/XML --orthography
   Blust2003`.** Writes original PHON from `Orthographies/Blust2003/Thao.tsv`
   and standard PHON from Ortho113.
7. **`prefer_the_etymology.py --path <tmp>/XML/Thao`** (corpus-local). Groups S
   by FORM (standard, else original) plus their TRANSLs; where a group has a
   member whose `FORM/@notes` carries `Etymology:`, deletes the members that do
   not, so the next step cannot keep the copy without the etymology. It then
   does the same, among the dictionary's entries, for Blust's printed note
   (`Source note:`).
8. **`QC/cleaning/remove_duplicate_sentences.py by_path --path <tmp>/XML/Thao
   --scope corpus --apply`.** POL-022: removes S that repeat another S's
   standard FORM and TRANSLs anywhere in the corpus, keeping the first by
   (file, S id) and moving any TRANSL the survivor lacks onto it as
   `ver="alt"`. This takes out Blust's second listing of each derived form.
9. **`apply_same_form_rulings.py --path <tmp>/XML/Thao`** (corpus-local).
   Applies `same-form-rulings.json`: 89 verdicts on groups with the same FORM
   and different glosses (26 `merge-alt`, 18 `keep-both`, 18 `keep-either`,
   15 `keep-second`, 11 `keep-first`, 1 `merge-notes`). The members of a group
   are matched to the verdict by their glosses, not by their order. A verdict whose
   recorded glosses no longer match the build is refused and printed, not
   applied. The verdicts were given when a definition's editorial parentheses
   were published as notes; a group whose glosses match the recorded ones once
   those parentheses are set aside is the same group, and its verdict applies
   (5 groups). Two verdicts no longer have a group to apply to, because the
   headwords *sharun takic* and *tishmamraw a kuskus* are now whole.
   Then **`assign_root_ids.py --path <tmp>/XML/Thao --root-records <held
   aside file>`** (corpus-local): moves the 565 root records into the entries
   file for their page, ahead of that page's entries, and writes `root_id` on
   every S of the word list: the first surviving own line of its root, or the
   record made for it. An entry that would be its own root and that no other
   entry names as its root then loses `original_root`, `standard_root` and
   `root_id`. The root records are kept out of steps 7-9 because two
   numbered roots with no definition are the same FORM with the same absent
   translation, and step 8 would keep one record for both.
10. **`QC/glossing/apply_gloss_standard.py --path <each examples file>
    --table Glossing/ConversionTables/Blust-Thao-Dictionary.tsv --rules
    Glossing/ConversionTables/Blust-Thao-Dictionary.rules.tsv --write`.** Adds
    the standard gloss tier to the label glosses (`PF.1s.c` → `PV.1SG.COMPL`;
    a bare `F` on a *ma-* form → `FUT.AV`), and `voice` to the standard FORM
    of a word whose original FORM has it (`AF` → `AV`, `PF` → `PV`, `LF` →
    `LV`, from the same table). Only the examples file: the five
    texts keep the interlinear glosses Blust printed, apart from the hand edits
    in step 3 and the three corrections in step 11. The entries file then gets
    the same tool with `--voice-attribute-only`, which writes the standard
    `voice` and no gloss.
11. **`correct_text_glosses.py --path <tmp>/XML/Thao`** (corpus-local, after
    standardization). Adds a standard-tier gloss to three words of text 2, which
    keep Blust's gloss as `kindOf="original"`: *izaháy* "was-seen" → "those"
    (sentences 25 and 26) and *riqazan* "(when)" → "was-seen" (sentence 26). See
    Notes and caveats. A word whose form or printed gloss differs from what the
    script lists is refused, not corrected.
12. **Finish.** Deletes `cleaner_warnings.csv` and `standardize_warnings.csv`
    from the temporary tree. With `--check`, compares every XML file byte for
    byte with `XML/Thao/` and exits 1 on any difference; otherwise copies the
    tree to `XML/.Thao-canonical-build` and swaps it in as `XML/Thao/`.

#### Maintainer rulings, and what happens when the code catches up

Most of what this corpus does is a rule that applies everywhere and is tested.
Where a rule cannot reach, the maintainer's ruling is recorded as data and the
build consults it. Three files, in the order the build reads them:

| file | what it holds |
|---|---|
| `CodeAndDocs/curated-readings.json` | readings the rules cannot derive, keyed by the **printed Thao** exactly as it appears. `readings()` checks this first, so a curated record bypasses every rule. |
| `CodeAndDocs/settled-readings.json` | rulings that **used** to be curated and no longer need to be, because a later rule derives them. Nothing reads this at build time. |
| `CodeAndDocs/entry-rulings.json` | findings the maintainer has ruled are facts about the printed book, so `validate_entries.py` stops reporting them. |

#### Why `settled-readings.json` exists

A curated reading is a decision somebody made about a page. When a new rule
starts deriving that same reading from the page itself, the curation becomes
dead weight — it makes the list longer for anyone trying to follow what the
build does, without changing anything. So it comes out of
`curated-readings.json`.

But the decision does not stop being true when the code that honours it changes.
It moves to `settled-readings.json`, where it goes on being **checked** instead
of applied. Two tests in `CodeAndDocs/test_entry_xml.py` keep the two files
honest:

- **`test_no_curated_reading_is_superfluous`** runs each curated entry with and
  without its curation. If the outcome is the same, the rules have caught up and
  the entry belongs in `settled-readings.json`. The test names it.
- **`test_settled_readings_still_hold`** asks the build to produce each retired
  ruling *without* consulting the file. If one no longer matches, the rule that
  replaced the curation has regressed.

#### What to do when a test fires

**`test_no_curated_reading_is_superfluous` names an entry.** A rule now covers
it. Cut the entry out of `curated-readings.json` and paste it into
`settled-readings.json` with two extra fields — `retired` (the date and which
rule made it unnecessary) and `maintainer` (the words the ruling was given in,
so the reason survives). Re-run the tests.

**`test_settled_readings_still_hold` names an entry.** Something in this round's
changes stopped reproducing a ruling that used to hold. This is the point of the
file: decide which it is.

- *The new behaviour is wrong.* Fix the rule. The ruling was right and the test
  has just earned its keep.
- *The new behaviour is right and the old ruling is superseded.* Say so
  explicitly — POL-050 — and update the `readings` in `settled-readings.json`
  with a note saying what superseded it and when.
- *The rule can no longer reach it at all.* Move the entry back to
  `curated-readings.json`. That is not a defeat; it is the file doing its job.

Never delete an entry from `settled-readings.json` to make a test pass. The
whole value of the file is that a ruling given once is never silently dropped.
