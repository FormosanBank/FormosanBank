#!/usr/bin/env bash
# REPRODUCTION ENTRY POINT (POL-047): rebuilds Corpora/ePark/XML/ from the committed source data in
# CodeAndDocs/ePark_1, ePark_2 and ePark_3, with the scripts in this folder and the shared QC tools of the
# FormosanBank checkout that contains this corpus (POL-052: the commit is recorded in provenance.json, never
# checked).
#
#   CodeAndDocs/generate_xml.sh            build into XML/
#
# No network access. Audio is not downloaded: every AUDIO element comes from frozen/audio_layer.tsv.gz, the
# audio layer of the XML published before the 2026-12 re-port (maintainer, 2026-12-11: ids, paths and audio
# files frozen from main). PYTHON selects the interpreter; REPORTS (default: a new temporary folder) receives
# the cleaners' warning reports.
set -euo pipefail

CODEDOCS="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
CORPUS="$(dirname "$CODEDOCS")"
FB="$(cd -- "$CORPUS/../.." && pwd)"
PY="${PYTHON:-python3}"
REPORTS="${REPORTS:-$(mktemp -d)}"
export PYTHONDONTWRITEBYTECODE=1
export EPARK_NO_AUDIO_DOWNLOAD=1
mkdir -p "$REPORTS"
cd "$CODEDOCS"

step() { printf '\n== %s  %s ==\n' "$(date +%T)" "$*"; }

rm -rf Final_XML Final_audio

step "1  ePark 1 and 2 source CSVs -> Final_XML (ePark1and2.py)"
"$PY" ePark1and2.py > "$REPORTS/01_ePark1and2.log"

step "2  ePark 3 source XML/CSV -> Final_XML (ePark3.py)"
"$PY" ePark3.py > "$REPORTS/02_ePark3.log"

step "3  dialect and glottocode attributes (add_dialects.py)"
"$PY" add_dialects.py --final_xml_dir Final_XML > "$REPORTS/03_add_dialects.log"

step "4  topic folders: ep<N>_<Chinese> -> romanized names (README table)"
while IFS=: read -r zh ro; do
    src=(Final_XML/ep?_"$zh")
    [[ -d "${src[0]}" ]] || { echo "missing Final_XML/ep?_$zh" >&2; exit 1; }
    mv "${src[0]}" "Final_XML/$ro"
done <<'EOF'
九階教材:jiu_jie_jiao_cai_nine_level_materials
學習詞表:xue_xi_ci_biao_learning_vocabulary
情境族語:qing_jing_zu_yu_contextual_indigenous_language
文化篇:wen_hua_pian_cultural_section
族語短文:zu_yu_duan_wen_indigenous_language_essays
生活會話篇:sheng_huo_hui_hua_pian_daily_conversation
閱讀書寫篇:yue_du_shu_xie_pian_reading_writing
句型篇國中:ju_xing_pian_guo_zhong_sentence_patterns_junior_high
句型篇高中:ju_xing_pian_gao_zhong_sentence_patterns_senior_high
圖畫故事篇:tu_hua_gu_shi_pian_picture_story
繪本平台:hui_ben_ping_tai_picture_book_platform
EOF
find Final_XML -maxdepth 2 -name '*.csv' -delete

step "5  TEXT/@source prefixes and TEXT ids (clean_source_prefixes.py, update_xml_ids.py)"
"$PY" clean_source_prefixes.py > "$REPORTS/05a_clean_source_prefixes.log"
"$PY" update_xml_ids.py > "$REPORTS/05b_update_xml_ids.log"

# Before clean_xml: the 7 Nanwang Puyuma en dashes must become spaces before the cleaner turns them into hyphens.
step "6  correction table on the original tier and translations (apply_corrections.py corrections.tsv)"
"$PY" apply_corrections.py --xml-dir Final_XML --table corrections.tsv

