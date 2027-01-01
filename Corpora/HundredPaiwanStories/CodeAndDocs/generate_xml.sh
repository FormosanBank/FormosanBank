#!/usr/bin/env bash
set -euo pipefail

CODE_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
CORPUS_ROOT=$(cd "$CODE_ROOT/.." && pwd)
SOURCE_ROOT=${PAIWAN_SOURCE_ROOT:-"$CODE_ROOT"}
PYTHON_BIN=${PAIWAN_PYTHON:-python3}
MODE=${1:---write}

if [[ "$MODE" != "--write" && "$MODE" != "--check" ]]; then
    echo "usage: CodeAndDocs/generate_xml.sh [--write|--check]" >&2
    exit 2
fi

"$PYTHON_BIN" -c "import docx, lxml, regex" || {
    echo "Install the pinned Python packages with: python3 -m pip install -r CodeAndDocs/requirements.txt" >&2
    exit 1
}

while read -r expected source_name; do
    [[ -n "$expected" ]] || continue
    source_path="$SOURCE_ROOT/$source_name"
    if [[ ! -f "$source_path" ]]; then
        echo "Missing source file: $source_path" >&2
        exit 1
    fi
    actual=$(shasum -a 256 "$source_path" | cut -d ' ' -f 1)
    if [[ "$actual" != "$expected" ]]; then
        echo "Source checksum mismatch: $source_name" >&2
        exit 1
    fi
done < "$CODE_ROOT/data/source_checksums.sha256"

# The published files live in XML/Paiwan/ (POL-059: a language-named
# directory on the path); the build itself writes a flat XML/.
PUBLISHED_XML="$CORPUS_ROOT/XML/Paiwan"

BUILD_ROOT=$(mktemp -d /tmp/hundred-paiwan-rebuild.XXXXXX)
cleanup() {
    rm -rf -- "$BUILD_ROOT"
}
trap cleanup EXIT

# Build against the live FormosanBank checkout. The bank's model is that
# shared tooling improves and corpora are regenerated against it, so this
# deliberately does not pin a commit or verify tooling blobs;
# CodeAndDocs/provenance.json records what the published output was built
# against (a --write build rewrites it below), and nothing reads it.
BANK=${PAIWAN_FORMOSANBANK_ROOT:-$(cd "$CORPUS_ROOT/../.." && pwd)}
if [[ ! -d "$BANK/QC" ]]; then
    echo "Not a FormosanBank checkout: $BANK" >&2
    echo "Set PAIWAN_FORMOSANBANK_ROOT to the repository root." >&2
    exit 1
fi

CONVERSION_TABLE="$BANK/Orthographies/ConversionTables/Paiwan_Ferrell_113.tsv"
"$PYTHON_BIN" "$BANK/QC/validation/validate_conversion_table.py" \
    "$BANK/Orthographies/Ferrell/Paiwan.tsv" \
    "$BANK/Orthographies/Ortho113/Paiwan.tsv" \
    "$CONVERSION_TABLE"

mkdir -p "$BUILD_ROOT/reports/rebuild" "$BUILD_ROOT/reports/qc"
"$PYTHON_BIN" "$CODE_ROOT/scripts/rebuild_xml.py" \
    --source "$SOURCE_ROOT/Paiwan Ch2 Preprocessed.docx" \
    --output "$BUILD_ROOT/XML" \
    --reports "$BUILD_ROOT/reports/rebuild"

# The apostrophe is never the glottal letter in this book (its glottal letter
# is "?"), so its single quotation marks become double ones before the
# cleaner, which would otherwise fold them to the glottal letter '. A mark
# between two letters is one of the two loanword apostrophes and is kept.
QUOTES=$(
    "$PYTHON_BIN" "$CODE_ROOT/scripts/convert_single_quotes.py" \
        --corpora-path "$BUILD_ROOT/XML"
)
echo "$QUOTES"
EXPECTED_QUOTES=$'files_changed=13\nconverted_S=55\nconverted_W=2\nconverted_M=2\nkept_between_letters_S=2\nkept_between_letters_W=1\nkept_between_letters_M=1'
if [[ "$QUOTES" != "$EXPECTED_QUOTES" ]]; then
    echo "unexpected single-quote conversion result" >&2
    exit 1
fi

