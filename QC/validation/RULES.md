# Validation rules

Every rule the validators run, generated from the code by
`QC/validation/rules_catalogue.py`. **Do not edit by hand** — add the rule
to its module's `RULES` list and regenerate.

**HARD** fails the run (exit 1 unless `--no-exit-on-hard`); **SOFT** and
**WARN** are reported and do not. Scope `corpus` means the rule needs the
whole collection, not one file. Per-finding detail goes to the findings CSV
the validator names on its `Details:` line, never to the terminal.

> **Duplicate rule ids.** These ids are claimed by more than one
> rule, so a finding under one is ambiguous until they are
> renumbered:

> - **V070** — `validate_glosses.py:gloss_code_as_FORM`; `validate_xml.py:phon_placement`

## `validate_xml.py` — XSD conformance and structure

| Rule | Mnemonic | Severity | Scope | Checks |
| --- | --- | --- | --- | --- |
| V000 | `schema_validation` | HARD | file | Validate the parsed tree against the canonical XSD. |
| V001 | `root_must_be_TEXT` | HARD | file | The document root element must be TEXT. |
| V010 | `count_s_without_form` | SOFT | file | count S elements that have no FORM children. |
| V011 | `W_must_have_FORM` | HARD | file | every <W> element must have at least one FORM child. |
| V012 | `M_must_have_FORM` | HARD | file | every <M> element must have at least one FORM child. |
| V013 | `S_must_have_original_FORM` | HARD | file | every S that HAS at least one FORM must have one with kindOf='original'. |
| V014 | `count_missing_standard_form` | SOFT | file | count S/W/M elements that have FORM children but none with kindOf='standard'. |
| V015 | `S_at_most_one_original_FORM` | HARD | file | each S must have at most one direct-child *base* FORM kindOf='original'. |
| V017 | `form_must_have_content` | HARD | file | every <FORM> element must have non-empty text content. |
| V022 | `M_originals_distinct_lang` | HARD | file | on an M element, multiple TRANSL kindOf='original' must have distinct xml:lang. |
| V023 | `transl_must_have_xml_lang` | HARD | file | every TRANSL element must have an xml:lang attribute. |
| V026 | `M_transl_kindof_enum` | HARD | file | TRANSL/@kindOf at M level must be 'original' or 'standard' when set. |
| V035 | `xml_lang_is_iso_639_3` | HARD | file | Every xml:lang attribute on every element must be a valid ISO 639-3 code, or in the explicit allow-list of non-ISO tags FormosanBank accepts. |
| V036 | `text_dialect_valid` | HARD | file | TEXT/@dialect is required and must be valid for the language. |
| V039 | `id_unique_within_file` | HARD | file | id values must be unique across S, W, M within a single file. |
| V051 | `audio_empty_file` | HARD | file | AUDIO/@file, if present, must be non-empty. |
| V052 | `audio_single_file_mode_requires_start_end` | HARD | file | AUDIO start/end attributes: required only when the AUDIO element has no @file of its own (single-file mode). |
| V053 | `orphan_audio` | HARD | file | AUDIO with no @file when TEXT/@audio is also absent is an orphan. |
| V054 | `audio_end_after_start` | HARD | file | Each <AUDIO> element with numeric start/end must have start < end. |
| V070 | `phon_placement` | HARD | file | PHON is only permitted as a child of S, W, or M. |
| V071 | `phon_kindof_enum` | HARD | file | PHON/@kindOf must be 'original' or 'standard' when set. |
| V072 | `duplicate_phon_kindof` | HARD | file | at most one PHON per kindOf value per parent element (S, W, M). |
| V073 | `phon_non_empty` | HARD | file | PHON must have non-empty text content. |
| V081 | `text_id_unique_across_published_corpora` | HARD | corpus | a TEXT/@id in the corpus-under-test must not collide with any TEXT/@id in published Corpora/. Cross-file rule; consults the CorpusIndex's published_ids. |
| V084 | `transl_ver_value_in_allowlist` | HARD | file | when TRANSL/@ver is set, its value must be in the project allowlist. |
| V085 | `multi_same_lang_transl_requires_ver` | HARD | file | when a parent has multiple TRANSL children sharing the same xml:lang *and* the same `kindOf`, at least one must carry a `ver` attribute to discriminate them. |
| V144 | `M_less_W_in_parsed_sentence` | SOFT | file | a morphologically parsed sentence with M-less Ws. |
| V145 | `degenerate_all_single_M_tier` | HARD | file | M level present but the file carries no parsing. |
| V148 | `W_less_S_in_segmented_file` | SOFT | file | a partially word-segmented file. |
| V149 | `alternate_FORM_requires_base_sibling` | HARD | file | a variant FORM must have exactly one base FORM in its own tier. |
| V150 | `alternate_FORM_low_overlap` | SOFT | file | an alternate FORM that does not look like a spelling variant of its sibling. |
| V151 | `S_TRANSL_has_no_kindOf` | SOFT | file | an S-level TRANSL must not carry @kindOf. |
| V156 | `form_ver_value_in_allowlist` | HARD | file | when FORM/@ver is set, its value must be in the project allowlist. |
| V157 | `legacy_alternate_kindOf` | SOFT | file | FORM[@kindOf='alternate'] is the deprecated variant spelling. |
| V160 | `copyright_present` | HARD | file | TEXT/@copyright must be present and non-empty (POL-042). |
| V161 | `copyright_in_vocabulary` | HARD | file | TEXT/@copyright must equal a rights_vocabulary.csv value exactly. |
| V162 | `shared_clip_under_different_sentences` | HARD | file | Two S in one file whose AUDIO names the same clip (same url/file, start and end) must carry the same original FORM; one clip cannot be two sentences. |
| V163 | `audio_on_sentence_with_printed_alternative` | SOFT | file | An S carrying AUDIO whose original FORM still prints an alternative (a slash between words, or an optional part in parentheses) should not carry that audio: the clip read one option, and the sentence states two. |
| V165 | `root_attributes_need_a_dictionary_file` | HARD | file | S/@original_root, S/@standard_root, S/@root_id and S/@bound belong to dictionary="yes" files, and standard_root and root_id need original_root (POL-065). |
| V166 | `voice_attribute` | HARD | file | FORM/@voice only on the FORM of a word (a W, or a single-word S with no W); on a standard FORM only AV, PV, LV or OV, or a cluster joined by "/" (alternatives) or "." (all apply) of at least one of them and labels the original FORM's voice has at the same place (POL-066). |
| V167 | `root_exists` | HARD | file | In a dictionary="yes" file, every root has an entry: each id in S/@root_id is the id of an S in a dictionary="yes" file of the same corpus whose original FORM is the matching root in S/@original_root, compared without segmentation markup (- < >) and with capitals kept; a corpus whose CodeAndDocs/qc_settings.json sets V167_root_match_ignores_capitals or V167_root_match_ignores_glottal_marks also passes a root that differs from its entry only in capitals or only in the glottal marks ' and ^, unless another entry (in a dictionary file) of the same language has the root's exact spelling; a root never has a space (several roots are separated by commas) (POL-065). |
| V168 | `root_not_in_form` | SOFT | file | in a dictionary="yes" file, a root in S/@original_root that is not a substring of the entry's original FORM once hyphens, stress accents and infixes in angle brackets are removed, and that does not break into two pieces both in the form, in order, with at most two letters between them (an infix). The message says whether it is within one letter of a substring. |
| V169 | `entry_with_several_roots` | SOFT | file | in a dictionary="yes" file, an entry whose S/@original_root lists several roots, separated by commas. A few are expected; many are worth a look. |
| V170 | `affix_markup_needs_bound` | HARD | file | In a dictionary="yes" file, an entry whose original FORM begins or ends with a hyphen, or is wholly in angle brackets, carries bound="yes" (POL-065). Affixes get no entry unless they are the root of other entries; a bound form that has one is tagged. |
| V171 | `homograph_as_root` | HARD | file | In a dictionary="yes" file, homographs are not each other's root: an id in S/@root_id that names a different S with the same original FORM as the entry. A homograph is its own root, has another word as its root, or has no root (POL-065). |
| V172 | `segmented_original_needs_M_tier` | HARD | file | frequent segmentation in the original tier with no M tier. |
| V173 | `file_audio_beside_sentence_audio` | SOFT | file | A TEXT with an AUDIO child whose S or W also carry AUDIO. An AUDIO directly under TEXT is a recording of the whole file (POL-068); beside clips of its own sentences it is usually a leftover clip, which belongs in <name>_untranscribed.xml. |
| V174 | `swadesh_id_registered` | HARD | file | Every S/@swadesh_id and W/@swadesh_id (each value, when several are comma-separated) is listed in QC/validation/swadesh_registry.tsv (POL-069). |