step "7  clean_xml"
"$PY" "$FB/QC/cleaning/clean_xml.py" --corpora_path Final_XML --warnings_dir "$REPORTS/clean_xml_1" \
    > "$REPORTS/07_clean_xml.log"

step "8  audio layer from frozen/audio_layer.tsv.gz (apply_audio_layer.py)"
"$PY" apply_audio_layer.py --xml-dir Final_XML --table frozen/audio_layer.tsv.gz --corrections corrections.tsv

step "8b senior-high: each sentence its own recording (apply_senior_recordings.py senior_high_recordings.tsv)"
"$PY" apply_senior_recordings.py --xml-dir Final_XML --table senior_high_recordings.tsv

step "8c the ePark website's text where ruled, nine-level word rows with it (apply_site_text.py site_text.tsv)"
"$PY" apply_site_text.py --xml-dir Final_XML --table site_text.tsv

step "8e recordings of the words the website respelled in place (apply_word_recordings.py word_recordings.tsv)"
"$PY" apply_word_recordings.py --xml-dir Final_XML --table word_recordings.tsv

step "8e2 the site's recordings for the 248 rewritten nine-level sentences (apply_rewritten_recordings.py rewritten_recordings.tsv)"
"$PY" apply_rewritten_recordings.py --xml-dir Final_XML --table rewritten_recordings.tsv

step "8e3 East Toda: 437 nine-level sentences in their own folder, Seediq/East_Toda/ (apply_east_toda.py east_toda.tsv)"
"$PY" apply_east_toda.py --xml-dir Final_XML --table east_toda.tsv

step "8e4 the 30 level 1-9 sentences the site has and the source did not (apply_site_only.py site_only.tsv)"
"$PY" apply_site_only.py --xml-dir Final_XML --table site_only.tsv

step "8f learning vocabulary: site forms, Chinese, levels, splits, remarks, new words (apply_vocabulary.py vocabulary.tsv)"
"$PY" apply_vocabulary.py --xml-dir Final_XML --table vocabulary.tsv

# The website's text arrives after step 7, so it is cleaned here, before step 11 copies the original tier into the
# standard tier; otherwise the standard tier keeps what step 14 later cleans out of the original (e.g. the site's
# 'e--lja-': original 'e-lja-', standard 'e--lja-').
step "8d clean_xml on the website's text (before the standard tier is made)"
"$PY" "$FB/QC/cleaning/clean_xml.py" --corpora_path Final_XML --warnings_dir "$REPORTS/clean_xml_8d" \
    > "$REPORTS/08d_clean_xml.log"

# README step 7 also runs cleanup_empty_words.py here. It is left out: step 10b drops every punctuation-only word
# row (card r3-punct), with or without a recording, and step 16b keeps the recordings as untranscribed audio.
step "9  picture-book recording URLs: sound// -> sound/ (fix_audio_urls.py)"
"$PY" fix_audio_urls.py --xml-dir Final_XML

step "10 question-mark spacing (fix_question_mark_spacing.py)"
"$PY" fix_question_mark_spacing.py --final_xml_dir Final_XML > "$REPORTS/10_fix_question_mark_spacing.log"

step "10b alternatives in sentences; punctuation-only words dropped; space before ; : ! ? , (resolve_alternatives.py)"
"$PY" resolve_alternatives.py --xml-dir Final_XML --report "$REPORTS/10b_resolve_alternatives.tsv"

step "10c nine-level sentences whose word rows are other words: word rows dropped (drop_mismatched_words.py)"
"$PY" drop_mismatched_words.py --xml-dir Final_XML --report "$REPORTS/10c_drop_mismatched_words.tsv"

# The word lists are split off before step 11, so that step 11 can give a word-list file its own conversion
# (the daily-conversation Bunun word lists take Bunun_94_113, their lesson files do not; card r15-bunun-hyphen).
step "10d word lists into their own files (split_word_lists.py)"
"$PY" split_word_lists.py --xml-dir Final_XML > "$REPORTS/10d_split_word_lists.log"

