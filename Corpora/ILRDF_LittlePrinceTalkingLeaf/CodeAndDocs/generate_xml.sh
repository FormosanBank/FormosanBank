#!/usr/bin/env bash
# generate_xml.sh — THE entry point: source -> published XML/ (POL-047).
#
# Runs from a FormosanBank checkout and from this dev repo alike. It reads only
# this corpus's CodeAndDocs/ and the shared tools (POL-048): no Private/, no
# second clone, no VALIDATOR_ROOT. It builds into a staging directory and
# installs the result, so a rerun on a clean checkout leaves `git status`
# empty (idempotent). It runs no validator — put those in validate.sh.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"          # CodeAndDocs/
CORPUS="$(cd "$HERE/.." && pwd)"                               # the corpus root
# The FormosanBank checkout: three levels up when installed under Corpora/<Name>/,
# otherwise a sibling of the dev repo. Override with FORMOSANBANK_ROOT.
FB="${FORMOSANBANK_ROOT:-}"
if [ -z "$FB" ]; then
  if [ -d "$CORPUS/../../QC" ]; then FB="$(cd "$CORPUS/../.." && pwd)"
  elif [ -d "$CORPUS/../FormosanBank/QC" ]; then FB="$(cd "$CORPUS/../FormosanBank" && pwd)"
  else echo "generate_xml.sh: cannot find a FormosanBank checkout; set FORMOSANBANK_ROOT" >&2; exit 2; fi
fi
PY="${PYTHON:-$FB/.venv/bin/python3}"
STAGE="$(mktemp -d)"; trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$STAGE/XML"

# 1. Initial parsing: the corpus-local step that builds the original tier from
#    the two committed JSON exports in CodeAndDocs/source/ (one per book, 15
#    languages each). It also writes the rejected list with a reason per unit,
#    which the source-accounting test reads.
"$PY" "$HERE/generate_xml.py" --source "$HERE/source" --out "$STAGE/XML" --rejected "$HERE/rejected.tsv" \
    --decisions "$HERE/decisions"

# 2. Recorded hand edits (POL-030). No-op when manual_edits.xml is absent.
"$PY" "$FB/QC/cleaning/apply_manual_edits.py" --corpora_path "$STAGE/XML" --manual_file "$HERE/manual_edits.xml" || true

# 3. The shared cleaner (dashes, quotes, null glyphs, entities — POL-010/011/012).
"$PY" "$FB/QC/cleaning/clean_xml.py" --corpora_path "$STAGE/XML" --warnings_dir "$STAGE/reports"

# 4. The standard tier: --copy for every file but Tsou and the three Ortho94 files
#    (4-ortho94). The rest are Ortho113 (maintainer, 2026-12-12, round-1 card 1: "Ortho113 for all 30").
#    Tsou goes through the shared Tsou_113_113.tsv, which converts x typed for
#    ʉ and removes accents (maintainer ruling, 2026-12-14: "Add Tsou_113_113.tsv
#    (x → ʉ) as a shared table ...; the Tsou builds whose source is Ortho113
#    (ePark, ILRDF_Dicts, Presidential_Apologies, ILRDF_LittlePrinceTalkingLeaf)
#    pass it").
for language_dir in "$STAGE/XML"/*/; do
  [ "$(basename "$language_dir")" = Tsou ] && continue
  "$PY" "$FB/QC/utilities/standardize.py" --corpora_path "$language_dir" --copy
done
"$PY" "$FB/QC/utilities/standardize.py" --corpora_path "$STAGE/XML/Tsou" \
    --tsv_path "$FB/Orthographies/ConversionTables/Tsou_113_113.tsv"
mkdir -p "$STAGE/reports"
for warnings in "$STAGE/XML"/*/standardize_warnings.csv; do
  [ -f "$warnings" ] && mv "$warnings" "$STAGE/reports/"
