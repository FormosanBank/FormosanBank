---
icon: text-height
---

# Formosan Dialects

The Taiwanese government officially recognizes 42 dialects belonging to 16 extant Formosan languages. Within this repository, where possible, we identify and label these dialects directly in the XML files (see the [FormosanBank XML format](formosanbank-xml-format.md) for more details). Although other authorities have proposed alternative sets of dialect groupings themselves, our approach here is to follow the official nomenclature as recognized by the Taiwanese government, without making any independent scientific judgments.

When a given source text or audio file is clearly aligned with one of the officially recognized dialects, we include that dialect's name directly in the XML. When the dialect cannot be firmly placed, the XML records `dialect="unknown"` rather than omitting the attribute — this preserves the distinction between "we don't know the dialect" and "we forgot to record it" (the latter is rejected by the validator). Any additional dialect-related context that doesn't fit on the `dialect` attribute is recorded in the accompanying corpus documentation.

For extant languages that have only one recognized dialect (Kanakanavu, Kavalan, Saaroa, Saisiyat, Sakizaya, Thao, Tsou, and Yami), the convention is to set `dialect` to the language name itself (e.g., `dialect="Tsou"` for an `xml:lang="tsu"` text). Siraya is supported with the same convention as a dormant language in FormosanBank, but it is not part of the official total of 42 dialects. Truku and Seediq share the ISO 639-3 code `trv`, so the validator uses the dialect value to distinguish Truku from the three official Seediq dialects.

***

### Language Registry: languages.csv

The main repository's [languages.csv](https://github.com/FormosanBank/FormosanBank/blob/main/languages.csv) (at the repo root, beside `dialects.csv` and `standards.csv`) is the canonical registry mapping ISO 639-3 codes to the language names used throughout FormosanBank. Every tool that resolves an `xml:lang` code — token counting, statistics, validators, orthography standardization — loads this one file, so adding or renaming a language happens in exactly one place. Its columns:

* **ISO639-3**: the lowercase ISO 639-3 code that appears in `xml:lang` (e.g., `ami`).
* **Language**: the display name used across the bank and in the other registries (e.g., `Amis`). These spellings are identical to the `language` values in `dialects.csv` and `standards.csv`; the registry validator checks the three files stay consistent.
* **Notes**: free-text caveats — most importantly that `trv` covers **both Seediq and Truku** (a text with `dialect="Truku"` resolves to Truku; anything else resolves to Seediq).

The registry also carries historical languages (Siraya, Babuza-Favorlang) and languages without published data yet (Pazeh), so their codes validate even though they sit outside the 16 officially recognized extant languages.

***

### Dialect Registry: dialects.csv

The main repository's [dialects.csv](https://github.com/FormosanBank/FormosanBank/blob/main/dialects.csv) is the registry of dialects: every value of the `dialect` attribute in the XML must be one of its names (or `unknown`). Its columns:

* **Language**:\
  The name of the officially recognized Formosan language to which the dialect belongs, e.g. 'Amis'.
* **Official**:\
  The dialect name used by FormosanBank. This is the name that appears in the XML and other primary data files, e.g. 'Southern', a dialect of Amis.
* **Chinese**:\
  The dialect's Chinese name, e.g. '南勢'.
* **glottocode**:\
  The [Glottocode identifier](https://glottolog.org/) corresponding to the dialect, if available, e.g. 'cent2104' for Coastal Amis.
* **OtherNames**:\
  Alternative names for the dialect. This column is no longer where alternative names are maintained (it is still read by some corpus build scripts); see the next section.

***

### Other names, villages, and how each corpus got its label

Sources call the same dialect by different names, and often identify their data only by a village. The [Dialects](../standardization/dialects.md) page records, for every language with more than one dialect, the other names we have met for each dialect, the villages we have tied to it, and how we decided that each corpus documents the dialect it is labelled with. That page is built from a single data file, [`docs/site/dialect_sources.yaml`](https://github.com/FormosanBank/FormosanBank/blob/main/docs/site/dialect_sources.yaml), which is the place to record a new name, village or decision.
