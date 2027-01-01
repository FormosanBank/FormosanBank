#!/usr/bin/env bash
# generate_xml.sh — THE entry point: tracked ledgers -> XML/Truku/ (POL-047).
#
# Builds XML/Truku/lowking_2019_truku_demonstratives.xml from the ledgers
# tracked in CodeAndDocs/ (the output of CodeAndDocs/refresh_source.sh). It never
# reads Private/ and runs no validator or test (maintainer 2026-11-29: "The
# validators and tests should be used to test the pipeline, they don't need to
# be part of the pipeline."); the checks are in CodeAndDocs/validate.sh.
#
# Order: build_xml.py (ledgers -> original tiers), apply_review.py (the
# student's corrections, the record-specific rulings and the corpus-wide rules),
# apply_sign_corrections.py (gloss_sign_corrections.tsv), apply_clitic_merges.py (clitic_merges.tsv), then the shared tools: apply_manual_edits, clean_xml, standardize,
# add_phonology, apply_gloss_standard.
#
# FormosanBank is never pinned (maintainer: "We only record what was used to
# build. That's it. Nothing else. We do not pin. Ever"). The build uses the
# checkout found below and records its commit in CodeAndDocs/provenance.json.
#
#   CodeAndDocs/generate_xml.sh                  # FormosanBank found automatically
#   FORMOSANBANK_ROOT=/path/to/FormosanBank PYTHON=/path/to/python3 CodeAndDocs/generate_xml.sh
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
GLOSS_TABLES="$FB/Glossing/ConversionTables"
XML_FILE="$CORPUS/XML/Truku/lowking_2019_truku_demonstratives.xml"
LOG_DIR="$CORPUS/logs/build"   # logs/ is gitignored here and in FormosanBank
TEMP="$(mktemp -d)"; trap 'rm -rf "$TEMP"' EXIT

cd "$CORPUS"
mkdir -p "$LOG_DIR"
export MPLCONFIGDIR="$TEMP/matplotlib" PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
mkdir -p "$MPLCONFIGDIR"
before_sha="$( [ -f "$XML_FILE" ] && sha256sum "$XML_FILE" | cut -d' ' -f1 || true )"

# 1. The original tiers, from the tracked ledgers.
"$PY" "$HERE/build_xml.py"
# 2. The student's corrections and the record-specific rulings
#    (CodeAndDocs/review/review_adjudication.tsv), then the corpus-wide rules
#    (apply_review.py's loanword and uncertainty rules, CodeAndDocs/batch_rules.py).
"$PY" "$HERE/apply_review.py"
# 2b. Reduplication written with a hyphen: the dissertation's ~ becomes - in the
#     word FORM and word gloss of the W listed in CodeAndDocs/gloss_sign_corrections.tsv
#     (each row with the maintainer's ruling). On the original tiers, before the
#     shared tools, which make the standard tiers from them; stops if a row does
#     not match.
"$PY" "$HERE/apply_sign_corrections.py"
# 2c. A host word and the clitic after it as one W, kept as two written words
#     (`hici-un =ta`), for the pairs listed in CodeAndDocs/clitic_merges.tsv (each
#     row with the maintainer's ruling): the clitic's M moves into the host W, the
#     clitic's W is removed. Stops if a row does not match.
"$PY" "$HERE/apply_clitic_merges.py"

# 3-6. The shared tools.
# Commas off the end of word and morpheme FORMs (maintainer, 2026-12-30: "Definitely get rid of the commas.").
"$PY" "$FB/QC/cleaning/strip_word_punctuation.py" --corpora_path XML --chars "," --ellipses --sentence-final "."
"$PY" "$FB/QC/cleaning/apply_manual_edits.py" --corpora_path XML
# Words whose cut differs from the source: the parse register (POLICIES.md, "Changing how a word is cut into
# morphemes"). It changes the original tier, so it runs before the cleaner and standardization.
"$PY" "$FB/QC/glossing/apply_parse_register.py" --path XML \
    --registry "$FB/Glossing/ParseRegister/Truku-Lowking-Demonstratives.tsv" --write
"$PY" "$FB/QC/cleaning/clean_xml.py" --corpora_path XML
if [ -f XML/cleaner_warnings.csv ]; then mv XML/cleaner_warnings.csv "$LOG_DIR/cleaner_warnings.csv"; fi
"$PY" "$FB/QC/utilities/standardize.py" \
    --tsv_path "$FB/Orthographies/ConversionTables/Seediq_94_113.tsv" \
    --target_column Truku --corpora_path XML
"$PY" "$FB/QC/utilities/add_phonology.py" \
    --corpora_path XML --orthography Ortho94 --target_column Truku
# 7. The standard gloss tier (POL-036, additive).
"$PY" "$FB/QC/glossing/apply_gloss_standard.py" \
    --path XML \
    --table "$GLOSS_TABLES/Truku-Lowking-Demonstratives.tsv" \
    --rules "$GLOSS_TABLES/Truku-Lowking-Demonstratives.rules.tsv" --write

# Per-item gloss registry, after every other gloss step: Glossing/ItemRegistry/Truku-Lowking-Demonstratives.tsv
# (single standard glosses no table row or rule can decide; stops if a row no longer matches)
"$PY" "$FB/QC/glossing/apply_gloss_items.py" \
    --path XML \
    --registry "$FB/Glossing/ItemRegistry/Truku-Lowking-Demonstratives.tsv" --write

# Provenance (POL-052): the FormosanBank commit that produced these bytes.
# Recorded, never checked. Rewritten only when the XML bytes changed or the file
# has no commit, so a rerun on a clean checkout leaves `git status` empty.
after_sha="$(sha256sum "$XML_FILE" | cut -d' ' -f1)"
commit="$(git -C "$FB" rev-parse HEAD)"
"$PY" - "$HERE/provenance.json" "$commit" "$before_sha" "$after_sha" <<'PYEOF'
import json, sys
from pathlib import Path
path, commit, before, after = Path(sys.argv[1]), *sys.argv[2:]
try:
    recorded = json.loads(path.read_text(encoding="utf-8")).get("formosanbank_commit", "")
except (OSError, ValueError):
    recorded = ""
if before != after or not recorded:
    path.write_text(json.dumps({"formosanbank_commit": commit}, indent=2) + "\n", encoding="utf-8")
PYEOF
echo "generate_xml.sh: built XML/Truku/lowking_2019_truku_demonstratives.xml with FormosanBank $(git -C "$FB" rev-parse --short HEAD)"
