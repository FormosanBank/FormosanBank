#!/usr/bin/env python3
from __future__ import annotations

import argparse
import copy
import csv
import json
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET

from linguistic_extract import (
    LinguisticRecord,
    Morpheme,
    Translation,
    Word,
    align_words,
    extract_main_records,
    load_source_text,
    tier_for_alignment,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_PDF = REPO_ROOT / "Private/source/lowking_2019_truku_demonstratives.pdf"
WORK_DIR = REPO_ROOT / "data/text-layer"
TEXT_PATH = WORK_DIR / "lowking_layout.txt"
XML_PATH = REPO_ROOT / "XML/Truku/lowking_2019_truku_demonstratives.xml"
REPORT_PATH = REPO_ROOT / "CodeAndDocs/extraction_report.csv"
LINGUISTIC_REPORT_PATH = REPO_ROOT / "CodeAndDocs/linguistic_records.csv"
INTERLINEAR_TIERS_PATH = REPO_ROOT / "CodeAndDocs/interlinear_tiers.csv"
ALIGNMENT_REVIEW_PATH = REPO_ROOT / "CodeAndDocs/interlinear_alignment_review.csv"
MAIN_CONSOLIDATED_PATH = (
    REPO_ROOT / "CodeAndDocs/main_consolidated_occurrences.csv"
)
REJECTED_PATH = REPO_ROOT / "CodeAndDocs/rejected_lines.csv"
SUMMARY_PATH = REPO_ROOT / "CodeAndDocs/extraction_summary.md"
# Examples the extractor does not reach, added on the maintainer's ruling.
ADDED_EXAMPLES_PATH = REPO_ROOT / "CodeAndDocs/added_examples.json"

TEXT_ID = "lowking_2019_truku_demonstratives"
CITATION = (
    "Hsu, L. W. C. (2019). Grammaticalization of Demonstratives in Truku. "
    "Doctoral dissertation, National Tsing Hua University."
)
BIBTEX = (
    "@phdthesis{hsu2019TrukuDemonstratives, "
    "author = {Hsu, Lowking Wei-Cheng}, "
    "title = {Grammaticalization of Demonstratives in Truku}, "
    "school = {National Tsing Hua University}, "
    "year = {2019}}"
)

XML_NS = "http://www.w3.org/XML/1998/namespace"
ET.register_namespace("xml", XML_NS)

CJK_RE = re.compile(r"[\u3400-\u9fff]")
LATIN_RE = re.compile(r"[A-Za-z][A-Za-z'.-]*")
SLASH_TOKEN_RE = re.compile(r"\b([A-Za-z'.-]+)/([A-Za-z'.-]+)\b")
SPEAKER_RE = re.compile(r"^([A-Z]\d+):\s*(.*)$")
PAGE_NUMBER_RE = re.compile(r"^\s*\d{1,3}\s*$")
APPENDIX_HEADER_RE = re.compile(r"^\s*(附錄|日期|編號|序號|主題|Pear Story|Frog Story)")
UNCLEAR_MARKER = "\ufff0"
UNCLEAR_REPORT_TEXT = "[UNCLEAR]"
UNCERTAIN_READING_MARKER = "\ufff1"
UNCERTAIN_READING_REPORT_TEXT = "[UNCERTAIN]"


@dataclass
class Record:
    seq: int
    source_id: str
    pdf_page: str
    pdf_lines: str
    dissertation_page: str
    raw_line: str
    form: str
    speaker: str = ""
    flags: list[str] = field(default_factory=list)
    alternates: list[str] = field(default_factory=list)
    record_id: str = ""


def require_command(name: str) -> None:
    if shutil.which(name) is None:
        raise RuntimeError(f"Required command not found on PATH: {name}")


def run_pdftotext() -> str:
    require_command("pdftotext")
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["pdftotext", "-layout", str(SOURCE_PDF), str(TEXT_PATH)],
        check=True,
        text=True,
        capture_output=True,
    )
    return TEXT_PATH.read_text(encoding="utf-8")


def clean_line(line: str) -> str:
    # Curly quotes are kept as printed; the shared clean_xml.py straightens them
    # (POL-010; maintainer, audit card F9: "we let the normal punctuation handler
    # fix everything later").
    # Ellipses and Chinese characters are kept as printed (maintainer
    # 2026-11-29: "yes, that's stupid. We should just not delete it."); a run of
    # three or more dots is written as one "…".
    line = re.sub(r"\([^)]*(?:\d+:\d+|日語)[^)]*\)", " ", line)
    line = re.sub(
        r"\(([^()]*)\?{2,}\)",
        lambda match: f"{match.group(1).rstrip()}{UNCERTAIN_READING_MARKER}",
        line,
    )
    line = re.sub(
        r"(?<=[A-Za-z'.-])\?{2,}",
        UNCERTAIN_READING_MARKER,
        line,
    )
    line = re.sub(r"\?{2,}", UNCLEAR_MARKER, line)
    line = re.sub(r"\.{3,}", "\u2026", line)
    line = re.sub(r"\s+", " ", line).strip()
    line = re.sub(r"\s+([,.?!])", r"\1", line)
    line = re.sub(r",\s*([.?!])", r"\1", line)
    line = re.sub(r"([.?!])\s*,", r"\1", line)
    line = re.sub(r"([.?!])\s*([.?!])", r"\1", line)
    line = re.sub(r"([,.?!])\s+([,.?!])", r"\1", line)
    line = re.sub(r",\s*,+", ",", line)
    line = re.sub(r"\s*/\s*", "/", line)
    line = line.strip(" -,:;")
    return line


