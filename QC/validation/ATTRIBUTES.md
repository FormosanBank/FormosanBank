# XML attributes

Every attribute a FormosanBank XML file may carry, generated from
`QC/validation/xml_template.xsd` by
`QC/validation/attributes_catalogue.py`. **Do not edit by hand** —
annotate the attribute in the XSD and regenerate.

The schema declares no `anyAttribute`, so this list is exhaustive:
an attribute not named here fails `validate_xml.py`. Adding one
requires an XSD declaration, an `xs:documentation` annotation, a
regenerated catalogue, and a policy entry (POL-053).

## `<TEXT>`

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

## `<S>`

| Attribute | Use | Allowed values | Meaning |
| --- | --- | --- | --- |
| `audio_url` | optional | `xs:string` | Source URL for this sentence's audio, where the recording is addressed by URL rather than by file. |
| `bound` | optional | `yes` | Dictionary and word-list entries only (POL-065): `yes` when the entry is a bound form, one that does not occur as a word by itself (a bound root, or another bound form the dictionary gives an entry). Absent on every other entry. An entry whose FORM begins or ends with a hyphen, or is wholly in angle brackets, must carry it (V170); a bound form the source prints without such markup carries it too. |
| `id` | required | `xs:string` | Sentence identifier, unique across all S, W and M within the file (V039). Part of the public identifier surface (POL-037). A sentence split from another for optional material takes the original's id plus `-opt` (POL-028). |
| `original_root` | optional | `xs:string` | Dictionary and word-list entries only (POL-065): the root the source files this entry under, spelled as the source spells it (the same orthography as the `original` FORM). An entry the source files under no other root names itself; several roots are separated by commas. Used only in a TEXT that carries `dictionary="yes"`. |
| `root_id` | optional | `xs:string` | Dictionary and word-list entries only (POL-065): the `id` of the S that is the root's own entry. A root the source prints with no definition still has an S (a FORM and no TRANSL), and an entry the source files under no other root names itself. Where the source gives an entry several roots, the ids are separated by commas, in the order of `original_root`. |
| `source` | optional | `xs:string` | Sentence-specific provenance — page, column, or editorial note about where this particular sentence came from. |
| `standard_root` | optional | `xs:string` | Dictionary and word-list entries only (POL-065): the same root as `original_root`, in FormosanBank's common standard orthography (the same orthography as the `standard` FORM). Derived from `original_root`, never written by hand. |
| `swadesh_id` | optional | `xs:string` | The identifier this sentence or entry shares with its equivalents in other languages, dialects and corpora (POL-069): every item that is the same entry of a parallel list (a word list slot, a sentence of a parallel text) carries the same value. Values are `set:key`, listed in QC/validation/swadesh_registry.tsv (V174); several items in one file may share a value. An item that is the equivalent of different items under different meanings carries one value per meaning, comma-separated. |

## `<W>`

| Attribute | Use | Allowed values | Meaning |
| --- | --- | --- | --- |
| `class` | optional | `xs:string` | Grammatical class label for the word. The schema imposes no controlled vocabulary. |
| `id` | required | `xs:string` | Word identifier, unique across all S, W and M within the file (V039). |
| `sclass` | optional | `xs:string` | Grammatical subclass label for the word. The schema imposes no controlled vocabulary. |
| `swadesh_id` | optional | `xs:string` | The identifier this word shares with its equivalents in other languages, dialects and corpora (POL-069): every item that is the same entry of a parallel list (a word list slot, a sentence of a parallel text) carries the same value. Values are `set:key`, listed in QC/validation/swadesh_registry.tsv (V174); several items in one file may share a value. An item that is the equivalent of different items under different meanings carries one value per meaning, comma-separated. |

## `<M>`

| Attribute | Use | Allowed values | Meaning |
| --- | --- | --- | --- |
| `class` | optional | `xs:string` | Grammatical class label for the morpheme. The schema imposes no controlled vocabulary. |
| `id` | required | `xs:string` | Morpheme identifier, unique across all S, W and M within the file (V039). |
| `sclass` | optional | `xs:string` | Grammatical subclass label for the morpheme. The schema imposes no controlled vocabulary. |

## `<FORM>`

