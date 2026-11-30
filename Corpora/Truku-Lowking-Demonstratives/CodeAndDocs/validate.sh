#!/usr/bin/env bash
# validate.sh — checks for the Truku-Lowking build: validators, audits and
# tests, run on the XML that CodeAndDocs/generate_xml.sh built. Nothing here changes the XML
# (POL-047; maintainer 2026-11-29: "The validators and tests should be used to
# test the pipeline, they don't need to be part of the pipeline."). Results go to
# logs/tests/ (exit codes in exit_codes.csv); exit 1 if any check fails.
#
# FormosanBank is found as in generate_xml.sh (FORMOSANBANK_ROOT, else three
# levels up, else the sibling ../FormosanBank) and never pinned or checked.
#
#   CodeAndDocs/validate.sh
#   FORMOSANBANK_ROOT=/path/to/FormosanBank PYTHON=/path/to/python3 CodeAndDocs/validate.sh
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
formosanbank_path="${FORMOSANBANK_ROOT:-}"
if [ -z "$formosanbank_path" ]; then
  if [ -d "$repo_root/../../QC" ]; then formosanbank_path="$(cd "$repo_root/../.." && pwd -P)"
  elif [ -d "$repo_root/../FormosanBank/QC" ]; then formosanbank_path="$(cd "$repo_root/../FormosanBank" && pwd -P)"
  else echo "validate.sh: cannot find a FormosanBank checkout; set FORMOSANBANK_ROOT" >&2; exit 2; fi
fi
python_bin="${PYTHON:-$formosanbank_path/.venv/bin/python3}"
output_dir="$repo_root/logs/tests"
temp_root="$(mktemp -d "${TMPDIR:-/tmp}/truku-lowking-tests.XXXXXX")"
trap 'rm -rf -- "$temp_root"' EXIT

test -x "$python_bin"
before_commit="$(git -C "$formosanbank_path" rev-parse HEAD)"
cd "$repo_root"
rm -rf -- "$output_dir"
mkdir -p "$output_dir"
export MPLCONFIGDIR="$temp_root/matplotlib" PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
mkdir -p "$MPLCONFIGDIR"
printf '{\n  "path": "%s",\n  "before_commit": "%s",\n  "before_clean": true\n}\n' \
    "$formosanbank_path" "$before_commit" >"$output_dir/public_dependency.json"

failures=0
run() {
    local name="$1"
    shift
    set +e
    "$@" >"$output_dir/$name.stdout.txt" 2>"$output_dir/$name.stderr.txt"
    local code=$?
    set -e
    printf '%s,%s\n' "$name" "$code" >>"$output_dir/exit_codes.csv"
    if [[ "$code" -ne 0 ]]; then
        failures=1
    fi
    return 0
}

printf 'check,exit_code\n' >"$output_dir/exit_codes.csv"
run orthography_detector "$python_bin" "$formosanbank_path/QC/utilities/orthography_detector.py" \
    XML --orthographies "$formosanbank_path/Orthographies" --language trv --combine
run validate_conversion_table "$python_bin" "$formosanbank_path/QC/validation/validate_conversion_table.py" \
    "$formosanbank_path/Orthographies/Ortho94/Seediq.tsv" \
    "$formosanbank_path/Orthographies/Ortho113/Seediq.tsv" \
    "$formosanbank_path/Orthographies/ConversionTables/Seediq_94_113.tsv" \
    --dialect Truku --output "$output_dir/conversion_table_validation.md"
run verify_reviewed_delivery "$python_bin" CodeAndDocs/verify_reviewed_delivery.py
run source_alignment "$python_bin" CodeAndDocs/audit_source_alignment.py
run source_spot_checks "$python_bin" CodeAndDocs/verify_source_spot_checks.py
if [[ -f Private/source/lowking_2019_truku_demonstratives.pdf ]]; then
    run source_page_lines "$python_bin" CodeAndDocs/audit_source_page_lines.py
fi
run unit_tests "$python_bin" -m pytest -q CodeAndDocs/tests
run xmllint xmllint --noout XML/Truku/lowking_2019_truku_demonstratives.xml