(
    cd "$BUILD_ROOT"
    "$PYTHON_BIN" "$BANK/QC/cleaning/clean_xml.py" \
        --corpora_path XML
)
# The cleaner writes each log only when it has something to record; with the
# single quotation marks converted above it normally has nothing, and the
# committed log is then its header alone.
CLEANER_LOG_HEADER="rule_id,file,s_id,character,position,form_before,form_after"
move_cleaner_log() {
    local from=$1 to=$2
    if [[ -f "$from" ]]; then
        mv "$from" "$to"
    else
        printf '%s\n' "$CLEANER_LOG_HEADER" > "$to"
    fi
}
move_cleaner_log "$BUILD_ROOT/XML/cleaner_warnings.csv" \
    "$BUILD_ROOT/reports/qc/cleaner_warnings.csv"
# POL-035: clean_xml writes its durable quote-correction log to
# <corpus root>/CodeAndDocs/. Keep it with the other QC evidence so any
# ' -> " rewrite it makes to the original tier stays auditable.
move_cleaner_log "$BUILD_ROOT/CodeAndDocs/quote_corrections.csv" \
    "$BUILD_ROOT/reports/qc/quote_corrections.csv"


# Reviewed source-annotation corrections, also BEFORE standardize.py: the
# source's "(?)" uncertain-reading mark is removed from the original FORM
# and recorded in its notes attribute, so the standard tier is derived
# rather than repaired afterwards (standardize would read "?" as a glottal).
CORRECTIONS=$(
    "$PYTHON_BIN" "$CODE_ROOT/scripts/apply_manual_corrections.py" \
        --corpora-path "$BUILD_ROOT/XML"
)
echo "$CORRECTIONS"
EXPECTED_CORRECTIONS=$'reviewed_corrections=11\ncorrected_originals=11'
if [[ "$CORRECTIONS" != "$EXPECTED_CORRECTIONS" ]]; then
    echo "unexpected source-annotation correction result" >&2
    exit 1
fi

# Words whose cut differs from the source's word line: the parse register (POLICIES.md,
# "Changing how a word is cut into morphemes"). Then the sentence's closing period off
# the last word and its last morpheme (the shared word-punctuation step). Both change
# the original tier, so they run before standardization.
"$PYTHON_BIN" "$BANK/QC/glossing/apply_parse_register.py" --path "$BUILD_ROOT/XML" \
    --registry "$BANK/Glossing/ParseRegister/HundredPaiwanStories.tsv" --prefix "Paiwan/" --write
"$PYTHON_BIN" "$BANK/QC/cleaning/strip_word_punctuation.py" \
    --corpora_path "$BUILD_ROOT/XML" --sentence-final "."

# Ferrell's "?" is the glottal letter only directly before a letter (plus the
# one reviewed exception in data/question_mark_glottals.tsv); every other "?"
# is a question mark. standardize.py and add_phonology.py read every "?" as the
# letter, so the question marks are hidden from them as "？" and restored after.
MASKED=$(
    "$PYTHON_BIN" "$CODE_ROOT/fix_ferrell.py" mask --corpora-path "$BUILD_ROOT/XML"
)
echo "$MASKED"
EXPECTED_MASKED=$'files_changed=57\nquestion_marks_masked=220\nglottal_overrides_used=1'
if [[ "$MASKED" != "$EXPECTED_MASKED" ]]; then
    echo "unexpected question-mark masking result" >&2
    exit 1
fi

(
    cd "$BUILD_ROOT"
    "$PYTHON_BIN" "$BANK/QC/utilities/standardize.py" \
        --corpora_path XML \
        --language Paiwan \
        --tsv_path "$CONVERSION_TABLE"
    "$PYTHON_BIN" "$BANK/QC/utilities/add_phonology.py" \
        --corpora_path XML \
        --orthography Ferrell
)

