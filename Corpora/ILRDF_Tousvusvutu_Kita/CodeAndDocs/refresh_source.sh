#!/usr/bin/env bash
# Re-scrape the magazines and rewrite CodeAndDocs/Source/ (the build's input).
#
# This is the scrape step only. It is never part of generate_xml.sh: the build
# reads the committed Source/ snapshot, so a rebuild never re-scrapes.
#
# Run from anywhere, on a machine that can reach www.ilrdf.org.tw (the
# development container cannot). Needs CodeAndDocs/requirements.txt.
#   PYTHON=/path/to/python3 bash CodeAndDocs/refresh_source.sh [--force]
# --force is passed to the crawlers (re-download pages already in the cache).
#
# Writes: data/raw/html/ (page cache, not tracked), data/processed/ (not
# tracked), CodeAndDocs/Metadata/{url_inventory,issues,pages}.csv and
# CodeAndDocs/Source/{blocks.jsonl,toc.json,manifest.json}. Review the diff
# (git diff --stat CodeAndDocs) before committing: the reviewed tables in
# Metadata/ are keyed on the current source text, and the build stops on any
# row whose text no longer matches.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(dirname "$HERE")"
PY="${PYTHON:-python3}"
cd "$ROOT"
"$PY" CodeAndDocs/scripts/crawl_indexes.py "$@"
"$PY" CodeAndDocs/scripts/crawl_ebooks.py "$@"
"$PY" CodeAndDocs/scripts/extract_page_text.py "$@"
"$PY" CodeAndDocs/scripts/snapshot_source.py
git -C "$ROOT" diff --stat -- CodeAndDocs/Source CodeAndDocs/Metadata || true