## `validate_text.py` — text and typography

| Rule | Mnemonic | Severity | Scope | Checks |
| --- | --- | --- | --- | --- |
| V110 | `smart_quotes` | SOFT | file | smart quotes in S-level standard FORM. |
| V111 | `imbalanced_parens` | SOFT | file | imbalanced ASCII parentheses in S-level standard FORM. |
| V112 | `repeated_punct` | SOFT | file | repeated terminal punctuation (??, !!) in S-standard FORM. |
| V113 | `consecutive_dashes` | SOFT | file | two or more consecutive dashes in S-standard FORM. |
| V114 | `multiple_whitespace` | SOFT | file | two or more consecutive spaces in S-standard FORM. |
| V115 | `mismatched_quotes` | SOFT | file | left/right smart quotes do not balance in S-standard FORM. |
| V116 | `non_ascii_in_form` | SOFT | file | count non-ASCII characters in ALL FORM tiers. |
| V120 | `null_in_S_standard` | SOFT | file | null symbol '∅' in S-level standard FORM is a warning. |
| V121 | `parens_slashes_in_W_or_M_FORM` | HARD | file | parens or '/' in W- or M-level FORM is forbidden. |
| V122 | `parens_slashes_anywhere` | SOFT | file | parens or '/' anywhere in FORM or TRANSL, except parens holding only gloss codes in a word or morpheme gloss that has other text. |
| V123 | `null_in_WM_std_requires_sister_original_null` | HARD | file | if a W- or M-level standard FORM contains the null symbol, the W's or M's direct-child kindOf='original' FORM must also contain it. |
| V124 | `null_in_M_requires_parent_W_and_S_original` | HARD | file | if an M FORM contains '∅', the parent W must also have a FORM containing '∅', AND the S-level original-tier FORM must also contain '∅'. |
| V125 | `null_in_W_requires_child_M_and_S_original` | HARD | file | if a W FORM contains '∅', AT LEAST ONE child M FORM must also contain '∅', AND the S-level original-tier FORM must contain '∅'. |
| V126 | `equal_sign_in_S_standard` | SOFT | file | '=' in S-level standard FORM, likely a leftover clitic boundary marker that should have been resolved. |
| V127 | `smart_quotes_in_FORM_hard` | HARD | file | smart-quote characters in any FORM (either tier). |
| V128 | `control_chars_in_FORM_TRANSL` | HARD | file | C0 control chars (<0x20 except \t \n \r) in FORM or TRANSL elements. |
| V129 | `asterisk_in_standard_FORM` | HARD | file | '*' in any FORM, either tier (original or standard). |
| V130 | `leading_trailing_whitespace_in_FORM` | HARD | file | FORM text has leading or trailing whitespace. |
| V131 | `zero_width_or_BOM_in_FORM_TRANSL` | HARD | file | zero-width or BOM in FORM or TRANSL. |
| V132 | `html_entities_in_FORM_TRANSL` | SOFT | file | HTML entity-like substrings in FORM or TRANSL. |
| V133 | `dash_in_S_standard_FORM` | SOFT | file | '-' in S-level standard FORM, likely a leftover segmentation/hyphenation marker that should have been removed. |
| V134 | `angle_brackets_in_S_FORM` | SOFT | file | '<' or '>' in S-level FORM at either tier. |
| V135 | `trailing_punct_mismatch` | SOFT | file | trailing-punct mismatch in S-level FORM pair. |
| V136 | `mixed_script_confusables` | SOFT | file | mixed Latin/Cyrillic/Greek scripts in FORM text. |
| V137 | `trailing_decimal_footnote_in_S_FORM_TRANSL` | SOFT | file | footnote-like substrings (`.<digits>` not preceded by a digit, or `<letter><digits>`) anywhere in any FORM (S/W/M, either kindOf) or any TRANSL element. |
| V138 | `superscript_digit_footnote` | SOFT | file | superscript digit (¹²³…) in FORM or TRANSL. |
| V139 | `bracketed_digit_footnote` | SOFT | file | bracketed-digit footnote in FORM or TRANSL. |
| V140 | `null_in_S_original_requires_child_W_and_M` | HARD | file | if an S-level FORM[@kindOf='original'] contains '∅', then S must have at least one child W with '∅' in some FORM, AND that same W must have at least one child M with '∅' in some FORM. |
| V141 | `W_reconstructs_S` | SOFT | file | the W FORMs of an S should spell the S FORM. |
| V142 | `unmarked_grammaticality` | SOFT | file | UNgrammaticality/marginality visible only informally. |
| V143 | `transl_language_script_mismatch` | SOFT | file | TRANSL script contradicts its declared language. |
| V146 | `phon_variant_group_malformed` | SOFT | file | malformed [x|y] variant group in a PHON. |
| V147 | `phon_legacy_tilde_variant` | SOFT | file | legacy x~y variant notation in a PHON. |
| V158 | `fused_terminal_punctuation` | SOFT | file | '!' or '?' glued to the following word, or a space before '!'/'?', in S-standard FORM. |
| V159 | `null_glyph_glued_to_word` | SOFT | file | a null-morpheme glyph (∅ anywhere, or ø/Ø at a word edge) touching a letter in the S-standard FORM. |
| V178 | `W_occurs_in_S` | SOFT | file | each W FORM, read straight through, should occur in the S FORM. |