def prepare_narrative_text(raw_text: str) -> str:
    """Protect uncertainty markers from sentence splitting."""
    raw_text = re.sub(r"\([^)]*(?:\d+:\d+|日語)[^)]*\)", " ", raw_text)
    raw_text = re.sub(
        r"\(([^()]*)\?{2,}\)",
        lambda match: f"{match.group(1).rstrip()}{UNCERTAIN_READING_MARKER}",
        raw_text,
    )
    raw_text = re.sub(
        r"(?<=[A-Za-z'.-])\?{2,}",
        UNCERTAIN_READING_MARKER,
        raw_text,
    )
    raw_text = re.sub(r"\?{2,}", UNCLEAR_MARKER, raw_text)
    # An ellipsis is kept, as one "…" (not a sentence end for the splitter).
    raw_text = re.sub(r"\.{3,}", "\u2026", raw_text)
    raw_text = re.sub(r"\s+", " ", raw_text).strip()
    return raw_text


def split_slash_alternates(form: str) -> tuple[str, list[str]]:
    matches = list(SLASH_TOKEN_RE.finditer(form))
    if len(matches) != 1:
        return form, []
    match = matches[0]
    left, right = match.groups()
    suffix = form[match.end() :]
    alternate_uncertain = suffix.startswith(UNCERTAIN_READING_MARKER)
    primary_suffix = suffix[1:] if alternate_uncertain else suffix
    primary = form[: match.start()] + left + primary_suffix
    alternate = form[: match.start()] + right + suffix
    return primary, [alternate]


def format_span(values: list[int | str]) -> str:
    cleaned: list[str] = []
    for value in values:
        text = str(value).strip()
        if text and text not in cleaned:
            cleaned.append(text)
    if not cleaned:
        return ""
    if len(cleaned) == 1:
        return cleaned[0]
    if all(value.isdigit() for value in cleaned):
        numbers = [int(value) for value in cleaned]
        if numbers == list(range(numbers[0], numbers[-1] + 1)):
            return f"{numbers[0]}-{numbers[-1]}"
    return "|".join(cleaned)


def format_source_locations(values: list[tuple[int, int]]) -> str:
    unique: list[tuple[int, int]] = []
    for value in values:
        if value not in unique:
            unique.append(value)
    if not unique:
        return ""

    groups: list[tuple[int, int, int]] = []
    for page, line_no in unique:
        if groups and groups[-1][0] == page and groups[-1][2] + 1 == line_no:
            start_page, start_line, _ = groups[-1]
            groups[-1] = (start_page, start_line, line_no)
        else:
            groups.append((page, line_no, line_no))
    return "|".join(
        f"{page}.{start}" if start == end else f"{page}.{start}-{end}"
        for page, start, end in groups
    )


def display_form(text: str) -> str:
    return (
        text.replace(UNCLEAR_MARKER, UNCLEAR_REPORT_TEXT)
        .replace(UNCERTAIN_READING_MARKER, UNCERTAIN_READING_REPORT_TEXT)
    )


def xml_form_text(text: str) -> str:
    return text.replace(UNCERTAIN_READING_MARKER, "")


def set_mixed_content(element: ET.Element, text: str) -> None:
    text = xml_form_text(text).strip()
    parts = text.split(UNCLEAR_MARKER)
    element.text = parts[0]
    for tail in parts[1:]:
        unclear = ET.SubElement(element, "UNCLEAR")
        unclear.tail = tail


def keep_form(form: str, source_id: str) -> tuple[bool, list[str]]:
    flags: list[str] = []
    if not form:
        return False, ["empty_after_cleanup"]
    tokens = LATIN_RE.findall(form)
    if not tokens and UNCLEAR_MARKER not in form:
        return False, ["no_latin_tokens"]
    if UNCLEAR_MARKER in form:
        flags.append("unclear")
        if not tokens:
            return True, flags
    if UNCERTAIN_READING_MARKER in form:
        flags.append("uncertain_reading")
    if "?" in form:
        flags.append("question_mark")
    if source_id.startswith("game_design") and len(tokens) == 1:
        if len(tokens[0]) <= 1:
            return False, ["too_short"]
    elif len(tokens) < 2 and len(form) < 6:
        return False, ["too_short"]
    return True, flags


def dissertation_page(lines: list[str]) -> str:
    for line in reversed(lines):
        if PAGE_NUMBER_RE.match(line):
            return line.strip()
    return ""


def append_narrative_record(
    records: list[Record],
    rejected: list[Record],
    source_id: str,
    pdf_pages: list[int],
    source_locations: list[tuple[int, int]],
    diss_pages: list[str],
    raw: str,
) -> None:
    raw = raw.strip()
    if not raw:
        return
    form = clean_line(raw)
    form, alternates = split_slash_alternates(form)
    ok, flags = keep_form(form, source_id)
    if alternates:
        flags.append("slash_alternate")
    target = records if ok or CJK_RE.search(form) else rejected
    target.append(
        Record(
            seq=len(target) + 1,
            source_id=source_id,
            pdf_page=format_span(pdf_pages),
            pdf_lines=format_source_locations(source_locations),
            dissertation_page=format_span(diss_pages),
            raw_line=raw,
            form=form,
            alternates=alternates,
            flags=flags,
        )
    )


