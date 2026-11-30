#!/usr/bin/env bash
# refresh_source.sh — the optional re-scrape step (POL-047).
#
# Re-extracts the tracked ledgers in CodeAndDocs/ (extraction_report.csv,
# rejected_lines.csv, linguistic_records.csv, interlinear_tiers.csv,
# interlinear_alignment_review.csv, main_consolidated_occurrences.csv,
# extraction_summary.md) from the private dissertation PDF, with
# `build_xml.py --from-source`. Needs pdftotext. Writes no XML: run
# CodeAndDocs/generate_xml.sh afterwards, which builds from these ledgers and
# never calls this script.
#
#   CodeAndDocs/refresh_source.sh
#   FORMOSANBANK_ROOT=/path/to/FormosanBank PYTHON=/path/to/python3 CodeAndDocs/refresh_source.sh
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"          # CodeAndDocs/
CORPUS="$(cd "$HERE/.." && pwd)"
PDF="$CORPUS/Private/source/lowking_2019_truku_demonstratives.pdf"
if [ ! -f "$PDF" ]; then
  echo "refresh_source.sh: the private source PDF is not on this machine ($PDF)." >&2
  echo "The tracked ledgers in CodeAndDocs/ are the build input; run CodeAndDocs/generate_xml.sh." >&2
  exit 2
fi
if ! command -v pdftotext >/dev/null 2>&1; then
  echo "refresh_source.sh: pdftotext (poppler-utils) is required." >&2
  exit 2
fi
FB="${FORMOSANBANK_ROOT:-}"
if [ -z "$FB" ]; then
  if [ -d "$CORPUS/../../QC" ]; then FB="$(cd "$CORPUS/../.." && pwd)"
  elif [ -d "$CORPUS/../FormosanBank/QC" ]; then FB="$(cd "$CORPUS/../FormosanBank" && pwd)"
  fi
fi
PY="${PYTHON:-${FB:+$FB/.venv/bin/python3}}"
PY="${PY:-python3}"
cd "$CORPUS"
PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 "$PY" "$HERE/build_xml.py" --from-source