## `validate_glosses.py` — word/morpheme glossing

| Rule | Mnemonic | Severity | Scope | Checks |
| --- | --- | --- | --- | --- |
| V060 | `W_count_matches_word_count` | SOFT | file | count of <W> children of S should match the number of whitespace-delimited words in the S's FORM[@kindOf="original"]. |
| V061 | `M_count_matches_form_segmentation` | SOFT | file | count of <M> children of W should match the number of morphemes implied by the W's FORM segmentation markers (``-``, ``=``, ``~``, ``<...>``). |
| V062 | `infix_M_needs_angle_gloss` | SOFT | file | an M whose FORM has infix shape ('-X-') should have a parent W with a TRANSL containing an angle-bracket gloss (e.g., '<AV>'). |
| V063 | `W_FORM_retains_segmentation` | — | file | when an S-level FORM[@kindOf='original'] carries more than 3 segmentation markers (``-``, ``=``, ``<``, ``>``), the W children's FORMs (both ``original`` and ``standard`` tiers) must collectively retain at least N/2 such markers each. |
| V064 | `every_M_has_TRANSL` | SOFT | file | every M element should have at least one TRANSL child. |
| V065 | `every_W_has_TRANSL` | SOFT | file | every W element should have at least one TRANSL child. |
| V066 | `clitic_in_W_requires_clitic_in_M` | HARD | file | if a W's preferred FORM contains '=' (clitic boundary) and the W has at least one child M, at least one of those child M FORMs (any kindOf, any tier) must also contain '='. |
| V067 | `no_angle_brackets_in_M_FORM` | HARD | file | no '<' or '>' in any M FORM, either tier. |
| V068 | `M_reconstructs_W` | SOFT | file | the M FORMs of a W should spell the W FORM. |
| V069 | `null_morpheme_in_W_requires_null_M` | HARD | file | if a W's preferred FORM contains a standalone null-morpheme marker '∅' (bordered by string edges, whitespace, or segmentation '-') and the W has at least one child M, then at least one child M FORM (any kindOf) must be exactly '∅'. |
| V070 | `gloss_code_as_FORM` | WARN | file | a W- or M-level FORM that is a bare gloss code. |
| V153 | `gloss_pieces_match_morphemes` | SOFT | file | a word's gloss should claim as many morphemes as its form does. |
| V154 | `gloss_script_matches_language` | SOFT | file | a gloss whose script its neighbours agree is wrong. |
| V155 | `gloss_language_set_incomplete` | SOFT | file | a glossed word should carry every gloss language the file uses. |
| V164 | `W_form_only_punctuation` | SOFT | file | a W FORM made only of punctuation or symbols is not a word. |
| V177 | `W_gloss_rebuilds_from_M_glosses` | SOFT | file | the M glosses of a W should rebuild the W gloss. |

