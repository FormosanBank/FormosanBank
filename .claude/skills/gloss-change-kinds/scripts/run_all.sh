#!/usr/bin/env bash
# Rerun the gloss change-kinds count end to end.
#   run_all.sh <FormosanBank checkout> <output folder> [date for the docs section, default today]
# Steps: build_variants.py for every corpus with Glossing/ConversionTables/<Corpus>.tsv -> classify.py ->
# examples.py -> spot_check.py -> summarize.py (writes <output>/glossing-change-kinds.md).
# One corpus at a time: the tool runs are memory-heavy (NTU needs ~2 GB).
set -euo pipefail
FB=$(cd "$1" && pwd); OUT=$(mkdir -p "$2" && cd "$2" && pwd); DATE=${3:-$(date +%F)}
HERE=$(cd "$(dirname "$0")" && pwd); DATA=$(cd "$HERE/../data" && pwd)
PY=${PYTHON:-python}
mkdir -p "$OUT/variants"
echo "FormosanBank: $FB at $(git -C "$FB" log -1 --format='%h %cs %s')"
for t in "$FB"/Glossing/ConversionTables/*.tsv; do
  c=$(basename "$t" .tsv)
  case "$c" in *.rules) continue;; esac
  [ -d "$FB/Corpora/$c/XML" ] || { echo "SKIP $c: no Corpora/$c/XML"; continue; }
  "$PY" "$HERE/build_variants.py" --fb "$FB" --corpus "$c" --out "$OUT/variants" | tee -a "$OUT/variants/build_all.log"
done
"$PY" "$HERE/classify.py" --fb "$FB" --variants "$OUT/variants" --out "$OUT" --original-tier "$DATA/original-tier" > "$OUT/classify_stdout.txt"
tail -40 "$OUT/classify_stdout.txt"
"$PY" "$HERE/examples.py" --fb "$FB" --out "$OUT"
"$PY" "$HERE/spot_check.py" --fb "$FB" --rewrites "$OUT/rewrites.tsv" | tee "$OUT/spot_check.txt" | tail -5
"$PY" "$HERE/summarize.py" --fb "$FB" --out "$OUT" --date "$DATE"
echo "Docs section: $OUT/glossing-change-kinds.md"
