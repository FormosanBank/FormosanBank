#!/usr/bin/env bash
# generate_xml.sh — THE entry point: CodeAndDocs/source/namoh_entries.jsonl -> XML/ (POL-047).
#
# Reads only this corpus's CodeAndDocs/ and the shared FormosanBank tools (POL-048): never Private/.
# Uses the CURRENT FormosanBank checkout and only records its commit in provenance.json (POL-052;
# never pinned). Builds into a staging directory and installs the result.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"          # CodeAndDocs/
CORPUS="$(cd "$HERE/.." && pwd)"
FB="${FORMOSANBANK_ROOT:-}"
if [ -z "$FB" ]; then
  if [ -d "$CORPUS/../../QC" ]; then FB="$(cd "$CORPUS/../.." && pwd)"
  elif [ -d "$CORPUS/../FormosanBank/QC" ]; then FB="$(cd "$CORPUS/../FormosanBank" && pwd)"
  else echo "generate_xml.sh: cannot find a FormosanBank checkout; set FORMOSANBANK_ROOT" >&2; exit 2; fi
fi
PY="${PYTHON:-$FB/.venv/bin/python3}"
STAGE="$(mktemp -d)"; trap 'rm -rf "$STAGE"' EXIT

# 1. The entries, one file pair per FormosanBank dialect (POL-067; tables/labels.tsv decides which).
"$PY" "$HERE/generate_xml.py" --out "$STAGE/XML" --rejected "$HERE/rejected.tsv" --rejected-examples "$HERE/rejected_examples.tsv" --report "$HERE/build_report.tsv"

# 2. Recorded hand edits (POL-030), when there are any.
if [ -f "$HERE/manual_edits.xml" ]; then
  "$PY" "$FB/QC/cleaning/apply_manual_edits.py" --corpora_path "$STAGE/XML" --manual_file "$HERE/manual_edits.xml"
fi

# 3. The shared cleaner (dashes, quotes, null glyphs, entities — POL-010/011/012).
"$PY" "$FB/QC/cleaning/clean_xml.py" --corpora_path "$STAGE/XML" --warnings_dir "$STAGE/reports"

# 4. The standard tier: the 1994 official orthography -> Ortho113 (the orthography detector's best
#    match on every file; maintainer, 2026-12-15 page round 3, o-table: "A. Amis_94_113"). Files whose dialect is "unknown" have no column of their
#    own; they are standardized apart with the Malan column, which in this table gives the same
#    result as every column except Southern.
mkdir -p "$STAGE/unknown/Amis"
for f in "$STAGE"/XML/Amis/*.xml; do
  if grep -q 'dialect="unknown"' "$f"; then mv "$f" "$STAGE/unknown/Amis/"; fi
done
"$PY" "$FB/QC/utilities/standardize.py" --tsv_path "$FB/Orthographies/ConversionTables/Amis_94_113.tsv" --corpora_path "$STAGE/XML/Amis"
"$PY" "$FB/QC/utilities/standardize.py" --tsv_path "$FB/Orthographies/ConversionTables/Amis_94_113.tsv" --target_column Malan --corpora_path "$STAGE/unknown/Amis"
mv "$STAGE"/unknown/Amis/*.xml "$STAGE/XML/Amis/"

# 5. Phonology for both tiers.
"$PY" "$FB/QC/utilities/add_phonology.py" --orthography Ortho94 --corpora_path "$STAGE/XML"

rm -rf "$CORPUS/XML"; cp -r "$STAGE/XML" "$CORPUS/XML"

"$PY" - "$FB" "$HERE/provenance.json" <<'PYEOF'
import json, subprocess, sys, datetime
fb, out = sys.argv[1], sys.argv[2]
commit = subprocess.run(["git", "-C", fb, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
json.dump({"_note": "The FormosanBank commit this corpus was built against. Provenance only — the build does not read this file.",
           "formosanbank_commit": commit, "built": datetime.date.today().isoformat()}, open(out, "w"), indent=2)
PYEOF
echo "generate_xml.sh: built $(find "$CORPUS/XML" -name '*.xml' | wc -l) XML file(s) with FormosanBank $(git -C "$FB" rev-parse --short HEAD)"
