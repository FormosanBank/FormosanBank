---
icon: file-lines
---

# FormosanBank XML Format

The **XML format** used in FormosanBank is a standardized structure based on the **Pangloss Collection**. It provides one consistent representation for source text, standardized text, translations, linguistic annotation, audio alignment, and source metadata across the corpora.

The canonical schema is [`QC/validation/xml_template.xsd`](https://github.com/FormosanBank/FormosanBank/blob/main/QC/validation/xml_template.xsd). The Python validator adds rules that the XSD cannot express. New or changed XML should pass [`validate_xml.py`](developers/qc-pipeline/validate-xml.md) before any other quality-control step.

***

### Basic Structure

A minimal text file has a `<TEXT>` root, required source metadata, and at least one sentence:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<TEXT
    id="sample_amis_text"
    citation="Example source citation."
    BibTeX_citation="@misc{sample_amis_text}"
    copyright="CC BY-NC 4.0"
    xml:lang="ami"
    dialect="Coastal">
    <S id="sample_amis_text_S1">
        <FORM kindOf="original">O maan ko ngangan iso?</FORM>
        <FORM kindOf="standard">O maan ko ngangan iso?</FORM>
        <TRANSL xml:lang="eng">What is your name?</TRANSL>
    </S>
</TEXT>
```

`xml:lang` uses ISO 639-3 codes, so translations use values such as `eng` and `zho`, not two-letter codes such as `en` and `zh`.

The hierarchy is:

```text
TEXT
├── AUDIO*                 optional document-level audio
└── S*                     sentence or utterance
    ├── FORM*
    ├── PHON*
    ├── TRANSL*
    ├── AUDIO*
    └── W*                 word
        ├── FORM*
        ├── PHON*
        ├── TRANSL*
        ├── AUDIO*
        └── M*             morpheme
            ├── FORM*
            ├── PHON*
            ├── TRANSL*
            └── AUDIO*
```

Document-level `<AUDIO>` elements must appear before `<S>` elements. Within `<S>`, `<W>`, and `<M>`, the order of sibling FORM, PHON, TRANSL, AUDIO, W, or M elements is not enforced.

***

### The `<TEXT>` Element

`<TEXT>` represents one document. It has five attributes required by the XSD:

* `id`: A stable identifier for the text. It must not collide with a published `TEXT/@id`.
* `citation`: The human-readable citation for the original source. Users must cite this source along with FormosanBank where required.
* `BibTeX_citation`: The corresponding BibTeX citation.
* `copyright`: The copyright or license notice that applies to the file.
* `xml:lang`: The source language as an ISO 639-3 code.

The validator also requires:

* `dialect`: An official FormosanBank dialect value for the language, or `unknown` when the dialect cannot be identified. See [Formosan Dialects](formosan-dialects.md) and [`dialects.csv`](https://github.com/FormosanBank/FormosanBank/blob/main/dialects.csv). For `xml:lang="trv"`, this value distinguishes Truku from the three Seediq dialects.

Optional attributes are:

* `source`: A more specific source location, chapter, file, or other provenance note.
* `audio`: The document-level audio filename, or `segmented` when separate clips are used.
* `glottocode`: A Glottolog code when one is useful for the variety represented.
* `dictionary`: `yes` when the file is a word list or dictionary list, whose `<S>` elements are entries (headwords and derived forms with definitions) and not example sentences. It is absent on every other file. See [Dictionaries and word lists](#dictionaries-and-word-lists).

A text-only file normally contains one or more `<S>` elements. An audio-only file may instead contain document-level `<AUDIO>` elements and no sentences.

***

### The `<S>`, `<W>`, and `<M>` Elements

* `<S>` represents a sentence or utterance and is a direct child of `<TEXT>`.
* `<W>` represents a word and is a direct child of `<S>`. Words the source glosses as a single unit (one gloss printed under two or more words) are one `<W>`, whose FORM is those words separated by spaces (Policy POL-060).
* `<M>` represents a morpheme and is a direct child of `<W>`.

All three require an `id`. IDs for S, W, and M elements must be unique within the XML file.

`<S>` may also have:

* `audio_url`: A source URL for sentence-level audio.
* `source`: A sentence-specific provenance note.
* `original_root`, `standard_root` and `root_id`: In a dictionary file only, the root the source files the entry under, in the source's spelling and in the standard orthography, and the `id` of the root's own entry. See [Dictionaries and word lists](#dictionaries-and-word-lists).

`<W>` and `<M>` may also have:

* `class`: A grammatical class label.
* `sclass`: A grammatical subclass label.

The schema does not impose a controlled vocabulary on `class` or `sclass`.

An `<S>` may be empty when an utterance has not yet been transcribed, although the validator reports this as a soft finding. Every `<W>` and `<M>` must contain at least one `<FORM>`.

**When does the `<W>` level exist?** Word segmentation is judged per *file*. A corpus that is not word-segmented has no `<W>` level at all — the normal state for most of the bank, and not a finding. But a file where some sentences carry a `<W>` tier and others do not is an incomplete segmentation pass, and the unsegmented sentences are reported (soft finding V148). An `<S>` with no `<FORM>` — an untranscribed-audio shell — never counts, because there is no text to segment. The scope here is deliberately the opposite of the `<M>` rule below: a parsed sentence announces itself, but a sentence with no `<W>` announces nothing, so only segmented siblings in the same file make the omission legible. (Policy POL-041.)

**When does the `<M>` level exist?** An `<M>` records parsing that was actually done. A `<W>` with two or more `<M>`s was segmented. A `<W>` with exactly one `<M>` asserts that the word is monomorphemic, so a word gets a single `<M>` only if the source says it is monomorphemic or there is other good evidence (for example, data from the same dialect); an `<M>` is never created just so that a word has one. A `<W>` with no `<M>` means its segmentation is unknown. A corpus without any morpheme segmentation has no `<M>` level at all. Two checks remain: soft finding V144 reports `<M>`-less words inside a parsed sentence so a reviewer can confirm they are deliberate, and hard finding V145 rejects a file that has an `<M>` tier but no segmented word anywhere. (Policy POL-057, which withdraws POL-023's requirement that every `<W>` in a parsed sentence carry an `<M>`.)

***

### Dictionaries and word lists

A file that is a word list or dictionary list is marked `dictionary="yes"` on `<TEXT>`. Each `<S>` is then one entry: the headword or derived form in `<FORM>`, its definition in `<TRANSL>`. Where the source files the entry under a root, the root is recorded on the `<S>`:

* `original_root`: the root as the source spells it, in the same orthography as the `original` FORM.
* `standard_root`: the same root in the standard orthography, like the `standard` FORM. It is derived from `original_root`, never written by hand.
* `root_id`: the `id` of the `<S>` that is the root's own entry. Every root has one: a root the source prints with no definition gets an `<S>` with a FORM and no TRANSL. An entry the source files under no other root is its own root (its own forms and its own id). Several roots are separated by commas in all three attributes.
* `bound`: `yes` on an entry that is a bound form, one that does not occur as a word by itself (a bound root, for example). An entry whose FORM begins or ends with a hyphen, or is wholly in angle brackets, must carry it.

```xml
<TEXT
    id="sample_paiwan_dictionary"
    citation="Example dictionary citation."
    BibTeX_citation="@book{sample_paiwan_dictionary}"
    copyright="CC BY-SA 4.0"
    xml:lang="pwn"
    dialect="Central"
    dictionary="yes">
    <S id="sample_paiwan_dictionary_S1" original_root="qaɫa" standard_root="qalja" root_id="sample_paiwan_dictionary_S1">
        <FORM kindOf="original">qaɫa</FORM>
        <FORM kindOf="standard">qalja</FORM>
        <TRANSL xml:lang="eng">enemy</TRANSL>
    </S>
    <S id="sample_paiwan_dictionary_S2" original_root="qaɫa" standard_root="qalja" root_id="sample_paiwan_dictionary_S1">
        <FORM kindOf="original">ta-qaɫá-n</FORM>
        <FORM kindOf="standard">taqaljan</FORM>
        <TRANSL xml:lang="eng">(one) entire village; fellow villagers</TRANSL>
    </S>
</TEXT>
```

Both root attributes are optional: an entry the source assigns no root has neither, and they are not used outside a `dictionary="yes"` file. A source's example sentences and its word list go in **separate files**: the sentences in ordinary files without the attribute, the entries in `dictionary="yes"` files. See POL-065 in the [policies](policies.md).

***

### The `<FORM>` Element

`<FORM>` contains the linguistic form at sentence, word, or morpheme level. Its required `kindOf` attribute names the **tier**:

* `original`: The source form, preserving the source's orthographic choices after limited punctuation, entity, and Unicode cleanup.
* `standard`: The same content converted as far as possible to FormosanBank's common standard orthography.

An optional `notes` attribute can record a transcription note, review status, or other human-readable qualification — including what the source actually printed where the tier departs from it.

A null-morpheme marker `∅` stays in the original tier and in word and morpheme FORMs, where the analysis lives. `standardize.py` removes it from the sentence-level standard FORM, except when the standard tier is made with `--copy` (a plain duplicate of the original). An asterisked reconstruction label such as `*-∅` is not a null marker and is kept.

#### Voice

The `<FORM>` of a word (a `<W>`, or an `<S>` that is a single word and has no `<W>` tier, as in a dictionary entry) may carry an optional `voice` attribute where the source itself glosses or labels the word's voice (focus). The original FORM holds the source's own code; the standard FORM holds one of `AV`, `PV`, `LV`, `OV`, written by the gloss standardiser from the corpus's conversion table. It is never inferred from the word's shape (POL-066).

```xml
<W id="sample_S3_W1">
    <FORM kindOf="original" voice="AF">q&lt;m&gt;aɫup</FORM>
    <FORM kindOf="standard" voice="AV">qmaljup</FORM>
    <TRANSL xml:lang="eng">hunt (A)</TRANSL>
</W>
```

#### Variant readings

Where a source offers more than one reading of the same form — a second witness's spelling, a cell giving two spellings, material the source brackets as optional — the extra readings are published as **variant FORMs**: `ver="alt"` on a FORM whose `kindOf` names the tier it varies from.

```xml
<W id="sample_S7_W6">
    <FORM kindOf="original">naku-yakuyab-yab</FORM>
    <FORM kindOf="original" ver="alt">aku-yakuyab-yab</FORM>
    <FORM kindOf="standard">nako-yakoyab-yab</FORM>
    <FORM kindOf="standard" ver="alt">ako-yakoyab-yab</FORM>
</W>
```

This is the same shape `<TRANSL>` uses for several translations into one language, and the two share an allowed-value list.

The rules are:

* **Exactly one base per tier.** A tier carrying any `ver` FORM must carry exactly one FORM of that `kindOf` *without* `ver` — the reading the variants vary from. Two bases in one tier is an error, because then no variant says what it varies from. (V149 HARD.)
* **Several variants may share one base.** A word list whose source gives three readings publishes one base and two variants.
* **A variant must look like a spelling variant of its own tier's base** — overlapping it closely, or short along with it, and neither more than twice the other's length. (V150 SOFT.)
* **A competing *word* for the same meaning is not a variant**: per POL-027 that becomes its own `<S>` block.
* **The variation may span the whole form** — a one-letter word alternating `a`/`u` is a perfectly good variant.
* **Variants are derived like their tier.** `standardize.py` builds each standard variant from the corresponding original one, so a variant is machine-owned on the standard side exactly as the base is.

(Policy POL-028; validator rules V149 and V156 HARD, V150 SOFT.)

> **Deprecated:** before September 2026 a variant was written `kindOf="alternate"`. That value named no tier, so a node with two variants could not say which base each belonged to and nothing could transliterate a variant. It remains schema-valid only until the last published FORMs using it are migrated — V157 (SOFT) counts them — and must not be used in new data.

If an `<S>` has any FORM, exactly one must be `kindOf="original"` without `ver`. A standard FORM is expected by much of the downstream tooling, but its absence is a soft validation finding. W and M elements also require a FORM, although their tier combinations can vary with the source annotation.

```xml
<S id="sample_S1">
    <FORM kindOf="original" notes="Source spelling retained.">...</FORM>
    <FORM kindOf="standard">...</FORM>
</S>
```

***

### The `<PHON>` Element

`<PHON>` contains an IPA representation of a FORM. In most corpora this is an automatic transliteration, not a phonetic transcription. It is marker-free: morphological segmentation markers carried by a W/M FORM (`-`, `=`, and the `<...>` infix brackets) are not represented in `PHON`, though an infix's content is retained since it is pronounced.

Its optional `kindOf` attribute may be `original` or `standard`, identifying the FORM tier from which it was derived. A parent may have at most one PHON for each `kindOf` value.

```xml
<PHON kindOf="standard">o maan ko ŋaŋan iso</PHON>
```

PHON is **machine-generated and machine-owned**: `add_phonology.py` regenerates it from the FORM tiers on every pipeline run, so hand edits to PHON do not survive — to change a PHON, correct the FORM (or the orthography profile) and regenerate. Original PHON is derived through the source orthography's profile; standard PHON uses the orthography each language declares in the repository's `standards.csv` registry (a language with no declared standard simply has no standard PHON).

Conventions of the generated content:

* **Phonemic variants** are written `[x|y]` — two or more pipe-separated alternatives in square brackets, e.g. `ta[b|v]aki` for a letter realized as either /b/ or /v/, or `[ɬ|ɮ]` for a three-way `[ɬ|ɮ|l]` style alternation. Multi-character alternatives are fine (`[l|ll]`). Some variants are resolved by context rules (e.g. Bunun's `c` resolving to `ʦ` before *a/u* but `ʨ` before *i*), in which case the resolved phone appears instead of a variant group.
* **Punctuation is not represented**: characters with no sound value are dropped from PHON rather than copied.
* **Unmapped letters** — characters the orthography profile cannot transcribe — surface as `*` so they can be found and reviewed, never silently guessed.
* **Null morphemes are silent**: a null marker (`∅`) inside a FORM contributes nothing to PHON, but a FORM that *is* a null morpheme gets `<PHON>∅</PHON>` so the tier is never empty.

***

### The `<TRANSL>` Element

`<TRANSL>` provides a translation at sentence, word, or morpheme level. Every translation requires `xml:lang` using an ISO 639-3 code.

Optional attributes are:

* `kindOf`: `original` or `standard`, and **only meaningful at word and morpheme level**, where a `TRANSL` carries a gloss: `original` is the source's own gloss, `standard` a standardized one. It is **forbidden on a sentence-level `TRANSL`** — a free translation has no original-vs-standard axis, so the attribute would carry no information. The validator reports S-level uses (V151) and the schema restricts the value at every level.
* `ver`: Distinguishes multiple translations into the same language on the same parent. The current allowed value is `alt`.
* `notes`: A translator, review status, caveat, or other human-readable note.

When a parent contains more than one translation with the same `xml:lang`, at least one must have a `ver` value:

```xml
<TRANSL xml:lang="eng">What is your name?</TRANSL>
<TRANSL xml:lang="eng" ver="alt">What are you called?</TRANSL>
<TRANSL xml:lang="zho">你叫什麼名字？</TRANSL>
```

Morpheme glosses are represented as translations within `<M>`:

```xml
<M id="sample_S1_W1_M1" class="pronoun">
    <FORM kindOf="original">ako</FORM>
    <TRANSL xml:lang="eng" kindOf="original">1SG.GEN</TRANSL>
</M>
```

Original source glosses should be preserved. A standardized gloss can be added as a separate `kindOf="standard"` translation.

***

### The `<AUDIO>` Element

`<AUDIO>` links a document, sentence, word, or morpheme to audio. It accepts:

* `start` and `end`: Numeric offsets in seconds.
* `file`: A non-empty audio filename.
* `url`: A web location for the audio.
* `source`: Additional audio provenance.

For a segment within one document-level recording, set `TEXT/@audio` and provide `start` and `end`:

```xml
<TEXT
    id="sample_recording"
    citation="Example source citation."
    BibTeX_citation="@misc{sample_recording}"
    copyright="CC BY-NC 4.0"
    xml:lang="ami"
    dialect="Coastal"
    audio="recording.wav">
    <S id="sample_recording_S1">
        <FORM kindOf="original">...</FORM>
        <AUDIO start="10.5" end="12.8"/>
    </S>
</TEXT>
```

For separate clips, use `file`. Start and end may describe the used region of that clip:

```xml
<AUDIO start="0" end="4.23" file="sentence1.wav"/>
```

The validator requires `start < end`. An AUDIO without its own `file` must have both offsets and a document-level `TEXT/@audio`. A `url` supplements the local or document-level reference; it does not replace these structural requirements.

***

### The `<UNCLEAR>` Element

`<UNCLEAR/>` marks audio or text that was actively reviewed but could not be transcribed or translated. It can replace the whole content of a FORM, PHON, or TRANSL, or appear inline:

```xml
<FORM kindOf="original"><UNCLEAR/></FORM>
<FORM kindOf="original">misa <UNCLEAR/> kako</FORM>
```

This is different from a missing FORM. A missing FORM means that no transcription is available; `<UNCLEAR/>` records that transcription was attempted but the content could not be recovered. Token-counting tools do not count it as a token.

`<UNCLEAR/>` is used for glosses when the gloss is reported by the original source as unknown or unclear. This is distinct from a gloss being missing without an explanation or when the glosses and segmentations do not match up one-to-one, in which case the gloss is left blank (POL-061).

***

### Special Rules

#### Infixes and circumfixes

When creating M levels for a word with an infix, the infix FORM should begin and end with `-`. The FORM for the surrounding morpheme should use `-` where the infix occurred. For example, `a-b-c` is represented by morpheme FORMs `a-c` and `-b-`.

Circumfixes can be handled in an analogous way, although some source glossing conventions treat their two parts as a prefix and a suffix.

A FORM that writes an infix in angle brackets (`s<em>eljec-an`) stores the brackets escaped in the XML file (`s&lt;em&gt;eljec-an`), so an XML parser returns them as ordinary text. A tool that then strips anything shaped like an HTML tag from that text will delete the infix: `<em>` is also an HTML tag.

#### Clitics

Formosan sources do not use one consistent convention for writing clitics as attached or separate words. In an M-level FORM for a clitic, retain the `=` marker whether or not the source wrote the clitic together with its host.

#### Optional material and alternatives

A source sentence with optional words — *x y (z)* — becomes **two** `<S>` blocks, one for *x y* and one for *x y z*, each with glosses and translations matching its own variant (the *x y* block must not carry *z*'s gloss). A source sentence offering alternatives — *Sally likes x / y / z* — becomes **one `<S>` block per option**, never a single block with the slashes retained. (Policies POL-026/POL-027; leftover parentheses or slashes in published FORMs are what the V121/V122 validator findings point at.)

#### Ungrammatical and marginal examples

Examples a source marks as ungrammatical (`*`) or questionable/marginal (`?`) are **not ingested** — neither with the marker inline nor with it stripped (policy POL-016). A `*` in any published FORM is a hard validator finding.

***

### Validation

Run the structural validator from the public FormosanBank repository before using the other QC tools:

```bash
source .venv/bin/activate
python QC/validation/validate_xml.py by_path --path Corpora/<CorpusName>/XML
```

The validator checks the XSD, required dialect and language metadata, FORM and TRANSL rules, audio modes, ID uniqueness, and other cross-file constraints. See the [`validate_xml.py` documentation](developers/qc-pipeline/validate-xml.md) for the complete rule list and output format.

***

### Every attribute, in one place

The attribute set is **closed**: the schema declares no `anyAttribute`, so an attribute not listed here fails validation. Adding one requires a schema declaration, documentation, a regenerated catalogue, and a policy entry (POL-053) — never ad hoc.

This table is generated from `QC/validation/xml_template.xsd` in the FormosanBank repo, where it is also published as `QC/validation/ATTRIBUTES.md`.

#### `<TEXT>`

| Attribute | Use | Allowed values | Meaning |
| --- | --- | --- | --- |
| `BibTeX_citation` | required | `xs:string` | The same source as a BibTeX entry, for machine reuse. Required on every published TEXT. |
| `audio` | optional | `xs:string` | Name or identifier of the audio collection this text's recordings belong to. Present only for corpora with audio. |
| `citation` | required | `xs:string` | Human-readable bibliographic citation for the source. Required on every published TEXT (POL-042). |
| `copyright` | required | `xs:string` | The rights statement under which this text is published. Required on every published TEXT; POL-042 through POL-045 govern what may go here. |
| `dialect` | optional | `xs:string` | Dialect label, from the canonical list in `dialects.csv` (V036). Together with `xml:lang` this determines language identity and which reference materials apply. |
| `dictionary` | optional | `yes` | `yes` when this file is a word list or dictionary list — its S elements are entries (headwords and derived forms with definitions), not example sentences (POL-065). Absent on every other file. A source's example sentences and its word list go in separate files. |
| `glottocode` | optional | `xs:string` | Glottolog code for the variety, where one is useful alongside the ISO 639-3 code. |
| `id` | required | `xs:string` | Stable public identifier for this text, unique across the published bank (V081). Renaming one breaks external references — see POL-037. |
| `source` | optional | `xs:string` | Free-text provenance for the whole text — the publication, page, URL or collection it came from. |
| `xml:lang` | required | — | ISO 639-3 code for the language of the Formosan-text tiers, validated against `QC/validation/iso-639-3.txt` (V035). Note `trv` covers the whole Seediq family: `trv` plus `dialect="Truku"` is Truku, anything else is Seediq. |

#### `<S>`

| Attribute | Use | Allowed values | Meaning |
| --- | --- | --- | --- |
| `audio_url` | optional | `xs:string` | Source URL for this sentence's audio, where the recording is addressed by URL rather than by file. |
| `bound` | optional | `yes` | Dictionary and word-list entries only (POL-065): `yes` when the entry is a bound form, one that does not occur as a word by itself (a bound root, or another bound form the dictionary gives an entry). Absent on every other entry. An entry whose FORM begins or ends with a hyphen, or is wholly in angle brackets, must carry it (V170); a bound form the source prints without such markup carries it too. |
| `id` | required | `xs:string` | Sentence identifier, unique across all S, W and M within the file (V039). Part of the public identifier surface (POL-037). A sentence split from another for optional material takes the original's id plus `-opt` (POL-028). |
| `original_root` | optional | `xs:string` | Dictionary and word-list entries only (POL-065): the root the source files this entry under, spelled as the source spells it (the same orthography as the `original` FORM). An entry the source files under no other root names itself; several roots are separated by commas. Used only in a TEXT that carries `dictionary="yes"`. |
| `source` | optional | `xs:string` | Sentence-specific provenance — page, column, or editorial note about where this particular sentence came from. |
| `root_id` | optional | `xs:string` | Dictionary and word-list entries only (POL-065): the `id` of the S that is the root's own entry. A root the source prints with no definition still has an S (a FORM and no TRANSL), and an entry the source files under no other root names itself. Where the source gives an entry several roots, the ids are separated by commas, in the order of `original_root`. |
| `standard_root` | optional | `xs:string` | Dictionary and word-list entries only (POL-065): the same root as `original_root`, in FormosanBank's common standard orthography (the same orthography as the `standard` FORM). Derived from `original_root`, never written by hand. |

#### `<W>`

| Attribute | Use | Allowed values | Meaning |
| --- | --- | --- | --- |
| `class` | optional | `xs:string` | Grammatical class label for the word. The schema imposes no controlled vocabulary. |
| `id` | required | `xs:string` | Word identifier, unique across all S, W and M within the file (V039). |
| `sclass` | optional | `xs:string` | Grammatical subclass label for the word. The schema imposes no controlled vocabulary. |
#### Subdialect

A `<FORM>` or `<TRANSL>` may carry an optional `subdialect` attribute: the variety, within the file's dialect, that it is from (a village's speech, or one of the named sources a dictionary draws on). The value is the source's own name or mark. `TEXT/@dialect` still names the file's dialect. It is used only in a file whose dialect has several subdialects, and then on every FORM and TRANSL of that file (POL-067).

```xml
<S id="sample_S4">
    <FORM kindOf="original" subdialect="W">kaitsia</FORM>
    <FORM kindOf="standard" subdialect="W">kaicia</FORM>
    <TRANSL xml:lang="eng" subdialect="W">beggar</TRANSL>
</S>
```


#### `<M>`

| Attribute | Use | Allowed values | Meaning |
| --- | --- | --- | --- |
| `class` | optional | `xs:string` | Grammatical class label for the morpheme. The schema imposes no controlled vocabulary. |
| `id` | required | `xs:string` | Morpheme identifier, unique across all S, W and M within the file (V039). |
| `sclass` | optional | `xs:string` | Grammatical subclass label for the morpheme. The schema imposes no controlled vocabulary. |

#### `<FORM>`

| Attribute | Use | Allowed values | Meaning |
| --- | --- | --- | --- |
| `kindOf` | required | `original \| standard \| alternate` | Which tier this FORM belongs to. `original` is the text as the actual source prints it, preserving the source's orthographic choices. `standard` is that content transliterated into FormosanBank's common standard orthography. A variant reading within a tier is that tier's value plus ver="alt" (POL-028). `alternate` is the deprecated pre-2026-09-09 spelling of a variant, kept valid only until the published FORMs using it are migrated (V157); it carries no tier, which is why it is going. |
| `notes` | optional | `xs:string` | Human-readable qualification of this FORM — a transcription note, a review status, or what the source actually printed where the tier departs from it. |
| `subdialect` | optional | `xs:string` | The variety, within the file's dialect, that this FORM is from (POL-067): a village's speech or one of the source's named sources. The value is the source's own name or mark for it. Used only in a file whose dialect has several subdialects, and then on every FORM and TRANSL of that file. `TEXT/@dialect` still names the file's dialect. |
| `ver` | optional | `xs:string` | Marks this FORM as a variant reading within its tier (POL-028). The tier is named by kindOf; ver="alt" says "one of several readings of that tier", exactly as it does for TRANSL (POL-025). A tier carrying any ver FORM must carry exactly one FORM of the same kindOf without ver — the reading the variants vary from (V149) — and each variant must look like a spelling variant of it (V150). Several variants may share one base. Allowed values are owned by V156's allowlist, currently {"alt"}, deliberately not an XSD enumeration so there is one place to update; this mirrors TRANSL/@ver and V084. |
| `voice` | optional | `xs:string` | The FORM of a word only (POL-066): a W's FORM, or the FORM of an S that is a single word and has no W tier (a dictionary entry). The voice (focus) of the word, where the source itself glosses or labels it. On a `kindOf="original"` FORM it is the source's own code (`AF`, `pf`, …); on a `kindOf="standard"` FORM it is one of `AV`, `PV`, `LV`, `OV`, or several joined by `/` (alternative readings) or `.` (all apply to the one word) (V166), written by the gloss standardiser from the corpus's conversion table. Never inferred from the word's shape. |

#### `<PHON>`

| Attribute | Use | Allowed values | Meaning |
| --- | --- | --- | --- |
| `kindOf` | optional | `original \| standard` | Which FORM tier this IPA representation was derived from, `original` or `standard` (V071). A parent may carry at most one PHON per value (V072). |

#### `<TRANSL>`

| Attribute | Use | Allowed values | Meaning |
| --- | --- | --- | --- |
| `kindOf` | optional | `original \| standard` | Only meaningful at W and M level, where a TRANSL carries a gloss: `original` is the source's own gloss, `standard` a standardized one. Forbidden on an S-level TRANSL, which is a free translation with no such axis (V151). |
| `notes` | optional | `xs:string` | Human-readable qualification of this translation — translator, review status, or a literal reading kept out of the translation text itself (POL-024). |
| `subdialect` | optional | `xs:string` | The variety, within the file's dialect, that this translation belongs to (POL-067): a village's speech or one of the source's named sources. The value is the source's own name or mark for it. Used only in a file whose dialect has several subdialects, and then on every FORM and TRANSL of that file. `TEXT/@dialect` still names the file's dialect. |
| `ver` | optional | `xs:string` | Discriminates multiple translations into the same language on one parent (POL-025). When a parent has two or more same-language TRANSLs, all but one must carry this (V085). The allowed values are owned by V084's allowlist — currently `{"alt"}` — deliberately not duplicated as an XSD enumeration, so there is one place to update. |
| `xml:lang` | optional | — | ISO 639-3 code for the language this translation is *into* — not the language of the text (V023, V035). |

#### `<AUDIO>`

| Attribute | Use | Allowed values | Meaning |
| --- | --- | --- | --- |
| `end` | optional | `xs:double` | End offset in seconds within the referenced audio file. Must be greater than `start` (V054). |
| `file` | optional | `xs:string` | Name of the audio file this element refers to. Audio files are gitignored and fetched per corpus by `download_audio_data.sh`. |
| `source` | optional | `xs:string` | Provenance of the recording — for example the video or broadcast a clip was extracted from. |
| `start` | optional | `xs:double` | Start offset in seconds within the referenced audio file. Typed `xs:double`, so non-numeric values fail at schema time. |
| `url` | optional | `xs:string` | URL the audio can be fetched from, where it is addressed remotely rather than by filename. |

35 attributes across 8 elements.