def parse_pages(text: str) -> tuple[list[Record], list[Record]]:
    pages = text.split("\f")
    records: list[Record] = []
    rejected: list[Record] = []
    current_source = ""
    narrative_text = ""
    narrative_pages: list[int] = []
    narrative_locations: list[tuple[int, int]] = []
    narrative_diss_pages: list[str] = []

    def flush_narrative() -> None:
        nonlocal narrative_text, narrative_pages, narrative_locations, narrative_diss_pages
        if current_source and narrative_text.strip():
            append_narrative_record(
                records,
                rejected,
                current_source,
                narrative_pages,
                narrative_locations,
                narrative_diss_pages,
                narrative_text,
            )
        narrative_text = ""
        narrative_pages = []
        narrative_locations = []
        narrative_diss_pages = []

    def append_narrative_line(
        stripped: str, pdf_page: int, line_no: int, diss_page: str
    ) -> None:
        nonlocal narrative_text, narrative_pages, narrative_locations, narrative_diss_pages
        prepared = prepare_narrative_text(stripped)
        if not prepared:
            return
        narrative_text = f"{narrative_text} {prepared}".strip()
        if pdf_page not in narrative_pages:
            narrative_pages.append(pdf_page)
        locator = (pdf_page, line_no)
        if locator not in narrative_locations:
            narrative_locations.append(locator)
        if diss_page and diss_page not in narrative_diss_pages:
            narrative_diss_pages.append(diss_page)

        while True:
            match = re.search(r"(?<=[.?!])\s+", narrative_text)
            if not match:
                break
            raw = narrative_text[: match.start()].strip()
            append_narrative_record(
                records,
                rejected,
                current_source,
                narrative_pages,
                narrative_locations,
                narrative_diss_pages,
                raw,
            )
            narrative_text = narrative_text[match.end() :].strip()
            narrative_pages = [pdf_page] if narrative_text else []
            narrative_locations = [locator] if narrative_text else []
            narrative_diss_pages = [diss_page] if narrative_text and diss_page else []

    for pdf_page in range(290, 299):
        lines = pages[pdf_page - 1].splitlines()
        diss_page = dissertation_page(lines)
        for line_no, raw_line in enumerate(lines, start=1):
            stripped = raw_line.strip()
            if not stripped or PAGE_NUMBER_RE.match(stripped):
                continue
            if stripped.startswith("2. Pear Story 001"):
                flush_narrative()
                current_source = "pear_story_001"
                continue
            if stripped.startswith("3. Frog Story 004"):
                flush_narrative()
                current_source = "frog_story_004"
                continue
            if "編號：13" in stripped:
                flush_narrative()
                current_source = "game_design_013"
                continue
            if "編號：1" in stripped:
                flush_narrative()
                current_source = "game_design_001"
                continue
            if APPENDIX_HEADER_RE.match(stripped) or stripped.startswith("1. "):
                continue
            if current_source.startswith("game_design"):
                match = SPEAKER_RE.match(stripped)
                if not match:
                    continue
                speaker, utterance = match.groups()
                form = clean_line(utterance)
                form, alternates = split_slash_alternates(form)
                ok, flags = keep_form(form, current_source)
                if alternates:
                    flags.append("slash_alternate")
                target = records if ok or CJK_RE.search(form) else rejected
                target.append(
                    Record(
                        seq=len(target) + 1,
                        source_id=current_source,
                        pdf_page=pdf_page,
                        pdf_lines=f"{pdf_page}.{line_no}",
                        dissertation_page=diss_page,
                        raw_line=utterance,
                        form=form,
                        alternates=alternates,
                        speaker=speaker,
                        flags=flags,
                    )
                )
            elif current_source:
                if stripped.startswith("日期"):
                    flush_narrative()
                    current_source = ""
                    continue
                append_narrative_line(stripped, pdf_page, line_no, diss_page)
    flush_narrative()

    for idx, record in enumerate(records, start=1):
        record.seq = idx
    for idx, record in enumerate(rejected, start=1):
        record.seq = idx
    return records, rejected


def number_appendix(lines: list[Record]) -> list[Record]:
    """Give every printed appendix line its S id, in printed order. Texts and
    dialogues are not folded (maintainer 2026-11-29: "If by "folding" you mean
    excluding repeats, that applies to examle sentences. It does not apply to
    texts or dialogues."), and the Mandarin-only turns are lines of the
    dialogue. A line that is a sentence and not a repeat of an earlier one
    takes the next number (appendix_sNNNN); a repeated line, or a Mandarin-only
    turn, takes the number of the line before it plus a letter (a, b, ...).
    `seq` becomes the line's position in print."""
    seen: set[str] = set()
    number = 0
    letter = 0
    for position, record in enumerate(lines, start=1):
        is_sentence, _ = keep_form(record.form, record.source_id)
        key = repeat_key(record.form)
        if is_sentence and key not in seen:
            seen.add(key)
            number += 1
            letter = 0
            record.record_id = f"appendix_s{number:04d}"
        else:
            if number == 0:
                raise RuntimeError(f"Appendix line {record.pdf_lines} has no line before it.")
            if is_sentence and "repeated_line" not in record.flags:
                record.flags.append("repeated_line")
            record.record_id = f"appendix_s{number:04d}{'abcdefgh'[letter]}"
            letter += 1
        record.seq = position
    return lines


def write_report(path: Path, records: list[Record]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            [
                "id",
                "seq",
                "source_id",
                "pdf_page",
                "pdf_lines",
                "dissertation_page",
                "speaker",
                "flags",
                "form",
                "alternate_forms",
                "raw_line",
            ]
        )
        for record in records:
            writer.writerow(
                [
                    record.record_id,
                    record.seq,
                    record.source_id,
                    record.pdf_page,
                    record.pdf_lines,
                    record.dissertation_page,
                    record.speaker,
                    ";".join(record.flags),
                    display_form(record.form),
                    "|".join(display_form(value) for value in record.alternates),
                    display_form(record.raw_line),
                ]
            )


def repeat_key(form: str) -> str:
    """The text two appendix lines are compared on to find repeats. Chinese
    characters and ellipses are left out, as the parser deleted them before
    2026-11-29, so the line numbering (appendix_sNNNN) stays what it was."""
    text = CJK_RE.sub(" ", xml_form_text(form)).replace("\u2026", " ")
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s+([,.?!])", r"\1", text)
    text = re.sub(r",\s*([.?!])", r"\1", text)
    text = re.sub(r"([.?!])\s*,", r"\1", text)
    text = re.sub(r"([.?!])\s*([.?!])", r"\1", text)
    text = re.sub(r"([,.?!])\s+([,.?!])", r"\1", text)
    text = re.sub(r",\s*,+", ",", text)
    return text.strip(" -,:;")