## `audit_gloss_scrape.py` — scrape-vs-source audit

| Rule | Mnemonic | Severity | Scope | Checks |
| --- | --- | --- | --- | --- |
| G001 | `marker_skeleton_parity` | HARD | file | the notation of a W FORM must match that of its W TRANSL (also run by validate_glosses.py). |
| G002 | `M_count_matches_gloss_units` | SOFT | file | the number of M children should match the number of gloss units in the W TRANSL. |
| G003 | `internal_dash_in_M_FORM` | SOFT | file | an M FORM with an internal '-' has un-split segmentation. |
| G004 | `infix_root_reconstructed` | HARD | file | a W FORM containing '<X>' must have an M spelling its root. |
| G005 | `gloss_label_inventory` | WARN | file | rare gloss labels one edit away from a frequent one. |
| G006 | `non_canonical_null_symbol` | HARD | file | null morphemes must be written '∅' (U+2205). |
| G007 | `marker_type_mismatch` | SOFT | file | FORM and TRANSL agree on segmentation but not marker type. |
| G010 | `mixed_marker_retention` | WARN | file | S-original tiers inconsistently retain segmentation markers. |
| G011 | `unsplit_slash_alternate` | SOFT | file | '/' in an S-original whose W tier also carries '/'. |
| G012 | `trailing_paren_note_in_TRANSL` | SOFT | file | a trailing '(...)' in a TRANSL belongs in the notes attribute. |
| G014 | `rare_gloss_is_substring_of_dominant` | WARN | file | a word's rare gloss is a substring of its dominant gloss. |
| G015 | `function_word_aberrant_gloss_rate` | WARN | file | sentences where function words carry glosses they almost never take. |
| G016 | `unbalanced_brackets_in_gloss` | SOFT | file | a W or M gloss with an unclosed or unopened bracket (ASCII or CJK). |
| G017 | `out_of_language_run` | SOFT | file | a run of an S original FORM holding three or more English, German or French function words with no word of the declared language in between — a scrape that caught the paper's prose, a citation left in the text, an untranslated passage. |
| G018 | `latin_gloss_on_chinese_tier` | SOFT | file | W/M glosses declared Chinese (xml:lang="zho") that are Latin letters only — an English word or a Leipzig code in the Chinese column. |
| G019 | `han_or_kana_in_form` | SOFT | file | S original FORMs that carry kana (Japanese) or three or more Han characters (Chinese or Japanese), one finding per file and script. |

## `validate_swadesh.py` — swadesh_id registry and shared items

| Rule | Mnemonic | Severity | Scope | Checks |
| --- | --- | --- | --- | --- |
| V175 | `swadesh_registry_valid` | HARD | corpus | the registry lists each swadesh_id once, as `<set>:<key>`, with its set in swadesh_sets.tsv (POL-069). |
| V176 | `swadesh_translations_agree` | SOFT | corpus | in at least one language, an item's translation overlaps at least 80% with that language's most common translation among the items sharing its swadesh_id (POL-069). |

118 rules.
