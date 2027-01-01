#!/usr/bin/env bash
# generate_xml.sh — THE entry point for Corpora/RauDong (POL-047): rebuilds the
# published XML/ from the POL-035 snapshot.
#
# Executable form of the "Reproducing XML/" section in ../README.md, and the
# only entry point: everything that shapes the published data happens here,
# in this order.
#
# RauDong's machine-readable text was supplied to FormosanBank already
# digitized; there is no scrape, OCR or parse stage in this repository to
# re-run, and none can be reconstructed. The source of record is therefore a
# snapshot in CodeAndDocs/pre_correction_snapshot/XML/ (POL-035), and this
# script rebuilds XML/ from it. The snapshot is the XML as published at
# 2bed0e22f, NOT the July 2025 delivery (0d0df4710): earlier hand corrections
# (quote normalization, one split sentence, translation edits) are baked into
# it and no script replays them. ../README.md lists what differs.
#
#
#   0. restore XML/ from the pre-correction snapshot
#   0b. apply_infix_notation.py (this corpus's own step): the words the book
#                        prints as k-om-an over the gloss <主焦>吃 get the
#                        angle brackets in the word FORM (k<om>an, POL-014);
#                        glosses of words whose om is a prefix lose the
#                        brackets (om-lavi 主焦-哭). Every change is a row of
#                        gloss_sign_corrections.tsv (words) or
#                        infix_notation.tsv (morphemes: -om- and k-an for
#                        the snapshot's om and k:an). Runs first so that the shared
#                        steps below build on the corrected original.
#   1. clean_xml         original-tier canonicalization (typographic quotes,
#                        dashes, tildes, null glyphs, XML entities)
#   2. standardize       --remove_accents: rebuild the standard tier as a copy
#                        of the original with Rau & Dong's lexical acute accent
#                        removed, and (S level only) morpheme-segmentation
#                        hyphens stripped
#   3. add_phonology     original PHON from the Ortho94 Yami profile (the
#                        source orthography); standard PHON from Ortho113, the
#                        scheme standards.csv designates for Yami
#   4. apply_unclear_glosses.py (this corpus's own step): the glosses and the
#                        one sentence translation the source leaves unknown,
#                        listed in unclear_glosses.tsv, become <UNCLEAR/> or
#                        are omitted (POL-021, POL-061). Runs last because the
#                        shared standardize/add_phonology do not handle
#                        <UNCLEAR/> inside TRANSL.
#   4b. restore_word_glosses.py (this corpus's own step): 33 word glosses that
#                        ran their morpheme glosses together in the delivery
#                        (``pillarfoot`` over morpheme ``pillar,foot``) get
#                        the morpheme glosses' commas and parentheses back,
#                        as listed in restored_word_glosses.tsv.
#
# Step 2 replaces the corpus's former bespoke remove_accents.py, which stripped
# the acute accent from an already-built standard tier after the fact. The
# shared utility's --remove_accents mode does the same job as one pipeline
# step, so the bespoke script was retired.
#
# On step 3's orthography: Rau & Dong (2006) write Yami in the letters of the
# ROC-94 official orthography (ng p b t d k g ' v c j s z h m n r l w y i e a
# o — no f, q or u), plus an acute accent that marks lexical stress rather
# than a segment. Ortho94 reproduces the published original PHON exactly, so
# the profile is identified rather than assumed; see ../README.md. Ortho94 has
# no letter for the accented vowels; add_phonology folds the stress accent
# before mapping, so accented vowels come out as the plain vowel in original
# PHON (no `*`). The only `*` left in either PHON tier are Chinese characters
# quoted in the text and the `UNK` placeholder morphemes (no Yami `u`).
#
# No apply_manual_edits step: this corpus has no CodeAndDocs/manual_edits.xml
# and no hand edits to re-apply. Per POL-038 nothing here is hand-edited —
# XML/ is a pure function of the snapshot, unclear_glosses.tsv and these steps.
#
# Warning sidecars (cleaner_warnings.csv, standardize_warnings.csv) are
# per-run reports (POL-033): review them after a run, then delete. Never
# commit them.
#
# Usage:
#   ./generate_xml.sh [FORMOSANBANK_ROOT]
#
# The FormosanBank repo root defaults to the checkout this corpus lives in
# (two levels above the corpus directory); pass a path (or set the
# FORMOSANBANK_ROOT environment variable) to use another checkout's QC
# scripts. Set PYTHON to override the interpreter. The script is idempotent:
# it always rebuilds from the snapshot.

