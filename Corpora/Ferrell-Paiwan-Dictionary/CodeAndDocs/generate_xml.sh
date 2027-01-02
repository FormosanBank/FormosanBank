#!/usr/bin/env bash
# Rebuild XML/ from the verified transcription tables in CodeAndDocs/source/, with the
# FormosanBank tools of the checkout this corpus sits in (or FORMOSANBANK_ROOT). Everything is
# built in a staging directory and installed only when every step has succeeded.
#
#   1. generate_xml.py                 transcription tables -> original-tier XML
#                                      (W tier for every record, M tier from Ferrell's marks)
#      QC/glossing/apply_parse_register.py   the words Glossing/ParseRegister/Ferrell-Paiwan-Dictionary.tsv re-cuts
#   2. QC/cleaning/clean_xml.py        (report kept out of XML/, POL-033)
#   3. QC/utilities/standardize.py     --tsv_path Paiwan_Ferrell_113.tsv --segmented-without-m-tier
#                                      (also derives standard_root from original_root, POL-065)
#   4. QC/glossing/apply_gloss_standard.py --voice-attribute-only   FORM/@voice (POL-066)
#                                      table: Glossing/ConversionTables/Ferrell-Paiwan-Dictionary.tsv
#   5. QC/utilities/add_phonology.py   --orthography Ferrell
#   6. install, then record provenance (POL-052)
#
# No manual-edits step: there is no manual_edits.xml; every correction is a row of the tables.
# Build only: no validator runs here.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
if [[ -n "${FORMOSANBANK_ROOT:-}" ]]; then FB="$FORMOSANBANK_ROOT"
elif [[ -e "$HERE/../../../QC/utilities/standardize.py" ]]; then FB="$(cd "$HERE/../../.." && pwd)"
else FB="$(cd "$ROOT/../FormosanBank" && pwd)"; fi
PY="${PYTHON:-python3}"
TABLE="$FB/Orthographies/ConversionTables/Paiwan_Ferrell_113.tsv"
GLOSS="$FB/Glossing/ConversionTables/Ferrell-Paiwan-Dictionary"
for f in "$FB/QC/cleaning/clean_xml.py" "$FB/QC/utilities/standardize.py" \
         "$FB/QC/utilities/add_phonology.py" "$TABLE" "$GLOSS.tsv" "$GLOSS.rules.tsv"; do
    [[ -e "$f" ]] || { echo "generate_xml.sh: missing $f (FormosanBank at $FB)" >&2; exit 1; }
done

STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
REPORTS="${REPORTS_DIR:-$STAGE/reports}"
mkdir -p "$REPORTS"

"$PY" "$HERE/generate_xml.py" --out "$STAGE/XML/Paiwan"
# Words whose cut differs from the source's: the parse register (POLICIES.md, "Changing how a word is cut into
# morphemes"). It changes the original tier, so it runs before the cleaner and the standard tier.
"$PY" "$FB/QC/glossing/apply_parse_register.py" --path "$STAGE/XML" \
    --registry "$FB/Glossing/ParseRegister/Ferrell-Paiwan-Dictionary.tsv" --write
"$PY" "$FB/QC/cleaning/clean_xml.py" --corpora_path "$STAGE/XML" --warnings_dir "$REPORTS"
"$PY" "$FB/QC/utilities/standardize.py" --corpora_path "$STAGE/XML" \
    --tsv_path "$TABLE" --segmented-without-m-tier
# POL-066: standard FORM voice from the original's, through this corpus's table. Voice only:
# Ferrell's glosses have not been through gloss standardization, so no standard gloss tier is written.
"$PY" "$FB/QC/glossing/apply_gloss_standard.py" --path "$STAGE/XML" --table "$GLOSS.tsv" \
    --rules "$GLOSS.rules.tsv" --voice-attribute-only --write
"$PY" "$FB/QC/utilities/add_phonology.py" --corpora_path "$STAGE/XML" --orthography Ferrell

find "$STAGE/XML" -name '*.csv' -exec mv -t "$REPORTS" {} +
if find "$STAGE/XML" -type f ! -name '*.xml' -print -quit | grep -q .; then
    echo "generate_xml.sh: non-XML file in staging" >&2; exit 1
fi

rm -rf "$ROOT/XML"
cp -r "$STAGE/XML" "$ROOT/XML"
"$PY" "$HERE/generate_xml.py" --record-provenance "$FB"
echo "generate_xml.sh: built $(find "$ROOT/XML" -name '*.xml' | wc -l) XML file(s) with FormosanBank $(git -C "$FB" rev-parse --short HEAD)"
