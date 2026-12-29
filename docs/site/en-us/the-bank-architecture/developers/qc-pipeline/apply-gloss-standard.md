---
icon: tags
---

# apply\_gloss\_standard.py

> Writes the `TRANSL kindOf="standard"` gloss tier beside every original gloss, converting each gloss code according to the corpus's conversion table and rules file. Additive per POL-036: the original tier is never changed.

## What it's for

Each glossed corpus keeps its source's own gloss codes in the original tier. `QC/glossing/apply_gloss_standard.py` adds a standard tier in FormosanBank's single gloss vocabulary (Leipzig Glossing Rules plus the registry in `Glossing/supplementary_codes.tsv`), so glosses are comparable across corpora. Codes without a ruled mapping are copied verbatim — the standard tier is always complete, and what remains undecided is visible in the corpus's conversion table.

## How it works

For every `W` and `M` gloss (`TRANSL` whose `xml:lang` is a gloss language):

- The gloss is segmented by the corpus's **rules file** (`Glossing/ConversionTables/<Corpus>.rules.tsv`): separators (`.`, `-`, `=`), infix brackets, and any corpus-specific conventions (for example prose separators for a corpus that glosses in sentences).
- Each atom is looked up in the corpus's **conversion table** (`Glossing/ConversionTables/<Corpus>.tsv`): `CONVERT` rows map to their standard code, `KEEP` and `UNDECIDED` rows copy the atom unchanged. `language_overrides` apply per language (`trv` resolves to Seediq or Truku by the `dialect` attribute); an override to the code itself means "unmapped for this language".
- **Context rules** (`CONTEXT-CONVERT→X` lines in the rules file) convert an atom only on words whose morphemes include a diagnostic affix; unsegmented words may satisfy an affix pattern by their own shape.
- **Rule 7 voice**: a gloss fusing one voice code with a lexical gloss (`AV.see`) is written `see(AV)`; a parenthesis attached to a gloss and holding only codes (`die(AV)`) is converted rather than flagged when the rules file declares `RULE7-PARENS` (maintainer, 2026-11-15).
- **Rule 7 parentheses after a space** (`RULE7-PARENS-SPACED`, per corpus): `go (AV)` → `go(AV)`.
- **Codes in a gloss with other parentheses** convert on both sides of the parentheses and inside them; the parentheses and the words stay, and the gloss is listed in the **parentheses kept** report: `主事焦點-完成貌-爬(山)` → `AV-PFV-爬(山)` (maintainer, 2026-12-16). A rules file may declare `PARENS-RESIDUE-WHOLE` to copy such glosses whole (YeddaPalemeqBlog).
- **Infix glosses in angle brackets** (`INFIX-GLOSS-BRACKETS`, per corpus; LGR Rule 9): in a word gloss, the gloss of a morpheme written `-X-` becomes `<X>`, e.g. `AV-talk` → `<AV>talk`.
- **Self-glossed voice affixes** (`<form>@<Language>  TWIN-VOICE`): a morpheme glossed as itself in one gloss language takes the other language's voice code, e.g. eng `<m>` → `<AV>` beside zho `<AV>`.
- **Whole-gloss replacement** (`<exact gloss>  WHOLE-GLOSS→<CODE>` lines): a gloss that is exactly that text becomes `<CODE>`, e.g. `(name)` → `PN` (maintainer, 2026-11-16).
- **Dialect limits** (`+dialect=A|B`, on a context rule or as the only condition on a whole-gloss line, `<exact gloss>&+dialect=A|B  WHOLE-GLOSS→<CODE>`): the rule fires only in sentences whose `dialect` attribute (the sentence's, else its `TEXT`'s) is one of those listed; text with no dialect never matches. For rules justified by grammars of some dialects only (maintainer, 2026-12-12).
- **Added voice** (`<gloss>&=<stem>  CONTEXT-ADD→<VOICE>` lines): on a word whose form is `<stem>` and which carries no voice code, the morpheme glossed `<gloss>` gets `(<VOICE>)`, and so does that morpheme's piece of the word-level standard gloss (`see=PFV` → `see(AV)=PFV`). A word whose morphemes carry no gloss, or which has no morpheme elements, is found through its own word-level gloss: the piece that reads exactly `<gloss>` gets the voice.
- Glosses containing other characters the rules flag (for example square brackets) are copied verbatim and listed in the **residue report**. Glosses with `<UNCLEAR/>` children convert their text segments and keep the children.
- `TRANSL`s with `ver=` (variant readings) are standardized like any other gloss, and their standard `TRANSL` carries the same `ver` value — so when a word has two glosses in one language, both appear in the standard tier, discriminated by `ver` exactly as the originals are. Multiple gloss languages on one element each get their own standard.
- A bare original gloss without `ver=` is stamped `kindOf="original"` (a `ver=` variant stays unstamped, since the schema forbids two same-language originals); pre-existing standard glosses are never overwritten.

## Usage

```bash
python QC/glossing/apply_gloss_standard.py --corpus <CorpusName> [--write]
# or explicitly:
python QC/glossing/apply_gloss_standard.py --path <XML dir> \
    --table Glossing/ConversionTables/<Corpus>.tsv \
    --rules Glossing/ConversionTables/<Corpus>.rules.tsv --write
```

`--redo-changed` re-derives existing standard glosses that these rules change, replacing one only if it is exactly what the tool produced before (hand-made standards stay). Without `--write` it is a dry run that prints the conversion statistics (converted / copied / residue / standard\_added). Every glossed corpus's `CodeAndDocs/generate_xml.sh` runs this as its final step.

## Tests

`tests/glossing/test_apply_gloss_standard.py` covers conversion and tier insertion, infix brackets, KEEP/UNDECIDED copying, language overrides, kindOf stamping, residue, pre-existing standard tiers, dry runs, context rules (segmented and unsegmented words), `<UNCLEAR/>` children, and `ver=` variants. `tests/glossing/test_gloss_dictionaries.py` enforces that every code the tables map onto is defined in the per-language gloss dictionaries (`Glossing/GlossDictionaries/`).

## Related

- [Utility functions overview](README.md)
- [Gloss standardization](../../../standardization/glossing.md)
- [validate_glosses.py](validate-glosses.md)
- [standardize.py](standardize.md)
