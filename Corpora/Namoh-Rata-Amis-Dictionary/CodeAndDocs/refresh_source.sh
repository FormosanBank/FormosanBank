#!/usr/bin/env bash
# refresh_source.sh — re-download the dictionary from new-amis.moedict.tw and rewrite the build's source,
# CodeAndDocs/source/namoh_entries.jsonl (POL-047's optional source step; generate_xml.sh never runs it).
#
# Usage: bash CodeAndDocs/refresh_source.sh <download folder>
#   <download folder>  where the raw download goes (API answers, saved web pages). Put it outside the
#                      repository: the raw download is never committed. Every step is resumable, so
#                      rerunning with the same folder skips what is already saved.
# Needs: Python 3 (standard library only) and a network that reaches new-amis.moedict.tw. A full run
# takes many hours at the default one request per second per worker.
#
#   1. fetch_namoh.py run   the entries through the site's API: search by Chinese character, fetch every
#                           headword found, follow root and synonym links, compare with /statistics.
#   2. fetch_pages.py run   every entry's web page (the API drops the dialect labels the page shows),
#                           then match pages to API records.
#   3. extract_pages.py     the pages (API records only where a page is silent) -> source/namoh_entries.jsonl,
#                           with a report of what was matched in source/extract_report.tsv.
set -euo pipefail

if [ $# -ne 1 ]; then
  echo "usage: bash $0 <download folder, outside the repository>" >&2
  exit 2
fi
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"          # CodeAndDocs/
DL="$1"
PY="${PYTHON:-python3}"
mkdir -p "$DL"

"$PY" "$HERE/fetch_namoh.py" run --out "$DL"
"$PY" "$HERE/fetch_pages.py" run --out "$DL"
"$PY" "$HERE/extract_pages.py" --download "$DL" --out "$HERE/source/namoh_entries.jsonl"
echo "refresh_source.sh: wrote $HERE/source/namoh_entries.jsonl; now run generate_xml.sh"