step "11 standard tier and PHON (standardize_and_phonology.py)"
"$PY" standardize_and_phonology.py --xml-dir Final_XML --formosanbank "$FB" --reports "$REPORTS/standardize" \
    --restores standard_restores.tsv glottal_pairs.tsv --python "$PY" > "$REPORTS/11_standardize_and_phonology.log"

step "12 drop fully unmapped original PHON (drop_unmapped_phon.py)"
"$PY" drop_unmapped_phon.py --final_xml_dir Final_XML > "$REPORTS/12_drop_unmapped_phon.log"

step "13 space around inline parentheticals (fix_parenthetical_spacing.py --apply)"
"$PY" fix_parenthetical_spacing.py --final_xml_dir Final_XML --apply > "$REPORTS/13_fix_parenthetical_spacing.log"

step "14 clean_xml again (now that the standard tier exists)"
"$PY" "$FB/QC/cleaning/clean_xml.py" --corpora_path Final_XML --warnings_dir "$REPORTS/clean_xml_2" \
    > "$REPORTS/14_clean_xml.log"

step "15 translation annotations (suppress_transl_annotations.py --apply)"
"$PY" "$FB/QC/cleaning/suppress_transl_annotations.py" --corpora_path Final_XML --apply \
    > "$REPORTS/15_suppress_transl_annotations.log"


step "16b recordings that belong to no sentence -> <name>_untranscribed.xml (untranscribed_companions.py)"
"$PY" untranscribed_companions.py --xml-dir Final_XML

step "16c swadesh_id on the learning vocabulary (add_swadesh_ids.py vocabulary.tsv)"
"$PY" add_swadesh_ids.py --xml-dir Final_XML --table vocabulary.tsv --formosanbank "$FB"

step "16d swadesh_id on the sentence sets (add_swadesh_sentences.py swadesh_sentences.tsv)"
"$PY" add_swadesh_sentences.py --xml-dir Final_XML --table swadesh_sentences.tsv --formosanbank "$FB"

# One XML declaration for every file: the minidom writers (ePark1and2.py, update_audio.py) write
# <?xml version="1.0" ?>, the lxml ones <?xml version='1.0' encoding='UTF-8'?>.
step "17 XML declaration, then Final_XML -> XML/"
"$PY" - <<'PYEOF'
import pathlib
n = 0
for p in pathlib.Path('Final_XML').rglob('*.xml'):
    b = p.read_bytes()
    if b.startswith(b'<?xml version="1.0" ?>'):
        p.write_bytes(b"<?xml version='1.0' encoding='UTF-8'?>" + b[len(b'<?xml version="1.0" ?>'):]); n += 1
print(f'XML declarations rewritten: {n}')
PYEOF
find "$CORPUS/XML" -name '*.xml' -delete
(cd Final_XML && find . -name '*.xml' -print0 | while IFS= read -r -d '' f; do
    mkdir -p "$CORPUS/XML/$(dirname "$f")"; mv "$f" "$CORPUS/XML/$f"; done)
find "$CORPUS/XML" -type d -empty -delete
rm -rf Final_XML Final_audio

step "18 provenance.json (POL-052: recorded, never checked)"
"$PY" - "$FB" "$CODEDOCS/provenance.json" <<'PYEOF'
import json, subprocess, sys, datetime
fb, out = sys.argv[1], sys.argv[2]
commit = subprocess.run(['git', '-C', fb, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
json.dump({'_note': 'The FormosanBank commit this corpus was built against (POL-052). Written by generate_xml.sh; '
                    'provenance only, nothing gates on it.',
           'formosanbank_commit': commit,
           'built': datetime.date.today().isoformat()}, open(out, 'w'), indent=2)
open(out, 'a').write('\n')
PYEOF

echo
echo "XML files: $(find "$CORPUS/XML" -name '*.xml' | wc -l)"
echo "reports: $REPORTS"
