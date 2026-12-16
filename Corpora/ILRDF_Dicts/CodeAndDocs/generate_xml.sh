#!/usr/bin/env bash
# REPRODUCTION ENTRY POINT (POL-047). Build only: validators and the id audit
# live in validate.sh.
#
#   CodeAndDocs/generate_xml.sh
#
# Rebuilds Corpora/ILRDF_Dicts/XML/ from committed inputs only (POL-048):
#   source_data/snapshots/          the 2026 ILRDF API snapshots
#   source_data/main_2024/          POL-035 snapshot of the 2024 XML main published
#   source_data/main_id_ledger.csv  frozen main-id matches (match_main_ids.py)
#   source_data/*.json              reviewed repair, exclusion and ruling tables
#   source_data/audio_fingerprints.tsv  frozen SHA-256 + real type of every recording
# No network access. The shared QC tools come from the FormosanBank checkout
# that contains this corpus. PYTHON selects the interpreter.
#
# Every derived tier is produced by the shared QC tools and by nothing else:
# the standard FORM comes from standardize.py, its voice from
# apply_gloss_standard.py, PHON from add_phonology.py.
set -euo pipefail

CODEDOCS="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
CORPUS="$(dirname "$CODEDOCS")"
XML_PATH="$CORPUS/XML"
FORMOSANBANK="$(cd -- "$CORPUS/../.." && pwd)"
PYTHON="${PYTHON:-python3}"
export PYTHONDONTWRITEBYTECODE=1

# POL-052: provenance is recorded, never a gate.
HEAD_COMMIT="$(git -C "$FORMOSANBANK" rev-parse HEAD 2>/dev/null || echo unknown)"
RECORDED="$(sed -n 's/.*"formosanbank_commit"[[:space:]]*:[[:space:]]*"\([0-9a-f]\{40\}\)".*/\1/p' "$CODEDOCS/provenance.json" 2>/dev/null || true)"
if [[ -n "$RECORDED" && "$RECORDED" != "$HEAD_COMMIT" ]]; then
    echo "note: FormosanBank at $HEAD_COMMIT; XML/ was last built at $RECORDED" >&2
fi

reference_dir="$(mktemp -d)"
trap 'rm -rf -- "$reference_dir"' EXIT
cd "$CODEDOCS"

step() { printf '\n== %s ==\n' "$*"; }

# The <Language>_untranscribed.xml files are this build's own output (step 13), which
# refuses to overwrite one; remove the previous build's before starting.
find "$XML_PATH" -name '*_untranscribed.xml' -delete

step "1/13  source tiers: sentences (2026 snapshots + main's ids, 2024 withdrawn sentences, audio)"
"$PYTHON" "$CODEDOCS/generate_xml.py" generate

step "2/13  source tiers: headword dictionaries"
"$PYTHON" "$CODEDOCS/generate_dictionary.py"

# Repairs come before the split: the split rewrites the very text a repair
# matches on (one Thao record is both repaired and split).
step "3/13  render manual_edits.xml from the reviewed repair table"
"$PYTHON" "$CODEDOCS/build_manual_edits.py" --xml-dir "$XML_PATH"

step "4/13  re-apply recorded manual edits (original tier, POL-030)"
"$PYTHON" "$FORMOSANBANK/QC/cleaning/apply_manual_edits.py" --corpora_path "$XML_PATH"

step "5/13  source-side alternatives: maintainer rulings, then automatic resolution"
"$PYTHON" "$CODEDOCS/split_alternatives.py" --apply \
    --xml-dir "$XML_PATH" --report "$CODEDOCS/docs/split_report.csv"

# After the split: a record whose source prints alternatives has already had
# its recordings moved to TEXT level, so only sentences that keep theirs split.
step "6/13  one S per distinct recording (-opt, -opt3; maintainer ruling 2026-10-17)"
"$PYTHON" "$CODEDOCS/one_recording_per_s.py" \
    --xml-dir "$XML_PATH" --report "$CODEDOCS/docs/recording_split_ids.csv"

step "7/13  clean_xml"
"$PYTHON" "$FORMOSANBANK/QC/cleaning/clean_xml.py" \
    --corpora_path "$XML_PATH" --reference_dir "$reference_dir"

# After clean_xml: it turns full-width ？！． into ASCII, which is what
# exposes some of these spaces.
step "8/13  original tier: no space next to punctuation at the start/end of a FORM (maintainer ruling 2026-10-18)"
"$PYTHON" "$CODEDOCS/tidy_edge_spaces.py" \
    --xml-dir "$XML_PATH" --report "$CODEDOCS/docs/edge_space_report.csv"

