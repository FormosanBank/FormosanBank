#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
FB="${FORMOSANBANK_ROOT:-$(cd "$HERE/../../.." && pwd)}"
PY="${PYTHON:-python3}"
REPORTS="${QC_OUTPUT_DIR:-$(mktemp -d "${TMPDIR:-/tmp}/presidential-build-reports.XXXXXX")}"
STAGE="$(mktemp -d "$HERE/.build.XXXXXX")"
trap 'rm -rf "$STAGE"' EXIT

test -f "$FB/QC/cleaning/clean_xml.py"
"$PY" "$HERE/main.py" --output-dir "$STAGE/XML"
"$PY" "$FB/QC/cleaning/apply_manual_edits.py" --corpora_path "$STAGE/XML" \
    --manual_file "$HERE/manual_edits.xml"
"$PY" "$FB/QC/cleaning/clean_xml.py" --corpora_path "$STAGE/XML" --warnings_dir "$REPORTS"
# The standard tier is a copy of the original, except Puyuma and Tsou, which go
# through a shared conversion table (accents removed too): Puyuma (Nanwang)
# writes Ortho94 lr, which Ortho113 writes ll (maintainer ruling, 2026-12-13:
# "Bank-wide: add the Nanwang row to Puyuma_94_113.tsv ... and rebuild
# ILRDF_Dicts, Presidential_Apologies and ePark"); Tsou is Ortho113 but types x
# for ʉ (maintainer ruling, 2026-12-14: "Add Tsou_113_113.tsv (x → ʉ) as a
# shared table ...; the Tsou builds whose source is Ortho113 (ePark,
# ILRDF_Dicts, Presidential_Apologies, ILRDF_LittlePrinceTalkingLeaf) pass it").
for language_dir in "$STAGE/XML"/*/; do
    case "$(basename "$language_dir")" in Puyuma|Tsou) continue ;; esac
    "$PY" "$FB/QC/utilities/standardize.py" --corpora_path "$language_dir" --copy
done
"$PY" "$FB/QC/utilities/standardize.py" --corpora_path "$STAGE/XML/Puyuma" \
    --tsv_path "$FB/Orthographies/ConversionTables/Puyuma_94_113.tsv"
"$PY" "$FB/QC/utilities/standardize.py" --corpora_path "$STAGE/XML/Tsou" \
    --tsv_path "$FB/Orthographies/ConversionTables/Tsou_113_113.tsv"
# Warning CSVs are review output, not corpus data (POL-033): one per language.
for warnings in "$STAGE/XML"/*/standardize_warnings.csv; do
    [ -f "$warnings" ] || continue
    mv "$warnings" "$REPORTS/standardize_warnings_$(basename "$(dirname "$warnings")").csv"
done
"$PY" "$HERE/scripts/apply_standard_corrections.py" --xml-dir "$STAGE/XML"
"$PY" "$FB/QC/utilities/add_phonology.py" --corpora_path "$STAGE/XML" --orthography Ortho113
"$PY" "$HERE/scripts/remove_standard_cjk_annotations.py" \
    --formosanbank-root "$FB" --xml-dir "$STAGE/XML"

mkdir -p "$ROOT/XML"
rsync -a --delete "$STAGE/XML/" "$ROOT/XML/"

# swadesh_id (POL-069): the source's own cross-language equivalents; see the script.
"$PY" "$HERE/add_swadesh_ids.py"
"$PY" - "$FB" "$HERE/provenance.json" <<'PY'
import json
import subprocess
import sys
from pathlib import Path

root, destination = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
if (root / ".git").exists():
    commit = subprocess.check_output(
        ["git", "-C", str(root), "rev-parse", "HEAD"], text=True
    ).strip()
    destination.write_text(json.dumps({"formosanbank_commit": commit}, indent=2) + "\n")
elif not destination.is_file():
    raise SystemExit("The export must retain CodeAndDocs/provenance.json.")
PY
printf 'Build warnings: %s\n' "$REPORTS"