def sentence_source(record: LinguisticRecord) -> str:
    parts = [
        record.source_kind,
        f"pdf_page_{record.pdf_page}",
        f"printed_page_{record.printed_page or 'unpaginated'}",
    ]
    # an added example (added_examples.json) has no pdftotext line numbers
    if record.pdf_lines:
        parts.append(f"pdf_lines_{record.pdf_lines}")
    if record.example_number:
        parts.append(f"example_{record.example_number.replace(' ', '_')}")
    if record.subexample:
        parts.append(f"subexample_{record.subexample}")
    if record.speaker:
        parts.append(f"speaker_{record.speaker}")
    return ":".join(parts)


def add_translation(
    parent: ET.Element,
    translation: Translation,
    language_versions: dict[str, int],
) -> None:
    attrs = {f"{{{XML_NS}}}lang": translation.language}
    language_versions[translation.language] = (
        language_versions.get(translation.language, 0) + 1
    )
    if language_versions[translation.language] > 1 or translation.version:
        attrs["ver"] = translation.version or "alt"
    element = ET.SubElement(parent, "TRANSL", attrs)
    element.text = translation.text


def canonical_sentence_form(text: str) -> tuple[str, list[str]]:
    normalized = text  # curly quotes: the shared clean_xml.py (POL-010)
    if "*" in normalized:
        normalized = normalized.replace("*", "")
    normalized = re.sub(r"<L2([^<>]+)L2>", r"\1", normalized)
    return normalized.strip(), []


def canonical_word_forms(
    text: str,
    *,
    preferred_surface: str = "",
) -> tuple[str, list[str]]:
    normalized = text  # curly quotes: the shared clean_xml.py (POL-010)
    normalized = re.sub(r"<L2([^<>]+)L2>", r"\1", normalized)
    normalized = normalized.replace("(", "").replace(")", "")
    normalized = normalized.replace("[", "").replace("]", "")
    raw_alternatives = [
        value.strip("()[]")
        for value in normalized.split("/")
        if value.strip("()[]")
    ]
    alternatives = [
        value.lstrip("*")
        for value in raw_alternatives
        if not value.startswith("*")
    ]
    if raw_alternatives and not alternatives:
        # Every alternative is starred: (*X) means X is forbidden (POL-017), so
        # nothing is written for it.
        return "", []
    if not alternatives:
        return normalized, []
    preferred_key = re.sub(r"[^A-Za-z0-9]", "", preferred_surface).casefold()
    if preferred_key:
        match = next(
            (
                value
                for value in alternatives
                if re.sub(r"[^A-Za-z0-9]", "", value).casefold()
                == preferred_key
            ),
            None,
        )
        if match is not None:
            alternatives.remove(match)
            alternatives.insert(0, match)
    return alternatives[0], alternatives[1:]


def canonical_morpheme_form(text: str, *, preferred_surface: str = "") -> str:
    primary, _ = canonical_word_forms(
        text,
        preferred_surface=preferred_surface,
    )
    primary = re.sub(r"<([^<>]+)>", r"-\1-", primary)
    if primary.startswith("="):
        return "=" + primary[1:].strip("-=~<>")
    if re.fullmatch(r"-[^-]+-", primary):
        return primary
    return primary.strip("-=~<>")


def add_interlinear_tiers(sentence: ET.Element, record: LinguisticRecord) -> None:
    for word_index, word in enumerate(record.words, start=1):
        word_element = ET.SubElement(
            sentence,
            "W",
            {"id": f"{record.stable_id}w{word_index:03d}"},
        )
        source_word = word.segmented or word.form
        primary_word, alternate_words = canonical_word_forms(
            source_word,
            preferred_surface=word.form,
        )
        if not primary_word and "*" in source_word:
            # POL-017: a forbidden (*X) word is not a W.
            sentence.remove(word_element)
            continue
        if not re.search(r"[A-Za-z]", primary_word) and word.segmented:
            primary_word, alternate_words = canonical_word_forms(
                tier_for_alignment(word.segmented),
                preferred_surface=word.form,
            )
        word_form = ET.SubElement(
            word_element,
            "FORM",
            {"kindOf": "original"},
        )
        word_form.text = primary_word
        for alternate_word in alternate_words:
            alternate_form = ET.SubElement(
                word_element,
                "FORM",
                {"kindOf": "original", "ver": "alt"},
            )
            alternate_form.text = alternate_word
        if word.gloss:
            word_translation = ET.SubElement(
                word_element,
                "TRANSL",
                {f"{{{XML_NS}}}lang": record.gloss_language},
            )
            word_translation.text = word.gloss

        morphemes = list(word.morphemes)
        infixed = infixed_root_forms(primary_word)
        for morpheme_index, morpheme in enumerate(morphemes, start=1):
            morpheme_form_value = canonical_morpheme_form(
                morpheme.form,
                preferred_surface=primary_word,
            )
            if not morpheme_form_value:
                continue
            # POL-014: an infixed root is written with "-" at the infixation
            # point (s<m>alu -> M s-alu), not rejoined.
            morpheme_form_value = infixed.get(morpheme_form_value, morpheme_form_value)
            morpheme_element = ET.SubElement(
                word_element,
                "M",
                {
                    "id": (
                        f"{record.stable_id}w{word_index:03d}"
                        f"m{morpheme_index:02d}"
                    )
                },
            )
            morpheme_form = ET.SubElement(
                morpheme_element,
                "FORM",
                {"kindOf": "original"},
            )
            morpheme_form.text = morpheme_form_value
            morpheme_translation = ET.SubElement(
                morpheme_element,
                "TRANSL",
                {f"{{{XML_NS}}}lang": record.gloss_language},
            )
            morpheme_translation.text = morpheme_gloss(morpheme.gloss)


def infixed_root_forms(word: str) -> dict[str, str]:
    """Rejoined root -> root with "-" where the infix(es) stood, for each unit of
    a word that carries an infix (h<m><n>ru -> {"hru": "h-ru"})."""
    out: dict[str, str] = {}
    for unit in re.split(r"[-=~]", word):
        if not re.search(r"<[^<>]+>", unit):
            continue
        plain = re.sub(r"<[^<>]+>", "", unit).strip(".,?!()[]")
        marked = re.sub(r"(?:<[^<>]+>)+", "-", unit).strip(".,?!()[]").strip("-")
        if plain and marked != plain:
            out[plain] = marked
    return out