# Village pronunciation (Ferrell 1982, pp. 4-5): texts told in a village whose
# q, k, l, r or ḍ Ferrell gives a different sound get their original PHON from
# that village's table, Orthographies/Ferrell/<Village>/Paiwan.tsv. The book's
# spelling, the conversion table and the standard tier are unchanged.
VILLAGE_FILES=0
while IFS=$'\t' read -r texts village group orthography; do
    [[ "$texts" == "texts" ]] && continue
    first=$((10#${texts%-*}))
    last=$((10#${texts#*-}))
    for ((number = first; number <= last; number++)); do
        file=$(printf '%s/XML/PaiwanCh2_%03d.xml' "$BUILD_ROOT" "$number")
        "$PYTHON_BIN" "$BANK/QC/utilities/add_phonology.py" \
            --corpora_path "$file" \
            --orthography "$orthography" >/dev/null
        VILLAGE_FILES=$((VILLAGE_FILES + 1))
    done
done < "$CODE_ROOT/data/village_orthographies.tsv"
echo "village_pronunciation_files=$VILLAGE_FILES"
if [[ "$VILLAGE_FILES" != 41 ]]; then
    echo "unexpected number of village pronunciation files" >&2
    exit 1
fi

UNMASKED=$(
    "$PYTHON_BIN" "$CODE_ROOT/fix_ferrell.py" unmask --corpora-path "$BUILD_ROOT/XML"
)
echo "$UNMASKED"
EXPECTED_UNMASKED=$'files_changed=57\nquestion_marks_restored=440'
if [[ "$UNMASKED" != "$EXPECTED_UNMASKED" ]]; then
    echo "unexpected question-mark restoring result" >&2
    exit 1
fi

# Every sentence whose question marks do not match its translation's is listed
# in reports/qc/question_mark_counts.tsv; it reports, it does not stop the build.
"$PYTHON_BIN" "$CODE_ROOT/scripts/check_question_marks.py" \
    --corpora-path "$BUILD_ROOT/XML" \
    --output "$BUILD_ROOT/reports/qc/question_mark_counts.tsv"
FIRST_NORMALIZE=$(
    "$PYTHON_BIN" "$CODE_ROOT/normalize_sentence_standards.py" \
        --corpora-path "$BUILD_ROOT/XML"
)
EXPECTED_FIRST_NORMALIZE=$'exact_decisions=16\ncorrected_forms=0\ncorrected_phon=0\nnormalized_complete_variants=0'
if [[ "$FIRST_NORMALIZE" != "$EXPECTED_FIRST_NORMALIZE" ]]; then
    echo "unexpected first normalization result" >&2
    echo "$FIRST_NORMALIZE" >&2
    exit 1
fi
SECOND_NORMALIZE=$(
    "$PYTHON_BIN" "$CODE_ROOT/normalize_sentence_standards.py" \
        --corpora-path "$BUILD_ROOT/XML"
)
EXPECTED_SECOND_NORMALIZE=$'exact_decisions=16\ncorrected_forms=0\ncorrected_phon=0\nnormalized_complete_variants=0'
if [[ "$SECOND_NORMALIZE" != "$EXPECTED_SECOND_NORMALIZE" ]]; then
    echo "normalization is not idempotent" >&2
    echo "$SECOND_NORMALIZE" >&2
    exit 1
fi

# The translator's bracketed "(?)" marks an uncertain rendering. Each one is
# recorded on the Paiwan word it queries, or on the English TRANSL where no
# single word can be identified (data/translation_uncertainty.tsv). The 11 words the
# book marks "(?)" on its Paiwan line get notes="uncertain" too
# (data/source_uncertain_words.tsv).
UNCERTAIN=$(
    "$PYTHON_BIN" "$CODE_ROOT/scripts/apply_uncertainty_notes.py" \
        --corpora-path "$BUILD_ROOT/XML"
)
echo "$UNCERTAIN"
EXPECTED_UNCERTAIN=$'rows=90\nword_notes=28\nsentence_notes=63\nsource_word_notes=11\nfiles_changed=42'
if [[ "$UNCERTAIN" != "$EXPECTED_UNCERTAIN" ]]; then
    echo "unexpected uncertainty-note result" >&2
    exit 1
fi

# Brackets in the English that are not translation -- second renderings,
# literal readings, translator's remarks, "(OA)" marks -- leave the English:
# each becomes an alternative TRANSL (ver="alt") or a note, as reviewed one by
# one (data/translation_brackets.tsv). Runs after apply_uncertainty_notes.py,
# which reads the brackets it witnesses.
BRACKETS=$(
    "$PYTHON_BIN" "$CODE_ROOT/scripts/apply_translation_brackets.py" \
        --corpora-path "$BUILD_ROOT/XML"
)
echo "$BRACKETS"
EXPECTED_BRACKETS=$'brackets_removed=52\nalternative_translations=13\nword_notes=7\ntranslation_notes=18\nfiles_changed=36'
if [[ "$BRACKETS" != "$EXPECTED_BRACKETS" ]]; then
    echo "unexpected translation-bracket result" >&2
    exit 1
fi

# The source's unknown-gloss marker: a W/M gloss that is only "?" becomes
# <UNCLEAR/>, and a "?" piece inside a gloss does too, but only for the
# glosses listed in unclear_gloss_placeholders.tsv (122 glosses); any other
# "?" in a W/M gloss is an uncertainty mark: removed, notes="uncertain". Runs
# last, after every step that re-indents the XML, because ET.indent would
# put whitespace inside a TRANSL that holds only <UNCLEAR/>.
UNCLEAR=$(
    "$PYTHON_BIN" "$CODE_ROOT/scripts/apply_unclear_glosses.py" \
        --corpora-path "$BUILD_ROOT/XML"
)
echo "$UNCLEAR"
EXPECTED_UNCLEAR=$'unclear_w_glosses=18\nunclear_m_glosses=338\nplaceholder_w_glosses=315\nplaceholder_m_glosses=0\nuncertain_w_glosses=2\nuncertain_m_glosses=2\nomitted_sentence_translations=0'
if [[ "$UNCLEAR" != "$EXPECTED_UNCLEAR" ]]; then
    echo "unexpected unknown-gloss conversion result" >&2
    exit 1
fi

PUBLISHED_ROOT="$BUILD_ROOT/published-corpora"
mkdir -p "$PUBLISHED_ROOT"
for corpus_path in "$BANK"/Corpora/*; do
    corpus_name=$(basename "$corpus_path")
    if [[ "$corpus_name" != "HundredPaiwanStories" ]]; then
        ln -s "$corpus_path" "$PUBLISHED_ROOT/$corpus_name"
    fi
done

(
    cd "$BUILD_ROOT"
    "$PYTHON_BIN" "$BANK/QC/validation/validate_xml.py" by_path \
        --path XML \
        --published-corpora published-corpora \
        --csv reports/qc/xml.csv
    "$PYTHON_BIN" "$BANK/QC/validation/validate_text.py" by_path \
        --path XML \
        --csv reports/qc/text.csv
    # --no-exit-on-hard: since 2026-12-25 validate_glosses runs G001 too, and it
    # fires once on 078S4W19 (waived in qc_waivers.tsv for the published XML/,
    # which this temporary build folder is not). review_qc_findings.py below is
    # the gate for this run.
    "$PYTHON_BIN" "$BANK/QC/validation/validate_glosses.py" --no-exit-on-hard by_path \
        --path XML \
        --csv reports/qc/gloss.csv
    # No --exit-on-hard: G001 fires once, by design, on the unglossed -i in
    # 078S4W19 (see review_qc_findings.py). scripts/review_qc_findings.py is
    # the gate -- it pins that finding to that location and rejects any other.
    "$PYTHON_BIN" "$BANK/QC/validation/audit_gloss_scrape.py" \
        --xml XML \
        --no-source \
        --csv reports/qc/scrape.csv

    # Standard gloss tier (POL-036, additive): Glossing/ConversionTables/HundredPaiwanStories.tsv
    "$PYTHON_BIN" "$BANK/QC/glossing/apply_gloss_standard.py" \
        --path XML \
        --table "$BANK/Glossing/ConversionTables/HundredPaiwanStories.tsv" \
        --rules "$BANK/Glossing/ConversionTables/HundredPaiwanStories.rules.tsv" --write

    # Per-item gloss registry, after every other gloss step: Glossing/ItemRegistry/HundredPaiwanStories.tsv
    # (single standard glosses no table row or rule can decide; stops if a row no longer matches)
    # At this step the files sit directly in XML/ (they move to XML/Paiwan/ later), so the registry names them without the folder.
    "$PYTHON_BIN" "$BANK/QC/glossing/apply_gloss_items.py" \
        --path XML \
        --registry "$BANK/Glossing/ItemRegistry/HundredPaiwanStories.tsv" --write
)

"$PYTHON_BIN" - "$BUILD_ROOT/reports" <<'PY'
import sys
from pathlib import Path

root = Path(sys.argv[1])
for pattern in ("*.csv", "*.tsv"):
    for path in root.rglob(pattern):
        content = path.read_bytes()
        path.write_bytes(content.replace(b"\r\n", b"\n"))
PY

(
    cd "$BUILD_ROOT"
    "$PYTHON_BIN" "$CODE_ROOT/scripts/review_qc_findings.py" \
        --xml XML \
        --xml-findings reports/qc/xml.csv \
        --text-findings reports/qc/text.csv \
        --gloss-findings reports/qc/gloss.csv \
        --scrape-findings reports/qc/scrape.csv \
        --decisions "$CODE_ROOT/standard_surface_decisions.tsv" \
        --json-output reports/qc/soft_findings_review.json \
        --markdown-output reports/qc/qc-summary.md
)

env \
    PYTHONPATH="$CODE_ROOT${PYTHONPATH:+:$PYTHONPATH}" \
    PAIWAN_XML_ROOT="$BUILD_ROOT/XML" \
    PAIWAN_REPORTS_ROOT="$BUILD_ROOT/reports" \
    PAIWAN_SOURCE_ROOT="$SOURCE_ROOT" \
    "$PYTHON_BIN" -m unittest discover -s "$CODE_ROOT/tests" -v

# --check: the XML and the rebuild reports must match the committed copies
# exactly. The five QC logs below are what the
# shared cleaner and validators report about that XML; when a shared tool
# changes (a new rule, a reworded message) they change with it while the XML
# does not. A difference there is shown, not fatal: review it and rerun with
# --write to refresh the committed logs.
report_qc_log_difference() {
    local built=$1 committed=$2
    if ! cmp -s "$built" "$committed"; then
        echo "NOTE: $(basename "$committed") differs from the committed copy" \
            "(shared tooling changed?); review and rerun with --write:" >&2
        diff -u "$committed" "$built" >&2 || true
    fi
}

if [[ "$MODE" == "--check" ]]; then
    diff -qr "$BUILD_ROOT/XML" "$PUBLISHED_XML"
    diff -qr "$BUILD_ROOT/reports/rebuild" "$CODE_ROOT/reports/rebuild"
    for log in qc-summary.md soft_findings_review.json \
        cleaner_warnings.csv quote_corrections.csv question_mark_counts.tsv; do
        report_qc_log_difference "$BUILD_ROOT/reports/qc/$log" \
            "$CODE_ROOT/reports/qc/$log"
    done
else
    mkdir -p "$PUBLISHED_XML" "$CODE_ROOT/reports/rebuild" "$CODE_ROOT/reports/qc"
    rsync -a --delete "$BUILD_ROOT/XML/" "$PUBLISHED_XML/"
    # POL-052: record the FormosanBank commit this build used. Provenance
    # only -- nothing reads it, and the build never checks it.
    "$PYTHON_BIN" - "$CODE_ROOT/provenance.json" "$(git -C "$BANK" rev-parse HEAD)" <<'PY'
import datetime
import json
import sys

path, commit = sys.argv[1], sys.argv[2]
record = {
    "_note": "The FormosanBank commit this corpus was built against. Provenance only — the build does not read this file, and does not depend on that commit being reachable: the previously published skeleton it reconciles against is committed as data/baseline_*.tsv.",
    "formosanbank_commit": commit,
    "built": datetime.date.today().isoformat(),
}
with open(path, "w", encoding="utf-8") as handle:
    handle.write(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
PY
    rsync -a --delete "$BUILD_ROOT/reports/rebuild/" "$CODE_ROOT/reports/rebuild/"
    cp "$BUILD_ROOT/reports/qc/qc-summary.md" "$CODE_ROOT/reports/qc/qc-summary.md"
    cp "$BUILD_ROOT/reports/qc/soft_findings_review.json" \
        "$CODE_ROOT/reports/qc/soft_findings_review.json"
    cp "$BUILD_ROOT/reports/qc/cleaner_warnings.csv" \
        "$CODE_ROOT/reports/qc/cleaner_warnings.csv"
    cp "$BUILD_ROOT/reports/qc/quote_corrections.csv" \
        "$CODE_ROOT/reports/qc/quote_corrections.csv"
    cp "$BUILD_ROOT/reports/qc/question_mark_counts.tsv" \
        "$CODE_ROOT/reports/qc/question_mark_counts.tsv"
    diff -qr "$BUILD_ROOT/XML" "$PUBLISHED_XML"
    diff -qr "$BUILD_ROOT/reports/rebuild" "$CODE_ROOT/reports/rebuild"
    cmp "$BUILD_ROOT/reports/qc/qc-summary.md" "$CODE_ROOT/reports/qc/qc-summary.md"
    cmp "$BUILD_ROOT/reports/qc/soft_findings_review.json" \
        "$CODE_ROOT/reports/qc/soft_findings_review.json"
    cmp "$BUILD_ROOT/reports/qc/cleaner_warnings.csv" \
        "$CODE_ROOT/reports/qc/cleaner_warnings.csv"
    cmp "$BUILD_ROOT/reports/qc/quote_corrections.csv" \
        "$CODE_ROOT/reports/qc/quote_corrections.csv"
    cmp "$BUILD_ROOT/reports/qc/question_mark_counts.tsv" \
        "$CODE_ROOT/reports/qc/question_mark_counts.tsv"
fi

echo "Hundred Paiwan Stories reproduction and QC completed successfully."
