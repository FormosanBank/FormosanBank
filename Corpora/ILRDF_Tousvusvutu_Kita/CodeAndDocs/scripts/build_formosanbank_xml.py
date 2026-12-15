from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse

from ilrdf_common import (
    CSV_FIELDS,
    PROCESSED_FILES,
    XML_NS,
    all_language_mapping_rows,
    compact_attr,
    family_prefix,
    filename_prefix,
    issue_short,
    load_config,
    mapped_language_slug,
    parse_args,
    read_csv,
    read_jsonl,
    sha256_text,
    text_hash,
    valid_xml_id,
    write_csv,
)
from source_ids import load_ids
from build_audio_manifest import load_reviewed_audio, load_unit_audio_pages


ROOT = Path(__file__).resolve().parents[2]
ET.register_namespace("xml", XML_NS)


# Maintainer, 2026-12-12 (licence card): "CC BY-NC 4.0".
COPYRIGHT = "CC BY-NC 4.0"

# A space between two Chinese characters (Han or full-width punctuation) is the
# printed page's line break or justification, not text. Maintainer, 2026-12-12:
# "Delete spaces between two Chinese characters in the build".
_CJK = "\u3001-\u303f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff01-\uff60\uffe0-\uffee"
_CJK_GAP = re.compile(f"(?<=[{_CJK}])[ \\t\u3000]+(?=[{_CJK}])")



def root_attribute(form):
    """The root as written in original_root: curly apostrophes straightened.

    FormosanBank's clean_xml.py straightens ’ and ‘ to ' in FORM text (POL-010) but
    not in attributes, so a root written with ’ would no longer match its own
    entry's FORM after cleaning (validate_xml V167, HARD). Maintainer's choice on
    the 2026-12-15 pre-port page: "Fix in this corpus's build".
    """
    return form.replace("\u2019", "'").replace("\u2018", "'")

def join_chinese(text: str) -> str:
    return _CJK_GAP.sub("", text)


# Sentence-level text fixes the maintainer ruled on the review page, one row per
# fix: the file, the tier (form = the Formosan FORM, zho = the Chinese TRANSL),
# the text to find, its replacement, and the maintainer's words. A row must
# match exactly once in its file, or the build stops: a fix never lands in the
# wrong place and never silently stops applying when the source text changes.
REVIEW_CORRECTIONS = ROOT / "CodeAndDocs/Metadata/review_text_corrections.csv"
TIER_KEYS = {"form": "formosan_unit_clean", "zho": "chinese_unit_clean"}


def load_review_corrections() -> dict[str, list[dict]]:
    by_file: dict[str, list[dict]] = defaultdict(list)
    for row in read_csv(REVIEW_CORRECTIONS):
        if row["tier"] not in TIER_KEYS or not row["find"] or not row["maintainer_words"]:
            raise ValueError(f"malformed review correction: {row}")
        by_file[row["file"]].append(row)
    return by_file


def apply_review_corrections(file_stem: str, units: list[dict], rows: list[dict]) -> None:
    for row in rows:
        key = TIER_KEYS[row["tier"]]
        # The Chinese is matched as written to the XML (spaces between Chinese
        # characters already deleted), since that is the text the review showed.
        view = join_chinese if key == "chinese_unit_clean" else (lambda text: text)
        hits = [unit for unit in units if row["find"] in view(unit.get(key) or "")]
        if len(hits) != 1 or view(hits[0][key]).count(row["find"]) != 1:
            raise ValueError(f"review correction does not match exactly once in {file_stem}: {row['card']} {row['find']!r}")
        hits[0][key] = view(hits[0][key]).replace(row["find"], row["replace"], 1)


# The language label printed on every article (e.g. "kari Truku 太魯閣語") as a
# sentence of its own, for the articles whose label the extraction did not make
# into one. Each row gives the label as printed, read on the page, and the
# sentence it goes before (empty: at the end), matched on that sentence's whole
# Formosan text. Maintainer, 2026-12-13 (card r10-labels): "Every article gets
# its label as a sentence, as printed". One row is a credit role word printed
# under a label (Yami "nimapeyvalyow sya 譯者"), kept here because the label it
# follows exists only from this step on: card r8-roles, "Add all eight"
# (2026-12-14).
LABEL_SENTENCES = ROOT / "CodeAndDocs/Metadata/label_sentences.csv"


def load_label_sentences() -> dict[str, list[dict]]:
    by_file: dict[str, list[dict]] = defaultdict(list)
    for row in read_csv(LABEL_SENTENCES):
        if not row["form"] or not row["zho"] or not row["maintainer_words"]:
            raise ValueError(f"malformed label sentence: {row}")
        by_file[row["file"]].append(row)
    return by_file


def insert_ruled_sentences(file_stem: str, article: dict, units: list[dict], rows: list[dict], kind: str) -> None:
    """Insert reviewed sentences (language labels, text typed from pictures) before
    the sentence each row names; rows naming the same sentence keep their order."""
    for number, row in enumerate(rows, 1):
        # A label must be new as a Formosan text; a picture line only as a pair,
        # since a table header can repeat a heading's Formosan with other Chinese.
        clash = (lambda unit: unit["formosan_unit_clean"] == row["form"]) if kind == "label" else (
            lambda unit: unit["formosan_unit_clean"] == row["form"] and unit.get("chinese_unit_clean") == row["zho"])
        if any(clash(unit) for unit in units):
            raise ValueError(f"{kind} sentence already present in {file_stem}: {row['form']!r}")
        if row["before"]:
            spots = [i for i, unit in enumerate(units) if unit["formosan_unit_clean"] == row["before"] and not unit.get("variant_of")]
            if len(spots) != 1:
                raise ValueError(f"{kind} position does not match exactly once in {file_stem}: {row['before']!r}")
            spot = spots[0]
        else:
            spot = len(units)
        neighbour = units[min(spot, len(units) - 1)]
        page = row.get("page") or neighbour["page_number_start"]
        units.insert(spot, {
            "unit_id": f"{article['article_id']}_{kind}{number}", "article_id": article["article_id"],
            "issue_id": article["issue_id"], "unit_type": {"label": "language_label", "picture": "picture_text"}[kind],
            "alignment_confidence": "reviewed",
            "formosan_unit_clean": row["form"], "chinese_unit_clean": row["zho"], "english_unit_clean_if_present": "",
            "form_component_ids": [], "translation_component_ids": [], "variant_of": "", "source_notes": "",
            "form_alternates": [], "translation_alternates": [], "words": [],
            "page_number_start": page, "page_number_end": page,
            "source_page_urls": "", "source_block_ids": "",
        })
    for order, unit in enumerate(units, 1):
        unit["unit_order"] = order