def morpheme_gloss(gloss: str) -> str:
    """M glosses do not carry the boundary hyphen (maintainer 2026-11-29, card
    a3-m-hyphen: "Drop it from M glosses (as other corpora)"): usa ‹-去› -> ‹去›;
    nor the reduplication boundary "~" (port audit card V2: "Drop it from M
    glosses: ~野橘子 → 野橘子"): bnaay ‹~野橘子› -> ‹野橘子›. The clitic "=" is kept."""
    return gloss[1:] if gloss[:1] in ("-", "~") and len(gloss) > 1 else gloss


def consolidate_main_records(
    records: list[LinguisticRecord],
) -> tuple[list[LinguisticRecord], list[tuple[str, LinguisticRecord]]]:
    retained: list[LinguisticRecord] = []
    consolidated: list[tuple[str, LinguisticRecord]] = []
    seen: dict[str, LinguisticRecord] = {}
    turns_per_example: dict[str, int] = {}
    for record in records:
        if "_turn" in record.stable_id:
            example = record.stable_id.rsplit("_turn", 1)[0]
            turns_per_example[example] = turns_per_example.get(example, 0) + 1
    for record in copy.deepcopy(records):
        # Repeats are not folded in texts and dialogues (maintainer 2026-11-29:
        # "that applies to examle sentences. It does not apply to texts or
        # dialogues."): a turn of a conversation (an example with more than one
        # turn) keeps its own S. A one-turn example that reprints an earlier
        # passage is still folded.
        normalized, _ = canonical_sentence_form(record.form)
        key = " ".join(normalized.split())
        if "_turn" in record.stable_id and turns_per_example[record.stable_id.rsplit("_turn", 1)[0]] > 1:
            seen.setdefault(key, record)
            retained.append(record)
            continue
        canonical = seen.get(key)
        if canonical is None:
            seen[key] = record
            retained.append(record)
            continue
        consolidated.append((canonical.stable_id, record))
        existing_translations = {
            (value.language, value.text, value.version)
            for value in canonical.translations
        }
        for translation in record.translations:
            signature = (
                translation.language,
                translation.text,
                translation.version,
            )
            if signature not in existing_translations:
                canonical.translations.append(translation)
                existing_translations.add(signature)
        for alternate in record.alternate_forms:
            if (
                alternate != canonical.form
                and alternate not in canonical.alternate_forms
            ):
                canonical.alternate_forms.append(alternate)
    return retained, consolidated


def write_main_consolidated_report(
    path: Path, consolidated: list[tuple[str, LinguisticRecord]]
) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            [
                "canonical_id",
                "occurrence_id",
                "source_kind",
                "example_number",
                "subexample",
                "speaker",
                "pdf_page",
                "printed_page",
                "pdf_lines",
                "form",
                "segmented",
                "gloss",
                "translations",
                "notes",
            ]
        )
        for canonical_id, record in consolidated:
            writer.writerow(
                [
                    canonical_id,
                    record.stable_id,
                    record.source_kind,
                    record.example_number,
                    record.subexample,
                    record.speaker,
                    record.pdf_page,
                    record.printed_page,
                    record.pdf_lines,
                    record.form,
                    record.segmented,
                    record.gloss,
                    "|".join(
                        f"{value.language}:{value.text}"
                        for value in record.translations
                    ),
                    " ".join(record.notes),
                ]
            )


def write_main_sentence(root: ET.Element, record: LinguisticRecord) -> ET.Element:
    """One non-appendix record as an S (also used by apply_review.py to restore
    a dialogue turn the consolidation had folded into an earlier one)."""
    sentence_form, source_notation_notes = canonical_sentence_form(record.form)
    sentence = ET.SubElement(
        root,
        "S",
        {
            "id": record.stable_id,
            "source": sentence_source(record),
        },
    )
    form_attrs = {"kindOf": "original"}
    all_notes = record.notes + source_notation_notes
    if all_notes:
        form_attrs["notes"] = " ".join(all_notes)
    form = ET.SubElement(sentence, "FORM", form_attrs)
    form.text = sentence_form
    for alternate_text in record.alternate_forms:
        alternate, _ = canonical_sentence_form(alternate_text)
        alternate_form = ET.SubElement(
            sentence,
            "FORM",
            {"kindOf": "original", "ver": "alt"},
        )
        alternate_form.text = alternate
    language_versions: dict[str, int] = {}
    for translation in record.translations:
        add_translation(sentence, translation, language_versions)
    add_interlinear_tiers(sentence, record)
    return sentence


