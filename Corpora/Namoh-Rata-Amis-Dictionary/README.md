# Namoh Rata Amis Dictionary

The Amis–Chinese dictionary of Namoh Rata (吳明義), 阿美族語辭典 (2nd edition, 2019), as published online by
g0v Amis Moedict: 31,963 dictionary entries with their Chinese definitions and 22,999 Amis example sentences with
Chinese translations, filed by the Amis dialect each entry is labelled with.

## Languages and dialects

**Language:** Amis (`ami`, glottocode `cent2104`) in every file.

The dictionary marks an entry with a code for the variety it belongs to (its key: "(N) 北部阿美語", "(Sn)
秀姑巒阿美語", and so on). An entry with no code is the author's base variety, 秀姑巒 (Xiuguluan). Each code is
filed under a FormosanBank dialect, and the book's variety is kept in the `subdialect` attribute of every `FORM` and
`TRANSL`:

| Code in the book | Variety | FormosanBank `dialect` | `subdialect` |
|---|---|---|---|
| Sn, or no code | 秀姑巒 | Xiuguluan | 秀姑巒 |
| T | 太巴塱 (Tafalong) | Xiuguluan | 太巴塱 |
| F | 馬太鞍 (Fata'an) | Xiuguluan | 馬太鞍 |
| K | 奇美 | Xiuguluan | 奇美 |
| N | 北部 | Southern | 北部 |
| Kn | 七腳川 | Southern | 七腳川 |
| E | 東海岸 | Coastal | 東海岸 |
| Mw | 成功地區 | Coastal | 成功地區 |
| Mk | 真柄 | Coastal | 真柄 |
| Tr. | 都歷 | Coastal | 都歷 |
| Pr. | 三仙 | Coastal | 三仙 |
| Fw | 馬蘭 | Malan | 馬蘭 |
| Fn | 池上 | Hengchun | 池上 |
| S | 南部 | unknown | none (the only variety in those files) |
| G (一般用語, general term) | all varieties | a copy in each of Xiuguluan, Coastal, Malan and Hengchun | none |

The book does not say where its 南部 ("southern") variety was recorded, so those entries are filed as `unknown`. A
ritual term (R-N, R-T, …) is filed with its variety, and its label is kept in the `notes` of its `FORM`; so is a
loanword's label (J, En, T-A, …), and the entry is filed by its variety. An entry with codes for two varieties of one
dialect is one `S` whose `subdialect` names both, comma-separated.

12 files under `XML/Amis/`, one file of entries (`TEXT dictionary="yes"`) and one of example sentences per dialect:

| Files | `dialect` | Entries (`S`) | Example sentences (`S`) |
|---|---|---|---|
| `namoh_Xiuguluan_*.xml` | Xiuguluan | 27,019 | 21,296 |
| `namoh_Southern_*.xml` | Southern | 2,267 | 707 |
| `namoh_unknown_*.xml` | unknown | 1,450 | 526 |
| `namoh_Coastal_*.xml` | Coastal | 574 | 190 |
| `namoh_Malan_*.xml` | Malan | 331 | 141 |
| `namoh_Hengchun_*.xml` | Hengchun | 322 | 139 |

## Source

Namoh Rata (吳明義) compiled 阿美族語辭典, an Amis–Chinese dictionary of about 32,000 entries (roots, stems and
derived words); the second edition was published by SMC Publishing (南天書局), Taipei, in 2019. The author's preface
says that about 90% of the example sentences are in the 秀姑巒 variety.

The author's family gave the dictionary's Word files to g0v Amis Moedict, which publishes it at
[new-amis.moedict.tw](https://new-amis.moedict.tw) as 吳明義阿美族語辭典. This corpus is built from that site: its
API answers and every entry's web page, downloaded on 2026-12-14 and 2026-12-15. The web page is the source for each
entry (it shows the dialect labels the API leaves out); the API fills in only what a page does not show. The result
is `CodeAndDocs/source/namoh_entries.jsonl`: 30,420 entries with 42,659 senses, 23,763 example sentences and 19,948
synonym (同) links, against the site's own count of 30,431 entries and 23,780 examples.

Every entry with a definition is published (`CodeAndDocs/rejected.tsv` lists the few that are not, with the reason).
There is no audio.

#### What the XML contains

- **Entries.** One `S` per entry: the headword as an original `FORM` (with a `ver="alt"` `FORM` for each other
  spelling the book gives), its standard `FORM` (Ortho113) and `PHON`, and its Chinese definitions as `TRANSL
  xml:lang="zho"` (the first sense first, each further sense a `ver="alt"` `TRANSL`). Usage notes and
  cross-references are in the `notes` of the `TRANSL` (see "Notes and caveats").
- **Roots** (POL-065). `original_root` is the book's 詞幹 (stem) for the entry, `standard_root` its standard spelling,
  and `root_id` the id of the root's own `S` in the same file. 629 `S` (ids `<dialect>-R<n>`) are roots that have no
  entry of their own in that file; they carry the root's spelling and, where the book defines the root in another
  dialect, the definitions of that entry that match. An `S` joined from two entries that named different roots can
  name both, comma-separated. `bound="yes"` marks a headword written with a leading or trailing hyphen.
- **Example sentences**, in the `_examples` files: each Amis sentence once per file, with its Chinese translation.
- **Words written in parts.** Where the book writes a word as its parts joined by "+", the parts are joined by
  hyphens, and the 211 `S` that have such a word are segmented: a `W` per word, an `M` per part.
- **swadesh_id** (POL-069). Words the book lists as the same word in two varieties (with 同, "=" or 又稱) share an
  identifier, `namoh-rata:<id of the first S>.<meaning>`, if the two are in different dialect files or in one file
  under different variety labels. A word that is the equivalent of different words in different meanings has one
  identifier per meaning, comma-separated. 6,024 `S` carry one of 1,717 identifiers.

## Statistics

The table of word counts, audio, translations and glossing is generated from
`statistics/Namoh-Rata-Amis-Dictionary_corpora_stats.csv` and appears on this corpus's page
on the [FormosanBank site](https://formosanbank.github.io/FormosanBank/).

## How to cite

If you use this corpus, or anything derived from it, in a publication, cite both
FormosanBank and:

Namoh Rata (吳明義). 阿美族語辭典 (Amis dictionary), 2nd ed. Taipei: SMC Publishing (南天書局), 2019. Online edition:
吳明義阿美族語辭典 on new-amis.moedict.tw (g0v Amis Moedict), provided by the author's family.

## License

**License:** CC BY-NC-SA 4.0
**Rights source:** the author's family, through g0v Amis Moedict (new-amis.moedict.tw), 2024-10-17; evidence: ask maintainer

The family's agreement with g0v Amis Moedict, signed 2024-10-17, allows the site to publish the dictionary. The site
states that the dictionary is published under CC BY-NC-SA 4.0, and this corpus carries that licence. (The agreement
itself names CC BY-SA 4.0; CC BY-NC-SA 4.0 is the more restrictive of the two.)

## Notes and caveats

**Everything here comes from moedict's scrape, so use it with caution.** The corpus is built from the 吳明義阿美族語辭典 pages of new-amis.moedict.tw (g0v Amis Moedict), not from the printed book, and that site's conversion of the author's files has a fair number of scraping errors: example sentences run into definitions, and sentences cut off in the middle. The build repairs the kinds it can recognise; but it is certain that errors remain.

**Some headwords may be the site's copies, not entries of the book.** When the site loaded the dictionary, every word listed as a synonym (同) of a definition was also made an entry of its own, with the same Chinese definition and a 同 link back. About a quarter of the entries (7,683 of 30,420) look exactly like such copies: every sense also appears word for word on a 同 partner, and they have no example sentence. Some of them are real headwords of the book; from the site's data the two cannot be told apart, so all are kept.

**A word without a dialect code takes the dialect of the headword it is listed under.** The book marks a word's dialect with a code after it, e.g. koliyol(N) = kodiwis(Sn); a headword with no code is taken to be Xiuguluan (秀姑巒), the author's base dialect. A synonym (同) or a derived form listed under a headword without a code of its own is filed in the headword's dialect. It takes only the dialect: the synonym of a ritual term (祭詞) is the everyday word, so it is not marked as a ritual term. The book does not state this rule.

**Usage notes and cross-references are in the translation's notes attribute, not in the translation.** Where the book adds a usage note to a definition (詞前通常置否定詞caay或禁止詞aka連用, "usually preceded by the negator caay or the prohibitive aka") or a pointer to another entry (見 ti'edap, 參閱 …), the note is in the `notes` attribute of the TRANSL and the TRANSL holds the meaning alone. This differs from POL-024, under which a dictionary's parenthesised notes stay in the translation; the maintainer chose notes for this dictionary (2026-12-16).

## Reproduction and processing

### How to reproduce

```bash
bash Corpora/Namoh-Rata-Amis-Dictionary/CodeAndDocs/generate_xml.sh
```

The FormosanBank commit the published XML was last built with is recorded in
[CodeAndDocs/provenance.json](CodeAndDocs/provenance.json) (POL-052; provenance
only, a rebuild always runs the current tools).

The build reads only `CodeAndDocs/` and the FormosanBank checkout it sits in, and needs no network. It needs one
package beyond FormosanBank's own, the Chinese word segmenter `jieba` (it compares Chinese definitions word by word):

```bash
.venv/bin/pip install -r Corpora/Namoh-Rata-Amis-Dictionary/CodeAndDocs/requirements.txt
```

To use another Python, set `PYTHON=<path to python3>`. The build writes `XML/` and, in `CodeAndDocs/`, the lists of
what it left out (`rejected.tsv`, `rejected_examples.tsv`), a report of every choice it made (`build_report.tsv`),
the `swadesh_id` registry rows (`swadesh_rows.tsv`) and `provenance.json`.

The corpus's tests check the published XML against the decision tables and the source:

```bash
python -m pytest Corpora/Namoh-Rata-Amis-Dictionary/CodeAndDocs/tests
```

**Refreshing the source.** `CodeAndDocs/refresh_source.sh <download folder>` downloads the dictionary again and
rewrites `CodeAndDocs/source/namoh_entries.jsonl`; `generate_xml.sh` never runs it. It needs a network that reaches
new-amis.moedict.tw and takes many hours. It runs, in order:

1. `fetch_namoh.py run`: the entries through the site's API. The site has no list of all entries, so it searches
   the Chinese definitions one character at a time (`chars_top400.txt`, then `chars_sweep.txt` if entries are still
   missing), fetches every headword found, follows each entry's root and synonym links, and compares the count with
   the site's statistics page.
2. `fetch_pages.py run`: every entry's web page, which shows the dialect labels the API leaves out.
3. `extract_pages.py`: the pages, with the API records where a page is silent, into `source/namoh_entries.jsonl`, and
   a list of what could not be matched into `source/extract_report.tsv`.

The download folder (API answers and saved pages) is not part of this repository.

### What each step does

`generate_xml.sh` runs five steps into a temporary folder and then replaces `XML/` with the result:

1. **`generate_xml.py`** reads `source/namoh_entries.jsonl` and writes one entries file and one examples file per
   dialect (below).
2. **`QC/cleaning/apply_manual_edits.py`**: there is no `manual_edits.xml`, so nothing happens.
3. **`QC/cleaning/clean_xml.py`**: dashes, quotation marks, null signs and entities in their standard form
   (POL-010, POL-011, POL-012).
4. **`QC/utilities/standardize.py`** with `Orthographies/ConversionTables/Amis_94_113.tsv`: the standard tier, from
   the 1994 official orthography into Ortho113, with each file's dialect column. The `unknown` files have no column
   of their own and use the Malan column, which gives the same result as every column except Southern.
5. **`QC/utilities/add_phonology.py --orthography Ortho94`**: `PHON` for both tiers.

**What `generate_xml.py` does.** It reads only the source file and the tables in `CodeAndDocs/tables/`; every
decision about a particular entry, definition or sentence is a row of a table, never a line of code.

*Dialects.* `tables/labels.tsv` gives each label the pages show its kind (variety, ritual term, general term,
loanword, or residue of the site's parsing, which is dropped), its FormosanBank dialect and its `subdialect`. An entry
goes into the file of each dialect its labels name; one with no variety label is 秀姑巒 (Xiuguluan). A synonym or
derived form listed under a headword without a code of its own takes the headword's dialect, and only the dialect.

*Repairing the site's conversion.* The site converted the author's Word files into entries by finding headwords in
bold type, and split lines in places the book does not. The build puts the pieces back where the tables say:

| Table | What it holds |
|---|---|
| `form_corrections.tsv`, `headword_fixes.tsv`, `derived_name_corrections.tsv` | headwords printed wrongly on the site, with the spelling to use; two names in one headword become two `S` |
| `definition_joins.tsv`, `definition_cuts.tsv`, `cut_lines.tsv`, `sentence_joins.tsv`, `quote_joins.tsv`, `quote_moves.tsv` | definitions and sentences the site cut, joined back; sentences that ran into a definition, cut off it; quotation marks moved back |
| `definition_rewrites.tsv`, `definition_fixes.tsv`, `transl_fixes.tsv`, `circled_splits.tsv` | definitions rewritten or repaired; a definition with numbered readings (㊀ ㊁) becomes one `TRANSL` per reading |
| `definition_notes.tsv`, `definition_codes.tsv` | definitions whose parenthesised remarks go to the `TRANSL` notes; dialect codes inside a definition, which send that meaning to the code's dialect |
| `eq_lines.tsv`, `equivalent_fixes.tsv`, `alt_sentences.tsv`, `pol028_spelling.tsv`, `ex_code_one.tsv` | every line of "=" equivalents among an entry's examples, read one by one: each piece is an example sentence, a headword phrase, or another spelling of the entry (POL-027, POL-028) |
| `misa_patterns.tsv`, `formula_drops.tsv`, `fragment_drops.tsv`, `one_word_held.tsv` | the book's description of the misa- prefix and word-building formulas (ci + 人名 + an …), which the site cut into entries; fragments of other lines |
| `rejected_entries.tsv` | entries that get no `S`: affixes (POL-065) and grammar formulas; their example sentences are kept |
| `negation_apart.tsv` | pairs of definitions that differ only by a negation (說話 / 不說話), kept apart when entries are joined |
| `dup_joins.tsv` | two entries with one spelling in one file that named different roots: how the roots and the entries are joined |
| `zh_function_words.txt` | Chinese function words left out when definitions are compared |

Amis phrases and Bible verses printed inside a definition become example sentences (a verse's reference goes to the
`TRANSL` notes). In a line of "=" equivalents, each side marked with a dialect code goes to that dialect's file, with
the code taken out of the text. `namoh_text.py` holds these text rules; `tests/test_namoh_text.py` checks them.

*Joining entries.* The site made a separate entry for each place a word is listed, so one word can be several entries.
Entries with the same spelling in the same file are one `S` when their definitions share a Chinese word (compared
with `jieba`, without function words and punctuation): the first in the book's order keeps its id and takes all the
senses, notes, varieties and examples. An entry absorbed this way is listed in `rejected.tsv` as "joined into <id>".
When the two entries named different roots, `dup_joins.tsv` says what happens: the two roots become one headword with
two spellings, or the joined `S` names both roots.

*Roots.* `original_root` is the page's 詞幹. `root_id` is an `S` of the same file spelled like the root (ignoring
capitals if needed: the book writes some roots with a capital, and `qc_settings.json` lets the root check do the same);
among several, the one whose definitions share the most Chinese words with the entry's. A root with no entry in the
file gets a root `S` (`<dialect>-R<n>`), with each definition of the root's entry in another dialect that shares a
Chinese word with an entry naming it. An entry that is the root of others and has none of its own is its own root. An
affix is nobody's root.

*Example sentences.* Each examples file holds each sentence with its translation once. Sentences that are only
pieces of a word-building formula, or that have "=" between some of their words, are left out and listed in
`rejected_examples.tsv` (66).

*swadesh_id.* The build records every 同, "=" and 又稱 link between two words, finds the `S` each end names (by
spelling in that word's dialect file; among several, the one whose definition shares most Chinese characters with
the link's meaning, and every one of them on a tie), and joins the two `S`' meanings when they are in different
files or carry different variety lists. An `S`'s definitions that share a Chinese word are one meaning. The copies of
one entry in several dialect files share their identifiers. Each connected set of meanings gets one identifier; the
rows for `QC/validation/swadesh_registry.tsv` are written to `swadesh_rows.tsv`.

**What is left out.** `rejected.tsv` lists every source entry without an `S` of its own: 2,975 joined into another
entry of the same spelling (above), and 59 others: affixes and entries whose every sense describes an affix (36),
the book's description of the misa- prefix as the site cut it (14), grammar formulas (7), an affix pair, and one
definition the site copied across a 同 link. `rejected_examples.tsv` lists the 66 example lines left out.

**Checks.** `CodeAndDocs/tests/` holds the corpus's tests: `test_source_accounting.py` (every source entry is in the
XML or in `rejected.tsv`), `test_extract_pages.py` (the page extraction), `test_namoh_text.py` (the text rules),
`test_rejected_entries.py`, and one file per set of decisions that the published XML must still show.
