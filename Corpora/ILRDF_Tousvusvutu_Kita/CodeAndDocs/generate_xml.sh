#!/usr/bin/env bash
# generate_xml.sh — THE entry point: committed source -> published XML/ (POL-047).
#
# Reads only this corpus's CodeAndDocs/ and the shared FormosanBank tools
# (POL-048). The FormosanBank checkout is the current one; its commit is only
# recorded in provenance.json, never checked (POL-052). Builds in a staging
# directory and installs the result, so a rerun on a clean checkout leaves
# `git status` empty. Runs no validator.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"          # CodeAndDocs/
CORPUS="$(cd "$HERE/.." && pwd)"                               # the corpus root
# FormosanBank: three levels up when installed under Corpora/<Name>/, otherwise
# a sibling of the dev repo. Override with FORMOSANBANK_ROOT.
FB="${FORMOSANBANK_ROOT:-}"
if [ -z "$FB" ]; then
  if [ -d "$CORPUS/../../QC" ]; then FB="$(cd "$CORPUS/../.." && pwd)"
  elif [ -d "$CORPUS/../FormosanBank/QC" ]; then FB="$(cd "$CORPUS/../FormosanBank" && pwd)"
  else echo "generate_xml.sh: cannot find a FormosanBank checkout; set FORMOSANBANK_ROOT" >&2; exit 2; fi
fi
PY="${PYTHON:-$FB/.venv/bin/python3}"
STAGE="$(mktemp -d)"; trap 'rm -rf "$STAGE"' EXIT
export PYTHONDONTWRITEBYTECODE=1

# 1. Initial parsing (corpus-local): the committed extraction in Source/ and the
#    record-level tables in Metadata/ -> original tier, Chinese and English
#    translations, dictionary files. Runs on a copy of CodeAndDocs/ because the
#    scripts write next to it (data/processed/, XML/, Metadata/xml_index.csv).
cp -R "$HERE" "$STAGE/CodeAndDocs"
rm -rf "$STAGE/CodeAndDocs/tests" "$STAGE/CodeAndDocs/scripts/__pycache__"
( cd "$STAGE" && "$PY" CodeAndDocs/scripts/prepare_build.py && "$PY" CodeAndDocs/scripts/build_formosanbank_xml.py )
X="$STAGE/XML"

# 2. Recorded hand edits (POL-030). No-op: this corpus has no manual_edits.xml.
"$PY" "$FB/QC/cleaning/apply_manual_edits.py" --corpora_path "$X" --manual_file "$HERE/manual_edits.xml"

# 3. The shared cleaner (dashes, quotes, null glyphs, entities: POL-010/011/012).
mkdir -p "$STAGE/reports"
"$PY" "$FB/QC/cleaning/clean_xml.py" --corpora_path "$X" --warnings_dir "$STAGE/reports"

# 4. The standard tier. Maintainer, 2026-12-15 (pre-port page): every language
#    folder is copied as printed ("Copy as printed" for Amis Xiuguluan, Coastal,
#    Southern and Malan, Sakizaya and "all other languages"); Tsou goes through the
#    shared Tsou_113_113.tsv, which changes nothing in this corpus (ruling of
#    2026-12-14 for Ortho113-source Tsou builds).
for language_dir in "$X"/*/; do
  [ "$(basename "$language_dir")" = Tsou ] && continue
  "$PY" "$FB/QC/utilities/standardize.py" --corpora_path "$language_dir" --copy
done
"$PY" "$FB/QC/utilities/standardize.py" --corpora_path "$X/Tsou" \
    --tsv_path "$FB/Orthographies/ConversionTables/Tsou_113_113.tsv"
#    4-ortho94. The two Tousvusvutu Nanwang Puyuma files are written in the 1994
#    spelling (lr, not ll): their standard tier goes through Puyuma_94_113.tsv.
#    Maintainer, 2026-12-15: "Convert only the 2 Tousvusvutu files".
ORTHO94_FILES="Puyuma/ILRDF_Tousvusvutu_01_011_puyuma_nanwang Puyuma/ILRDF_Tousvusvutu_04_016_puyuma_nanwang"
for f in $ORTHO94_FILES; do
  "$PY" "$FB/QC/utilities/standardize.py" --corpora_path "$X/$f.xml" \
      --tsv_path "$FB/Orthographies/ConversionTables/Puyuma_94_113.tsv"
done
for warnings in "$X"/*/standardize_warnings.csv; do
  [ -f "$warnings" ] && mv "$warnings" "$STAGE/reports/$(basename "$(dirname "$warnings")")_standardize_warnings.csv"
done

# 5. Phonology for both tiers. The two 1994-spelling files get their original-tier
#    IPA from Ortho94 (stated on the same card); everything else from Ortho113.
"$PY" "$FB/QC/utilities/add_phonology.py" --corpora_path "$X" --orthography Ortho113
for f in $ORTHO94_FILES; do
  "$PY" "$FB/QC/utilities/add_phonology.py" --corpora_path "$X/$f.xml" --orthography Ortho94
done

# 6. (corpus-local) No standard tier for the seven Wanshan Rukai song lines quoted
#    from the 1999 song book, whose spelling system is unknown: the standard FORM
#    and standard PHON made above are removed again (Metadata/unstandardized_units.csv).
#    Maintainer, 2026-12-15: "for those songs with unknown orthography: you can just
#    not standardize those lines. Easiest would be to run the standardizer than
#    blank out the standard tier for those songs."
"$PY" "$HERE/scripts/blank_standard_units.py" --xml-dir "$X" --table "$HERE/Metadata/unstandardized_units.csv"

# Install: XML/ is replaced wholesale, so nothing stale survives a rebuild; the
# build's sentence index and language mapping are kept beside the tables.
rm -rf "$CORPUS/XML"; cp -R "$X" "$CORPUS/XML"
cp "$STAGE/CodeAndDocs/Metadata/xml_index.csv" "$STAGE/CodeAndDocs/Metadata/language_mapping.csv" "$HERE/Metadata/"

# Provenance (POL-052): the FormosanBank commit used. Recorded, never checked.
"$PY" - "$FB" "$HERE/provenance.json" <<'PYEOF'
import json, subprocess, sys
fb, out = sys.argv[1], sys.argv[2]
commit = subprocess.run(["git", "-C", fb, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
json.dump({"_note": "The FormosanBank commit this corpus was built against. Provenance only: the build does not read this file.",
           "formosanbank_commit": commit}, open(out, "w"), indent=2)
open(out, "a").write("\n")
PYEOF
echo "generate_xml.sh: built $(find "$CORPUS/XML" -name '*.xml' | wc -l) XML file(s) with FormosanBank $(git -C "$FB" rev-parse --short HEAD)"
