#!/usr/bin/env bash
# THE entry point (POL-047): source records -> published XML/.
#
#   1a. build_xml.py --texts-only         corpus-local; the five interlinear
#                                         texts. FIRST: it replaces its output
#                                         directory atomically.
#   1b. build_entry_xml.py                corpus-local; the headword entries
#                                         (dictionary="yes" files with each
#                                         entry's original_root and Blust's
#                                         focus code as voice; the entries of
#                                         more than one word in their own
#                                         file) and the example sentences, from
#                                         the schema parse. Additive, so it
#                                         goes second.
#   2. QC/cleaning/apply_manual_edits.py  CodeAndDocs/manual_edits.xml (hand edits)
#   3. QC/cleaning/clean_xml.py
#   4. QC/utilities/standardize.py        --tsv_path Thao_Blust2003_113.tsv
#                                         (also derives S/@standard_root from
#                                         S/@original_root, POL-065)
#   5. QC/utilities/add_phonology.py      --orthography Blust2003
#   6a. prefer_the_etymology.py           corpus-local; among identical
#                                         entries keep the one carrying the
#                                         etymology, so 6b cannot lose it
#   6b. QC/cleaning/remove_duplicate_sentences.py --scope corpus --apply
#                                         POL-022: a reference resource dedups
#   6c. apply_same_form_rulings.py        corpus-local; the maintainer's
#                                         verdicts on the groups 6b cannot
#                                         touch - same FORM, different gloss
#   6d. assign_root_ids.py                corpus-local; S/@root_id = the id of
#                                         the root's own record (POL-065); the
#                                         records made for roots with no entry
#                                         of their own, held aside during
#                                         6a-6c, join the entries file
#   7. QC/glossing/apply_gloss_standard.py  standard gloss tier, examples only
#   7b. QC/glossing/apply_gloss_standard.py --voice-attribute-only
#                                         entries file: standard FORM voice
#                                         (AV/PV/LV) from the original's
#                                         (POL-066)
#   8. correct_text_glosses.py           corpus-local; standard-tier glosses
#                                         for izahay "was-seen" (x2) and
#                                         riqazan "(when)" in text 2
#   9. add_text_possessive_glosses.py    corpus-local; standard glosses for
#                                         the texts' possessive words, from
#                                         text_possessive_glosses.tsv
#
# Build only: no validator runs here. See CodeAndDocs/validate.sh.
#
set -euo pipefail
exec python3 "$(dirname "$0")/regenerate.py" "$@"