def insert_label_sentences(file_stem: str, article: dict, units: list[dict], rows: list[dict]) -> None:
    insert_ruled_sentences(file_stem, article, units, rows, "label")


# Whole-sentence corrections from the review page: a sentence rewritten (set),
# removed (delete), a new sentence placed after or before one (insert_after,
# insert_before), or a sentence moved to print order (move_after, move_before).
# Each row names its sentence by the Formosan and Chinese the review showed (as
# written to the XML), which must match exactly one sentence of the file; every
# set/insert/delete row is matched before any is applied, so two sentences can
# trade text. Move rows run last, in file order, and name both sentences by
# their text after the other rows: the one to move (match_form, match_zho) and
# the one it goes after or before (form, zho). Maintainer, 2026-12-14: see each
# row's card and maintainer_words.
REVIEW_SENTENCE_EDITS = ROOT / "CodeAndDocs/Metadata/review_sentence_edits.csv"


EDIT_ACTIONS = ("set", "delete", "insert_after", "insert_before", "move_after", "move_before")
MOVE_ACTIONS = ("move_after", "move_before")


def load_sentence_edits() -> dict[str, list[dict]]:
    by_file: dict[str, list[dict]] = defaultdict(list)
    for row in read_csv(REVIEW_SENTENCE_EDITS):
        if row["action"] not in EDIT_ACTIONS or not row["match_form"] or not row["maintainer_words"]:
            raise ValueError(f"malformed sentence edit: {row}")
        if row["action"] != "delete" and not row["form"]:
            raise ValueError(f"sentence edit leaves no Formosan: {row}")
        by_file[row["file"]].append(row)
    return by_file


def apply_sentence_edits(file_stem: str, article: dict, units: list[dict], rows: list[dict]) -> None:
    def shown(unit: dict) -> tuple[str, str]:
        return join_chinese(unit["formosan_unit_clean"]), join_chinese(unit.get("chinese_unit_clean") or "")
    def only(form: str, zho: str, row: dict) -> dict:
        hits = [unit for unit in units if shown(unit) == (form, zho)]
        if len(hits) != 1:
            raise ValueError(f"sentence edit matches {len(hits)} sentences in {file_stem}: {row['card']} {form[:60]!r}")
        return hits[0]
    moves = [row for row in rows if row["action"] in MOVE_ACTIONS]
    rows = [row for row in rows if row["action"] not in MOVE_ACTIONS]
    targets = [only(row["match_form"], row["match_zho"], row) for row in rows]
    for row, unit in zip(rows, targets):
        if row["action"] == "set":
            unit["formosan_unit_clean"], unit["chinese_unit_clean"] = row["form"], row["zho"]
    inserted: dict[int, int] = defaultdict(int)
    for number, (row, anchor) in enumerate(zip(rows, targets), 1):
        if row["action"] not in ("insert_after", "insert_before"):
            continue
        # Several rows after one sentence keep their order; a row before one
        # goes straight before it, after any earlier row before it.
        spot = next(i for i, unit in enumerate(units) if unit is anchor)
        if row["action"] == "insert_after":
            spot += 1 + inserted[id(anchor)]
            inserted[id(anchor)] += 1
        units.insert(spot, {
            "unit_id": f"{article['article_id']}_edit{number}", "article_id": article["article_id"],
            "issue_id": article["issue_id"], "unit_type": "review_split", "alignment_confidence": "reviewed",
            "formosan_unit_clean": row["form"], "chinese_unit_clean": row["zho"], "english_unit_clean_if_present": "",
            "form_component_ids": [], "translation_component_ids": [], "variant_of": "", "source_notes": "",
            "form_alternates": [], "translation_alternates": [], "words": [],
            "page_number_start": anchor["page_number_start"], "page_number_end": anchor["page_number_end"],
            "source_page_urls": anchor.get("source_page_urls", ""), "source_block_ids": "",
        })
    doomed = {id(unit) for row, unit in zip(rows, targets) if row["action"] == "delete"}
    units[:] = [unit for unit in units if id(unit) not in doomed]
    for row in moves:
        mover = only(row["match_form"], row["match_zho"], row)
        anchor = only(row["form"], row["zho"], row)
        if mover is anchor:
            raise ValueError(f"sentence moved relative to itself in {file_stem}: {row['match_form'][:60]!r}")
        units.remove(mover)
        spot = next(i for i, unit in enumerate(units) if unit is anchor)
        units.insert(spot + (row["action"] == "move_after"), mover)
    for order, unit in enumerate(units, 1):
        unit["unit_order"] = order


# Exercise blanks "( )" filled from the answer printed on the page, with the
# note the Kita blanks carry. Maintainer, 2026-12-14 (card r17-bunun-blanks):
# "Fill them from the printed answers, as in Kita". Each row names its sentence
# by the Formosan and Chinese after the sentence edits, which must match exactly
# one sentence holding exactly one blank.
EXERCISE_FILLS = ROOT / "CodeAndDocs/Metadata/exercise_fills.csv"
BLANK = "( )"


def load_exercise_fills() -> dict[str, list[dict]]:
    by_file: dict[str, list[dict]] = defaultdict(list)
    for row in read_csv(EXERCISE_FILLS):
        if not row["match_form"] or not row["answer"] or not row["notes"] or not row["maintainer_words"]:
            raise ValueError(f"malformed exercise fill: {row}")
        by_file[row["file"]].append(row)
    return by_file


# A row with filled_form is a quiz sentence whose blank the scrape lost altogether
# (no "( )" left): filled_form is the sentence with the answer where the page
# prints the blank, and taking the answer out of it must give back the scraped
# sentence. Maintainer, 2026-12-15 (card acc-quiz-blanks): "Fill every blank from
# its printed answer and fix the order (shown to me first)".
def _without_answer(text: str, answer: str) -> str:
    return re.sub(r"\s+([.,!?])", r"\1", " ".join(text.replace(answer, "", 1).split()))


def apply_exercise_fills(file_stem: str, units: list[dict], rows: list[dict]) -> None:
    for row in rows:
        hits = [unit for unit in units if (join_chinese(unit["formosan_unit_clean"]), join_chinese(unit.get("chinese_unit_clean") or "")) == (row["match_form"], row["match_zho"])]
        filled = row.get("filled_form") or ""
        if filled:
            if len(hits) != 1 or BLANK in hits[0]["formosan_unit_clean"] or filled.count(row["answer"]) != 1 \
                    or _without_answer(filled, row["answer"]) != " ".join(hits[0]["formosan_unit_clean"].split()):
                raise ValueError(f"lost-blank fill does not fit its sentence in {file_stem}: {row['match_form'][:60]!r}")
            hits[0]["formosan_unit_clean"] = filled
        else:
            if len(hits) != 1 or hits[0]["formosan_unit_clean"].count(BLANK) != 1:
                raise ValueError(f"exercise fill matches {len(hits)} sentences (or not one blank) in {file_stem}: {row['match_form'][:60]!r}")
            hits[0]["formosan_unit_clean"] = hits[0]["formosan_unit_clean"].replace(BLANK, row["answer"])
        hits[0]["source_notes"] = row["notes"]