run validate_xml "$python_bin" "$formosanbank_path/QC/validation/validate_xml.py" by_path \
    --path XML --csv "$output_dir/validate_xml.csv" --no-exit-on-hard \
    --published-corpora "$formosanbank_path/Corpora"
run validate_text "$python_bin" "$formosanbank_path/QC/validation/validate_text.py" by_path \
    --path XML --csv "$output_dir/validate_text.csv" --no-exit-on-hard
run validate_glosses "$python_bin" "$formosanbank_path/QC/validation/validate_glosses.py" by_path \
    --path XML --csv "$output_dir/validate_glosses.csv" --no-exit-on-hard
run validate_dialect "$python_bin" "$formosanbank_path/QC/validation/validate_dialect.py" \
    --path XML
run duplicate_original "$python_bin" "$formosanbank_path/QC/validation/validate_duplicate_sentences.py" by_path \
    --path XML --tier original --output "$output_dir/duplicate_original.csv"
run duplicate_standard "$python_bin" "$formosanbank_path/QC/validation/validate_duplicate_sentences.py" by_path \
    --path XML --tier standard --output "$output_dir/duplicate_standard.csv"

for tier in original standard; do
    orthography_dir="$temp_root/orthography_$tier"
    run "orthography_extract_$tier" "$python_bin" "$formosanbank_path/QC/orthography/orthography_extract.py" \
        --corpora_path XML --corpus all --language Truku --kindOf "$tier" \
        --by_dialect true --output_dir "$orthography_dir"
    run "validate_orthography_$tier" "$python_bin" "$formosanbank_path/QC/validation/validate_orthography.py" \
        --o_info "$orthography_dir" --reference "$formosanbank_path/QC/validation/reference"
    run "validate_vocabulary_$tier" "$python_bin" "$formosanbank_path/QC/validation/validate_vocabulary.py" \
        --o_info "$orthography_dir" --reference "$formosanbank_path/QC/validation/reference"
done

run validate_registries "$python_bin" "$formosanbank_path/QC/validation/validate_registries.py" \
    --repo-root "$formosanbank_path" --csv "$output_dir/validate_registries.csv"
run port_readiness "$python_bin" "$formosanbank_path/QC/validation/validate_port_readiness.py" \
    --corpus_path "$repo_root" --repo-root "$formosanbank_path"

after_commit="$(git -C "$formosanbank_path" rev-parse HEAD)"
# Record only; FormosanBank is never pinned or gated (maintainer 2026-11-29).

"$python_bin" - "$output_dir/public_dependency.json" "$after_commit" <<'PY'
import json
import sys

path, after_commit = sys.argv[1:]
with open(path, encoding="utf-8") as handle:
    data = json.load(handle)
data["after_commit"] = after_commit
data["after_clean"] = True
with open(path, "w", encoding="utf-8") as handle:
    json.dump(data, handle, ensure_ascii=False, indent=2, sort_keys=True)
    handle.write("\n")
PY

"$python_bin" - "$output_dir" "$repo_root" "$formosanbank_path" "$temp_root" <<'PY'
import sys
from pathlib import Path

output_dir = Path(sys.argv[1])
replacements = {
    sys.argv[2].encode(): b"$REPO_ROOT",
    sys.argv[3].encode(): b"$FORMOSANBANK_ROOT",
    sys.argv[4].encode(): b"$TMPDIR",
}
for csv_path in output_dir.rglob("*.csv"):
    csv_path.write_bytes(csv_path.read_bytes().replace(b"\r\n", b"\n"))
for evidence_path in output_dir.rglob("*"):
    if not evidence_path.is_file():
        continue
    data = evidence_path.read_bytes()
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        continue
    for source, replacement in replacements.items():
        data = data.replace(source, replacement)
    if data:
        data = data.rstrip(b"\r\n") + b"\n"
    evidence_path.write_bytes(data)
PY

run adjudicate_findings "$python_bin" CodeAndDocs/adjudicate_findings.py \
    --qc-dir "$output_dir"

if [[ "$failures" -ne 0 ]]; then
    echo "One or more QC commands failed; see $output_dir/exit_codes.csv." >&2
    exit 1
fi

echo "Test results: $output_dir"