| Attribute | Use | Allowed values | Meaning |
| --- | --- | --- | --- |
| `kindOf` | required | `original \| standard \| alternate` | Which tier this FORM belongs to. `original` is the text as the actual source prints it, preserving the source's orthographic choices. `standard` is that content transliterated into FormosanBank's common standard orthography. A variant reading within a tier is that tier's value plus ver="alt" (POL-028). `alternate` is the deprecated pre-2026-09-09 spelling of a variant, kept valid only until the published FORMs using it are migrated (V157); it carries no tier, which is why it is going. |
| `notes` | optional | `xs:string` | Human-readable qualification of this FORM — a transcription note, a review status, or what the source actually printed where the tier departs from it. |
| `subdialect` | optional | `xs:string` | The variety, within the file's dialect, that this FORM is from (POL-067): a village's speech or one of the source's named sources. The value is the source's own name or mark for it. Used only in a file whose dialect has several subdialects, and then on every FORM and TRANSL of that file, except an S the source gives to no single variety, which carries none. `TEXT/@dialect` still names the file's dialect. |
| `ver` | optional | `xs:string` | Marks this FORM as a variant reading within its tier (POL-028). The tier is named by kindOf; ver="alt" says "one of several readings of that tier", exactly as it does for TRANSL (POL-025). A tier carrying any ver FORM must carry exactly one FORM of the same kindOf without ver — the reading the variants vary from (V149) — and each variant must look like a spelling variant of it (V150). Several variants may share one base. Allowed values are owned by V156's allowlist, currently {"alt"}, deliberately not an XSD enumeration so there is one place to update; this mirrors TRANSL/@ver and V084. |
| `voice` | optional | `xs:string` | The FORM of a word only (POL-066): a W's FORM, or the FORM of an S that is a single word and has no W tier (a dictionary entry). The voice (focus) of the word, where the source itself glosses or labels it. On a `kindOf="original"` FORM it is the source's own code (`AF`, `pf`, …); on a `kindOf="standard"` FORM it is one of `AV`, `PV`, `LV`, `OV`, or several joined by `/` (alternative readings) or `.` (all apply to the one word) (V166), written by the gloss standardiser from the corpus's conversion table. Never inferred from the word's shape. |

## `<PHON>`

| Attribute | Use | Allowed values | Meaning |
| --- | --- | --- | --- |
| `kindOf` | optional | `original \| standard` | Which FORM tier this IPA representation was derived from, `original` or `standard` (V071). A parent may carry at most one PHON per value (V072). |

## `<TRANSL>`

| Attribute | Use | Allowed values | Meaning |
| --- | --- | --- | --- |
| `kindOf` | optional | `original \| standard` | Only meaningful at W and M level, where a TRANSL carries a gloss: `original` is the source's own gloss, `standard` a standardized one. Forbidden on an S-level TRANSL, which is a free translation with no such axis (V151). |
| `notes` | optional | `xs:string` | Human-readable qualification of this translation — translator, review status, or a literal reading kept out of the translation text itself (POL-024). |
| `subdialect` | optional | `xs:string` | The variety, within the file's dialect, that this translation belongs to (POL-067): a village's speech or one of the source's named sources. The value is the source's own name or mark for it. Used only in a file whose dialect has several subdialects, and then on every FORM and TRANSL of that file, except an S the source gives to no single variety, which carries none. `TEXT/@dialect` still names the file's dialect. |
| `ver` | optional | `xs:string` | Discriminates multiple translations into the same language on one parent (POL-025). When a parent has two or more same-language TRANSLs, all but one must carry this (V085). The allowed values are owned by V084's allowlist — currently `{"alt"}` — deliberately not duplicated as an XSD enumeration, so there is one place to update. |
| `xml:lang` | optional | — | ISO 639-3 code for the language this translation is *into* — not the language of the text (V023, V035). |

## `<AUDIO>`

| Attribute | Use | Allowed values | Meaning |
| --- | --- | --- | --- |
| `end` | optional | `xs:double` | End, in seconds, of the same stretch of the source recording (see `start`). Must be greater than `start` (V054). |
| `file` | optional | `xs:string` | Name of the audio file this element refers to. Audio files are gitignored and fetched per corpus by `download_audio_data.sh`. |
| `source` | optional | `xs:string` | Provenance of the recording — for example the video or broadcast a clip was extracted from. |
| `start` | optional | `xs:double` | Start, in seconds, of this element's stretch of its source recording. The source recording is `url` if given; otherwise the recording named by `TEXT/@audio` (a filename or URL, not "segmented" or "diarized"); otherwise `file`. When `file` is given and the source is another recording, `file` is the clip cut from the source at `start`–`end`: inside `file` the stretch runs from 0 to `end` − `start`. Typed `xs:double`, so non-numeric values fail at schema time. |
| `url` | optional | `xs:string` | URL the audio can be fetched from, where it is addressed remotely rather than by filename. |

41 attributes across 8 elements.