# After the cleaning steps: the review tables name each record by the text
# those steps leave on the original tier.
step "9/13  dictionary format: roots, voice, merges, affixes (POL-065, POL-066)"
"$PYTHON" "$CODEDOCS/dictionary_format.py" \
    --xml-dir "$XML_PATH" --report "$CODEDOCS/docs/dictionary_format_report.csv"

# Accents removed for every language. Puyuma and Tsou also go through a shared
# conversion table: Puyuma (Nanwang) is written in Ortho94, whose lr Ortho113
# writes ll (maintainer ruling, 2026-12-13: "Bank-wide: add the Nanwang row to
# Puyuma_94_113.tsv ... and rebuild ILRDF_Dicts, Presidential_Apologies and
# ePark"); Tsou is Ortho113 but types x for ʉ (maintainer ruling, 2026-12-14: "Add
# Tsou_113_113.tsv (x → ʉ) as a shared table ...; the Tsou builds whose source
# is Ortho113 (ePark, ILRDF_Dicts, Presidential_Apologies,
# ILRDF_LittlePrinceTalkingLeaf) pass it"). Table mode removes accents too.
step "10/13  standardize (Ortho113; accents removed; Puyuma and Tsou through their conversion tables)"
for language_dir in "$XML_PATH"/*/; do
    case "$(basename "$language_dir")" in Puyuma|Tsou) continue ;; esac
    "$PYTHON" "$FORMOSANBANK/QC/utilities/standardize.py" \
        --corpora_path "$language_dir" --remove_accents \
        --ortho-path "$FORMOSANBANK/Orthographies/Ortho113"
done
"$PYTHON" "$FORMOSANBANK/QC/utilities/standardize.py" \
    --corpora_path "$XML_PATH/Puyuma" \
    --tsv_path "$FORMOSANBANK/Orthographies/ConversionTables/Puyuma_94_113.tsv" \
    --ortho-path "$FORMOSANBANK/Orthographies/Ortho113"
"$PYTHON" "$FORMOSANBANK/QC/utilities/standardize.py" \
    --corpora_path "$XML_PATH/Tsou" \
    --tsv_path "$FORMOSANBANK/Orthographies/ConversionTables/Tsou_113_113.tsv" \
    --ortho-path "$FORMOSANBANK/Orthographies/Ortho113"

# The standard FORM's voice comes from the original's through the shared
# conversion table (AV, PV, LV, OV); a label the table does not convert is
# left to the shared tool. Headword files only.
step "11/13  standard-tier voice on headword entries (POL-066)"
for dictionary in "$XML_PATH"/*/*_dictionary.xml; do
    "$PYTHON" "$FORMOSANBANK/QC/glossing/apply_gloss_standard.py" \
        --path "$dictionary" \
        --table "$FORMOSANBANK/Glossing/ConversionTables/ILRDF_Dicts.tsv" \
        --rules "$CODEDOCS/dictionary_format/voice.rules.tsv" \
        --voice-attribute-only --write
done

step "12/13  phonology: original and standard tiers, Ortho113"
"$PYTHON" "$FORMOSANBANK/QC/utilities/add_phonology.py" \
    --corpora_path "$XML_PATH" --orthography Ortho113

# Last: recordings the steps above took off a sentence sit directly under TEXT; an
# AUDIO there reads as a recording of the whole file, so they get a file of their own
# (maintainer, 2026-12-14: "they should be in different files").
step "13/13  recordings that belong to no sentence -> <name>_untranscribed.xml (untranscribed_companions.py)"
"$PYTHON" "$CODEDOCS/untranscribed_companions.py" --xml-dir "$XML_PATH"

# POL-033: warning CSVs are review output, not corpus data. standardize.py
# writes one per directory it was pointed at (one per language here).
while IFS= read -r -d '' f; do
    echo "  ${f#"$XML_PATH"/}: $(( $(wc -l < "$f") - 1 )) rows"
    rm -f -- "$f"
done < <(find "$XML_PATH" \( -name cleaner_warnings.csv -o -name standardize_warnings.csv \) -print0 | sort -z)
rm -f -- "$XML_PATH/html_entities.log"

cat > "$CODEDOCS/provenance.json" <<JSON
{
  "_note": "The FormosanBank commit this corpus was built against (POL-052). Written by generate_xml.sh; provenance only, nothing gates on it.",
  "formosanbank_commit": "$HEAD_COMMIT"
}
JSON

echo
echo "Rebuilt $XML_PATH"
echo "  shared tooling: $HEAD_COMMIT"
echo "  digest:         $(find "$XML_PATH" -name '*.xml' | sort | xargs sha256sum | sha256sum | cut -d' ' -f1)"