set -euo pipefail

CODEDOCS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"   # .../CodeAndDocs
CORPUS="$(dirname "$CODEDOCS")"                            # corpus root
BANK="${1:-${FORMOSANBANK_ROOT:-$(cd "$CORPUS/../.." && pwd)}}"
BANK="$(cd "$BANK" && pwd)"
XML="$CORPUS/XML"
REPORTS="${QC_OUTPUT_DIR:-$(mktemp -d "${TMPDIR:-/tmp}/raudong-build-reports.XXXXXX")}"  # cleaner warnings stay outside XML/ (POL-033)
SNAPSHOT="$CODEDOCS/pre_correction_snapshot/XML"

PY="${PYTHON:-$BANK/.venv/bin/python}"
[[ -x "$PY" ]] || PY="$(command -v python3)"

# The published XML was last regenerated against the FormosanBank commit in
# provenance.json (POL-052). Informational only: a different commit is fine and
# the build never gates on it; a mismatch is noted on stderr and the build goes on.
RECORDED="$(sed -n 's/.*"formosanbank_commit"[[:space:]]*:[[:space:]]*"\([0-9a-f]\{40\}\)".*/\1/p' "$CODEDOCS/provenance.json" 2>/dev/null || true)"
HEAD_COMMIT="$(git -C "$BANK" rev-parse HEAD 2>/dev/null || echo unknown)"
if [[ "$HEAD_COMMIT" != "$RECORDED" ]]; then
  echo "note: FormosanBank at $HEAD_COMMIT; XML/ was last built at ${RECORDED:-<none recorded>}" >&2
fi

[[ -d "$SNAPSHOT" ]] || { echo "missing POL-035 snapshot: $SNAPSHOT" >&2; exit 1; }

step() { printf '\n=== %s ===\n' "$*"; }

step "0. Restore XML/ from pre-correction snapshot"
rm -rf "$XML"
cp -r "$SNAPSHOT" "$XML"

step "0b. apply_infix_notation (tables: gloss_sign_corrections.tsv, infix_notation.tsv)"
"$PY" "$CODEDOCS/apply_infix_notation.py" --corpora_path "$XML"

step "0c. ellipses out of word and morpheme FORMs and glosses (shared word-punctuation step)"
"$PY" "$BANK/QC/cleaning/strip_word_punctuation.py" --corpora_path "$XML" --ellipses

step "1. clean_xml"
"$PY" "$BANK/QC/cleaning/clean_xml.py" --corpora_path "$XML" --warnings_dir "$REPORTS"

step "2. standardize --remove_accents"
"$PY" "$BANK/QC/utilities/standardize.py" --remove_accents --corpora_path "$XML"

step "3. add_phonology (original: Ortho94; standard: Ortho113)"
"$PY" "$BANK/QC/utilities/add_phonology.py" --orthography Ortho94 --corpora_path "$XML"

step "4. apply_unclear_glosses (POL-021/POL-061; tables: unclear_glosses.tsv, gloss_notes.tsv)"
"$PY" "$CODEDOCS/apply_unclear_glosses.py" --corpora_path "$XML"

step "4b. restore_word_glosses (table: restored_word_glosses.tsv)"
"$PY" "$CODEDOCS/restore_word_glosses.py" --corpora_path "$XML"

step "5. standard gloss tier (POL-036, additive; after step 4, which expects one gloss per language)"
# Glossing/ConversionTables/RauDong.tsv
"$PY" "$BANK/QC/glossing/apply_gloss_standard.py" \
    --path "$XML" \
    --table "$BANK/Glossing/ConversionTables/RauDong.tsv" \
    --rules "$BANK/Glossing/ConversionTables/RauDong.rules.tsv" --write

# Per-item gloss registry, after every other gloss step: Glossing/ItemRegistry/RauDong.tsv
# (single standard glosses no table row or rule can decide; stops if a row no longer matches)
"$PY" "$BANK/QC/glossing/apply_gloss_items.py" \
    --path "$XML" \
    --registry "$BANK/Glossing/ItemRegistry/RauDong.tsv" --write

step "Done. Cleaner warnings (not published, POL-033): $REPORTS"