done
#    4-ortho94. Three files are written in Ortho94, not Ortho113; their standard
#    tier goes through the shared <Language>_94_113.tsv:
#      Puyuma/LittlePrince_Puyuma (Nanwang: lr -> ll). Maintainer, 2026-12-14:
#        "Convert it" (detector: Ortho94 96.1, Ortho113 93.0).
#      Amis/LittlePrince_Amis (Xiuguluan: u -> o). Maintainer, 2026-12-14:
#        "Amis Little Prince: Ortho94".
#      Kavalan/TalkingLeaf_Kavalan (the table is empty: the standard tier is unchanged).
#        Maintainer, 2026-12-14: "Kavalan Talking Leaf: Ortho94".
#    Every other file is Ortho113 (maintainer, 2026-12-14: "For everything else, Ortho113").
ORTHO94_FILES="Puyuma/LittlePrince_Puyuma Amis/LittlePrince_Amis Kavalan/TalkingLeaf_Kavalan"
for f in $ORTHO94_FILES; do
  "$PY" "$FB/QC/utilities/standardize.py" --corpora_path "$STAGE/XML/$f.xml" \
      --tsv_path "$FB/Orthographies/ConversionTables/${f%%/*}_94_113.tsv"
done
#    4a. (corpus-local) the standard FORM gets the original FORM's notes too
#    (the Tsou translator's note; round-1 card 4: "in both tiers").
"$PY" "$HERE/scripts/copy_notes_to_standard.py" --xml-dir "$STAGE/XML"

# 5. Phonology for both tiers, from the registered orthography profiles.
"$PY" "$FB/QC/utilities/add_phonology.py" --corpora_path "$STAGE/XML" \
    --orthography Ortho113
#    5-ortho94. The same three files: their original-tier IPA is made from
#    Ortho94 (the standard tier's IPA still comes from Ortho113).
for f in $ORTHO94_FILES; do
  "$PY" "$FB/QC/utilities/add_phonology.py" --corpora_path "$STAGE/XML/$f.xml" --orthography Ortho94
done

# 5a. (corpus-local, after phonology) Chinese glosses in parentheses, e.g.
#     lien-he-kuo(聯合國), stay in the original tier and leave the standard tier;
#     the IPA is rewritten without them. Copied from
#     Corpora/Presidential_Apologies/CodeAndDocs/scripts/ (maintainer,
#     2026-12-12, round-1 card 2: option A), plus --keep: the groups listed in
#     decisions/standard_keep_parentheses.tsv stay (the number units (億) and
#     (萬) in Talking Leaf Saisiyat S3; round-2 card 18).
"$PY" "$HERE/scripts/remove_standard_cjk_annotations.py" --formosanbank-root "$FB" --xml-dir "$STAGE/XML" \
    --keep "$HERE/decisions/standard_keep_parentheses.tsv"

# Install: the published tree is replaced wholesale, so a removed source unit
# disappears from XML/ too (nothing stale survives a rebuild).
rm -rf "$CORPUS/XML"; cp -r "$STAGE/XML" "$CORPUS/XML"

# swadesh_id (POL-069): the source's own cross-language equivalents; see the script.
"$PY" "$HERE/add_swadesh_ids.py"

# Provenance (POL-052): which FormosanBank commit produced these bytes. Reporting
# only — nothing reads it to decide what to do.
"$PY" - "$FB" "$HERE/provenance.json" <<'PYEOF'
import json, subprocess, sys, datetime
fb, out = sys.argv[1], sys.argv[2]
commit = subprocess.run(["git", "-C", fb, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
json.dump({"_note": "The FormosanBank commit this corpus was built against. Provenance only — the build does not read this file.",
           "formosanbank_commit": commit, "built": datetime.date.today().isoformat()}, open(out, "w"), indent=2)
PYEOF
echo "generate_xml.sh: built $(find "$CORPUS/XML" -name '*.xml' | wc -l) XML file(s) with FormosanBank $(git -C "$FB" rev-parse --short HEAD)"