# Stretches printed in a different order from the scrape, put in print order.
# Maintainer, 2026-12-14 (card r16-print-order): "Put all seven in print order,
# as listed". One row per file: the stretch's source unit ids in print order and
# a hash of their texts; the units take the stretch's positions in that order.
# (Unit ids, not text: a practice word can repeat a quiz word letter for letter.)
PRINT_ORDER = ROOT / "CodeAndDocs/Metadata/print_order.csv"


def load_print_order() -> dict[str, list[dict]]:
    by_file: dict[str, list[dict]] = defaultdict(list)
    for row in read_csv(PRINT_ORDER):
        if not row["unit_ids"] or not row["texts_sha256"] or not row["maintainer_words"]:
            raise ValueError(f"malformed print-order row: {row}")
        by_file[row["file"]].append(row)
    return by_file


def apply_print_order(file_stem: str, units: list[dict], rows: list[dict]) -> None:
    for row in rows:
        wanted = row["unit_ids"].split()
        spots = []
        for unit_id in wanted:
            hits = [i for i, unit in enumerate(units) if unit["unit_id"] == unit_id]
            if len(hits) != 1:
                raise ValueError(f"print-order unit {unit_id} found {len(hits)} times in {file_stem}")
            spots.append(hits[0])
        ordered = [units[i] for i in spots]
        text = "\n".join(join_chinese(u["formosan_unit_clean"]) + "\t" + join_chinese(u.get("chinese_unit_clean") or "") for u in ordered)
        if sha256_text(text) != row["texts_sha256"]:
            raise ValueError(f"print-order stretch in {file_stem} no longer reads as recorded")
        for spot, unit in zip(sorted(spots), ordered):
            units[spot] = unit
    for order, unit in enumerate(units, 1):
        unit["unit_order"] = order


# A space after every comma in the Formosan text, except between two digits
# (3,400). Maintainer, 2026-12-14, picture-text page card p18: "Always have a
# space after a comma"; card r12-comma-space: "Add the space everywhere (all of
# these)". Not before a second comma (aniamin,, as printed) or a closing
# quotation mark (siyakayay,” nikasaditan): card r13-comma-quotes, "Fix these
# three as shown" (2026-12-14).
_COMMA_NO_SPACE = re.compile(r",(?=\S)(?!,)(?!”(?:\s|$))")


def space_after_commas(text: str) -> str:
    return _COMMA_NO_SPACE.sub(
        lambda m: "," if m.string[m.start() - 1:m.start()].isdigit() and m.string[m.end():m.end() + 1].isdigit() else ", ", text)


# Formosan and Chinese printed only inside five pictures of toʉsvʉsvʉtʉ 1 (two
# diagrams, two tables, a list), typed from the page scans and reviewed line by
# line. Each row gives the line as it goes in, the printed page, how it was typed
# and the sentence it goes before. Maintainer, 2026-12-13 (card r10-pictures-only):
# "Type them in from the scans (review page first)"; review page, 2026-12-14: see
# each row's maintainer_words.
PICTURE_SENTENCES = ROOT / "CodeAndDocs/Metadata/picture_text_sentences.csv"


def load_picture_sentences() -> dict[str, list[dict]]:
    by_file: dict[str, list[dict]] = defaultdict(list)
    for row in read_csv(PICTURE_SENTENCES):
        if not row["form"] or not row["zho"] or not row["before"] or not row["maintainer_words"]:
            raise ValueError(f"malformed picture sentence: {row}")
        by_file[row["file"]].append(row)
    return by_file


# English for toʉsvʉsvʉtʉ 3 and 4, from ILRDF's English editions, paired with each
# sentence through its Chinese (the English is translated from the Chinese). Each
# row names the sentence and repeats its Formosan and Chinese as written to the
# XML; the build stops if either differs, so a pairing never lands on a changed or
# renumbered sentence, and stops if a row is not used. Charts, organisation charts
# and other graphics have no rows: maintainer, 2026-12-14, "Tables and box labels
# are fine. No charts, org charts, or graphics."
ENGLISH_TRANSLATIONS = ROOT / "CodeAndDocs/Metadata/english_translations.csv"


def load_english_translations() -> dict[str, dict]:
    by_id: dict[str, dict] = {}
    for row in read_csv(ENGLISH_TRANSLATIONS):
        if not row["eng"] or not row["maintainer_words"] or row["sentence_id"] in by_id:
            raise ValueError(f"malformed or repeated English row: {row}")
        by_id[row["sentence_id"]] = row
    return by_id


def apply_english(unit: dict, sentence_id: str, row: dict) -> None:
    form = join_chinese(unit["formosan_unit_clean"])
    zho = join_chinese(unit.get("chinese_unit_clean") or "")
    if form != row["form"] or zho != row["zho"]:
        raise ValueError(f"English row no longer matches its sentence {sentence_id}: expected {row['zho']!r}, found {zho!r}")
    if unit.get("english_unit_clean_if_present"):
        raise ValueError(f"{sentence_id} already has English: {unit['english_unit_clean_if_present']!r}")
    unit["english_unit_clean_if_present"] = row["eng"]
    unit["english_notes"] = row["eng_notes"]


def citation_for(article: dict, issue: dict, source_url: str, retrieval_date: str) -> str:
    family = article["source_family"]
    year = issue.get("publication_year") or article.get("publication_year") or ""
    title = article.get("article_title_chinese") or issue.get("issue_title_chinese") or article["article_id"]
    issue_no = issue.get("issue_number") or article.get("issue_number") or ""
    if family == "kita":
        return f"ILRDF. {year}. {title}. 《Kita!說族語》第{issue_no}期."
    if family == "ilrdf_news_excerpt":
        return f"ILRDF. {year or retrieval_date[:4]}. {title}."
    return f"ILRDF. {year}. {title}. 《toʉsvʉsvʉtʉ》第{issue_no}期."


def bibtex_for(article: dict, issue: dict, source_url: str) -> str:
    key = valid_xml_id(f"{family_prefix(article['source_family'])}_{issue_short(article['issue_id'])}_{article.get('article_order', '')}")
    year = issue.get("publication_year") or ""
    title = article.get("article_title_chinese") or issue.get("issue_title_chinese") or article["article_id"]
    return compact_attr(
        f"@misc{{{key}, author = {{{{ILRDF}}}}, title = {{{{{title}}}}}, year = {{{year}}}}}"
    )