def write_xml(
    appendix_records: list[Record],
    main_records: list[LinguisticRecord] | None = None,
) -> None:
    main_records = main_records or []
    XML_PATH.parent.mkdir(parents=True, exist_ok=True)
    root = ET.Element(
        "TEXT",
        {
            "id": TEXT_ID,
            f"{{{XML_NS}}}lang": "trv",
            "source": (
                "Hsu 2019 Truku demonstratives dissertation: complete "
                "source-backed linguistic examples and appendices"
            ),
            "dialect": "Truku",
            # Maintainer 2026-11-29 (round 13): "CC BY-NC 4.0 (as his 2008 thesis)".
            "copyright": "CC BY-NC 4.0",
            "citation": CITATION,
            "BibTeX_citation": BIBTEX,
        },
    )
    for record in main_records:
        write_main_sentence(root, record)

    for record in appendix_records:
        source_parts = [
            record.source_id,
            f"pdf_page_{record.pdf_page}",
            f"pdf_lines_{record.pdf_lines}",
            f"dissertation_page_{record.dissertation_page}",
        ]
        if record.speaker:
            source_parts.append(f"speaker_{record.speaker}")
        attrs = {
            "id": record.record_id or f"appendix_s{record.seq:04d}",
            "source": ":".join(source_parts),
        }
        sentence = ET.SubElement(root, "S", attrs)
        form_attrs = {"kindOf": "original"}
        if UNCERTAIN_READING_MARKER in record.form:
            form_attrs["notes"] = "Source marks one or more readings as uncertain."
        form = ET.SubElement(sentence, "FORM", form_attrs)
        set_mixed_content(form, record.form)
        for alternate_text in record.alternates:
            alternate_attrs = {"kindOf": "original", "ver": "alt"}
            if UNCERTAIN_READING_MARKER in alternate_text:
                alternate_attrs["notes"] = "Source marks this reading as uncertain."
            alternate = ET.SubElement(sentence, "FORM", alternate_attrs)
            set_mixed_content(alternate, alternate_text)
    tree = ET.ElementTree(root)
    mixed_content = [
        (
            element,
            element.text,
            [(child, child.tail) for child in element],
        )
        for element in root.iter()
        if element.find("UNCLEAR") is not None
    ]
    ET.indent(tree, space="    ")
    for element, element_text, child_tails in mixed_content:
        element.text = element_text
        for child, tail in child_tails:
            child.tail = tail
    tree.write(XML_PATH, encoding="utf-8", xml_declaration=True)


def write_linguistic_report(
    path: Path, records: list[LinguisticRecord], *, review_only: bool = False
) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            [
                "stable_id",
                "source_kind",
                "example_number",
                "subexample",
                "speaker",
                "pdf_page",
                "printed_page",
                "pdf_lines",
                "form",
                "alternate_forms",
                "segmented",
                "gloss",
                "gloss_language",
                "chinese_translations",
                "english_translations",
                "word_count",
                "morpheme_count",
                "alignment_status",
                "notes",
                "raw_block",
            ]
        )
        for record in records:
            if review_only and record.alignment_status in {
                "aligned",
                "word_aligned",
                "not_applicable",
            }:
                continue
            writer.writerow(
                [
                    record.stable_id,
                    record.source_kind,
                    record.example_number,
                    record.subexample,
                    record.speaker,
                    record.pdf_page,
                    record.printed_page,
                    record.pdf_lines,
                    record.form,
                    "|".join(record.alternate_forms),
                    record.segmented,
                    record.gloss,
                    record.gloss_language,
                    "|".join(
                        translation.text
                        for translation in record.translations
                        if translation.language == "zho"
                    ),
                    "|".join(
                        translation.text
                        for translation in record.translations
                        if translation.language == "eng"
                    ),
                    len(record.words),
                    sum(len(word.morphemes) for word in record.words),
                    record.alignment_status,
                    " ".join(record.notes),
                    record.raw_block,
                ]
            )


def write_interlinear_tiers(
    path: Path, records: list[LinguisticRecord]
) -> None:
    """Write the exact reviewed W/M model needed by a source-free build."""
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            [
                "stable_id",
                "word_index",
                "form",
                "segmented",
                "gloss",
                "morphemes_json",
            ]
        )
        for record in records:
            for word_index, word in enumerate(record.words, start=1):
                writer.writerow(
                    [
                        record.stable_id,
                        word_index,
                        word.form,
                        word.segmented,
                        word.gloss,
                        json.dumps(
                            [
                                [morpheme.form, morpheme.gloss]
                                for morpheme in word.morphemes
                            ],
                            ensure_ascii=False,
                            separators=(",", ":"),
                        ),
                    ]
                )


def restore_report_markers(text: str) -> str:
    return (
        text.replace(UNCLEAR_REPORT_TEXT, UNCLEAR_MARKER)
        .replace(UNCERTAIN_READING_REPORT_TEXT, UNCERTAIN_READING_MARKER)
    )


def split_report_values(text: str) -> list[str]:
    return [] if not text else text.split("|")


def load_appendix_report(path: Path) -> list[Record]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    records = [
        Record(
            seq=int(row["seq"]),
            source_id=row["source_id"],
            pdf_page=row["pdf_page"],
            pdf_lines=row["pdf_lines"],
            dissertation_page=row["dissertation_page"],
            raw_line=restore_report_markers(row["raw_line"]),
            form=restore_report_markers(row["form"]),
            speaker=row["speaker"],
            flags=split_report_values(row["flags"].replace(";", "|")),
            alternates=[
                restore_report_markers(value)
                for value in split_report_values(row["alternate_forms"])
            ],
            record_id=row.get("id", ""),
        )
        for row in rows
    ]
    if [record.seq for record in records] != list(range(1, len(records) + 1)):
        raise RuntimeError("Appendix review ledger has non-contiguous sequence IDs.")
    return records


def load_interlinear_tiers(path: Path) -> dict[str, tuple[Word, ...]]:
    words_by_record: dict[str, list[tuple[int, Word]]] = {}
    with path.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            morpheme_values = json.loads(row["morphemes_json"])
            if not isinstance(morpheme_values, list) or any(
                not isinstance(value, list) or len(value) != 2
                for value in morpheme_values
            ):
                raise RuntimeError(
                    f"Malformed morpheme ledger for {row['stable_id']} word "
                    f"{row['word_index']}."
                )
            word = Word(
                form=row["form"],
                segmented=row["segmented"],
                gloss=row["gloss"],
                morphemes=tuple(
                    Morpheme(form=value[0], gloss=value[1])
                    for value in morpheme_values
                ),
            )
            words_by_record.setdefault(row["stable_id"], []).append(
                (int(row["word_index"]), word)
            )

    result: dict[str, tuple[Word, ...]] = {}
    for stable_id, indexed_words in words_by_record.items():
        indexes = [value[0] for value in indexed_words]
        if indexes != list(range(1, len(indexed_words) + 1)):
            raise RuntimeError(
                f"Interlinear review ledger has non-contiguous words for {stable_id}."
            )
        result[stable_id] = tuple(value[1] for value in indexed_words)
    return result


