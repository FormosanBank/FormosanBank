#!/usr/bin/env python3
"""Recover structured Truku linguistic records from the complete thesis."""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path

from source_inventory import (
    CJK_RE,
    EXPECTED_PAGES,
    EXAMPLE_RE,
    TRUKU_EXAMPLES,
    printed_page,
    split_pages,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_TEXT = REPO_ROOT / "data/text-layer/lowking_layout.txt"
# The sentence line for the 21 records the book prints only as a segmented line
# (original tier; never the standard tier), each with the maintainer's ruling.
ORIGINAL_SENTENCE_DECISIONS = (
    REPO_ROOT / "CodeAndDocs/original_sentence_decisions.tsv"
)

LATIN_WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9'’.-]*")
SPEAKER_RE = re.compile(r"^\s*([A-Z][0-9]*):\s*(.*)$")
IGT_TURN_RE = re.compile(r"^\s*(?:→\s*)?(\d+)\s+([A-Z][0-9]*):?\s*(.*)$")
CHINESE_SPEAKER_RE = re.compile(
    r"^\s*(?:→\s*)?([A-Z][0-9]*)[：:]\s*(.*)$"
)
SUBEXAMPLE_RE = re.compile(r"^\s*([a-z])\.\s+(.*)$")
SOURCE_NOTE_RE = re.compile(r"^\s*[（(].*(?:引自|故事|對話|教材|詞典|節目).*[）)]\s*$")
BRACKETED_ANALYSIS_RE = re.compile(r"^\s*[【\[].*[】\]]\s*$")
MORPH_DELIMITER_RE = re.compile(r"([-=~]|<[^<>]+>)")


@dataclass(frozen=True)
class Translation:
    language: str
    text: str
    version: str = ""


@dataclass(frozen=True)
class Morpheme:
    form: str
    gloss: str


@dataclass(frozen=True)
class Word:
    form: str
    segmented: str
    gloss: str
    morphemes: tuple[Morpheme, ...] = ()


@dataclass
class LinguisticRecord:
    stable_id: str
    source_kind: str
    pdf_page: int
    printed_page: str
    pdf_lines: str
    form: str
    example_number: str = ""
    subexample: str = ""
    speaker: str = ""
    segmented: str = ""
    gloss: str = ""
    gloss_language: str = "zho"
    words: tuple[Word, ...] = ()
    translations: list[Translation] = field(default_factory=list)
    alternate_forms: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    raw_block: str = ""
    alignment_status: str = "not_applicable"


@dataclass(frozen=True)
class Line:
    pdf_page: int
    line_number: int
    text: str


@dataclass(frozen=True)
class ExampleBlock:
    number: int
    lines: tuple[Line, ...]


@dataclass(frozen=True)
class TableSeed:
    stable_id: str
    pdf_page: int
    entry: str
    form: str
    segmented: str
    gloss: str
    english: str
    notes: str


TABLE_1_1_RECORDS = (
    TableSeed(
        "table1_1_niyi",
        23,
        "niyi",
        "huling niyi",
        "huling niyi",
        "dog this",
        "This dog.",
        "near speaker; visible; source spells the form niyi",
    ),
    TableSeed(
        "table1_1_gaga",
        23,
        "ga/gaga",
        "huling gaga",
        "huling gaga",
        "dog that",
        "That dog.",
        "farther from speaker; visible",
    ),
    TableSeed(
        "table1_1_kiya",
        23,
        "ki/kiya",
        "me-huqil ka huling (kiya) da.",
        "me-huqil ka huling (kiya) da",
        "AV-die NOM dog (the) NS",
        "The dog died.",
        "anaphoric/identifiable referent; visible or not visible; kiya is often omitted",
    ),
    TableSeed(
        "table1_1_hini_adverbial",
        24,
        "hini adverbial",
        "me-taqi=ku hini.",
        "me-taqi=ku hini",
        "AV-sleep=1s.NOM hini.OBL",
        "I sleep here. (I stay here; I live here.)",
        "place near speaker; adverbial use",
    ),
    TableSeed(
        "table1_1_hini_attributive",
        24,
        "hini attributive",
        "kiyukay hini ka sa’an=nami.",
        "kiyukay hini ka sa’an=nami",
        "church here NOM go-GV2=1pe.GEN",
        "The church here is the one we go to.",
        "place near speaker; attributive use",
    ),
    TableSeed(
        "table1_1_kehaya",
        24,
        "kehaya",
        "kehaya ka k-en-pera-’an=na.",
        "kehaya ka k-en-pera-’an=na",
        "this:much NOM bigness=3s.GEN",
        "His bigness is as much as this.",
        "demonstrative quantity",
    ),
    TableSeed(
        "table1_1_kehenu",
        24,
        "kehenu",
        "kehenu ka k-en-pera-’an=na?",
        "kehenu ka k-en-pera-’an=na",
        "how:much NOM bigness=3s.GEN",
        "How much is his bigness/tallness? How big/tall is he?",
        "interrogative quantity",
    ),
    TableSeed(
        "table1_1_kehaw",
        24,
        "kehaw",
        "kehaw ki me-taqi ka lawking",
        "kehaw ki me-taqi ka lawking",
        "like:this so AV-sleep NOM Lawking",
        "Lawking sleeps like this.",
        "manner demonstrative",
    ),
    TableSeed(
        "table1_1_kesaw",
        24,
        "kesaw",
        "kesaw=ta pawsa tele’ngan.",
        "kesaw=ta pawsa tele’ngan",
        "AV.NFIN.do:this:way=1pe.NOM AV.put chair.OBL",
        "Let’s put chairs in this way.",
        "imperative counterpart of kehaw",
    ),
)

EXAMPLE_8_PHRASES = (
    ("a", "lukus gaga", "那件衣服", "noun + demonstrative"),
    ("b", "lukus =mu", "我的衣服", "noun + possessive pronoun"),
    ("c", "lukus rudan", "老人的衣服", "noun + noun modifier"),
    ("d", "lukus =mu gaga", "我的那件衣服", "noun + possessive pronoun + demonstrative"),
    ("e", "kingal lukus", "一件衣服", "numeral + noun"),
    ("f", "kingal lukus =mu", "我的一件衣服", "numeral + noun + possessive pronoun"),
    (
        "g",
        "kingal lukus =mu gaga",
        "我的那一件衣服",
        "numeral + noun + possessive pronoun + demonstrative",
    ),
    ("h", "lukus bhgay", "白色的衣服", "noun + stative modifier"),
    ("i", "bhgay lukus", "白色的衣服", "stative modifier + noun"),
    (
        "j",
        "bhgay lukus =mu",
        "我的白色衣服",
        "stative modifier + noun + possessive pronoun",
    ),
    (
        "k",
        "kingal bhgay lukus =mu gaga",
        "我的那件白色衣服",
        "numeral + stative modifier + noun + possessive pronoun + demonstrative",
    ),
)

STRUCTURAL_EXAMPLES = {
    32: (
        "nii",
        "[[head + relative clause]NP + nii]",
    ),
    37: (
        "nii",
        "attributive demonstrative [noun phrase + nii]; aspect auxiliary "
        "[noun phrase + [nii + verb phrase]]",
    ),
    40: (
        "nii/gaga",
        "noun head + modifying relative clause; noun head + nii/gaga + "
        "modifying relative clause",
    ),
    149: (
        "dgiyaq hiya",
        "three source schemas contrast declarative, polar-question, and "
        "tag-question analyses",
    ),
    176: (
        "hiya",
        "place demonstrative > third-person pronoun > self-confirmation > "
        "confirmation request",
    ),
}

MIXED_SPEAKER_IGT_RECORDS = {
    "ex041_r3",
    "ex056_r2",
    "ex056_r4",
    "ex063_r1",
    "ex092_r1",
    "ex178_a",
    "ex178_b",
}

EXCLUDED_NON_TRUKU_RECORD_IDS = {
    # Table 3-7 is a semantic-relation matrix, not an interlinear sentence.
    "ex072_r3",
    # Table 3-11 was flattened into a false IGT record. Its six attested
    # fusion forms are recovered separately by table_3_11_records().
    "ex086_r2",
    "ex177_r4",
}


SURFACE_FORM_VARIANTS: dict[str, tuple[str, tuple[str, ...]]] = {
    "ex005_b": (
        "Mimah ku qsiya.",
        ("Mimah ku qsiya ka yaku.",),
    ),
    "ex017_turn01": (
        "Gaga su hmuya?",
        ("Ga su hmuya?",),
    ),
    "ex017_turn02": (
        "Gisu ku mita patas.",
        (
            "Gaga ku mita patas.",
            "Ga ku mita patas.",
            "Nii ku mita patas.",
        ),
    ),
    "ex018_turn01": (
        "Dhuq ku da. Gaga su inu da?",
        ("Dhuq ku da. Ga su inu da?",),
    ),
    "ex018_turn03": (
        "Dhuq ku da. Gaga su inu da?",
        ("Dhuq ku da. Ga su inu da?",),
    ),
    "ex018_turn05": (
        "Dhuq ku da. Gaga su inu da?",
        ("Dhuq ku da. Ga su inu da?",),
    ),
    "ex018_turn06": (
        "Gaga ku suni da.",
        (
            "Ga ku suni da.",
            "Gaga ku da.",
            "Ga ku da.",
        ),
    ),
    "ex019_b": (
        "Wada inu ka tama su da.",
        ("Wada inu ka tama su.",),
    ),
    "ex019_d": (
        "Tna mnkan ku nhapuy ka sayang da.",
        (
            "Tna mnkan ku nhapuy ka shiga da.",
            "Jima mnkan ku nhapuy ka sayang da.",
            "Jima mnkan ku nhapuy ka shiga da.",
        ),
    ),
    "ex021_turn01": (
        "Nima ka patas gaga?",
        ("Nima ka patas kiya?",),
    ),
    "ex021_turn03": (
        "Ga meudus na? Payi kiya ga?",
        (),
    ),
    "ex033_b": (
        "Gaga hini ka patas su.",
        ("Gaga hiya ka patas su.",),
    ),
    "ex040_schema": (
        "nii",
        ("gaga",),
    ),
    "ex048_r2": (
        (
            "Seuxal, kingal dmux masu ga, mttuku balay uqun, "
            "kingal hngkawas kingal ruwan sapah."
        ),
        (
            (
                "Seuxal, kingal dmux masu ga, mttuku balay uqun, "
                "kingal ruwan sapah."
            ),
        ),
    ),
    "ex183_r1": (
        (
            "Seuxal, kingal dmux masu ga, mttuku balay uqun, "
            "kingal hngkawas kingal ruwan sapah."
        ),
        (
            (
                "Seuxal, kingal dmux masu ga, mttuku balay uqun, "
                "kingal ruwan sapah."
            ),
        ),
    ),
    "ex069_r2": (
        (
            "Lenglung do, ima da, wada mnda tmijil lnamu mu hiyi qhuni ga, "
            "hmuya ni mkan ka laqi ki uri dhug?"
        ),
        (
            (
                "Lenglung do, ima da, wada mnda tmijil lnamu mu qhuni ga, "
                "hmuya ni mkan ka laqi ki uri dhug?"
            ),
        ),
    ),
    "ex106_r1": (
        "Wada daya ka tama na ga da.",
        (),
    ),
    "ex146_turn01": (
        (
            "Ga inu ka pusu lnglungan namu? Peeniq hini ka lnglungan namu. "
            "Iya psai isil, kiya."
        ),
        (),
    ),
}

REALIGN_AFTER_SURFACE_CHANGE = {
    "ex005_b",
    "ex106_r1",
    "ex146_turn01",
}


def all_lines(text: str) -> list[Line]:
    pages = split_pages(text)
    return [
        Line(pdf_page, line_number, value.rstrip())
        for pdf_page, page in enumerate(pages, start=1)
        for line_number, value in enumerate(page.splitlines(), start=1)
    ]


def numbered_example_blocks(text: str) -> list[ExampleBlock]:
    lines = all_lines(text)
    starts: list[tuple[int, int]] = []
    expected = 1
    for index, line in enumerate(lines):
        if line.pdf_page < 27:
            continue
        match = EXAMPLE_RE.match(line.text)
        if match and int(match.group(1)) == expected:
            starts.append((expected, index))
            expected += 1
    if expected != 186:
        raise RuntimeError(f"Numbered example sequence stopped at {expected}")

    blocks: list[ExampleBlock] = []
    for position, (number, start) in enumerate(starts):
        end = starts[position + 1][1] if position + 1 < len(starts) else len(lines)
        blocks.append(ExampleBlock(number, tuple(lines[start:end])))
    return blocks


def normalize_spaces(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def load_original_sentence_decisions() -> dict[str, dict[str, object]]:
    expected_ids = {
        *(seed.stable_id for seed in TABLE_1_1_RECORDS),
        *(f"ex008_{label}" for label, *_ in EXAMPLE_8_PHRASES),
        "ex068_r1",
    }
    with ORIGINAL_SENTENCE_DECISIONS.open(
        encoding="utf-8",
        newline="",
    ) as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    required = {
        "id",
        "pdf_page",
        "expected_source",
        "surface",
        "alternate_surfaces_json",
        "decision_basis",
        "evidence",
        "review_status",
        "maintainer_ruling",
    }
    if len(rows) != 21 or any(set(row) != required for row in rows):
        raise ValueError("expected 21 exact original-sentence decisions")
    decisions: dict[str, dict[str, object]] = {}
    for row in rows:
        record_id = row["id"]
        if record_id in decisions:
            raise ValueError(f"duplicate original-sentence decision: {record_id}")
        if row["review_status"] != "source_checked":
            raise ValueError(f"unreviewed original-sentence decision: {record_id}")
        if not row["decision_basis"] or not row["evidence"] or not row["maintainer_ruling"]:
            raise ValueError(f"unsupported original-sentence decision: {record_id}")
        alternates = json.loads(row["alternate_surfaces_json"])
        if not isinstance(alternates, list) or not all(
            isinstance(value, str) and value for value in alternates
        ):
            raise ValueError(f"invalid alternate surfaces: {record_id}")
        decisions[record_id] = {**row, "alternate_surfaces": alternates}
    if set(decisions) != expected_ids:
        raise ValueError("original-sentence decision IDs differ from source-only rows")
    return decisions


ORIGINAL_SENTENCE_DECISION_ROWS = load_original_sentence_decisions()


def reviewed_surface(
    record_id: str,
    pdf_page: int,
    source_form: str,
) -> tuple[str, tuple[str, ...]]:
    """Return one exact source-checked surface without marker inference."""
    decision = ORIGINAL_SENTENCE_DECISION_ROWS[record_id]
    expected = {
        "pdf_page": str(pdf_page),
        "expected_source": source_form,
        "review_status": "source_checked",
    }
    for field, value in expected.items():
        if decision[field] != value:
            raise ValueError(
                f"{record_id}: surface decision {field} mismatch: "
                f"{decision[field]!r} != {value!r}"
            )
    surface = str(decision["surface"])
    alternates = tuple(decision["alternate_surfaces"])
    if not surface or any(
        re.search(r"[-=<>]", value)
        for value in (surface, *alternates)
    ):
        raise ValueError(f"{record_id}: unresolved reviewed surface {surface!r}")
    return surface, alternates


def clean_natural_line(text: str, example_number: int | None = None) -> str:
    if example_number is not None:
        text = re.sub(rf"^\s*\({example_number}\)\s*", "", text)
    text = re.sub(r"^\s*[a-z](?:[’'])?\.\s*", "", text)
    text = re.sub(r"^\s*\([ivxlcdm]+\)\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"^\s*(?:→\s*)?\d+\s+[A-Z][0-9]*:?\s*", "", text)
    text = re.sub(r"^\s*[A-Z][0-9]*:\s*", "", text)
    text = re.sub(r"\s+\d{1,3}\s*$", "", text)
    return normalize_spaces(text)


def latin_word_count(text: str) -> int:
    return len(LATIN_WORD_RE.findall(text))


def is_source_speaker_content(text: str) -> bool:
    cjk_count = len(CJK_RE.findall(text))
    if not cjk_count:
        return latin_word_count(text) >= 1
    latin_count = latin_word_count(text)
    return latin_count >= 2 and cjk_count <= latin_count


def is_latin_data_line(text: str) -> bool:
    if CJK_RE.search(text):
        return False
    if SOURCE_NOTE_RE.match(text):
        return False
    # a word line that wraps onto a line of its own with one loanword, e.g.
    # "<L2sanlincyunantaduyL2>." in ex144 (port audit card D2)
    if re.fullmatch(r"\s*<L2[^<>]+L2>[.,?!]*\s*", text):
        return True
    return latin_word_count(text) >= 2


def is_gloss_line(text: str) -> bool:
    return (
        (
            len(CJK_RE.findall(text)) >= 2
            # a one-character gloss line such as 好 or 是 under iq (port audit card D3)
            or bool(CJK_RE.search(text) and re.fullmatch(r"[\u4e00-\u9fff\s]+", text.strip()))
            or bool(re.fullmatch(r"(?:[A-Z][A-Z0-9.:-]*\s*)+", text.strip()))
        )
        and not re.search(r"[，。！？；：]", text)
        and not BRACKETED_ANALYSIS_RE.match(text)
    )


def nonblank_indices(lines: tuple[Line, ...]) -> list[int]:
    return [index for index, line in enumerate(lines) if line.text.strip()]


def source_line_span(start: Line, end: Line) -> str:
    if start.pdf_page == end.pdf_page:
        return f"{start.pdf_page}.{start.line_number}-{end.line_number}"
    return (
        f"{start.pdf_page}.{start.line_number}-"
        f"{end.pdf_page}.{end.line_number}"
    )


def layout_only_between(
    lines: tuple[Line, ...], start_index: int, end_index: int
) -> bool:
    return all(
        not line.text.strip() or re.fullmatch(r"\s*\d{1,3}\s*", line.text)
        for line in lines[start_index + 1 : end_index]
    )


def join_source_rows(rows: list[str]) -> str:
    return normalize_spaces(
        " ".join(
            re.sub(r"\s+\d{1,3}\s*$", "", row.strip())
            for row in rows
            if row.strip()
        )
    )


def join_gloss_rows(rows: list[str]) -> str:
    text = re.sub(
        r"(?<!\S)\d{1,3}(?!\S)",
        " ",
        join_source_rows(rows),
    )
    text = re.sub(r"(?<=\.)\s+(?=\S)", "", text)
    return normalize_spaces(text)


def aligned_source_units(
    segmented_rows: list[str], gloss_rows: list[str]
) -> tuple[list[str], list[str]]:
    """Recover word/gloss units from the source's horizontal column layout."""
    if len(segmented_rows) != len(gloss_rows):
        return [], []
    segmented_units: list[str] = []
    gloss_units: list[str] = []
    for segmented_row, gloss_row in zip(
        segmented_rows, gloss_rows, strict=True
    ):
        segmented_row = re.sub(
            r"\s+\d{1,3}\s*$", "", segmented_row.rstrip()
        ).lstrip()
        gloss_row = re.sub(r"\s+\d{1,3}\s*$", "", gloss_row.rstrip()).lstrip()
        token_matches = list(re.finditer(r"\S+", segmented_row))
        if not token_matches:
            continue
        token_matches = [
            match
            for match in token_matches
            if not re.fullmatch(
                r"(?:→?\d+|\.*\(\d+(?:\.\d+)?\)|\.*)",
                match.group(),
            )
        ]
        if not token_matches:
            continue
        row_segmented = [match.group() for match in token_matches]
        row_gloss: list[list[str]] = [[] for _ in row_segmented]
        minimum_index = 0
        for gloss_match in re.finditer(r"\S+", gloss_row):
            gloss_token = gloss_match.group()
            if re.fullmatch(r"\d{1,3}", gloss_token):
                continue
            index = min(
                range(minimum_index, len(token_matches)),
                key=lambda candidate: abs(
                    token_matches[candidate].start() - gloss_match.start()
                ),
            )
            if (
                "=" in gloss_token
                and index + 1 < len(row_segmented)
                and row_segmented[index + 1].startswith("=")
            ):
                host_gloss, clitic_gloss = gloss_token.split("=", 1)
                if host_gloss:
                    row_gloss[index].append(host_gloss)
                row_gloss[index + 1].append(f"={clitic_gloss}")
                minimum_index = index + 1
            else:
                row_gloss[index].append(gloss_token)
                minimum_index = index
        joined_gloss = [normalize_spaces(" ".join(value)) for value in row_gloss]
        if row_segmented and all(joined_gloss):
            segmented_units.extend(row_segmented)
            gloss_units.extend(joined_gloss)
            continue

        # Some dialogue rows lose their line-number indentation during parsing.
        # Retain a positional fallback only when it is unambiguous.
        fallback_gloss = gloss_row.split()
        if len(row_segmented) == len(fallback_gloss):
            segmented_units.extend(row_segmented)
            gloss_units.extend(fallback_gloss)
        else:
            return [], []
    return segmented_units, gloss_units


def split_morpheme_units(text: str) -> list[str]:
    normalized = text.replace("><", "> <")
    parts = MORPH_DELIMITER_RE.split(normalized)
    units: list[str] = []
    pending_prefix = ""
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if part in {"-", "=", "~"}:
            pending_prefix = part
            continue
        if part.startswith("<") and part.endswith(">"):
            units.append(part[1:-1])
            continue
        for token in part.split():
            stripped = token.strip(".,?!()[]")
            # Keep a closing parenthesis that belongs to the gloss itself:
            # 背(東西) must stay 背(東西), not lose its ")" to the edge strip.
            opened = stripped.count("(") - stripped.count(")")
            if opened > 0 and token.rstrip(".,?![]").endswith(")" * opened):
                stripped += ")" * opened
            token = stripped
            if token:
                units.append(f"{pending_prefix}{token}" if pending_prefix else token)
                pending_prefix = ""
    return units


def split_two_gloss_hosts(segmented: str, gloss: str) -> tuple[str, str]:
    """A unit whose one infix sits between two differently glossed pieces
    ('s<em>kuxul' glossed '動詞化<主事焦點>喜歡') is two morphemes, each with its
    own gloss: the unit becomes 's-<em>kuxul' / '動詞化-<主事焦點>喜歡', so the
    infix gloss is no longer deleted into one run-together root gloss
    ('動詞化喜歡'). Maintainer 2026-12-16, page "Why morpheme glosses disagree
    with word glosses", card 2: "Split into two morphemes, each with its own
    source gloss". Units whose gloss sides are equal or empty are unchanged."""
    forms, glosses = re.split(r"([-=~])", segmented), re.split(r"([-=~])", gloss)
    if len(forms) != len(glosses):
        return segmented, gloss
    for i in range(0, len(forms), 2):
        f, g = forms[i], glosses[i]
        if len(re.findall(r"<[^<>]+>", f)) != 1 or len(re.findall(r"<[^<>]+>", g)) != 1:
            continue
        fa, fb = re.split(r"<[^<>]+>", f)
        ga, gb = re.split(r"<[^<>]+>", g)
        if fa and fb and ga and gb and ga != gb:
            forms[i] = f.replace("<", "-<", 1)
            glosses[i] = g.replace("<", "-<", 1)
    return "".join(forms), "".join(glosses)


def aligned_morphemes(segmented: str, gloss: str) -> tuple[Morpheme, ...]:
    if "<" in segmented and ">" in segmented:
        infix_forms = re.findall(r"<([^<>]+)>", segmented)
        infix_glosses = re.findall(r"<([^<>]+)>", gloss)
        segmented, gloss = split_two_gloss_hosts(segmented, gloss)
        base_form = re.sub(r"<[^<>]+>", "", segmented)
        base_gloss = re.sub(r"<[^<>]+>", "", gloss)
        base_forms = split_morpheme_units(base_form)
        base_glosses = split_morpheme_units(base_gloss)
        if len(base_forms) == len(base_glosses) and len(infix_forms) == len(
            infix_glosses
        ):
            return tuple(
                [
                    Morpheme(form, gloss_value)
                    for form, gloss_value in zip(
                        base_forms, base_glosses, strict=True
                    )
                ]
                + [
                    Morpheme(f"-{form}-", f"<{gloss_value}>")
                    for form, gloss_value in zip(
                        infix_forms, infix_glosses, strict=True
                    )
                ]
            )
    forms = split_morpheme_units(segmented)
    glosses = split_morpheme_units(gloss)
    if forms and len(forms) == len(glosses):
        return tuple(
            Morpheme(form, gloss_value)
            for form, gloss_value in zip(forms, glosses, strict=True)
        )
    return ()


def tier_for_alignment(text: str, *, gloss: bool = False) -> str:
    text = re.sub(r"<L2([^<>]+)L2>", r"\1", text)
    text = re.sub(r"(?:→\s*)?\d+\s+(?=\.\.)", " ", text)
    text = re.sub(r"=\(\d+(?:\.\d+)?\)", "", text)
    text = re.sub(r"\.{2,}", " ", text)
    text = re.sub(r"\(\d+(?:\.\d+)?\)", " ", text)
    text = re.sub(r"\s*/\s*", "/", text)
    text = re.sub(r"=\s+", " ", text)
    text = text.replace("[", "").replace("]", "")
    text = re.sub(r"(?<!\S)[.,;:](?!\S)", " ", text)
    if gloss:
        text = re.sub(r"\(\([^()]*\)\)", " ", text)
        text = re.sub(r"(\S+)\s*;\s*(\S+)", r"\1/\2", text)
        text = re.sub(r"(?<!\S)\d{1,3}(?!\S)", " ", text)
    return normalize_spaces(text)


def natural_tokens(text: str) -> list[str]:
    return [
        token
        for token in text.split()
        if re.search(r"[A-Za-z0-9]", token)
        and not re.fullmatch(r"\([ivxlcdm]+\)", token, flags=re.IGNORECASE)
    ]


def alignment_key(text: str) -> str:
    text = re.sub(r"<L2([^<>]+)L2>", r"\1", text)
    text = re.sub(r"<([^<>]+)>", r"\1", text)
    return re.sub(r"[^A-Za-z0-9]", "", text).casefold()


def sequence_alignment(
    natural_words: list[str], segmented_words: list[str]
) -> tuple[list[int | None], set[int]]:
    """Align source natural and segmented words without shifting later tokens."""
    natural_count = len(natural_words)
    segmented_count = len(segmented_words)
    gap_score = -0.8
    scores = [
        [float("-inf")] * (segmented_count + 1)
        for _ in range(natural_count + 1)
    ]
    actions = [[""] * (segmented_count + 1) for _ in range(natural_count + 1)]
    scores[0][0] = 0.0
    for natural_index in range(1, natural_count + 1):
        scores[natural_index][0] = natural_index * gap_score
        actions[natural_index][0] = "natural_gap"
    for segmented_index in range(1, segmented_count + 1):
        scores[0][segmented_index] = segmented_index * gap_score
        actions[0][segmented_index] = "segmented_gap"

    for natural_index in range(1, natural_count + 1):
        natural_key = alignment_key(natural_words[natural_index - 1])
        for segmented_index in range(1, segmented_count + 1):
            segmented_key = alignment_key(segmented_words[segmented_index - 1])
            ratio = (
                SequenceMatcher(None, natural_key, segmented_key).ratio()
                if natural_key and segmented_key
                else 0.0
            )
            candidates = (
                (
                    scores[natural_index - 1][segmented_index - 1]
                    + (6.0 * ratio - 2.0),
                    "match",
                ),
                (
                    scores[natural_index - 1][segmented_index] + gap_score,
                    "natural_gap",
                ),
                (
                    scores[natural_index][segmented_index - 1] + gap_score,
                    "segmented_gap",
                ),
            )
            scores[natural_index][segmented_index], actions[natural_index][
                segmented_index
            ] = max(candidates, key=lambda value: value[0])

    mapping: list[int | None] = [None] * natural_count
    matched_segmented: set[int] = set()
    natural_index = natural_count
    segmented_index = segmented_count
    while natural_index or segmented_index:
        action = actions[natural_index][segmented_index]
        if action == "match":
            mapping[natural_index - 1] = segmented_index - 1
            matched_segmented.add(segmented_index - 1)
            natural_index -= 1
            segmented_index -= 1
        elif action == "natural_gap":
            natural_index -= 1
        elif action == "segmented_gap":
            segmented_index -= 1
        else:
            raise RuntimeError("Word alignment backtracking failed.")
    return mapping, matched_segmented


def align_words(
    natural: str,
    segmented: str,
    gloss: str,
    *,
    source_units: tuple[list[str], list[str]] | None = None,
) -> tuple[tuple[Word, ...], str]:
    natural_words = natural_tokens(natural)
    flat_segmented_words = tier_for_alignment(segmented).split()
    flat_gloss_words = tier_for_alignment(gloss, gloss=True).split()
    if len(flat_segmented_words) == len(flat_gloss_words):
        segmented_words = flat_segmented_words
        gloss_words = flat_gloss_words
    elif source_units and all(source_units):
        segmented_words = [
            tier_for_alignment(value)
            for value in source_units[0]
            if tier_for_alignment(value)
        ]
        gloss_words = [
            tier_for_alignment(value, gloss=True)
            for value in source_units[1]
            if tier_for_alignment(value, gloss=True)
        ]
    else:
        segmented_words = flat_segmented_words
        gloss_words = flat_gloss_words
    if len(gloss_words) == len(segmented_words) + 1:
        for index in range(len(gloss_words) - 1):
            if gloss_words[index] == gloss_words[index + 1]:
                gloss_words.pop(index)
                break
    gloss_mismatch = len(segmented_words) != len(gloss_words)
    mismatch_status = (
        f"source_gloss_unaligned:{len(segmented_words)}_segmented:"
        f"{len(gloss_words)}_gloss"
    )
    if gloss_mismatch:
        gloss_words = [""] * len(segmented_words)
    paired_tiers = [
        (segmented_word, gloss_word)
        for segmented_word, gloss_word in zip(
            segmented_words, gloss_words, strict=True
        )
        if re.search(r"[A-Za-z0-9]", segmented_word)
    ]
    segmented_words = [value[0] for value in paired_tiers]
    gloss_words = [value[1] for value in paired_tiers]
    expanded_segmented: list[str] = []
    expanded_gloss: list[str] = []
    for segmented_word, gloss_word in zip(
        segmented_words, gloss_words, strict=True
    ):
        segmented_parts = (
            [segmented_word]
            if segmented_word.startswith("=")
            else re.split(r"(?==)", segmented_word)
        )
        gloss_parts = (
            [gloss_word]
            if gloss_word.startswith("=")
            else re.split(r"(?==)", gloss_word)
        )
        if len(segmented_parts) == len(gloss_parts):
            expanded_segmented.extend(segmented_parts)
            expanded_gloss.extend(gloss_parts)
        else:
            expanded_segmented.append(segmented_word)
            expanded_gloss.append(gloss_word)
    if abs(len(expanded_segmented) - len(natural_words)) < abs(
        len(segmented_words) - len(natural_words)
    ):
        segmented_words = expanded_segmented
        gloss_words = expanded_gloss

    mapping, matched_segmented = sequence_alignment(
        natural_words, segmented_words
    )
    words: list[Word] = []
    fully_aligned = True
    for word_index, natural_word in enumerate(natural_words):
        segmented_index = mapping[word_index]
        if segmented_index is None:
            words.append(Word(form=natural_word, segmented="", gloss=""))
            fully_aligned = False
            continue
        segmented_word = segmented_words[segmented_index]
        gloss_word = gloss_words[segmented_index]
        morphemes = aligned_morphemes(segmented_word, gloss_word)
        if not morphemes:
            fully_aligned = False
        words.append(
            Word(
                form=natural_word,
                segmented=segmented_word,
                gloss=gloss_word,
                morphemes=morphemes,
            )
        )
    if len(matched_segmented) != len(segmented_words) or any(
        segmented_index is None for segmented_index in mapping
    ):
        if gloss_mismatch:
            return tuple(words), mismatch_status
        return tuple(words), "partial_word_alignment"
    if gloss_mismatch:
        return tuple(words), mismatch_status
    return tuple(words), "aligned" if fully_aligned else "word_aligned"


def chinese_translation_after(
    lines: tuple[Line, ...], start_index: int, limit: int = 8
) -> str:
    parts: list[str] = []
    for line in lines[start_index : start_index + limit]:
        text = line.text.strip()
        if not text:
            if parts:
                break
            continue
        if BRACKETED_ANALYSIS_RE.match(text):
            continue
        if SOURCE_NOTE_RE.match(text):
            continue
        if CJK_RE.search(text):
            parts.append(text)
            if re.search(r"[。！？）]$", text):
                return normalize_spaces("".join(parts))
            continue
        if parts:
            break
    return ""


def speaker_from_natural_line(text: str) -> tuple[str, str] | None:
    text = re.sub(r"^\s*\(\d+\)\s*", "", text)
    text = re.sub(r"^\s*[a-z]\.\s*", "", text)
    match = SPEAKER_RE.match(text)
    if not match or not is_source_speaker_content(match.group(2)):
        return None
    return match.group(1), clean_natural_line(match.group(2))


def nearby_gloss_index(lines: tuple[Line, ...], start: int) -> int | None:
    for index in range(start + 1, min(len(lines), start + 6)):
        value = lines[index].text.strip()
        if not value:
            break
        if SPEAKER_RE.match(value):
            break
        if is_gloss_line(value):
            return index
    return None


def speaker_translation_values(
    lines: tuple[Line, ...],
) -> dict[str, list[str]]:
    values: dict[str, list[str]] = {}
    active_speaker = ""
    active_value = ""

    def flush() -> None:
        nonlocal active_speaker, active_value
        if active_speaker and active_value:
            values.setdefault(active_speaker, []).append(normalize_spaces(active_value))
        active_speaker = ""
        active_value = ""

    for line in lines:
        match = CHINESE_SPEAKER_RE.match(line.text)
        if (
            match
            and CJK_RE.search(match.group(2))
            and not is_source_speaker_content(match.group(2))
        ):
            flush()
            active_speaker, active_value = match.groups()
            continue
        if active_speaker:
            if not line.text.strip():
                flush()
            elif CJK_RE.search(line.text) and not SPEAKER_RE.match(line.text):
                active_value = f"{active_value}{line.text.strip()}"
            else:
                flush()
    flush()
    return values


def collect_unlabelled_tiers(
    lines: tuple[Line, ...], natural_index: int
) -> tuple[str, str, int]:
    segmented_rows: list[str] = []
    gloss_rows: list[str] = []
    end = natural_index
    for index in range(natural_index + 1, len(lines)):
        value = lines[index].text.strip()
        if not value:
            break
        if SPEAKER_RE.match(value) or CHINESE_SPEAKER_RE.match(value):
            break
        if is_gloss_line(value):
            gloss_rows.append(value)
            end = index
        elif is_latin_data_line(value) or latin_word_count(value) == 1:
            segmented_rows.append(value)
            end = index
        else:
            break
    return join_source_rows(segmented_rows), join_gloss_rows(gloss_rows), end


def collect_labelled_tiers(
    lines: tuple[Line, ...], tier_index: int
) -> tuple[str, str, int]:
    speaker_match = speaker_from_natural_line(lines[tier_index].text)
    if not speaker_match:
        return "", "", tier_index
    _, first_row = speaker_match
    segmented_rows = [first_row]
    gloss_rows: list[str] = []
    end = tier_index
    for index in range(tier_index + 1, len(lines)):
        value = lines[index].text.strip()
        if not value:
            break
        if SPEAKER_RE.match(value) or CHINESE_SPEAKER_RE.match(value):
            break
        if is_gloss_line(value):
            gloss_rows.append(value)
            end = index
        elif is_latin_data_line(value) or latin_word_count(value) == 1:
            segmented_rows.append(value)
            end = index
        else:
            break
    return join_source_rows(segmented_rows), join_gloss_rows(gloss_rows), end


def simple_speaker_records(block: ExampleBlock) -> list[LinguisticRecord]:
    natural_rows: list[dict[str, object]] = []
    unmatched: dict[str, list[int]] = {}
    tier_rows: set[int] = set()

    for index, line in enumerate(block.lines):
        parsed = speaker_from_natural_line(line.text)
        if not parsed:
            continue
        speaker, form = parsed
        gloss_index = nearby_gloss_index(block.lines, index)
        if unmatched.get(speaker) and gloss_index is not None:
            natural_position = unmatched[speaker].pop(0)
            segmented, gloss, end = collect_labelled_tiers(block.lines, index)
            natural_rows[natural_position]["segmented"] = segmented
            natural_rows[natural_position]["gloss"] = gloss
            natural_rows[natural_position]["tier_end"] = end
            tier_rows.add(index)
            continue

        segmented, gloss, end = collect_unlabelled_tiers(block.lines, index)
        natural_rows.append(
            {
                "speaker": speaker,
                "form": form,
                "index": index,
                "segmented": segmented,
                "gloss": gloss,
                "tier_end": end,
            }
        )
        if not gloss:
            unmatched.setdefault(speaker, []).append(len(natural_rows) - 1)

    translations = speaker_translation_values(block.lines)
    translation_positions: dict[str, int] = {}
    records: list[LinguisticRecord] = []
    for row in natural_rows:
        speaker = str(row["speaker"])
        form = str(row["form"])
        source_index = int(row["index"])
        segmented = str(row["segmented"])
        gloss = str(row["gloss"])
        tier_end = int(row["tier_end"])
        words, alignment = (
            align_words(form, segmented, gloss)
            if segmented and gloss
            else ((), "not_aligned")
        )
        speaker_position = translation_positions.get(speaker, 0)
        translation_positions[speaker] = speaker_position + 1
        source_translations = translations.get(speaker, [])
        record = LinguisticRecord(
            stable_id=f"ex{block.number:03d}_turn{len(records) + 1:02d}",
            source_kind="numbered_speaker_example",
            pdf_page=block.lines[source_index].pdf_page,
            printed_page=printed_page(block.lines[source_index].pdf_page),
            pdf_lines=(
                f"{block.lines[source_index].pdf_page}."
                f"{block.lines[source_index].line_number}-{block.lines[tier_end].line_number}"
            ),
            form=form,
            example_number=str(block.number),
            subexample=f"turn{len(records) + 1}",
            speaker=speaker,
            segmented=segmented,
            gloss=gloss,
            words=words,
            raw_block="\n".join(
                line.text for line in block.lines[source_index : tier_end + 1]
            ),
            alignment_status=alignment,
        )
        if speaker_position < len(source_translations):
            record.translations.append(
                Translation("zho", source_translations[speaker_position])
            )
        records.append(record)
    return records


def simple_igt_records(block: ExampleBlock) -> list[LinguisticRecord]:
    lines = block.lines
    positions = nonblank_indices(lines)
    records: list[LinguisticRecord] = []
    used_natural_indices: set[int] = set()

    for slot in range(len(positions) - 2):
        natural_index, segmented_index, gloss_index = positions[slot : slot + 3]
        natural_start = natural_index
        natural_position = slot
        while natural_position > 0:
            previous_index = positions[natural_position - 1]
            current_index = positions[natural_position]
            previous_line = lines[previous_index]
            current_line = lines[current_index]
            if (
                previous_line.pdf_page != current_line.pdf_page
                or previous_line.line_number + 1 != current_line.line_number
                or not is_latin_data_line(previous_line.text)
                or SOURCE_NOTE_RE.match(previous_line.text)
            ):
                break
            natural_start = previous_index
            natural_position -= 1
        natural_raw = " ".join(
            line.text.strip() for line in lines[natural_start : natural_index + 1]
        )
        segmented_raw = lines[segmented_index].text
        gloss_raw = lines[gloss_index].text
        natural = clean_natural_line(natural_raw, block.number)
        segmented = normalize_spaces(segmented_raw)
        gloss = normalize_spaces(gloss_raw)
        if any(
            index in used_natural_indices
            for index in range(natural_start, natural_index + 1)
        ):
            continue
        if not is_latin_data_line(natural):
            continue
        if not is_latin_data_line(segmented):
            continue
        if not is_gloss_line(gloss):
            continue
        # Natural and segmented rows should either differ in morphology or
        # in capitalization. This rejects adjacent prose/source-title lines.
        if (
            not re.search(r"[-=~<>]", segmented)
            and natural.casefold() == segmented.casefold()
        ):
            continue

        segmented_rows = [segmented_raw]
        gloss_rows = [gloss_raw]
        last_gloss_index = gloss_index
        cursor = slot + 3
        while cursor + 1 < len(positions):
            next_segmented_index = positions[cursor]
            if re.fullmatch(
                r"\s*\d{1,3}\s*", lines[next_segmented_index].text
            ):
                cursor += 1
                continue
            next_gloss_index = positions[cursor + 1]
            next_segmented = normalize_spaces(lines[next_segmented_index].text)
            next_gloss = normalize_spaces(lines[next_gloss_index].text)
            if (
                is_latin_data_line(next_segmented)
                and is_gloss_line(next_gloss)
                and (
                    next_segmented_index - last_gloss_index <= 2
                    or (
                        lines[next_segmented_index].pdf_page
                        != lines[last_gloss_index].pdf_page
                        and layout_only_between(
                            lines, last_gloss_index, next_segmented_index
                        )
                    )
                )
            ):
                segmented_rows.append(lines[next_segmented_index].text)
                gloss_rows.append(lines[next_gloss_index].text)
                last_gloss_index = next_gloss_index
                cursor += 2
                continue
            break

        segmented = join_source_rows(segmented_rows)
        gloss = join_gloss_rows(gloss_rows)
        source_units = aligned_source_units(segmented_rows, gloss_rows)
        words, alignment = align_words(
            natural,
            segmented,
            gloss,
            source_units=source_units,
        )
        translation = chinese_translation_after(lines, last_gloss_index + 1)
        subexample_match = re.match(
            rf"^\s*\({block.number}\)\s*([a-z])\.", natural_raw
        ) or SUBEXAMPLE_RE.match(natural_raw)
        subexample = subexample_match.group(1) if subexample_match else ""
        stable_suffix = subexample or f"r{len(records) + 1}"
        record = LinguisticRecord(
            stable_id=f"ex{block.number:03d}_{stable_suffix}",
            source_kind="numbered_example",
            pdf_page=lines[natural_start].pdf_page,
            printed_page=printed_page(lines[natural_start].pdf_page),
            pdf_lines=source_line_span(
                lines[natural_start], lines[last_gloss_index]
            ),
            form=natural,
            example_number=str(block.number),
            subexample=subexample,
            segmented=segmented,
            gloss=gloss,
            words=words,
            raw_block="\n".join(
                line.text for line in lines[natural_start : last_gloss_index + 1]
            ),
            alignment_status=alignment,
        )
        if translation:
            record.translations.append(Translation("zho", translation))
        if not words:
            record.notes.append(
                "Source segmentation/gloss retained in the extraction report; "
                "token alignment requires review."
            )
        records.append(record)
        used_natural_indices.update(range(natural_start, natural_index + 1))
    return records


def dialogue_transcript(lines: tuple[Line, ...]) -> list[tuple[str, str, int]]:
    turns: list[tuple[str, str, int]] = []
    in_transcript = False
    blank_after_turn = False
    for index, line in enumerate(lines):
        if IGT_TURN_RE.match(line.text):
            break
        if not line.text.strip():
            if turns:
                blank_after_turn = True
            continue
        if blank_after_turn:
            break
        parsed_speaker = speaker_from_natural_line(line.text)
        if parsed_speaker:
            in_transcript = True
            speaker, value = parsed_speaker
            turns.append((speaker, value, index))
            continue
        if (
            in_transcript
            and turns
            and line.text.strip()
            and latin_word_count(line.text) >= 2
        ):
            speaker, value, start = turns[-1]
            turns[-1] = (speaker, normalize_spaces(f"{value} {line.text}"), start)
    return turns


def footnote_page_break(lines: tuple[Line, ...], index: int, last_turn: int) -> int | None:
    """Index of the gloss turn that continues an example on the next page after
    a footnote, or None. Everything from `index` to that turn must be on the
    footnote's page (the footnote and the page number) or blank."""
    page = lines[index].pdf_page
    for later in range(index + 1, len(lines)):
        line = lines[later]
        if line.pdf_page == page or not line.text.strip():
            continue
        match = IGT_TURN_RE.match(line.text)
        if line.pdf_page == page + 1 and match and int(match.group(1)) == last_turn + 1:
            return later
        return None
    return None


def dialogue_igt(lines: tuple[Line, ...]) -> list[tuple[str, str, str, int, int]]:
    turns: list[tuple[str, str, str, int, int]] = []
    current: tuple[str, list[str], list[str], int, int] | None = None
    turn_numbers: list[int] = []
    skip_until = -1
    for index, line in enumerate(lines):
        if index < skip_until:
            continue
        match = IGT_TURN_RE.match(line.text)
        if match:
            turn_numbers.append(int(match.group(1)))
            if current:
                speaker, segmented, gloss, start, end = current
                turns.append(
                    (
                        speaker,
                        join_source_rows(segmented),
                        join_gloss_rows(gloss),
                        start,
                        end,
                    )
                )
            _, speaker, value = match.groups()
            current = (speaker, [value], [], index, index)
            continue
        if current is None:
            continue
        speaker, segmented, gloss, start, _ = current
        value = line.text.strip()
        if not value:
            continue
        if CHINESE_SPEAKER_RE.match(line.text):
            break
        if is_gloss_line(value):
            gloss.append(value)
        elif is_latin_data_line(value):
            segmented.append(value)
        elif CJK_RE.search(value) and re.search(r"[。！？]$", value):
            # A Chinese sentence normally starts the translations. But a footnote
            # at the foot of a page looks the same; if the next numbered gloss
            # turn, with the next number, starts the next page, skip to it
            # (port audit card D1: ex116, ex121).
            resume = footnote_page_break(lines, index, turn_numbers[-1])
            if resume is None:
                break
            skip_until = resume
            continue
        current = (speaker, segmented, gloss, start, index)
    if current:
        speaker, segmented, gloss, start, end = current
        turns.append(
            (
                speaker,
                join_source_rows(segmented),
                join_gloss_rows(gloss),
                start,
                end,
            )
        )
    return turns


def dialogue_translations(lines: tuple[Line, ...]) -> list[tuple[str, str]]:
    values: list[tuple[str, str]] = []
    active = False
    for line in lines:
        match = CHINESE_SPEAKER_RE.match(line.text)
        if (
            match
            and CJK_RE.search(match.group(2))
            and not is_source_speaker_content(match.group(2))
        ):
            if re.fullmatch(r"[（(]?點頭[）)]?", match.group(2).strip()):
                continue
            active = True
            speaker, value = match.groups()
            values.append((speaker, normalize_spaces(value)))
            continue
        if active and values and line.text.strip() and CJK_RE.search(line.text):
            speaker, value = values[-1]
            values[-1] = (
                speaker,
                normalize_spaces(f"{value}{line.text.strip()}"),
            )
        elif active and not line.text.strip():
            active = False
        elif active and line.text.strip():
            break
    return [
        (speaker, re.sub(r"\s+\d{1,3}\s*$", "", value))
        for speaker, value in values
    ]


def align_speaker_sequences(
    source_speakers: list[str], target_speakers: list[str]
) -> list[int | None]:
    mapping: list[int | None] = []
    target_index = 0
    for source_speaker in source_speakers:
        match_index = next(
            (
                index
                for index in range(target_index, len(target_speakers))
                if target_speakers[index] == source_speaker
            ),
            None,
        )
        mapping.append(match_index)
        if match_index is not None:
            target_index = match_index + 1
    return mapping


def dialogue_records(block: ExampleBlock) -> list[LinguisticRecord]:
    if not any(IGT_TURN_RE.match(line.text) for line in block.lines):
        return []
    transcript = dialogue_transcript(block.lines)
    if not transcript:
        return []
    igt = dialogue_igt(block.lines)
    translations = dialogue_translations(block.lines)
    igt_mapping = align_speaker_sequences(
        [speaker for speaker, _, _ in transcript],
        [speaker for speaker, *_ in igt],
    )
    translation_mapping = align_speaker_sequences(
        [speaker for speaker, _, _ in transcript],
        [speaker for speaker, _ in translations],
    )
    records: list[LinguisticRecord] = []
    for index, (speaker, form, source_index) in enumerate(transcript, start=1):
        record = LinguisticRecord(
            stable_id=f"ex{block.number:03d}_turn{index:02d}",
            source_kind="numbered_dialogue",
            pdf_page=block.lines[source_index].pdf_page,
            printed_page=printed_page(block.lines[source_index].pdf_page),
            pdf_lines=(
                f"{block.lines[source_index].pdf_page}."
                f"{block.lines[source_index].line_number}"
            ),
            form=form,
            example_number=str(block.number),
            subexample=f"turn{index}",
            speaker=speaker,
            raw_block=block.lines[source_index].text,
        )
        mapped_igt_index = igt_mapping[index - 1]
        if mapped_igt_index is not None:
            igt_speaker, segmented, gloss, start, end = igt[mapped_igt_index]
            if igt_speaker == speaker:
                record.segmented = segmented
                record.gloss = gloss
                record.words, record.alignment_status = align_words(
                    form, segmented, gloss
                )
                record.pdf_lines = (
                    f"{record.pdf_lines}|{block.lines[start].pdf_page}."
                    f"{block.lines[start].line_number}-{block.lines[end].line_number}"
                )
            else:
                record.alignment_status = "speaker_order_mismatch"
                record.notes.append(
                    f"Natural speaker {speaker} did not align with IGT speaker "
                    f"{igt_speaker}."
                )
        mapped_translation_index = translation_mapping[index - 1]
        if mapped_translation_index is not None:
            translation_speaker, translation = translations[
                mapped_translation_index
            ]
            if translation_speaker == speaker:
                record.translations.append(Translation("zho", translation))
        records.append(record)
    return records


def table_records() -> list[LinguisticRecord]:
    records: list[LinguisticRecord] = []
    for seed in TABLE_1_1_RECORDS:
        surface_form, alternate_forms = reviewed_surface(
            seed.stable_id,
            seed.pdf_page,
            seed.form,
        )
        words, alignment = align_words(
            surface_form,
            seed.segmented,
            seed.gloss,
        )
        notes = [seed.notes]
        translations = [Translation("eng", seed.english)]
        if seed.stable_id == "table1_1_kehenu":
            translations = [
                Translation("eng", "How much is his bigness/tallness?"),
                Translation("eng", "How big/tall is he?", "alt"),
            ]
        records.append(
            LinguisticRecord(
                stable_id=seed.stable_id,
                source_kind="table_1_1",
                pdf_page=seed.pdf_page,
                printed_page=printed_page(seed.pdf_page),
                pdf_lines=f"{seed.pdf_page}.table_1_1",
                form=surface_form,
                example_number="table 1-1",
                subexample=seed.entry,
                segmented=seed.segmented,
                gloss=seed.gloss,
                gloss_language="eng",
                words=words,
                translations=translations,
                alternate_forms=list(alternate_forms),
                notes=notes,
                alignment_status=alignment,
            )
        )
    return records


def table_3_11_records() -> list[LinguisticRecord]:
    """Recover the attested fusion forms from dissertation Table 3-11."""
    values = (
        ("dga", "da + ga"),
        ("kido", "kiya + do"),
        ("kida", "kiya + da"),
        ("kika", "kiya + ka"),
        ("hido", "hini/hiya + do"),
        ("hida", "hini/hiya + da"),
    )
    return [
        LinguisticRecord(
            stable_id=f"table3_11_{form}",
            source_kind="table_3_11",
            pdf_page=137,
            printed_page=printed_page(137),
            pdf_lines="137.table_3_11",
            form=form,
            example_number="table 3-11",
            subexample=form,
            notes=[f"Fusion form from {components}."],
        )
        for form, components in values
    ]


def example_8_records() -> list[LinguisticRecord]:
    records: list[LinguisticRecord] = []
    for label, source_form, translation, description in EXAMPLE_8_PHRASES:
        record_id = f"ex008_{label}"
        pdf_page = 38 if label <= "f" else 39
        surface_form, alternate_forms = reviewed_surface(
            record_id,
            pdf_page,
            source_form,
        )
        notes = [f"Source noun-phrase order: {description}."]
        surface_words = natural_tokens(surface_form)
        segmented_words = tier_for_alignment(source_form).split()
        words = (
            tuple(
                Word(form=surface, segmented=segmented, gloss="")
                for surface, segmented in zip(
                    surface_words,
                    segmented_words,
                    strict=True,
                )
            )
            if len(surface_words) == len(segmented_words)
            else ()
        )
        records.append(
            LinguisticRecord(
                stable_id=record_id,
                source_kind="numbered_phrase_paradigm",
                pdf_page=pdf_page,
                printed_page=printed_page(pdf_page),
                pdf_lines=f"{pdf_page}.example_8{label}",
                form=surface_form,
                example_number="8",
                subexample=label,
                segmented=source_form,
                words=words,
                alternate_forms=list(alternate_forms),
                translations=[Translation("zho", translation)],
                notes=notes,
                alignment_status="word_aligned" if words else "not_aligned",
            )
        )
    return records


def structural_example_records() -> list[LinguisticRecord]:
    pages = {32: 77, 37: 80, 40: 82, 149: 213, 176: 247}
    return [
        LinguisticRecord(
            stable_id=f"ex{number:03d}_schema",
            source_kind="grammatical_schema",
            pdf_page=pages[number],
            printed_page=printed_page(pages[number]),
            pdf_lines=f"{pages[number]}.example_{number}",
            form=form,
            example_number=str(number),
            subexample="schema",
            notes=[description],
        )
        for number, (form, description) in STRUCTURAL_EXAMPLES.items()
    ]


def example_55_inline_records() -> list[LinguisticRecord]:
    values = (
        ("a", "Kiya bi ka kari su.", "你說得非常正確。", "affirmative predicate"),
        ("b", "Smkuxul su bi tmalang hug?", "你很喜歡跑步嗎？", "question"),
        ("c", "Kiya o.", "是喔", "affirmative response"),
        (
            "d",
            "Ini su ekan nhapuy na, kiya?",
            "你還沒吃過飯，是嗎？",
            "confirmation tag",
        ),
    )
    return [
        LinguisticRecord(
            stable_id=f"inline_p100_{label}",
            source_kind="inline_prose_example",
            pdf_page=100,
            printed_page=printed_page(100),
            pdf_lines="100.20-26",
            form=form,
            example_number="inline after example 55",
            subexample=label,
            translations=[Translation("zho", translation)],
            notes=[description],
        )
        for label, form, translation, description in values
    ]


def example_64_record() -> LinguisticRecord:
    natural = (
        "Ini kla smalu ana manu ka baga, mdka ungat tduling emputung ka baga sun. "
        "Kiya ni niqan ka kari o wana kuyuh ka mcinun msa o, aji o, duma "
        "lnglungan dha o wana kuyuh ka mcinun ni miri msa, kiya ni snaw ka "
        "ssaun dha o mgkala."
    )
    segmented = (
        "ini kla s<m>alu ana manu ka baga, mdka ungat tduling em-putung ka baga "
        "sun. kiya ni niqan ka kari o wana kuyuh ka m-cinun msa o, aji o, duma "
        "lnglunan=dha o wana kuyuh ka m-cinun ni miri msa, kiya ni snaw ka "
        "s~usa-un=dha o m-g-kala"
    )
    gloss = (
        "否定詞 知道 <主事焦點>做 無定 什麼 主格 手 像.主事焦點 沒有 手指 "
        "主事焦點-斷掉 主格 手 稱作 那 連接詞 有 主格 話 主題 只有 女人 補語連詞 "
        "主事焦點-織布 說.主事焦點 助詞 否定詞 助詞 有些 想法=他們.屬格 主題 "
        "只有 女人 補語連詞 主事焦點-織布 連接詞 編織 說.主事焦點 那 連接詞 男人 "
        "主格 重疊~去-受惠焦點=他們.屬格 主題標記 主事焦點-動詞化-超過"
    )
    translation = (
        "笨拙就好像什麼都不會做的手，好像手指斷了一樣。所以就有「只有女人才會"
        "織布」這樣的話，這些人認為只有女人才會織布和編織，事實上，男人的手工藝"
        "編織等能力是超過女性他們的。"
    )
    words, alignment = align_words(natural, segmented, gloss)
    return LinguisticRecord(
        stable_id="ex064_r1",
        source_kind="numbered_example",
        pdf_page=111,
        printed_page=printed_page(111),
        pdf_lines="111.40-43|112.1-19",
        form=natural,
        example_number="64",
        segmented=segmented,
        gloss=gloss,
        words=words,
        translations=[Translation("zho", translation)],
        alignment_status=alignment,
    )


def example_92_records(block: ExampleBlock) -> list[LinguisticRecord]:
    narrative = next(
        record
        for record in simple_igt_records(block)
        if record.stable_id == "ex092_r1"
    )
    narrative.stable_id = "ex092_a"
    narrative.subexample = "a"

    seeds = (
        (
            "ex092_b_turn01",
            "A",
            "Psaun inu?",
            "powsa-un inu?",
            "放-受事焦點 哪裡",
            "要放哪裡？",
            "142.12-17",
        ),
        (
            "ex092_b_turn02",
            "B",
            "Powsa siyaw ni baga su gani.",
            "powsa siyaw ni baga=su gaga.ni.↓",
            "放 旁邊 連接詞 手=你.屬格 那.助詞",
            "放在你那個手旁邊。",
            "142.13-19",
        ),
    )
    records = [narrative]
    for stable_id, speaker, form, segmented, gloss, translation, locator in seeds:
        words, alignment = align_words(form, segmented, gloss)
        records.append(
            LinguisticRecord(
                stable_id=stable_id,
                source_kind="numbered_dialogue",
                pdf_page=142,
                printed_page=printed_page(142),
                pdf_lines=locator,
                form=form,
                example_number="92",
                subexample=f"b_{speaker.lower()}",
                speaker=speaker,
                segmented=segmented,
                gloss=gloss,
                words=words,
                translations=[Translation("zho", translation)],
                raw_block=(
                    f"{form}\n{segmented}\n{gloss}\n{translation}"
                ),
                alignment_status=alignment,
            )
        )
    return records


def truku_abstract_records(text: str) -> list[LinguisticRecord]:
    page = split_pages(text)[10]
    body = re.sub(r"^\s*Kari Gnhuway\s*", "", page)
    body = re.sub(r"\s*Lowking Nowbucyang\s+2019\.08\.16\s*$", "", body)
    body = normalize_spaces(body)
    sentences = [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+", body)
        if latin_word_count(sentence) >= 2
    ]
    return [
        LinguisticRecord(
            stable_id=f"abstract_{index:02d}",
            source_kind="Truku_abstract",
            pdf_page=11,
            printed_page="",
            pdf_lines="11.abstract",
            form=sentence,
            notes=["Truku-language dissertation abstract; no aligned translation."],
        )
        for index, sentence in enumerate(sentences, start=1)
    ]


def extract_main_records(text: str) -> tuple[list[LinguisticRecord], list[int]]:
    records = (
        table_records()
        + truku_abstract_records(text)
        + example_8_records()
        + table_3_11_records()
        + structural_example_records()
        + example_55_inline_records()
    )
    missing_examples: list[int] = []
    for block in numbered_example_blocks(text):
        if block.number not in TRUKU_EXAMPLES:
            continue
        if block.number in STRUCTURAL_EXAMPLES or block.number == 8:
            continue
        if block.number == 64:
            records.append(example_64_record())
            continue
        if block.number == 92:
            records.extend(example_92_records(block))
            continue
        extracted = dialogue_records(block)
        if not extracted and any(
            speaker_from_natural_line(line.text) for line in block.lines
        ):
            extracted = simple_speaker_records(block)
            existing_forms = {
                normalize_spaces(record.form).casefold()
                for record in extracted
            }
            extracted.extend(
                record
                for record in simple_igt_records(block)
                if record.stable_id in MIXED_SPEAKER_IGT_RECORDS
                and normalize_spaces(record.form).casefold()
                not in existing_forms
            )
        if not extracted:
            extracted = simple_igt_records(block)
        if not extracted:
            missing_examples.append(block.number)
        records.extend(extracted)
    records = [
        record
        for record in records
        if record.stable_id not in EXCLUDED_NON_TRUKU_RECORD_IDS
    ]
    for record in records:
        if record.stable_id == "ex068_r1":
            surface, alternate_surfaces = reviewed_surface(
                record.stable_id,
                record.pdf_page,
                record.form,
            )
            record.form = surface
            record.alternate_forms = list(alternate_surfaces)
        if record.stable_id in SURFACE_FORM_VARIANTS:
            primary, alternates = SURFACE_FORM_VARIANTS[record.stable_id]
            record.form = primary
            record.alternate_forms = list(alternates)
        if (
            record.stable_id in REALIGN_AFTER_SURFACE_CHANGE
            and record.segmented
            and record.gloss
        ):
            record.words, record.alignment_status = align_words(
                record.form,
                record.segmented,
                record.gloss,
            )
        if record.alignment_status.startswith("source_gloss_unaligned:"):
            record.notes.append(
                "Source segmentation and gloss rows have unequal token counts."
            )

    source_indices = {
        record.stable_id: index for index, record in enumerate(records)
    }

    def source_order(record: LinguisticRecord) -> tuple[int, int, int]:
        match = re.match(r"\d+\.(\d+)", record.pdf_lines)
        return (
            record.pdf_page,
            int(match.group(1)) if match else 0,
            source_indices[record.stable_id],
        )

    return sorted(records, key=source_order), missing_examples


def load_source_text() -> str:
    text = SOURCE_TEXT.read_text(encoding="utf-8")
    if len(split_pages(text)) != EXPECTED_PAGES:
        raise RuntimeError("The complete 298-page text layer has not been generated.")
    return text