def source_label(family: str) -> str:
    if family == "tousvusvutu":
        return "ILRDF toʉsvʉsvʉtʉ magazine"
    if family == "kita":
        return "ILRDF Kita!說族語"
    if family == "ilrdf_news_excerpt":
        return "ILRDF news excerpt"
    return f"ILRDF {family}"


def source_attr(family: str, issue_id: str, issue: dict, article: dict) -> str:
    return compact_attr(
        f"{source_label(family)}; source_family={family}; issue={issue_id}; no={issue.get('issue_number', article.get('issue_number', ''))}; "
        f"pages={article.get('page_start')}-{article.get('page_end')}; article={article.get('article_id', '')}"
    )


def raw_paths_for_unit(unit: dict, pages_rows: list[dict]) -> list[str]:
    issue_id = unit["issue_id"]
    start = int(unit["page_number_start"] or 0)
    end = int(unit["page_number_end"] or start)
    paths = []
    for row in pages_rows:
        if row.get("issue_id") != issue_id:
            continue
        try:
            page = int(row.get("page_number") or 0)
        except ValueError:
            continue
        if start <= page <= end and row.get("raw_html_path"):
            paths.append(row["raw_html_path"])
    return sorted(set(paths))


def parse_int(value) -> int | None:
    try:
        if value in {None, ""}:
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def parse_page_span(value: str) -> tuple[int | None, int | None]:
    value = (value or "").strip()
    if not value:
        return None, None
    if "-" in value:
        left, right = value.split("-", 1)
        start = parse_int(left)
        end = parse_int(right)
        return start, end or start
    page = parse_int(value)
    return page, page


def spans_overlap(a_start: int | None, a_end: int | None, b_start: int | None, b_end: int | None) -> bool:
    if a_start is None or b_start is None:
        return False
    a_end = a_end or a_start
    b_end = b_end or b_start
    return max(a_start, b_start) <= min(a_end, b_end)


def audio_rows_by_article() -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = defaultdict(list)
    for row in load_reviewed_audio():
        article_id = row.get("article_id_if_known")
        if article_id:
            out[article_id].append(row)
    for rows in out.values():
        rows.sort(key=lambda row: (parse_page_span(row.get("page_number_if_known", ""))[0] or 0, row.get("audio_id", "")))
    return out


def audio_for_unit(article_audio: list[dict], unit: dict, reviewed_pages: list[int] | None = None) -> list[dict]:
    if unit.get("variant_of"):
        return []
    unit_start = parse_int(unit.get("page_number_start"))
    unit_end = parse_int(unit.get("page_number_end")) or unit_start
    unit_pages = reviewed_pages if reviewed_pages is not None else list(range(unit_start, unit_end + 1))
    matched = []
    seen = set()
    page_audio_files = defaultdict(set)
    for row in article_audio:
        page_audio_files[parse_page_span(row["page_number_if_known"])].add(row["source_url"])
    for row in article_audio:
        audio_start, audio_end = parse_page_span(row.get("page_number_if_known", ""))
        if not any(spans_overlap(page, page, audio_start, audio_end) for page in unit_pages):
            continue
        if len(page_audio_files[(audio_start, audio_end)]) > 1:
            continue
        key = (row.get("local_path"), row.get("source_url"))
        if key in seen:
            continue
        seen.add(key)
        matched.append(row)
    return matched


TRACK_NUMBER = re.compile(r"(\d+)-(\d+)")
TRACK_FIELDS = ["xml_file", "text_id", "audio_file", "order", "audio_id", "page", "display_name", "source_url", "local_path", "sha256", "duration_seconds"]


def article_tracks(audio_rows: list[dict]) -> dict[str, list[dict]]:
    """Each article's page recordings in reading order: page, then printed track number.

    Maintainer, 2026-12-12 (page audio card): "Combine the MP3s for a single
    article into a single, XML-level audio file." Track labels are printed as
    "004-1_1114.mp3" (page 4, track 1), "P6.mp3" or "替代原先090-1.mp3".
    """
    controls = json.loads((ROOT / "CodeAndDocs/Source/audio_controls.json").read_text())
    names = {row["audio_id"]: row["display_name"] or "" for row in controls["reviewed_records"]}
    by_article: dict[str, list[dict]] = defaultdict(list)
    seen: set[tuple[str, str]] = set()
    for row in sorted(audio_rows, key=lambda r: r["audio_id"]):
        key = (row["article_id_if_known"], row["source_url"])
        if key in seen:  # one asset behind two reader controls
            continue
        seen.add(key)
        by_article[row["article_id_if_known"]].append(row)

    def order(row: dict) -> tuple[int, int, str]:
        page = parse_page_span(row["page_number_if_known"])[0] or 0
        match = TRACK_NUMBER.search(names.get(row["audio_id"], ""))
        return page, int(match.group(2)) if match else 1, row["audio_id"]

    return {article: sorted(rows, key=order) for article, rows in by_article.items()}


def audio_attrs(row: dict) -> dict:
    local = row.get("local_path", "")
    source_url = row.get("source_url", "")
    filename = Path(local).name if local else Path(urlparse(source_url).path).name
    attrs = {}
    if filename:
        attrs["file"] = filename
    if source_url:
        attrs["url"] = source_url
    return attrs


def file_sentence_ids(file_stem: str, article_units: list[dict]) -> dict[str, str]:
    """Number one file's sentences <file stem>_U001, _U002, ... in document order.

    An optional reading (variant_of) takes its base sentence's id plus -opt,
    -opt3, ... in document order, so it never consumes a number.
    Maintainer, 2026-12-12: "Renumber every sentence id to match its file
    before porting" -- "This isn't a published corpus, so we don't need to
    worry about stable IDs yet."
    """
    units = sorted(article_units, key=lambda u: int(u["unit_order"]))
    by_component = {component: unit for unit in units for component in unit["form_component_ids"]}
    ids: dict[str, str] = {}
    number = 0
    for unit in units:
        if not unit.get("variant_of"):
            number += 1
            ids[unit["unit_id"]] = f"{file_stem}_U{number:03}"
    readings: dict[str, int] = defaultdict(int)
    for unit in units:
        if not unit.get("variant_of"):
            continue
        base = by_component.get(unit["variant_of"])
        if base is None or base.get("variant_of") or base["unit_id"] not in ids:
            raise ValueError(f"optional reading has no base in its file: {unit['unit_id']}")
        base_id = ids[base["unit_id"]]
        readings[base_id] += 1
        count = readings[base_id] + 1
        ids[unit["unit_id"]] = base_id + ("-opt" if count == 2 else f"-opt{count}")
    if len(set(ids.values())) != len(ids):
        raise ValueError(f"duplicate sentence identifiers in {file_stem}")
    return ids