def load_linguistic_report(
    path: Path, tiers_path: Path
) -> list[LinguisticRecord]:
    words_by_record = load_interlinear_tiers(tiers_path)
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))

    records: list[LinguisticRecord] = []
    seen: set[str] = set()
    for row in rows:
        stable_id = row["stable_id"]
        if stable_id in seen:
            raise RuntimeError(f"Duplicate stable ID in review ledger: {stable_id}")
        seen.add(stable_id)
        translations = [
            Translation("zho", value)
            for value in split_report_values(row["chinese_translations"])
        ] + [
            Translation("eng", value)
            for value in split_report_values(row["english_translations"])
        ]
        words = words_by_record.get(stable_id, ())
        expected_words = int(row["word_count"])
        expected_morphemes = int(row["morpheme_count"])
        actual_morphemes = sum(len(word.morphemes) for word in words)
        if len(words) != expected_words or actual_morphemes != expected_morphemes:
            raise RuntimeError(
                f"Interlinear tier count mismatch for {stable_id}: expected "
                f"{expected_words} W/{expected_morphemes} M, found "
                f"{len(words)} W/{actual_morphemes} M."
            )
        records.append(
            LinguisticRecord(
                stable_id=stable_id,
                source_kind=row["source_kind"],
                pdf_page=int(row["pdf_page"]),
                printed_page=row["printed_page"],
                pdf_lines=row["pdf_lines"],
                form=row["form"],
                example_number=row["example_number"],
                subexample=row["subexample"],
                speaker=row["speaker"],
                segmented=row["segmented"],
                gloss=row["gloss"],
                gloss_language=row["gloss_language"],
                words=words,
                translations=translations,
                alternate_forms=split_report_values(row["alternate_forms"]),
                notes=[row["notes"]] if row["notes"] else [],
                raw_block=row["raw_block"],
                alignment_status=row["alignment_status"],
            )
        )
    extra_tiers = sorted(set(words_by_record) - seen)
    if extra_tiers:
        raise RuntimeError(
            "Interlinear tiers reference unknown records: " + ", ".join(extra_tiers)
        )
    return records


def write_summary(
    records: list[Record],
    rejected: list[Record],
    main_records: list[LinguisticRecord] | None = None,
    main_consolidated: list[tuple[str, LinguisticRecord]] | None = None,
) -> None:
    main_records = main_records or []
    main_consolidated = main_consolidated or []
    counts: dict[str, int] = {}
    for record in records:
        counts[record.source_id] = counts.get(record.source_id, 0) + 1
    SUMMARY_PATH.write_text(
        "\n".join(
            [
                "# Extraction Summary",
                "",
                f"Total XML sentence records: {len(main_records) + len(records)}",
                f"Raw non-appendix source records before consolidation: {len(main_records) + len(main_consolidated)}",
                f"Non-appendix records: {len(main_records)}",
                f"Appendix records: {len(records)}",
                f"Consolidated main-text source occurrences: {len(main_consolidated)}",
                f"Appendix lines that repeat an earlier line (kept, lettered ids): {sum('repeated_line' in record.flags for record in records)}",
                f"Appendix Mandarin-only turns (kept, lettered ids): {sum(not keep_form(record.form, record.source_id)[0] for record in records)}",
                f"Rejected lines: {len(rejected)}",
                f"Records with Chinese translations: {sum(any(value.language == 'zho' for value in record.translations) for record in main_records)}",
                f"Records with English translations: {sum(any(value.language == 'eng' for value in record.translations) for record in main_records)}",
                f"Segmented word records: {sum(len(record.words) for record in main_records)}",
                f"Morpheme records: {sum(len(word.morphemes) for record in main_records for word in record.words)}",
                f"Morpheme glosses: {sum(bool(morpheme.gloss) for record in main_records for word in record.words for morpheme in word.morphemes)}",
                f"Word glosses: {sum(bool(word.gloss) for record in main_records for word in record.words)}",
                f"Records with unequal source segmentation/gloss token counts preserved in review sidecars: {sum(record.alignment_status.startswith('source_gloss_unaligned:') for record in main_records)}",
                "",
                "## Retained Records By Source",
                "",
                *(f"- `{key}`: {counts[key]}" for key in sorted(counts)),
                "",
                "## Notes",
                "",
                "- Primary extraction uses the embedded PDF text layer with `pdftotext -layout`; the complete inventory independently compares MuPDF structured text, and 40 distributed records were checked with local Tesseract OCR and rendered page images.",
                "- Scope covers the Truku abstract, numbered Truku examples, source paradigms and tables, inline prose examples, and Appendix B/C transcripts.",
                "- Main-text records preserve natural forms, source segmentation, Chinese word and morpheme glosses, and every aligned Chinese or English free translation.",
                "- When source segmentation and gloss rows have unequal token counts, the generator does not guess an alignment: aligned surface/segmentation words are retained and the exact full source segmentation and gloss strings are preserved in the review CSVs.",
                "- Line-numbered discourse examples are paired by speaker and turn; prosodic pauses remain in the intermediate report but are excluded from word/morpheme token alignment.",
                "- Narrative uncertainty markers are protected before sentence splitting so they do not create false boundaries.",
                "- Narrative records use page spans when one extracted sentence crosses a physical page boundary.",
                "- Chinese task prompts and parenthetical timing notes are removed from FORM; transcription uncertainty is preserved as `<UNCLEAR/>`.",
                "- Texts and dialogues are not folded: every printed appendix line, repeats and Mandarin-only turns included, is its own record in `CodeAndDocs/extraction_report.csv`, in printed order, with its S id.",
                "- Unknown `??`/`???` spans are preserved inline as `<UNCLEAR/>`; tentative source readings such as `word(??)` are retained and annotated on FORM.",
                "- The parsed source line and page metadata are preserved in `CodeAndDocs/extraction_report.csv` for review.",
                "",
                "## Outputs",
                "",
                f"- XML: `{XML_PATH.relative_to(REPO_ROOT)}`",
                f"- Main linguistic records: `{LINGUISTIC_REPORT_PATH.relative_to(REPO_ROOT)}`",
                f"- Exact interlinear tiers: `{INTERLINEAR_TIERS_PATH.relative_to(REPO_ROOT)}`",
                f"- Interlinear review queue: `{ALIGNMENT_REVIEW_PATH.relative_to(REPO_ROOT)}`",
                f"- Retained-line report: `{REPORT_PATH.relative_to(REPO_ROOT)}`",
                f"- Rejected-line report: `{REJECTED_PATH.relative_to(REPO_ROOT)}`",
                f"- Consolidated main-text occurrences: `{MAIN_CONSOLIDATED_PATH.relative_to(REPO_ROOT)}`",
            ]
        )
        + "\n",
        encoding="utf-8",
    )


