#!/usr/bin/env bash
# generate_xml.sh: THE entry point, source -> published XML/ (POL-047).
#
# Builds from the committed frozen OCR reports and the page readings in this
# CodeAndDocs/ and from the shared FormosanBank tools (POL-048); it never reads
# the scans. It builds into a staging directory and installs the result, so a
# rerun on a clean checkout leaves `git status` empty. It runs no validator.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"          # CodeAndDocs/
CORPUS="$(cd "$HERE/.." && pwd)"                               # the corpus root
# The FormosanBank checkout: two levels up when installed under Corpora/<Name>/,
# otherwise a sibling of the dev repo. Override with FORMOSANBANK_ROOT.
FB="${FORMOSANBANK_ROOT:-}"
if [ -z "$FB" ]; then
  if [ -d "$CORPUS/../../QC" ]; then FB="$(cd "$CORPUS/../.." && pwd)"
  elif [ -d "$CORPUS/../FormosanBank/QC" ]; then FB="$(cd "$CORPUS/../FormosanBank" && pwd)"
  else echo "generate_xml.sh: cannot find a FormosanBank checkout; set FORMOSANBANK_ROOT" >&2; exit 2; fi
fi
if [ -n "${PYTHON:-}" ]; then PY="$PYTHON"; elif [ -x "$FB/.venv/bin/python3" ]; then PY="$FB/.venv/bin/python3"; else PY="python3"; fi
STAGE="$(mktemp -d)"; trap 'rm -rf "$STAGE"' EXIT
export PYTHONDONTWRITEBYTECODE=1
XML_NAME="Siraya/gravius_1662_formulier_des_christendoms.xml"
mkdir -p "$STAGE/XML/Siraya"

# 1. Initial parsing: the original tier from the frozen OCR report, replaced by
#    the page readings (page_readings.tsv, page_reading_additions.tsv and the
#    correction tables). The printed lines are grouped into blocks (one question,
#    answer, heading or paragraph each) with the Dutch read from the Utrecht copy,
#    from dutch_blocks.tsv. Maintainer, 2026-12-14 (review page round 7):
#    "A: one record per block".
"$PY" "$HERE/build_xml.py" --from-report --xml "$STAGE/XML/$XML_NAME"

# 2. Recorded hand edits (POL-030). No-op when manual_edits.xml is absent.
"$PY" "$FB/QC/cleaning/apply_manual_edits.py" --corpora_path "$STAGE/XML"

# 3. The shared cleaner.
"$PY" "$FB/QC/cleaning/clean_xml.py" --corpora_path "$STAGE/XML" --warnings_dir "$STAGE/reports"

# 4. The standard tier: a copy of the original, as for Siraya_Gospels. There is
#    no Siraya conversion table, so no spelling is changed. Maintainer,
#    2026-12-14 (review page round 6): "Copy the original into a standard tier".
"$PY" "$FB/QC/utilities/standardize.py" --corpora_path "$STAGE/XML" --copy

# 4b. A corpus step after the copy (a deviation from the plain copy, as in
#     Siraya_Gospels): in the standard tier only, the hyphen of a word broken
#     across printed lines is dropped where the book prints that word unbroken
#     only without the hyphen. Maintainer, 2026-12-14 (review page round 7):
#     "B: drop it in the standard tier where only the unhyphenated form is printed".
#     Writes the words changed to standard_hyphens.tsv.
"$PY" "$HERE/standard_hyphens.py" --xml "$STAGE/XML/$XML_NAME"

# 5. No phonology: there is no Siraya orthography profile.

# Install: the published tree is replaced wholesale.
rm -rf "$CORPUS/XML"; cp -r "$STAGE/XML" "$CORPUS/XML"

# Provenance (POL-052): which FormosanBank commit produced these bytes. Reporting
# only; nothing reads it to decide what to do.
"$PY" - "$FB" "$HERE/provenance.json" <<'PYEOF'
import json, subprocess, sys
fb, out = sys.argv[1], sys.argv[2]
commit = subprocess.run(["git", "-C", fb, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
json.dump({"_note": "The FormosanBank commit this corpus was built against. Provenance only: the build does not read this file.",
           "formosanbank_commit": commit}, open(out, "w"), indent=2)
open(out, "a").write("\n")
PYEOF
echo "generate_xml.sh: built $(find "$CORPUS/XML" -name '*.xml' | wc -l) XML file(s) with FormosanBank $(git -C "$FB" rev-parse --short HEAD)"