# toʉsvʉsvʉtʉ prints its section names in Tsou on the pages of articles in every
# language ("’oyona yahioa 工作站" in a Bunun article). They are Tsou, so they are
# not filed in the article; each issue gets one Tsou text holding every printed
# occurrence, in page order. Maintainer, 2026-12-14 (card r6-tsou-names): "One
# Tsou text per issue, every occurrence". One row per printed line; a row whose
# line no longer reads as recorded stops the build.
TSOU_SECTION_NAMES = ROOT / "CodeAndDocs/Metadata/tsou_section_names.csv"


def tsou_section_name_texts(config: dict, out_dir: Path, retrieval_date: str) -> list[tuple[Path, dict, list[dict]]]:
    blocks = {b["block_id"]: b for b in read_jsonl(ROOT / "CodeAndDocs/Source/blocks.jsonl")}
    by_issue: dict[str, list[dict]] = defaultdict(list)
    for row in read_csv(TSOU_SECTION_NAMES):
        block = blocks.get(row["block_id"])
        if block is None or sha256_text(block["clean_text"]) != row["block_sha256"]:
            raise ValueError(f"Tsou section name no longer matches its printed line: {row['block_id']}")
        # The Chinese is printed beside the Tsou name, or (issue 1: running headers
        # print the Tsou name alone) on the contents page, named in zho_block_id.
        zho_block = blocks.get(row.get("zho_block_id") or row["block_id"])
        if zho_block is None:
            raise ValueError(f"Tsou section name row names a missing Chinese block: {row}")
        if row["form"] not in block["clean_text"] or row["zho"] not in zho_block["clean_text"] or not row["maintainer_words"]:
            raise ValueError(f"malformed Tsou section name row: {row}")
        by_issue[row["issue_id"]].append(row)
    texts = []
    for issue_id, rows in sorted(by_issue.items()):
        issue = config.get("issues", {}).get(issue_id, {})
        family = issue.get("source_family", "tousvusvutu")
        pages = [int(row["page"]) for row in rows]
        article = {
            "article_id": f"tsvt_{issue_short(issue_id)}_000", "source_family": family, "issue_id": issue_id,
            "issue_number": issue.get("issue_number", ""), "article_order": 0, "article_title_chinese": "",
            "page_start": min(pages), "page_end": max(pages),
        }
        source_url = issue.get("e_book_root_url", "")
        out_path = out_dir / "Tsou" / f"{filename_prefix(family)}_{issue_short(issue_id)}_000_tsou.xml"
        attrs = {
            "id": out_path.stem,
            "citation": citation_for(article, issue, source_url, retrieval_date),
            "BibTeX_citation": bibtex_for(article, issue, source_url),
            "copyright": COPYRIGHT,
            f"{{{XML_NS}}}lang": "tsu",
            "source": source_attr(family, issue_id, issue, article),
            "dialect": "Tsou",
        }
        texts.append((out_path, attrs, rows))
    return texts


# The magazines print a vocabulary box (單字銀行, 本篇詞彙) after many articles.
# Its entries leave the article and go into one dictionary file (POL-065,
# dictionary="yes") per language and dialect, both magazines together.
# Maintainer: "Move the vocabulary-box entries into dictionary files" (card
# r5-dict-scope, 2026-12-12); "One file per language and dialect" (r6-dict-dialect)
# and "Both magazines in one file" (r6-dict-magazine, 2026-12-14); which boxes:
# "How about just the 12 runs that follow a vocabulary heading. Then you don't
# need to run it by me." (r15-dict-inventory, 2026-12-14). One row per printed
# entry, in the box's printed order, keyed on the source unit id; the build stops
# if that unit's text no longer reads as recorded.
VOCABULARY_BOXES = ROOT / "CodeAndDocs/Metadata/vocabulary_boxes.csv"
VOCABULARY_PREFIX = "ILRDF_Vocabulary_"


def load_vocabulary_boxes() -> dict[str, list[dict]]:
    by_file: dict[str, list[dict]] = defaultdict(list)
    for row in read_csv(VOCABULARY_BOXES):
        if not row["dictionary"].startswith(VOCABULARY_PREFIX) or not row["form"] or not row["zho"] or not row["maintainer_words"]:
            raise ValueError(f"malformed vocabulary-box row: {row}")
        by_file[row["article_file"]].append(row)
    return by_file


def take_vocabulary_entries(file_stem: str, units: list[dict], rows: list[dict]) -> list[tuple[dict, dict]]:
    taken = []
    for row in rows:
        hits = [unit for unit in units if unit["unit_id"] == row["unit_id"]]
        if len(hits) != 1:
            raise ValueError(f"vocabulary entry {row['unit_id']} found {len(hits)} times in {file_stem}")
        unit = hits[0]
        shown = (join_chinese(unit["formosan_unit_clean"]), join_chinese(unit.get("chinese_unit_clean") or ""))
        if shown != (row["form"], row["zho"]):
            raise ValueError(f"vocabulary entry {row['unit_id']} no longer reads as recorded: {shown!r}")
        taken.append((row, unit))
    gone = {id(unit) for _row, unit in taken}
    units[:] = [unit for unit in units if id(unit) not in gone]
    for order, unit in enumerate(units, 1):
        unit["unit_order"] = order
    return taken


# Kita 3 prints part of each vocabulary word in colour: the root. Maintainer,
# 2026-12-14 (card r16-roots): "Record the coloured part as each entry's root".
# One row per entry: the word as printed with the coloured letters in brackets
# (two pieces around an infix are joined), and that root. POL-065: a wholly
# coloured word is its own root; a root that is another entry of the same file
# points to it; any other root gets an S of its own with a FORM and no TRANSL,
# placed after the entries, in order of first use.
VOCABULARY_ROOTS = ROOT / "CodeAndDocs/Metadata/vocabulary_roots.csv"


def load_vocabulary_roots() -> dict[tuple[str, str, str], dict]:
    out = {}
    for row in read_csv(VOCABULARY_ROOTS):
        printed = row["printed_colour"]
        if printed.replace("[", "").replace("]", "") != row["form"] or "".join(re.findall(r"\[([^\]]+)\]", printed)) != row["original_root"] or not row["maintainer_words"]:
            raise ValueError(f"malformed vocabulary root row: {row}")
        out[(row["article_file"], row["box_order"], row["form"])] = row
    return out


# Maintainer, 2026-12-14 (card r16-senses): "Split the Chinese at 、 into separate
# translations" -- in the dictionary files, each gloss of a Chinese translation
# listed with 、 is its own TRANSL, all but the first ver="alt" (POL-025). The
# English stays as printed.
def split_chinese_senses(unit: dict) -> dict:
    senses = [part.strip() for part in (unit.get("chinese_unit_clean") or "").split("、")]
    if len(senses) < 2:
        return unit
    if not all(senses):
        raise ValueError(f"empty gloss in a Chinese translation: {unit['chinese_unit_clean']!r}")
    return dict(unit, chinese_unit_clean=senses[0],
                translation_alternates=[{"language": "zho", "text": sense} for sense in senses[1:]] + list(unit.get("translation_alternates", [])))