def squash_space(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def load_added_examples(path: Path = ADDED_EXAMPLES_PATH) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))["records"]


def check_added_examples(pages: list[str], entries: list[dict]) -> None:
    """Refuse an added record whose printed lines are no longer on its source
    page (or the page after it, for an example that runs over a page break).
    `pages` is the PDF text, one string per page (page 1 first)."""
    missing = []
    for entry in entries:
        page = entry["pdf_page"]
        text = squash_space(" ".join(pages[page - 1 : page + 1]))
        for line in entry["printed"]:
            if squash_space(line) not in text:
                missing.append(f"{entry['id']} (PDF page {page}): {line}")
    if missing:
        raise RuntimeError("Added examples no longer match the source:\n" + "\n".join(missing))


def added_example_record(entry: dict) -> LinguisticRecord:
    """One ledger entry as a record, its W/M tiers aligned by the extractor's
    own code (align_words), exactly as an extracted example."""
    words, status = align_words(entry["form"], entry["segmented"], entry["gloss"])
    if status != "aligned":
        raise RuntimeError(f"{entry['id']}: added example does not align ({status})")
    return LinguisticRecord(
        stable_id=entry["id"],
        source_kind=entry["source_kind"],
        pdf_page=entry["pdf_page"],
        printed_page=entry["printed_page"],
        pdf_lines="",
        form=entry["form"],
        example_number=entry["example_number"],
        subexample=entry["subexample"],
        speaker=entry["speaker"],
        segmented=entry["segmented"],
        gloss=entry["gloss"],
        words=words,
        translations=[Translation(t["lang"], t["text"]) for t in entry["translations"]],
        alternate_forms=list(entry["alternate_forms"]),
        notes=list(entry["notes"]),
        alignment_status=status,
    )


def with_added_examples(main_records: list[LinguisticRecord]) -> list[LinguisticRecord]:
    out = list(main_records)
    for entry in load_added_examples():
        ids = [record.stable_id for record in out]
        if entry["id"] in ids:
            raise RuntimeError(f"{entry['id']}: added example already exists")
        anchor = entry.get("after") or entry.get("before")
        if anchor not in ids:
            raise RuntimeError(f"{entry['id']}: placement anchor {anchor} not found")
        index = ids.index(anchor) + (1 if "after" in entry else 0)
        out.insert(index, added_example_record(entry))
    return out


def ledger_records() -> tuple[list[Record], list[LinguisticRecord]]:
    """The records the XML is built from, read from the tracked ledgers."""
    appendix = load_appendix_report(REPORT_PATH)
    main_records, _ = consolidate_main_records(
        load_linguistic_report(LINGUISTIC_REPORT_PATH, INTERLINEAR_TIERS_PATH)
    )
    return appendix, with_added_examples(main_records)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Build complete Truku XML from reviewed ledgers, or refresh the "
            "ledgers from the private Lowking 2019 dissertation."
        )
    )
    parser.add_argument(
        "--from-source",
        action="store_true",
        help="refresh the tracked ledgers from the local private dissertation (writes no XML)",
    )
    args = parser.parse_args()
    if not args.from_source:
        records, main_records = ledger_records()
        write_xml(records, main_records)
        print(
            f"Wrote {len(main_records) + len(records)} reviewed records "
            f"({len(main_records)} non-appendix, {len(records)} appendix) "
            f"to {XML_PATH}"
        )
        return

    text = run_pdftotext()
    check_added_examples(text.split("\f"), load_added_examples())
    records, rejected = parse_pages(text)
    if not records:
        raise RuntimeError("No appendix records extracted.")
    number_appendix(records)
    extracted_main_records, missing_examples = extract_main_records(load_source_text())
    if missing_examples:
        raise RuntimeError(
            "No record recovered for in-scope examples: "
            + ", ".join(str(value) for value in missing_examples)
        )
    write_report(REPORT_PATH, records)
    write_report(REJECTED_PATH, rejected)
    write_linguistic_report(LINGUISTIC_REPORT_PATH, extracted_main_records)
    write_interlinear_tiers(INTERLINEAR_TIERS_PATH, extracted_main_records)
    write_linguistic_report(
        ALIGNMENT_REVIEW_PATH,
        extracted_main_records,
        review_only=True,
    )
    main_records, main_consolidated = consolidate_main_records(
        extracted_main_records
    )
    write_main_consolidated_report(
        MAIN_CONSOLIDATED_PATH,
        main_consolidated,
    )
    # --from-source refreshes the tracked ledgers only (CodeAndDocs/refresh_source.sh);
    # the XML is built from them by CodeAndDocs/generate_xml.sh.
    write_summary(
        records,
        rejected,
        main_records,
        main_consolidated,
    )
    print(
        f"Refreshed the ledgers: {len(main_records)} non-appendix and {len(records)} "
        f"appendix records, {len(rejected)} rejected lines (CodeAndDocs/). "
        "Build the XML with CodeAndDocs/generate_xml.sh."
    )


if __name__ == "__main__":
    main()
