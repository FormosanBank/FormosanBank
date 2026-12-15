# Cuerq & Pourrias (2002) Amis–Chinese Dictionary

The Amis–Chinese dictionary of Gérard Cuerq and Louis Pourrias (2002), with French translations for its first four
pages from the Poinsot/Pourrias Amis–French dictionary: 27,524 entries and examples in Amis and Sakizaya, each with its
Chinese translation, printed page and line. The corpus folder is `Corpora/Cuerq-Pourrias-Poinsot-Amis-Dictionary/`.

**Status:** built, cleaned, standardized, tested and validated (2026-10-18). Open items deliberately left for later are
listed under [Notes and caveats](#notes-and-caveats).
**History:** first built from the Amis–French volume (2026-06-12); rebuilt from the Amis–Chinese volume on 2026-10-17,
and the French build was retired.

## Languages and dialects

**Languages:** Amis (`ami`, glottocode `amis1246`); Sakizaya (`szy`, glottocode `saki1247`) for the entries the book marks {Z}

Entries marked {Z} are Sakizaya (698) and are published as Sakizaya. The others are Amis, filed by the book's labels: {N}
as Southern (FormosanBank's label for 南勢 Amis), {S} as unknown (see "Notes and caveats"), {F}, {T} and unmarked
entries as Xiuguluan, and two readings labelled with places on the coast
(豐濱, Tingalaw) as Coastal.

The {F}, {T} and unmarked entries are one file pair, `XML/Amis/poinsot_chinese_Xiuguluan_*.xml` (maintainer,
2026-12-15: "A. Rebuild Poinsot one file per dialect"). Each `S` keeps the book's label as the first part of its id
(`F-…`, `T-…`, `unmarked-…`), and the {F} and {T} entries name their variety in `subdialect` on every `FORM` and
`TRANSL` (POL-067):

| Label in the book | Meaning (book's own key) | `subdialect` | `S` (head words + examples) |
|---|---|---|---|
| {F} | 鳳林話 | 鳳林 | 1,020 (958 + 62) |
| {T} | 富田語 | 富田 | 336 (313 + 23) |
| (none) | — | none | 22,636 (18,788 + 3,848) |

- 富田 is the book's own name for the variety, and the book places it at Tafalong (太巴塱), in Guangfu (光復鄉):
  "Tafalog：花蓮縣光復鄉富田村". Maintainer, 2026-12-15: "Let's assume Tafalong and Fata'an are Xiuguluan, but use the
  subdialect mechanism as suggested", with the value 富田, the book's own name.
- 鳳林 is the place name in the book's 鳳林話, without 話 (maintainer, 2026-12-15: "A. 鳳林").
- Unmarked entries carry no `subdialect`: the book gives them to no single variety (maintainer, 2026-12-15:
  "B. No subdialect on unmarked entries").

No other file carries the attribute. A record the book prints identically under more than one of these labels is
one `S` with the first id in the order {F}, {T}, unmarked and the `subdialect` of every marked copy, `鳳林,富田` where
it is both (maintainer, 2026-12-15: "A. One S, both marks"; POL-067): 36 head words and 62 examples (an unmarked copy
adds no `subdialect`). The build report lists each joined id with the id kept.

9 files under `XML/`, one head-word file and one example file per dialect:

| Label in the book | Meaning (book's own key) | Files | `xml:lang` | `dialect` |
|---|---|---|---|---|
| {S} | 南方話 | `XML/Amis/poinsot_chinese_S_*.xml` | ami | unknown |
| {N} | 北方話 | `XML/Amis/poinsot_chinese_N_*.xml` | ami | Southern |
| {F}, {T}, (none) | 鳳林話, 富田語, — | `XML/Amis/poinsot_chinese_Xiuguluan_*.xml` | ami | Xiuguluan |
| {豐濱}, {Tingalaw} | places | `XML/Amis/poinsot_chinese_Coastal_headwords.xml` (2 entries; no examples) | ami | Coastal |
| {Z} | Zakiraya 話 | `XML/Sakizaya/poinsot_chinese_Z_*.xml` | szy | Sakizaya |

## Source

*O Citig no Amis* (阿美語－漢語字典, also known as 博利亞潘世光阿漢字典) is a 600-page Amis–Chinese dictionary compiled by
Gérard Cuerq (顧向前, Ci Ka Ogto), with the Amis text revised by Louis Pourrias (博利亞), and published in 2002 by the
Paris Foreign Missions Society (Missions Étrangères de Paris). It is the Chinese companion to the older Amis–French
dictionary of Maurice Poinsot and Louis Pourrias. The book labels many entries and readings with the variety they belong
to: 南方話 {S}, 北方話 {N}, 鳳林話 {F}, 富田語 {T} and Zakiraya 話 {Z}.

This corpus contains the dictionary's head words and the derived forms and equivalents listed under them, each with its
Chinese definition, plus the Amis example sentences printed in the entries with their Chinese translations: 23,380
head-word entries (2,841 of them records for a root the book names but does not define) and 4,144 examples in all. The text comes from the g0v community's crowd transcription, typed twice
(2017 and 2020) line by line against the page scans, and every entry records the printed page and line it came from. The
French translations of the first four pages, hand-checked upstream, are included alongside the Chinese.

Cuerq, Gérard (顧向前, Ci Ka Ogto) & Pourrias, Louis (博利亞) (2002). *O Citig no Amis: 阿美語－漢語字典*
(博利亞潘世光阿漢字典), a 600-page Amis–Chinese dictionary from the Paris Foreign Missions Society (Missions Étrangères de Paris).
The French translations of pages 1–4 come from the companion Amis–French dictionary: Poinsot, Maurice & Pourrias,
Louis, *Amis-French dictionary*, n.d. The XML cites both.

The text is the g0v crowd transcription, typed twice (2017 and 2020) line by line against the page scans:

| Source | Pinned commit | Used for |
|---|---|---|
| [wildjcrt/amis-chinese-poinsot-onefile](https://github.com/wildjcrt/amis-chinese-poinsot-onefile) `pourrias-poinsot.txt` | `365cfce` | the text, one entry per line |
| [miaoski/amis-chinese-poinsot](https://github.com/miaoski/amis-chinese-poinsot) branch `toufu`, `toufu.sq3` | `a35e2cb` | printed page and line of every line (2020 proofreading database) |
| [miaoski/amis-francais](https://github.com/miaoski/amis-francais) `txt/001–004.txt` | `8d74f90` | French pages 1–4, hand-checked upstream in 2015 → `CodeAndDocs/data/french_pages_1_4.json` |
| miaoski/amis-chinese-poinsot branch `master`, `convert/` | — | page scans, used to check decisions (not needed to build) |

The two files the build reads are committed under `CodeAndDocs/source/` (`pourrias-poinsot.txt` and the whole
`toufu.sq3`, 5.4 MB), with their SHA-256 pinned in `CodeAndDocs/build_amis_chinese_xml.py`.

There is no audio: the source is a printed dictionary, and no XML file has an `AUDIO` element.

#### What the XML contains

Every `S` has a `kindOf="original"` `FORM` (the book's spelling), a `kindOf="standard"` `FORM` (Ortho113) and a standard
`PHON`. All but 2,946 of the 27,524 `S` also have one or more Chinese `TRANSL` (the first is the main reading, the rest
`ver="alt"`). Of the 2,970 without Chinese, 2,841 are records for a root that has no entry of its own. The other 129
are 108 with no translation at all (91 examples the book prints without a
translation and 17 head words with no Chinese gloss), 11 with only a French translation (10 from the 9 French entries
of pages 1–4 kept separate, `french_decisions.tsv` decision `separate`, one of them filed under both N and Z; and the
example on source line 91, which the Amis–Chinese volume prints without a translation), 8 with only a Latin and 2 with
only a German translation. Some also have
Latin, English, French or German `TRANSL` for names printed in the book. The `FORM`
notes give the printed page and line (`printed p.123 l.04`).

The head-word files are dictionary files (`dictionary="yes"` on `TEXT`); the example files are ordinary files. A
head-word entry names its root in `original_root`, `standard_root` and `root_id` where the book prints one (see
[Notes and caveats](#notes-and-caveats)): 12,253 entries have root attributes, 4,740 of them as their own root (the 2,841 root records and 1,899 others), and
11,163 have none.

`S` ids name the book's label (`S`, `N`, `F`, `T`, `Z`, `unmarked` or `Coastal`) and the source line: `<label>-L<line>-<nn>` for head words, `<label>-L<line>-e<nn>` for
examples (with `-1`, `-2` for alternative sentences), `-s<part>` after the line number for an entry split off a source
line, `-r<nn>` in place of the number for the record of a root that has no entry of its own (on the first line that
names it), and `<label>-FR-<French id>` for French entries kept separate.

## Statistics

The table of word counts, audio, translations and glossing is generated from
`statistics/Cuerq-Pourrias-Poinsot-Amis-Dictionary_corpora_stats.csv` and appears on this corpus's page
on the [FormosanBank site](https://formosanbank.github.io/FormosanBank/).

## How to cite

If you use this corpus, or anything derived from it, in a publication, cite both
FormosanBank and:

Cuerq, G. (顧向前, Ci Ka Ogto), & Pourrias, L. (博利亞) (2002). *O Citig no Amis: 阿美語－漢語字典*. Missions Étrangères de Paris.

For the French translations of pages 1–4: Poinsot, M., & Pourrias, L. (n.d.). *Amis-French dictionary*. Missions
Étrangères de Paris.

The [FormosanBank Terms of Use](https://formosanbank.github.io/FormosanBank/additional-resources/terms-of-use/) apply.

## License

**License:** CC BY-NC 4.0
**Rights source:** [`g0v/amis-moedict@e7c6976` README](https://github.com/g0v/amis-moedict/blob/e7c6976a0766e9b0aeb7083e2c06db60f5485252/README.md#%E6%8E%88%E6%AC%8A),
which says that Maurice Poinsot and Louis Pourrias, through the Missions Étrangères de Paris, provided the Amis–French
and Amis–Chinese dictionaries under CC BY-NC, with no version given. The maintainer's ruling of 2026-10-17: "CC BY-NC
4.0, as we do elsewhere. Their fault that they didn't say."

The Amis–French and Amis–Chinese dictionaries were provided by Maurice Poinsot and Louis Pourrias, through the Missions
Étrangères de Paris, to the g0v Amis dictionary project under a CC BY-NC licence.

The text comes from the g0v crowd transcription (`miaoski/amis-chinese-poinsot`, `wildjcrt/amis-chinese-poinsot-onefile`)
and the French pages from `miaoski/amis-francais` (pinned commits above). Use and redistribution of the XML must follow
CC BY-NC, including attribution and the non-commercial restriction. The scripts and tests under `CodeAndDocs/` are not
covered by the dictionary's licence. This section records source evidence and scope; it is not legal advice.

## Notes and caveats

**One entry per word.** A head word and each form listed with it (derived forms, `=` equivalents, and pairs of forms
printed with one shared definition) are separate entries. Forms that differ by one or two letters within one line and
dialect, with identical translations, are kept together as alternative spellings of one entry, except four derived
words that the book also lists beside their root (`CodeAndDocs/data/alternates_kept_apart.tsv`). The book's numbered
words, and head words it prints twice with the same spelling, are separate entries. "Roughly the same definition"
below means that two definitions share more than one Chinese character and that the shared characters are at least a
third of the shorter definition, or that the two share one identical sense, however short.

**Roots.** The root of an entry is the word the book prints before the dash at the start of its line
(`'aca - mi'aca：買`). A derived form is the form after the dash, or a later form of the line whose spelling contains
the root. An equivalent is a form given after an equals sign, or glossed inside another word's line; it names the
line's root only if its spelling contains it. The entries and their roots are made in thirteen steps. A merge keeps
each distinct definition once and happens only within one file. A form that could go to several entries goes to
the one whose definition shares the most with it.

| Step | What it does | Count |
| --- | --- | --- |
| 1 | Every head-word line is an entry, with the root it names, if any. Numbered words and head words printed twice are separate entries. | 10,877 entries (367 numbered) |
| 2 | A derived form spelled like no entry (glottal stops aside) is an entry that names its root. | 6,306 entries |
| 3 | A derived form spelled like an entry, with roughly the same definition, is merged into it; the entry gains the root. | 812 merged |
| 4 | A derived form spelled like an entry but for glottal stops is merged into it when the two were read as one word (`CodeAndDocs/data/glottal_judgments.tsv`). | 46 merged |
| 5 | The other derived forms are held back. | 393 |
| 6 | An equivalent is merged into an entry of the same spelling and root; or of the same spelling, with roughly the same definition; or spelled like it but for glottal stops and read as the same word. The head word of its line then carries the note `= B`. The others are held back. | 1,576 merged; 3,244 held back |
| 7 | A named root is mapped to the entry spelled like it when their definitions share a Chinese character that is at least a fifth of the shorter one, or when the pair was read as related (`CodeAndDocs/data/root_readings.tsv`). A number the book prints on a derived form selects the numbered word. An entry that becomes a root and names none is its own root. | 2,893 mapped (1,839 by shared characters, 1,054 by reading); 42 by number; 11 by the table below; 1,468 entries their own root |
| 8 | The derived forms of step 5 become entries, each first tried against the entries made just before it. | 379 entries; 14 merged |
| 9 | Step 6 again for the equivalents it held back. | 35 merged |
| 10 | Step 7 again for the roots not yet mapped. | 179 mapped (89; 90); 31 entries their own root |
| 11 | The equivalents still held back become entries, each first tried against the entries made just before it. | 3,013 entries; 196 merged |
| 12 | Step 7 again. | 751 mapped (519; 232); 2 by the table below; 399 entries their own root |
| 13 | A named root still unmapped gets a record with a form and no translation, one per spelling in each dialect (the unmarked, F and T entries are one dialect). The record takes the label unmarked if an unmarked entry names the root, otherwise the label of the first entry that names it; its id and `subdialect` follow that label. | 2,841 records (239 spelled like an entry whose definition is unrelated; 48 named from more than one label of a dialect) |

An entry that names no root and is the root of nothing has no root attributes (11,163 entries). A phrase of several words is never a root: the 26 entries whose book root is a
phrase (`paao ao` under `ao ao`) take no root from it, and no entry of several words is its own root. Where the book
prints a word under two roots and one root is contained in the other, the entry has the shorter root (115); otherwise
it has both (24). A root is looked for in the entry's own file first, then in the other head-word files. Capital
letters count: a root is matched to a head word only when the spelling is the same. Seven roots that differ from a
head word by a glottal stop or a mark are linked to it (`CodeAndDocs/data/near_root_links.tsv`); the corpus's
`CodeAndDocs/qc_settings.json` tells the root check to accept that difference.

**Affixes.** Head words whose definition calls them an affix (綴), and frames written with dots (`ni…an`), are not
entries.

**Dialect labels are the book's.** Where the book labels a reading with a variety, that reading appears only in that
variety's file. Words with no label of their own inherit the label of the head word they are listed under.

**The book's "southern speech" is filed as `unknown`.** The book marks some readings 南方話
"southern speech" {S} and others 北方話 "northern speech" {N}, without saying where either
was recorded. Its compilers worked in Yuli and Fuli, and its unmarked, {F} 鳳林 and
{T} 富田 entries are Xiuguluan Amis, so "north" and "south" are relative to that area.
Checked against the official word lists for each Amis variety, {N} prefers 南勢 forms in
every pairing, and is filed as `Southern`, which is FormosanBank's label for 南勢 (officially
once called 北部阿美語, "Northern Amis"). {S} avoids 南勢 forms in every pairing (for
example, 57 Hengchun-only forms against 19 南勢-only). It contains words found only in Malan
Amis, such as *safitay* and *tadasay*, and words found only in Hengchun Amis, such as
*'axnan* and *'udax*. The nearest southern Amis to the compilers' parishes are Hengchun-group
villages around Chishang and Malan-group villages around Taitung. We think {S} mixes the two
southern varieties, so it is labelled `unknown`, and its standard tier does not apply the
南勢 conversions `o`→`u` and `f`→`v`.

**Known gaps.** Reading every root line against the scans finds 19 printed lines missing from the typed text, and 40 more printed lines are marked blank in the 2020 proofreading database though the scans have text. All are in the corpus, typed from the scans, except one root line on p. 282, which is printed too faintly to read with confidence. Three definitions/translations included Chinese characters that appeared to be typos and have been fixed: unmarked-L11616-s134-01, unmarked-L11616-s134-02, unmarked-L15976-01, unmarked-L11630-s136-01, unmarked-L14903-s144-01. Ten entries that could not be read with confidence were left out. About 25 entries mix a dialect label with several Amis forms in a way the book does not make unambiguous, and some Amis phrases quoted inside Chinese definitions are kept in notes rather than as examples.

## Reproduction and processing

### How to reproduce

Run these from the corpus folder (`generate_xml.sh` finds its own paths, so it can also be run from anywhere):

```bash
bash CodeAndDocs/generate_xml.sh      # build, clean, standardize, add phonology, install XML/ (POL-047)
bash CodeAndDocs/refresh_source.sh    # optional: re-pull the two source files from their pinned commits (GitHub access)
python -m pytest CodeAndDocs/tests    # the corpus tests (see Tests)
python CodeAndDocs/audit_entry_format.py   # optional: re-run the entry-format audit (CodeAndDocs/data/format_audit.tsv)
```

It reads only `CodeAndDocs/` and the FormosanBank checkout it sits in (POL-048), installs `XML/` only when every step
succeeds, and a second run leaves `git status` unchanged. The FormosanBank commit the published XML was built against is
recorded in [`CodeAndDocs/provenance.json`](CodeAndDocs/provenance.json) (POL-052). Python 3.13, with FormosanBank's
`.venv`.

What `generate_xml.sh` needs: a FormosanBank checkout two levels above the corpus folder (or a sibling `FormosanBank/`
of the dev repo; override with the environment variable `FORMOSANBANK_ROOT`), and the Python at `<FormosanBank>/.venv/bin/python3`
(override with `PYTHON`). It needs no network. It stops with an error if `QC/cleaning/clean_xml.py`,
`Orthographies/ConversionTables/Amis_Church_113.tsv` or `Orthographies/ConversionTables/Sakizaya_Church_113.tsv` is
missing. It writes `XML/` and `CodeAndDocs/provenance.json`, and nothing else in the repository; the cleaner's warning
reports go to a temporary folder that is deleted at the end unless `REPORTS_DIR` names a folder to keep them in. It runs
no validator. `refresh_source.sh` needs GitHub access; it is never called by `generate_xml.sh`.

### What each step does

`CodeAndDocs/generate_xml.sh` is the entry point in the POL-047 shape:

1. `CodeAndDocs/build_amis_chinese_xml.py` builds the original tier into a staging folder from `CodeAndDocs/source/`
   and the decision tables in `CodeAndDocs/data/`. Flag: `--xml-out-dir <staging>/XML`. In order, it reads the
   non-empty lines of `source/pourrias-poinsot.txt`; applies `data/text_corrections.tsv` (74 rows; it stops if a
   correction's old text no longer occurs exactly once on its line); joins the lines marked `joined` in
   `data/line_wraps.tsv` (54) onto the line before; finds each source line's printed page and line in
   `source/toufu.sq3` (rows marked 這是空白, "this is blank", are skipped; a line that cannot be matched gets the note
   "uncertain; need to check"); splits off the entries marked `split` in `data/line_splits.tsv` (158; it stops if a
   split point is no longer found); adds the 59 lines of `data/restored_lines.tsv`; closes dangling parentheses; drops
   the 10 lines of `data/exclusions.tsv`; parses each entry into head forms, senses and examples; assigns each item to
   its label; merges alternative forms (except the pairs of `data/alternates_kept_apart.tsv`, 4); applies
   `data/card_rulings.json` (32 lines) and `data/record_fixes.json` (33 fixes on 32 lines); attaches French pages 1–4
   from `data/french_pages_1_4.json` and `data/french_decisions.tsv`; puts the head-word records into the dictionary
   format (`dictionary_format.py`, described under "How the build reads the book"); and writes one file per dialect and
   kind (head words, examples), skipping empty ones; the {F}, {T} and unmarked records go to the Xiuguluan pair, the
   {F} and {T} records with their `subdialect`. `--report <file>` writes what the dictionary-format step did to
   each record, as CSV. Every `TEXT` gets the citation, BibTeX citation, `copyright="CC BY-NC 4.0"`,
   `xml:lang` (`ami`, or `szy` for {Z}), glottocode, dialect, and a `source` attribute naming both pinned commits and
   the label or labels. The SHA-256 of the two source files is checked by the corpus tests, not by the build. The rules it
   applies are listed under "How the build reads the book" below.
2. `QC/cleaning/apply_manual_edits.py` (a no-op: there are no manual edits). Flags: `--corpora_path <staging>/XML
   --manual_file CodeAndDocs/manual_edits.xml --allow-missing`. There is no `CodeAndDocs/manual_edits.xml`, so it
   prints "nothing to do".
3. `QC/cleaning/clean_xml.py`, then `CodeAndDocs/dictionary_format.py --sync-roots <staging>/XML`, which gives a root
   attribute the cleaned spelling of the entry it names where the two differ only in what the cleaning normalizes
   (punctuation width, apostrophe variants). Flags of `clean_xml.py`: `--corpora_path <staging>/XML --warnings_dir <reports>`. In every `FORM` it
   removes zero-width characters, decodes leftover HTML entities, turns caret-like characters into `^`, turns
   full-width and typographic punctuation into ASCII, normalizes null-morpheme signs, collapses whitespace and trims
   repeated punctuation. In Chinese `TRANSL` it keeps the full-width punctuation, unifies double-quote variants and
   reports single quotes. Its warning reports go to the reports folder (POL-033).
4. `QC/utilities/standardize.py`, with `Amis_Church_113.tsv` for Amis and `Sakizaya_Church_113.tsv` for Sakizaya.
   It runs three times: `--tsv_path Orthographies/ConversionTables/Amis_Church_113.tsv --corpora_path <staging>/XML/Amis`
   for every Amis file except the two {S} files; the same table with `--target_column Malan` for the two {S} files,
   which are moved to `<staging>/S/Amis` for that call and back afterwards; and
   `--tsv_path Orthographies/ConversionTables/Sakizaya_Church_113.tsv --corpora_path <staging>/XML/Sakizaya`. It
   writes the `kindOf="standard"` `FORM`. For Amis the file's `dialect` attribute picks the table's column
   (Southern, Xiuguluan or Coastal). The {S} files are `dialect="unknown"`, which the table has no column for, so
   their column is named on the command line; the Sakizaya table has one `standard` column. The rules are under "Orthography and
   standardization" below.
5. `QC/utilities/add_phonology.py`. Flag: `--corpora_path <staging>/XML`. It writes a `kindOf="standard"` `PHON` from
   each standard `FORM`. No `--orthography` is given, so no original-tier `PHON` is written. Letters with no mapping
   become `*`.

After the five steps, `generate_xml.sh` moves any `.csv` report the tools left beside the XML into the reports folder,
stops if any other non-XML file is in the staging folder, replaces `XML/` wholesale with the staging copy (so nothing
stale survives a rebuild), writes `CodeAndDocs/provenance.json` (the FormosanBank commit and the date), and prints the
number of XML files built.

#### How the build reads the book

All the rules below were set by the maintainer, card by card, on the decision page
(https://claude.ai/artifact/Jjv2qdtPzyDcvRHiZaSt7Y). Each is quoted in `FormosanBank/claudeplans/sweep-qa-decision-log.md`
("Poinsot" entries, 2026-10-16/17) and in the data file that carries it. Nothing in `XML/` is edited by hand.

- **Entries.** One source line is one entry. Printed lines that the typists split are joined (`line_wraps.tsv`), and
  entries glued onto the line before are split off (`line_splits.tsv`). Both are checked against the 2020 database's
  page and line numbers.
- **One `S` per defined form.** A derived form or an equivalent (`X - Y = Z`) gets its own record at this stage.
- **Dictionary format.** `dictionary_format.py` then works on all the head-word records together. It moves the
  records of `data/oneword_examples_to_entries.tsv` (5) from the example files to the head-word files; removes the
  entries of `data/affix_removals.tsv` (102); removes the final `?` or `!` of a head word of several words; and then
  makes the entries and their roots in the thirteen steps of Notes and caveats, one function per step. The readings
  of steps 4 and 6 are `data/glottal_judgments.tsv` (133 pairs: 40 the same word, 93 different) and those of steps
  7, 10 and 12 are `data/root_readings.tsv` (2,333 pairs: 1,403 plausible, 930 refused); a pair the build has to
  read that has no row stops the build. Every table row names an id and the text it expects, and the build stops if a row
  no longer matches.
- **Dialect markers.** Before the colon, a marker belongs to its `=` group. After the colon, it belongs to its `；` piece.
  An item marked with several dialects gets one `S` under each of their labels, and a reading marked for one dialect
  gets an `S` under that label only.
- **Inheritance.** Words written after the colon of a marked head word, with no marker of their own, take the head
  word's dialect. Example: `ciyak - {N}：西瓜：cak, lidaw, kacawas, sinar` puts all five in the N file.
- **Alternative forms.** Within one entry and one label, forms that differ by at most 2 characters and have
  identical translations become one `S`. The first form is the main `FORM`, the others `FORM ver="alt"`. A form with
  notes of its own, such as a borrowing marker, is not merged.
- **Borrowings.** {J} → note "Japanese borrowing", {Tw} → "Hokkien borrowing", {Ch} → "Mandarin borrowing", and so on.
- **Names in translations** (`latin_runs.tsv`, one row per name) become their own `TRANSL`: scientific names →
  `xml:lang="lat"`, English → `eng`, French → `fra`. Two Amis terms stay inside the Chinese (`mama no kapah`,
  `’Na Taolan’`), and the rest go to notes. German glosses → `deu`.
- **The compiler's "(？)"** → note "translation uncertain" on that sense.
- **Bible references, cross-references, and Chinese remarks in parentheses** go to notes, not the translation. The label
  `[宗]` is dropped.
- **A dangling "("** closes just before the next example, or at the end of the entry.
- **Typing errors** checked on the scan are corrected (`text_corrections.tsv`). Printed lines that the 2020 database
  marked blank but that have text were restored (`restored_lines.tsv`, 59 lines: 4 read from the scan by the maintainer, 8 from the
  volunteers' first-pass log in `toufu.sq3`, 47 typed from the scans and checked by the maintainer); a typed line that
  continues or completes a line of the typed text is added to that line (`text_corrections.tsv`).
- **Lines the maintainer ruled out** of the corpus: `exclusions.tsv`, 10 lines.
- **Lines whose result the maintainer specified word by word:** `card_rulings.json`, 32 lines.
- **Record fixes** (`record_fixes.json`): an Amis example printed without a translation and cut at its comma is one
  example record; a word printed with optional letters in parentheses (`dat(a)dat`) is one entry with both readings
  (`datdat`, alternate `datadat`); a phrase cut after a parenthesis is one record with its own translation; `samtek
  mitgil` and `na`, two entries typed on one line, are both entries; Amis words cited inside a Chinese definition stay
  in it; a reference to another word inside a definition (`= mafotos`) goes to the `FORM` note.
- **French pages 1–4** attach to the matching Chinese entries (`french_decisions.tsv` records the exceptions).

#### Orthography and standardization (QC, 2026-10-17)

- **Original spelling.** The book's spelling is Church-style. The orthography detector ranks Church first in every Amis
  file it can score (93.3% for the Xiuguluan files, 93.2% for the {N} and {S} files together). The letters agree: `g` 6,516 times against `ng` 19 (Church `g` =
  ŋ), `o` 26,070 against `u` 8, and no `^`. The maintainer ruled Amis = Church.
- **Amis standard tier.** `Amis_Church_113.tsv` with the file's dialect column: `g`→`ng` everywhere; `o`→`u` and `f`→`v`
  in the Southern files ({N}) only. The {S} files (`unknown`) use the table's Malan column, which keeps `o` and `f`.
  The Southern `f`→`v` rule was added for this corpus (approved 2026-10-17, decision page card m1; FormosanBank
  PR #298), when {N} and {S} were both filed as Southern: of their 370 standard words with `f`, 0 were in the Southern
  reference as written and 46 with `f`→`v`. It took their PHON with an unmapped `*` from 407 entries to 1.
- **Sakizaya standard tier.** The compiler wrote Sakizaya in the same Church-style spelling, and no table existed for it.
  The new `Sakizaya_Church_113.tsv` (ruled: *"Let's go with option 2."*) has `g`→`ng`, `o`→`u`, `f`→`b`, `r`→`l`.
  Against FormosanBank's Sakizaya reference vocabulary (10,484 words), 247 of the book's 728 distinct Sakizaya words are
  found after conversion, against 114 as written and 145 with the Ortho94 table. No rule breaks a word that was found
  before.
- **Letters with no standard mapping**, shown as `*` in PHON (POL-003):
  - `ù` in `tansù` (the one Southern entry left).
  - `b`, `z`, `v` in names and loans (`Abraham`, `caliber`), and in the book's short z-section (`zadan`, `mizaao`).

#### QC

Validators run on `XML/` on 2026-10-18 (full logs under `qc-output/`, not committed):

- **`validate_xml`:** 0 HARD after the fixes below. 178 SOFT V150: alternative spellings that look quite different, which
  are expected where forms 1–2 letters apart were merged.
- **`validate_text`:** SOFT only.
  - V122 parentheses in Chinese translations: these are the book's own explanatory notes.
  - V126 `=` in an example (1): line 13861 `raro’itan = o sapihafay a lisin`, a pair printed without a translation,
    which stays an example (see "Word pairs" below).
  - V133 dashes: prefixes listed as head words (`aki-`) and printed hyphens.
  - V116: the printed `…`, and `ù` in `tansù`.
  - V135: 0. Before FormosanBank PR #304 (2026-10-18) it reported 164 false alarms: both tiers end in `?`, but the rule
    read the original tier with the letters of every Amis spelling profile, including Montgomery's, where `?` is a
    letter. It now uses the spelling the corpus declares in `CodeAndDocs/generate_xml.sh` (Church).
- **Orthography vs reference** (standard tier, character overlap coefficient / cosine):
  - Xiuguluan: 0.90 / 0.991.
  - Southern ({N}): 1.00 / 0.980.
  - unknown ({S}): 1.00 / 0.989 (against `reference/Amis/default`).
  - Sakizaya: 1.00 / 0.974 (against `reference/Sakizaya/default`).
- **Vocabulary vs reference (top-100 words, overlap coefficient):** Xiuguluan 0.55, Southern 0.19, unknown 0.31,
  Sakizaya 0.18. Low
  is expected for a dictionary against references made from running text: their top words are function words
  (Sakizaya `u atu ayza kiya …`), and a dictionary lists each word once.
- **Coastal** (2 entries, `alomdas podok`) is too small to profile and is skipped with a warning.
- The Sakizaya comparison and the Coastal skip use the FormosanBank fixes merged in PR #301 (2026-10-18, cards r2-m4a
  and r2-m4c). With older QC code, Sakizaya is not compared (the validators looked for `reference/Sakizaya/Sakizaya`)
  and `orthography_extract.py` crashes on Coastal.

#### Word pairs

Examples printed as two forms with one translation (`sasoalen = sasowalen：話，要講的話`) are head-word entries, one S
per form, listed under the line's head word and in its dialects (ruled 2026-10-17, card m5; 2026-10-18, card r3-pairs).
Forms 1–2 letters apart merge into one S with an alternative spelling. Every Chinese-only `；` piece after the pair is the
pair's (card r2-m5: *"Please try reparsing assuming the mandarin is a translation/definition"*; lines 16113 and 17211
confirmed, cards r3-16113 and r3-17211). 50 of the 52 pair lines convert. Two stay examples: line 13861
`raro’itan = o sapihafay a lisin`, which has no translation, and line 12604, printed `ccay a pawti = 26 斗`, which
is the example `ccay a pawti` with translation `26 斗` (card r3-12604).

Fixed in this repository's build after the first QC run:
- V085 (23 entries with two Latin, English or French translations, now `ver="alt"` on the second).
- The Safolu `?`/`!` spacing rule, which had not been applied to the full-width `？！` the source uses.
- POL-027: an example printed as two alternative sentences (`dada kiso = tanam kiso`) is now one `S` per option (41
  examples).
- Sub-entries printed `X = Y：gloss` now give one `S` per form.
- `ma’deg - (夠了！：ma’deg to！)：適當，足夠` (line 9710; the only entry of this shape): the parenthesised `(Chinese：Amis)`
  is now read as an example of the head word. Previously the two translations were swapped.

#### Tests

`CodeAndDocs/tests/test_amis_chinese_volume.py` checks the XML against the source with its own small parser,
independent of the build. It covers the pinned source files (hashes), the file layout, dialect assignment, that nothing
is lost (every source line, Amis word and Chinese run appears somewhere), the rulings, and reproducibility.
It reads the tree as it is before the dictionary-format step, which it builds into a temporary folder.
`CodeAndDocs/tests/test_dictionary_format.py` checks that step, on small made-up records and on `XML/`.
`CodeAndDocs/tests/test_source_accounting.py` checks that every one of the source's 17,930 lines is in `XML/` (17,178),
rejected with a reason (64: 10 ruled exclusions in `exclusions.tsv`, 54 printed continuations joined to the line
above in `line_wraps.tsv`), or a line whose every record the dictionary-format step removed or combined into another
line's entry (688, named in that step's report). Current result: **102 of 104 pass**. The 2 failing tests
(`test_mixed_marker_pieces_are_accounted_for`, `test_every_item_in_a_dialect_file_was_marked_with_that_dialect`) are the
25 unruled mixed-marker lines listed under “Known gaps” in Notes and caveats. They are expected to fail until those lines are decided.

#### Files

Everything the build needs is under `CodeAndDocs/`:

- `generate_xml.sh`: the entry point (above). `refresh_source.sh` and `fetch_sources.py`: re-pull the pinned sources.
- `build_amis_chinese_xml.py`: the corpus-local build of the original tier.
- `dictionary_format.py`: the dictionary-format step of that build, and the `--sync-roots` step run after cleaning.
- `source/`: `pourrias-poinsot.txt` and `toufu.sq3`, the two build inputs.
- `data/`: every hand decision (see "How the build reads the book"), the French pages 1–4
  (`french_pages_1_4.json`), and `french_reference_pages_1_4.json`, the old French build's pages 1–4 that the tests
  compare against (written by `snapshot_french_reference.py`, which needs the private dev repo's history).
- `data/manual_ocr/Poinsot/004.txt`: an earlier re-typing of French page 4. It is not used, and is kept because only
  pages 5–353 were ruled for deletion.
- `audit_entry_format.py`: reports entries that depart from the expected format (`data/format_audit.tsv`).
  `find_glued_entries.py`: regenerates `data/line_splits.tsv`.
- `transcription_page/`: the student transcription page for the 54 blank-marked lines.
- `tests/`: the corpus tests.
- `provenance.json`: the FormosanBank commit of the last build (POL-052).
