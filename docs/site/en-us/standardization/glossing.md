---
icon: tags
---

# Gloss standardization

Morphological gloss codes vary across sources just as spellings do: one source writes `AF`, another 主事焦點, a third `AV` — for the same category. FormosanBank therefore attempts to standardize glosses across sources, into a single vocabulary based on the [Leipzig Glossing Rules](https://www.eva.mpg.de/lingua/resources/glossing-rules.php) plus a small registry of project codes. The standardized glosses live in the **STANDARD tier** of the XMLs — beside every original gloss (`TRANSL kindOf="original"`, never altered) sits a `TRANSL kindOf="standard"` with the converted codes; codes whose mapping is not yet decided are copied verbatim, so the standard tier is always complete.

- The per-corpus conversion documents — one standardization list per source, recording every decided and still-open code — live in [`Glossing/ConversionTables/`](https://github.com/FormosanBank/FormosanBank/tree/main/Glossing/ConversionTables), and the project-wide approach is described in [`Glossing/README.md`](https://github.com/FormosanBank/FormosanBank/blob/main/Glossing/README.md).
- The **gloss dictionary** — the ruled vocabulary per language, with a definition for every code the standard tier uses — is in [`Glossing/GlossDictionaries/`](https://github.com/FormosanBank/FormosanBank/tree/main/Glossing/GlossDictionaries); the [combined gloss dictionary](gloss-dictionary.md) on this site lists every registered code with its meaning and the languages that use it, and each [language page](../languages/README.md) also renders its language's dictionary ("Ruled gloss codes").
- Some morphemes mark voice **in addition to** the category the source glossed (perfective, causative, stative); where that is established, the standard tier *expands* the gloss (`PFV` → `PFV.PV`, `CAUS` → `CAUS.AV`). Every such case, with its reasoning and counts, is on [Expanded double-duty glosses](double-duty-glosses.md).
- The tool that builds the standard gloss tier is `QC/glossing/apply_gloss_standard.py`; see [its documentation](../the-bank-architecture/developers/qc-pipeline/apply-gloss-standard.md#related).

## Person and number

Person codes without a number mean different things in different languages. Most standard tiers write person and number together (`3SG`, `1PL.EXCL`), with person-number before case (`1SG.GEN`). Two languages also have a bare person code:

- **Paiwan** (One Hundred Paiwan Texts): singular is assumed unless a plural morpheme is present. *ti-madju* `NOM-3` is "he/she"; *ti-a-madju* `NOM-PL-3` (with plural *a*) is "they". All four Paiwan grammars we use list *timadju, nimadju, tjaimadju* as third person singular and *tiamadju, niamadju, tjaiamadju* as plural (the 來義 reference grammar 表5.2, Ng 2024 Table 50.6, Chang 2006 Table 7.4, Whitehorn's sketch in One Hundred Paiwan Texts); they describe Central and Northern Paiwan.
- **Kanakanavu** (ILCAA-Kanakanavu-Texts, Wild-Lehmann-Kanakanavu): a bare `3` covers singular and plural. Zeitoun (2024) finds no number distinction in the third person; 宋麗梅's 語法概論 distinguishes singular and plural for some forms (*=in*/*=ni*, *nguain*/*nguani*) but not for *=kee* or *'inia*.

Do not read a bare `3` as singular in any other language.

## Related

- [Orthography standardization](orthography.md)
- [apply_gloss_standard.py](../the-bank-architecture/developers/qc-pipeline/apply-gloss-standard.md)
- [validate_glosses.py](../the-bank-architecture/developers/qc-pipeline/validate-glosses.md)
- [FormosanBank XML Format](../the-bank-architecture/formosanbank-xml-format.md)
