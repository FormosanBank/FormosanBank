#!/usr/bin/env bash
set -euo pipefail
CODEDOCS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CORPUS="$(dirname "$CODEDOCS")"
XML="$CORPUS/XML"

if [[ -n "${FORMOSANBANK_ROOT:-${1:-}}" ]]; then
    BANK="$(cd "${FORMOSANBANK_ROOT:-$1}" && pwd)"
elif [[ -d "$CORPUS/../../QC" ]]; then
    BANK="$(cd "$CORPUS/../.." && pwd)"
else
    BANK="$(cd "$CORPUS/../FormosanBank" && pwd)"
fi
PY="${PYTHON:-python3}"
REPORTS="${QC_OUTPUT_DIR:-$(mktemp -d "${TMPDIR:-/tmp}/virginia-fey-build-reports.XXXXXX")}"  # cleaner warnings stay outside XML/ (POL-033)
test -f "$BANK/QC/cleaning/clean_xml.py"
test -f "$CODEDOCS/pre_correction_snapshot/Amis/Amis.xml"

rm -rf "$XML"
mkdir -p "$XML"
cp -R "$CODEDOCS/pre_correction_snapshot/." "$XML/"
"$PY" "$CODEDOCS/fix_duplicate_ids.py" --path "$XML"
"$PY" "$CODEDOCS/reconcile_source.py" --path "$XML/Amis/Amis.xml"
# Headword entries from the committed source sheet (defaults = the maintainer's rulings; see generate_headwords.py)
"$PY" "$CODEDOCS/generate_headwords.py" --sheet "$CODEDOCS/source/virginia_fey_source.csv" --out "$XML/Amis/Amis_headwords.xml"
# Dictionary format: dictionary="yes" on the headword file, and the record decisions in dictionary_format.tsv
"$PY" "$CODEDOCS/dictionary_format.py" --headwords "$XML/Amis/Amis_headwords.xml" --sentences "$XML/Amis/Amis.xml"
"$PY" "$BANK/QC/cleaning/clean_xml.py" --corpora_path "$XML" --warnings_dir "$REPORTS"
"$PY" "$BANK/QC/utilities/standardize.py" --corpora_path "$XML" \
    --tsv_path "$BANK/Orthographies/ConversionTables/Amis_Church_113.tsv" --target_column Xiuguluan
"$PY" "$BANK/QC/utilities/add_phonology.py" --corpora_path "$XML" --orthography Ortho113
"$PY" "$BANK/QC/cleaning/remove_duplicate_sentences.py" by_path --path "$XML" --apply

"$PY" - "$BANK" "$CODEDOCS/provenance.json" <<'PROVENANCE_PY'
import json
import subprocess
import sys
from pathlib import Path

root, destination = Path(sys.argv[1]), Path(sys.argv[2])
if (root / ".git").exists():
    commit = subprocess.check_output(
        ["git", "-C", str(root), "rev-parse", "HEAD"], text=True
    ).strip()
    destination.write_text(json.dumps({"formosanbank_commit": commit}, indent=2) + "\n")
else:
    print("No Git metadata: retain provenance and verify the export's tools revision separately.")
    if not destination.is_file():
        raise SystemExit("The export must retain CodeAndDocs/provenance.json.")
PROVENANCE_PY
printf 'Cleaner warnings: %s\n' "$REPORTS"