def sentence_element(unit: dict, sentence_id: str) -> ET.Element:
    sentence = ET.Element("S", {"id": sentence_id})
    attrs = {"kindOf": "original"}
    if unit.get("source_notes"):
        attrs["notes"] = unit["source_notes"]
    # Maintainer, 2026-12-13 (card r10-cjk-form-spaces): "Apply the rule to the
    # Formosan tier too" -- the round-2 Chinese-space rule, on Chinese printed
    # inside a Formosan sentence.
    ET.SubElement(sentence, "FORM", attrs).text = join_chinese(unit["formosan_unit_clean"])
    for alternate in unit.get("form_alternates", []):
        ET.SubElement(sentence, "FORM", {"kindOf": "original", "ver": "alt"}).text = join_chinese(alternate)
    for language, key in (("zho", "chinese_unit_clean"), ("eng", "english_unit_clean_if_present")):
        if unit.get(key):
            transl_attrs = {f"{{{XML_NS}}}lang": language}
            if language == "eng" and unit.get("english_notes"):
                transl_attrs["notes"] = unit["english_notes"]
            ET.SubElement(sentence, "TRANSL", transl_attrs).text = join_chinese(unit[key]) if language == "zho" else unit[key]
    for alternate in unit.get("translation_alternates", []):
        text = join_chinese(alternate["text"]) if alternate["language"] == "zho" else alternate["text"]
        ET.SubElement(sentence, "TRANSL", {f"{{{XML_NS}}}lang": alternate["language"], "ver": "alt"}).text = text
    for number, word in enumerate(unit.get("words", []), 1):
        word_id = f"{sentence_id}W{number}"
        node = ET.SubElement(sentence, "W", {"id": word_id})
        ET.SubElement(node, "FORM", {"kindOf": "original"}).text = word["form"]
        if word.get("translation"):
            ET.SubElement(node, "TRANSL", {f"{{{XML_NS}}}lang": "zho", "kindOf": "original"}).text = join_chinese(word["translation"])
        for position, morph in enumerate(word.get("morphemes", []), 1):
            child = ET.SubElement(node, "M", {"id": f"{word_id}M{position}"})
            ET.SubElement(child, "FORM", {"kindOf": "original"}).text = morph["form"]
            if morph.get("translation"):
                ET.SubElement(child, "TRANSL", {f"{{{XML_NS}}}lang": "zho", "kindOf": "original"}).text = join_chinese(morph["translation"])
    return sentence


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    out_dir = ROOT / config["xml"]["output_dir"]
    articles = {a["article_id"]: a for a in read_jsonl(PROCESSED_FILES["articles"])}
    units = read_jsonl(PROCESSED_FILES["aligned"])
    pages_rows = read_csv(PROCESSED_FILES["pages"])
    xml_config = config.get("xml", {})
    include_audio = bool(xml_config.get("include_audio_tags", False))
    include_source_families = set(xml_config.get("include_source_families", []))
    by_article: dict[str, list[dict]] = defaultdict(list)
    for unit in units:
        article = articles[unit["article_id"]]
        if include_source_families and article["source_family"] not in include_source_families:
            continue
        if not unit.get("formosan_unit_clean") or not article.get("ISO_639_3") or not article.get("FormosanBank_language_name"):
            raise ValueError(f"incomplete source unit or language: {unit['unit_id']}")
        by_article[unit["article_id"]].append(unit)
    included_units = [unit for group in by_article.values() for unit in group]
    # load_ids still refuses source text that changed since review; its stored
    # sentence ids are no longer written (see file_sentence_ids).
    _reviewed_text_ids, _reviewed_sentence_ids = load_ids(included_units)
    audio_pages = load_unit_audio_pages(included_units)
    audio_by_article = audio_rows_by_article()
    tracks_by_article = article_tracks(load_reviewed_audio()) if include_audio else {}
    controls = json.loads((ROOT / "CodeAndDocs/Source/audio_controls.json").read_text())
    display_names = {row["audio_id"]: row["display_name"] or "" for row in controls["reviewed_records"]}
    track_rows = []
    xml_index = []
    corrections = load_review_corrections()
    corrected_files = set()
    sentence_edits = load_sentence_edits()
    edited_files = set()
    labels = load_label_sentences()
    labelled_files = set()
    pictures = load_picture_sentences()
    pictured_files = set()
    english = load_english_translations()
    english_used = set()
    print_order = load_print_order()
    exercise_fills = load_exercise_fills()
    filled_files = set()
    ordered_files = set()
    vocabulary = load_vocabulary_boxes()
    vocabulary_files = set()
    dictionaries: dict[str, list[dict]] = defaultdict(list)
    outputs = {}
    retrieval_date = config.get("retrieval_date", "2026-05-14")

    def index_row(file_rel: str, text_id: str, s_id: str, article: dict, unit: dict, granularity: str = "") -> dict:
        form_text = unit["formosan_unit_clean"]
        raw_paths = raw_paths_for_unit(unit, pages_rows)
        lang_name = article["FormosanBank_language_name"]
        return {
            "xml_file": file_rel,
            "text_id": text_id,
            "sentence_id": s_id,
            "source_family": article["source_family"],
            "issue_id": article["issue_id"],
            "issue_number": article.get("issue_number", ""),
            "article_id": article["article_id"],
            "unit_id": unit["unit_id"],
            "page_number_start": unit["page_number_start"],
            "page_number_end": unit["page_number_end"],
            "language_variety_label_raw": article.get("language_variety_label_raw", ""),
            "FormosanBank_language_name": lang_name,
            "iso_639_3": article["ISO_639_3"],
            "dialect": article.get("dialect_attribute_value", ""),
            "article_title_formosan": article.get("article_title_formosan", ""),
            "article_title_chinese": article.get("article_title_chinese", ""),
            "source_page_urls": unit.get("source_page_urls", ""),
            "source_block_ids": unit["source_block_ids"],
            "source_input_path": "CodeAndDocs/Source/blocks.jsonl",
            "audio_source_pages": "|".join(str(page) for page in audio_pages.get(unit["unit_id"], range(int(unit["page_number_start"]), int(unit["page_number_end"]) + 1))),
            "raw_html_paths": "|".join(raw_paths),
            "alignment_granularity": granularity or unit.get("unit_type", ""),
            "formosan_sha256": text_hash(form_text),
            "chinese_sha256": text_hash(unit["chinese_unit_clean"]) if unit.get("chinese_unit_clean") else "",
            "english_sha256_if_any": text_hash(unit["english_unit_clean_if_present"]) if unit.get("english_unit_clean_if_present") else "",
            "pair_sha256": sha256_text(form_text + "\n---\n" + unit["chinese_unit_clean"]) if unit.get("chinese_unit_clean") else text_hash(form_text),
            "parse_confidence": unit.get("alignment_confidence", ""),
        }

    for article_id, article_units in sorted(by_article.items()):
        article = articles[article_id]
        iso = article["ISO_639_3"]
        lang_name = article["FormosanBank_language_name"]
        article_units.sort(key=lambda u: int(u["unit_order"]))
        family = article["source_family"]
        issue_id = article["issue_id"]
        issue = config.get("issues", {}).get(issue_id, {})
        source_url = (article.get("source_page_urls", "").split("|")[0] or issue.get("e_book_root_url") or config.get("source_families", {}).get(family, {}).get("index_url", ""))
        slug = mapped_language_slug(article.get("language_variety_label_raw", ""), lang_name, article.get("dialect_attribute_value", ""))
        out_path = out_dir / lang_name / f"{filename_prefix(family)}_{issue_short(issue_id)}_{int(article.get('article_order') or 0):03}_{slug}.xml"
        # Maintainer, 2026-12-12 (TEXT ids card): "Set every TEXT id to its file name".
        text_id = out_path.stem
        attrs = {
            "id": text_id,
            "citation": citation_for(article, issue, source_url, retrieval_date),
            "BibTeX_citation": bibtex_for(article, issue, source_url),
            "copyright": COPYRIGHT,
            f"{{{XML_NS}}}lang": iso,
            "source": source_attr(family, issue_id, issue, article),
        }
        if article.get("dialect_attribute_value"):
            attrs["dialect"] = article["dialect_attribute_value"]

        root = ET.Element("TEXT", attrs)
        file_rel = out_path.relative_to(ROOT).as_posix()
        # One recording per text: the article's page recordings joined in reading
        # order by combine_article_audio.py. Not segmented into sentences.
        tracks = tracks_by_article.get(article_id, [])
        if tracks:
            audio_file = f"{text_id}.wav"
            root.set("audio", issue.get("e_book_root_url", "") or source_url)
            ET.SubElement(root, "AUDIO", {"file": audio_file})
            for number, row in enumerate(tracks, 1):
                track_rows.append({
                    "xml_file": file_rel, "text_id": text_id, "audio_file": audio_file, "order": number,
                    "audio_id": row["audio_id"], "page": row["page_number_if_known"],
                    "display_name": display_names.get(row["audio_id"], ""), "source_url": row["source_url"],
                    "local_path": row["local_path"], "sha256": row["sha256"],
                    "duration_seconds": row["duration_seconds_if_measured"],
                })
        if out_path.stem in corrections:
            apply_review_corrections(out_path.stem, article_units, corrections[out_path.stem])
            corrected_files.add(out_path.stem)
        # Before the sentence edits, so an edit never sees a box entry (a practice
        # sentence's headword repeats the box entry word for word).
        if out_path.stem in vocabulary:
            for row, unit in take_vocabulary_entries(out_path.stem, article_units, vocabulary[out_path.stem]):
                if row["dictionary"] != VOCABULARY_PREFIX + slug:
                    raise ValueError(f"vocabulary entry {row['unit_id']} filed under {row['dictionary']}, not its language and dialect {slug}")
                dictionaries[row["dictionary"]].append({"row": row, "unit": unit, "article": article, "issue": issue, "source_url": source_url})
            vocabulary_files.add(out_path.stem)
        if out_path.stem in sentence_edits:
            apply_sentence_edits(out_path.stem, article, article_units, sentence_edits[out_path.stem])
            edited_files.add(out_path.stem)
        if out_path.stem in exercise_fills:
            apply_exercise_fills(out_path.stem, article_units, exercise_fills[out_path.stem])
            filled_files.add(out_path.stem)
        if out_path.stem in labels:
            insert_label_sentences(out_path.stem, article, article_units, labels[out_path.stem])
            labelled_files.add(out_path.stem)
        if out_path.stem in pictures:
            insert_ruled_sentences(out_path.stem, article, article_units, pictures[out_path.stem], "picture")
            pictured_files.add(out_path.stem)
        if out_path.stem in print_order:
            apply_print_order(out_path.stem, article_units, print_order[out_path.stem])
            ordered_files.add(out_path.stem)
        for unit in article_units:
            unit["formosan_unit_clean"] = space_after_commas(unit["formosan_unit_clean"])
            unit["form_alternates"] = [space_after_commas(text) for text in unit.get("form_alternates", [])]
        file_ids = file_sentence_ids(out_path.stem, article_units)
        for unit in article_units:
            s_id = file_ids[unit["unit_id"]]
            if s_id in english:
                apply_english(unit, s_id, english[s_id])
                english_used.add(s_id)
            s = sentence_element(unit, s_id)
            root.append(s)
            xml_index.append(index_row(file_rel, text_id, s_id, article, unit))

        ET.indent(root, space="    ")
        if out_path in outputs:
            raise ValueError(f"multiple articles target the same XML file: {file_rel}")
        outputs[out_path] = ET.tostring(root, encoding="UTF-8", xml_declaration=True) + b"\n"

    for out_path, attrs, rows in tsou_section_name_texts(config, out_dir, retrieval_date):
        root = ET.Element("TEXT", attrs)
        file_rel = out_path.relative_to(ROOT).as_posix()
        for number, row in enumerate(rows, 1):
            s_id = f"{out_path.stem}_U{number:03}"
            root.append(sentence_element({"formosan_unit_clean": row["form"], "chinese_unit_clean": row["zho"]}, s_id))
            xml_index.append({
                "xml_file": file_rel, "text_id": out_path.stem, "sentence_id": s_id,
                "source_family": config.get("issues", {}).get(row["issue_id"], {}).get("source_family", "tousvusvutu"), "issue_id": row["issue_id"],
                "issue_number": config.get("issues", {}).get(row["issue_id"], {}).get("issue_number", ""),
                "article_id": f"tsvt_{issue_short(row['issue_id'])}_000", "unit_id": f"{row['block_id']}:tsou_section_name",
                "page_number_start": row["page"], "page_number_end": row["page"],
                "language_variety_label_raw": "鄒語", "FormosanBank_language_name": "Tsou", "iso_639_3": "tsu", "dialect": "Tsou",
                "article_title_formosan": "", "article_title_chinese": "",
                "source_page_urls": "", "source_block_ids": "|".join(dict.fromkeys(x for x in (row["block_id"], row.get("zho_block_id")) if x)),
                "source_input_path": "CodeAndDocs/Source/blocks.jsonl",
                "audio_source_pages": row["page"], "raw_html_paths": "", "alignment_granularity": "tsou_section_name",
                "formosan_sha256": text_hash(row["form"]), "chinese_sha256": text_hash(row["zho"]), "english_sha256_if_any": "",
                "pair_sha256": sha256_text(row["form"] + "\n---\n" + row["zho"]), "parse_confidence": "reviewed",
            })
        ET.indent(root, space="    ")
        if out_path in outputs:
            raise ValueError(f"Tsou section names target an existing XML file: {file_rel}")
        outputs[out_path] = ET.tostring(root, encoding="UTF-8", xml_declaration=True) + b"\n"

    roots = load_vocabulary_roots()
    roots_used = set()
    for name, entries in sorted(dictionaries.items()):
        entries.sort(key=lambda e: (e["row"]["article_file"], int(e["row"]["box_order"])))
        first = entries[0]["article"]
        for key in ("ISO_639_3", "FormosanBank_language_name", "dialect_attribute_value"):
            if {e["article"].get(key, "") for e in entries} != {first.get(key, "")}:
                raise ValueError(f"dictionary {name} mixes {key} values")
        sources = list(dict.fromkeys(e["row"]["article_file"] for e in entries))
        by_source = {e["row"]["article_file"]: e for e in entries}
        out_path = out_dir / first["FormosanBank_language_name"] / f"{name}.xml"
        attrs = {
            "id": name,
            "dictionary": "yes",
            "citation": " ; ".join(citation_for(by_source[s]["article"], by_source[s]["issue"], by_source[s]["source_url"], retrieval_date) for s in sources),
            "BibTeX_citation": " ".join(bibtex_for(by_source[s]["article"], by_source[s]["issue"], by_source[s]["source_url"]) for s in sources),
            "copyright": COPYRIGHT,
            f"{{{XML_NS}}}lang": first["ISO_639_3"],
            "source": " | ".join(source_attr(by_source[s]["article"]["source_family"], by_source[s]["article"]["issue_id"], by_source[s]["issue"], by_source[s]["article"]) for s in sources),
        }
        if first.get("dialect_attribute_value"):
            attrs["dialect"] = first["dialect_attribute_value"]
        root = ET.Element("TEXT", attrs)
        file_rel = out_path.relative_to(ROOT).as_posix()
        ids_by_form: dict[str, list[str]] = defaultdict(list)
        for number, entry in enumerate(entries, 1):
            ids_by_form[join_chinese(entry["unit"]["formosan_unit_clean"])].append(f"{name}_U{number:03}")
        root_entries: dict[str, str] = {}
        for number, entry in enumerate(entries, 1):
            unit, s_id = entry["unit"], f"{name}_U{number:03}"
            if s_id in english:
                apply_english(unit, s_id, english[s_id])
                english_used.add(s_id)
            xml_index.append(index_row(file_rel, name, s_id, entry["article"], unit, "vocabulary_box_entry"))
            unit = split_chinese_senses(unit)
            s = sentence_element(unit, s_id)
            # The Chinese senses together: main, then its alternatives, then the English.
            zho_alts = [c for c in s.findall("TRANSL") if c.get(f"{{{XML_NS}}}lang") == "zho" and c.get("ver") == "alt"]
            if zho_alts:
                for c in zho_alts:
                    s.remove(c)
                main = next(i for i, c in enumerate(s) if c.tag == "TRANSL" and c.get(f"{{{XML_NS}}}lang") == "zho")
                for offset, c in enumerate(zho_alts, 1):
                    s.insert(main + offset, c)
            root_row = roots.get((entry["row"]["article_file"], entry["row"]["box_order"], entry["row"]["form"]))
            if root_row:
                roots_used.add((entry["row"]["article_file"], entry["row"]["box_order"], entry["row"]["form"]))
                form = root_row["original_root"]
                if form == entry["row"]["form"]:
                    root_id = s_id
                elif len(ids_by_form.get(form, [])) == 1:
                    root_id = ids_by_form[form][0]
                elif ids_by_form.get(form):
                    raise ValueError(f"root {form!r} matches several entries of {name}")
                else:
                    root_id = root_entries.setdefault(form, f"{name}_U{len(entries) + len(root_entries) + 1:03}")
                s.set("original_root", root_attribute(form))
                s.set("root_id", root_id)
            root.append(s)
        for form, s_id in root_entries.items():
            s = sentence_element({"formosan_unit_clean": form}, s_id)
            s.set("original_root", root_attribute(form))
            s.set("root_id", s_id)
            root.append(s)
        ET.indent(root, space="    ")
        if out_path in outputs:
            raise ValueError(f"dictionary {name} targets an existing XML file: {file_rel}")
        outputs[out_path] = ET.tostring(root, encoding="UTF-8", xml_declaration=True) + b"\n"

    if not outputs:
        raise ValueError("no XML articles were generated")
    if set(print_order) - ordered_files:
        raise ValueError(f"print-order rows name files the build did not write: {sorted(set(print_order) - ordered_files)}")
    if set(roots) - roots_used:
        raise ValueError(f"vocabulary roots name entries the build did not write: {sorted(set(roots) - roots_used)}")
    if set(vocabulary) - vocabulary_files:
        raise ValueError(f"vocabulary boxes name files the build did not write: {sorted(set(vocabulary) - vocabulary_files)}")
    if set(corrections) - corrected_files:
        raise ValueError(f"review corrections name files the build did not write: {sorted(set(corrections) - corrected_files)}")
    if set(exercise_fills) - filled_files:
        raise ValueError(f"exercise fills name files the build did not write: {sorted(set(exercise_fills) - filled_files)}")
    if set(sentence_edits) - edited_files:
        raise ValueError(f"sentence edits name files the build did not write: {sorted(set(sentence_edits) - edited_files)}")
    if set(labels) - labelled_files:
        raise ValueError(f"label sentences name files the build did not write: {sorted(set(labels) - labelled_files)}")
    if set(pictures) - pictured_files:
        raise ValueError(f"picture sentences name files the build did not write: {sorted(set(pictures) - pictured_files)}")
    if set(english) - english_used:
        raise ValueError(f"English rows name sentences the build did not write: {sorted(set(english) - english_used)[:10]}")
    for out_path, content in outputs.items():
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(content)
    for old_file in out_dir.rglob("*.xml"):
        if old_file not in outputs:
            old_file.unlink()
    write_csv(PROCESSED_FILES["xml_index"], xml_index, CSV_FIELDS["xml_index"])
    write_csv(ROOT / "CodeAndDocs/Metadata/article_audio_tracks.csv", track_rows, TRACK_FIELDS)
    write_csv(PROCESSED_FILES["language_mapping"], all_language_mapping_rows(), CSV_FIELDS["language_mapping"])
    print(f"build_formosanbank_xml: wrote {len(outputs)} XML files and {len(xml_index)} xml_index rows")


if __name__ == "__main__":
    main()
