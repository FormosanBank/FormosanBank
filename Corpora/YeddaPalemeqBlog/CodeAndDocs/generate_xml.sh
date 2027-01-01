#!/usr/bin/env bash
# THE entry point (POL-047): frozen source snapshot -> published XML/.
#
# Build only. It runs no validators and no tests; those are in validate.sh,
# so a failing check never stops a rebuild that is needed to investigate it.
# The shared tools come from the FormosanBank checkout that contains this
# corpus (POL-048); the commit they were at is recorded in provenance.json
# (POL-052), which is documentation only -- nothing here compares against it.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CORPUS_ROOT="$(cd "$HERE/.." && pwd)"
FB="$(cd "$CORPUS_ROOT/../.." && pwd -P)"
PY="${PYTHON:-python3}"
REPORTS="${BUILD_LOG_DIR:-$(mktemp -d "${TMPDIR:-/tmp}/yedda-build.XXXXXX")}"

test -f "$FB/QC/cleaning/clean_xml.py"
mkdir -p "$REPORTS"

# 1. Corpus-local generator: frozen snapshot + reviewed repairs -> original tier.
"$PY" "$HERE/scripts/build_xml.py"
# Corpus-local, after 1: forms the author glosses only in her notes -> a second
# file, Paiwan_Yedda_Blog_Dictionary.xml (prose_dictionary.tsv; see the README).
"$PY" "$HERE/scripts/build_dictionary.py"
# 2. Recorded hand edits (CodeAndDocs/manual_edits.xml), re-applied before any cleaning.
"$PY" "$FB/QC/cleaning/apply_manual_edits.py" --corpora_path "$CORPUS_ROOT/XML" \
    --manual_file "$HERE/manual_edits.xml"
# Words whose cut differs from the source: the parse register (POLICIES.md, "Changing how a word is cut into
# morphemes"). It changes the original tier, so it runs before the cleaner and standardization.
"$PY" "$FB/QC/glossing/apply_parse_register.py" --path "$CORPUS_ROOT/XML" \
    --registry "$FB/Glossing/ParseRegister/YeddaPalemeqBlog.tsv" --write
# 3. Shared cleaner; its warnings go outside the published tree.
"$PY" "$FB/QC/cleaning/clean_xml.py" --corpora_path "$CORPUS_ROOT/XML" \
    --warnings_dir "$REPORTS"
# Corpus-local, between 3 and 4: POL-023 per-sentence M tier (see README).
"$PY" "$HERE/scripts/fix_m_tier.py" --corpora_path "$CORPUS_ROOT/XML" \
    --formosanbank_root "$FB"
# 4. Standard tier.
"$PY" "$FB/QC/utilities/standardize.py" --corpora_path "$CORPUS_ROOT/XML" \
    --remove_accents
# 5. Phonology.
"$PY" "$FB/QC/utilities/add_phonology.py" --corpora_path "$CORPUS_ROOT/XML" \
    --orthography Ortho113

# Corpus-local, after 5: label the word/morpheme glosses kindOf="original".
# Yedda glosses words in free prose, not in gloss codes, so the shared gloss
# standardizer is not run (see the script's docstring and the README).
"$PY" "$HERE/scripts/label_original_glosses.py" --corpora_path "$CORPUS_ROOT/XML"
# Corpus-local, after the labels: the standard gloss of the genitive and
# possessive words, from standard_glosses.tsv (one row per gloss wording).
# Stops if a row no longer matches a word.
"$PY" "$HERE/scripts/add_standard_glosses.py" --corpora_path "$CORPUS_ROOT/XML" \
    --table "$HERE/standard_glosses.tsv"
# Per-item gloss registry, after every other gloss step: Glossing/ItemRegistry/YeddaPalemeqBlog.tsv
# (genitive words the free translation shows to be possessors; stops if a row no longer matches)
"$PY" "$FB/QC/glossing/apply_gloss_items.py" --path "$CORPUS_ROOT/XML" \
    --registry "$FB/Glossing/ItemRegistry/YeddaPalemeqBlog.tsv" --write
# Corpus-local, after 5: hashes and counts of the output, for validate.sh.
"$PY" "$HERE/scripts/finalize_manifest.py" > "$REPORTS/manifest.log"

# POL-052: record the tools commit. A note, never a gate.
commit="$(git -C "$FB" rev-parse HEAD 2>/dev/null || true)"
if [[ -z "$commit" ]]; then
    echo "note: $FB is not a git checkout; provenance.json left as it was" >&2
elif ! grep -q "\"formosanbank_commit\": \"$commit\"" "$HERE/provenance.json" 2>/dev/null; then
    echo "note: recording FormosanBank $commit in provenance.json" >&2
    printf '{\n  "_note": "%s",\n  "formosanbank_commit": "%s",\n  "built": "%s"\n}\n' \
        "The FormosanBank commit this corpus was built against. Provenance only — the build does not read this file." \
        "$commit" "$(date -u +%Y-%m-%d)" > "$HERE/provenance.json"
fi

echo "Built $CORPUS_ROOT/XML with the tools in $FB."
echo "Build logs (cleaner warnings): $REPORTS"
