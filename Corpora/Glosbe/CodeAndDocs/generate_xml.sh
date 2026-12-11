#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
FB="${FORMOSANBANK_ROOT:-$(cd "$HERE/../../.." && pwd)}"
PY="${PYTHON:-python3}"
XML="$ROOT/XML"
REPORTS="${QC_OUTPUT_DIR:-$(mktemp -d "${TMPDIR:-/tmp}/glosbe-build-reports.XXXXXX")}"  # cleaner warnings stay outside XML/ (POL-033)
CT="$FB/Orthographies/ConversionTables"

test -f "$FB/QC/cleaning/clean_xml.py"
"$PY" "$HERE/process_source.py" --formosanbank-root "$FB"
"$PY" "$FB/QC/cleaning/apply_manual_edits.py" --corpora_path "$XML"
(cd "$ROOT" && "$PY" "$FB/QC/cleaning/clean_xml.py" --corpora_path XML --warnings_dir "$REPORTS")
"$PY" "$HERE/process_source.py" --remove-duplicates "$FB" ${GLOSBE_WRITE_MERGE_LEDGER:+--write-ledger}
"$PY" "$HERE/process_source.py" --apply-rulings "$FB"
"$PY" "$HERE/process_source.py" --apply-aliases "$FB"
"$PY" "$HERE/process_source.py" --apply-typography "$FB"
"$PY" "$HERE/process_source.py" --merge-translations "$FB" ${GLOSBE_WRITE_MERGE_LEDGER:+--write-ledger}
"$PY" "$HERE/dictionary_format.py"
"$PY" "$FB/QC/utilities/standardize.py" --tsv_path "$CT/Amis_94_113.tsv" --target_column Coastal --corpora_path "$XML/Amis"
"$PY" "$FB/QC/utilities/standardize.py" --tsv_path "$CT/Atayal_Church_113.tsv" --target_column standard --corpora_path "$XML/Atayal"
"$PY" "$FB/QC/utilities/standardize.py" --tsv_path "$CT/Seediq_94_113.tsv" --target_column Truku --corpora_path "$XML/Truku"
"$PY" "$FB/QC/utilities/standardize.py" --tsv_path "$CT/Saisiyat_94_113.tsv" --target_column standard --corpora_path "$XML/Saisiyat"
"$PY" "$FB/QC/utilities/add_phonology.py" --orthography Ortho94 --target_column Coastal --corpora_path "$XML/Amis"
"$PY" "$FB/QC/utilities/add_phonology.py" --orthography Church --corpora_path "$XML/Atayal"
"$PY" "$FB/QC/utilities/add_phonology.py" --orthography Ortho94 --corpora_path "$XML/Truku"
"$PY" "$FB/QC/utilities/add_phonology.py" --orthography Ortho94 --corpora_path "$XML/Saisiyat"
"$PY" "$HERE/process_source.py" --record-provenance "$FB"
printf 'Cleaner warnings: %s\n' "$REPORTS"
