#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import re
import shutil
import subprocess
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image, ImageFilter, ImageOps

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = REPO_ROOT / "Private/source"
WORK_DIR = REPO_ROOT / "Private/ocr-work"
XML_PATH = REPO_ROOT / "XML/Siraya/gravius_1662_formulier_des_christendoms.xml"
REPORT_PATH = REPO_ROOT / "CodeAndDocs/extraction_report.csv"
REJECTED_PATH = REPO_ROOT / "CodeAndDocs/rejected_lines.csv"
READINGS_PATH = REPO_ROOT / "CodeAndDocs/page_readings.tsv"
ADDITIONS_PATH = REPO_ROOT / "CodeAndDocs/page_reading_additions.tsv"
# Kinds of reading that replace a record's text.
APPLIED_READING_KINDS = {"siraya"}
# Records that are page furniture, not text: running headers, catchwords, and
# records holding only OCR noise or a margin Bible reference. Maintainer,
# 2026-12-14 (review page round 5): "Delete all 112".
DROPPED_READING_KINDS = {"header", "catchword", "noise", "reference_only"}
SUMMARY_PATH = REPO_ROOT / "CodeAndDocs/extraction_summary.md"
VISION_OCR_SOURCE = REPO_ROOT / "CodeAndDocs/vision_ocr.swift"
VISION_OCR_BIN = WORK_DIR / "vision_ocr"

TEXT_ID = "gravius_1662_formulier_des_christendoms"
CITATION = "Gravius, D. (1662). 't Formulier des Christendoms."
BIBTEX = (
    "@book{gravius1662Formulier, "
    "author = {Gravius, Daniel}, "
    "title = {'t Formulier des Christendoms}, "
    "year = {1662}}"
)

DEFAULT_DPI = 300
XML_NS = "http://www.w3.org/XML/1998/namespace"
ET.register_namespace("xml", XML_NS)

LATIN_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z'.-]*")
BIBLE_REF_RE = re.compile(
    r"\b(?:[1I]\.?\s*)?"
    r"(?:Rom|Cor|Joh|Jef|Jes|Luc|Thefl|Thess|Matth|Marc|Ef|Eph|Col|"
    r"Phil|Heb|Pet|Tim)\.?\s*\d+\s*[:.]\s*\d+(?:\s*[:.]\s*\d+)?\.?",
    re.IGNORECASE,
)
LEADING_CITATION_RE = re.compile(
    r"^\s*(?:[a-z]\.?\s*)?(?:[1IiLlRr]\.?\s*)?"
    r"(?:PC[a-z]*|Corri|Corrogt|Cord|Coll|March|Matth|Math|Ephef|Philip|"
    r"Petr|Jefai|Joan|Rom|Cor|Joh|Toh|Jef|Jes|Luc|Tef|Thefl|Thess|Marc|Mal|"
    r"Ef|Eph|Col|Phil|Heb|Pet|Tim|Dan)"
    r"(?=[.,:]|\s+[\dIiLlRrTtAaFfXxSsGgOo+])"
    r"[.,:]?\s*(?:[A-Za-z0-9+.,: ]{0,18}[.:,]\s*)+",
    re.IGNORECASE,
)

PARTICLE_HINTS = {
    "a",
    "am",
    "an",
    "annata",
    "anna-ta",
    "ato",
    "dau",
    "dou",
    "ka",
    "kana",
    "kaua",
    "ki",
    "kidi",
    "koua",
    "mau",
    "na",
    "ni",
    "ta",
    "tou",
    "tyn",
    "tyni",
    "ymyt",
}
SOURCE_HINTS = {
    "alid",
    "alei",
    "assi",
    "chrifang",
    "chrifian",
    "chrifias",
    "chriftang",
    "chriftus",
    "chriltus",
    "christang",
    "christus",
    "jehova",
    "jefus",
    "hahei",
    "h'ahei",
    "kahaniap",
    "kaoumang",
    "kaumang",
    "mamang",
    "meirang",
    "moukouna",
    "paka",
    "patar",
    "rama",
    "rara",
    "soufou",
    "tataitaligh",
    "varau",
    "vatti",
    "voel",
}
SOURCE_PREFIXES = (
    "alid",
    "alei",
    "alli",
    "assi",
    "chri",
    "chif",
    "hahei",
    "kah",
    "kaou",
    "kava",
    "mama",
    "meir",
    "mouk",
    "paka",
    "pata",
    "rama",
    "safa",
    "sou",
    "tata",
    "var",
    "ym",
)
DUTCH_HINTS = {
    "aan",
    "alle",
    "antwoord",
    "dat",
    "de",
    "deeze",
    "den",
    "des",
    "door",
    "een",
    "ende",
    "geen",
    "geloof",
    "ghy",
    "god",
    "het",
    "hier",
    "in",
    "is",
    "met",
    "niet",
    "om",
    "onse",
    "op",
    "vraag",
    "van",
    "voor",
    "wat",
    "welke",
    "wordt",
    "zyn",
}
DROP_PHRASES = {
    "fommulie",
    "formalie",
    "formulic",
    "formulie",
    "formulicr",
    "formulier",
    "chriftendoms",
    "christendoms",
    "godtvrucktigen",
    "godtvruchtigen",
    "bescheydenen",
    "leeser",
    "leser",
}


@dataclass(frozen=True)
class SourceDoc:
    key: str
    pdf_name: str
    start_page: int
    end_page: int
    printed_left_offset: int
    # PDF pages that photograph the previous spread a second time. Maintainer,
    # 2026-12-14: "Delete the second copy"; later pages are labelled one
    # spread lower ("Correct the labels (-2 from old-PDF page 69 on)").
    repeated_pages: tuple[int, ...] = ()

    @property
    def pdf_path(self) -> Path:
        return SOURCE_DIR / self.pdf_name

    def printed_page(self, pdf_page: int, side: str) -> int:
        left_page = pdf_page * 2 + self.printed_left_offset
        left_page -= 2 * sum(1 for page in self.repeated_pages if page <= pdf_page)
        return left_page if side == "left" else left_page + 1

    def folio(self, pdf_page: int, side: str) -> str:
        """The leaf as the book numbers it: only the right-hand page (recto) is
        numbered, so a right page is folio N recto and the left page before it
        folio N-1 verso. Maintainer, 2026-12-14 (review page round 8): "Label by
        folio (folio_2r, folio_1v)". Checked on the scans: B012R = 2, B030R = 20,
        B054R = 44, C001R = 45, C040R = 84, C067R = 111, C069R = 112, C101R = 144."""
        half = self.printed_page(pdf_page, "left") // 2
        return f"{half - 4}r" if side == "right" else f"{half - 5}v"


@dataclass
class Candidate:
    seq: int
    source_key: str
    pdf_page: int
    side: str
    printed_page: int
    line_index: int
    raw_line: str
    source_line: str
    source_score: int
    dutch_score: int
    flags: list[str] = field(default_factory=list)
    # The printed lines of the record's page reading (see apply_page_readings).
    printed_lines: list[str] = field(default_factory=list)


SOURCES = [
    SourceDoc(
        key="beginning",
        pdf_name="gravius_1662_formulier_des_christendoms_beginning_97.pdf",
        start_page=12,
        end_page=54,
        printed_left_offset=-12,
    ),
    SourceDoc(
        key="patar_continuation",
        pdf_name="gravius_card_patar_merged.pdf",
        start_page=1,
        end_page=102,
        printed_left_offset=96,
        repeated_pages=(68,),
    ),
]

CROP_BOXES = {
    "left": (0.17, 0.12, 0.345, 0.87),
    "right": (0.565, 0.12, 0.735, 0.87),
}


def require_command(name: str) -> None:
    if shutil.which(name) is None:
        raise RuntimeError(f"Required command not found on PATH: {name}")


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def can_use_vision_ocr() -> bool:
    return sys.platform == "darwin" and VISION_OCR_SOURCE.exists() and shutil.which("swiftc") is not None


def resolve_ocr_backend(requested: str) -> str:
    if requested == "auto":
        return "vision" if can_use_vision_ocr() else "tesseract"
    if requested == "vision" and not can_use_vision_ocr():
        raise RuntimeError("Vision OCR requires macOS, swiftc, and CodeAndDocs/vision_ocr.swift")
    return requested


def compile_vision_ocr() -> Path:
    require_command("swiftc")
    VISION_OCR_BIN.parent.mkdir(parents=True, exist_ok=True)
    if (
        VISION_OCR_BIN.exists()
        and VISION_OCR_BIN.stat().st_mtime >= VISION_OCR_SOURCE.stat().st_mtime
    ):
        return VISION_OCR_BIN
    run(["swiftc", "-O", str(VISION_OCR_SOURCE), "-o", str(VISION_OCR_BIN)])
    return VISION_OCR_BIN


def render_pages(source: SourceDoc, dpi: int) -> Path:
    rendered_dir = WORK_DIR / source.key / f"rendered-{dpi}"
    rendered_dir.mkdir(parents=True, exist_ok=True)
    expected = [rendered_page_path(rendered_dir, page) for page in range(source.start_page, source.end_page + 1)]
    if all(path.exists() for path in expected):
        return rendered_dir
    run(
        [
            "pdftoppm",
            "-png",
            "-r",
            str(dpi),
            "-f",
            str(source.start_page),
            "-l",
            str(source.end_page),
            str(source.pdf_path),
            str(rendered_dir / "page"),
        ]
    )
    return rendered_dir


def rendered_page_path(rendered_dir: Path, page: int) -> Path:
    candidates = [
        rendered_dir / f"page-{page}.png",
        rendered_dir / f"page-{page:03d}.png",
        rendered_dir / f"page-{page:06d}.png",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


def source_crop(rendered_path: Path, crop_dir: Path, source: SourceDoc, page: int, side: str) -> Path:
    crop_dir.mkdir(parents=True, exist_ok=True)
    out = crop_dir / f"{source.key}-pdf{page:03d}-{side}.png"
    if out.exists():
        return out
    image = Image.open(rendered_path)
    width, height = image.size
    x0, y0, x1, y1 = CROP_BOXES[side]
    crop = image.crop((int(width * x0), int(height * y0), int(width * x1), int(height * y1)))
    crop = crop.convert("L")
    crop = ImageOps.autocontrast(crop, cutoff=1)
    crop = crop.filter(ImageFilter.SHARPEN)
    crop.save(out)
    return out


def ocr_image(
    image_path: Path,
    text_path: Path,
    dpi: int,
    ocr_backend: str,
    vision_ocr_bin: Path | None = None,
) -> str:
    if text_path.exists():
        return text_path.read_text(encoding="utf-8")
    text_path.parent.mkdir(parents=True, exist_ok=True)
    if ocr_backend == "vision":
        if vision_ocr_bin is None:
            raise RuntimeError("Vision OCR backend selected without compiled helper")
        result = subprocess.run(
            [str(vision_ocr_bin), str(image_path)],
            check=True,
            text=True,
            capture_output=True,
        )
    else:
        result = subprocess.run(
            [
                "tesseract",
                str(image_path),
                "stdout",
                "-l",
                "eng",
                "--psm",
                "6",
                "--dpi",
                str(dpi),
            ],
            check=True,
            text=True,
            capture_output=True,
        )
    text_path.write_text(result.stdout, encoding="utf-8")
    return result.stdout


def join_hyphenated_lines(text: str) -> list[str]:
    lines: list[str] = []
    buffer = ""
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            if buffer:
                lines.append(buffer)
                buffer = ""
            continue
        if buffer:
            if buffer.endswith("-"):
                buffer = buffer[:-1] + line
            else:
                lines.append(buffer)
                buffer = line
        else:
            buffer = line
    if buffer:
        lines.append(buffer)
    return lines


# OCR characters that are look-alikes of Latin letters: dotless i and
# Cyrillic homoglyphs. Gravius prints none of them.
OCR_LOOKALIKES = str.maketrans(
    {
        "\u0131": "i",
        "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p", "\u0441": "c",
        "\u0443": "y", "\u0445": "x", "\u0456": "i", "\u0458": "j", "\u0455": "s",
        "\u0410": "A", "\u0412": "B", "\u0415": "E", "\u041a": "K", "\u041c": "M",
        "\u041d": "H", "\u041e": "O", "\u0420": "P", "\u0421": "C", "\u0422": "T",
        "\u0425": "X",
    }
)


def normalize_line(line: str) -> str:
    # \u00e6, \u0153 and accented letters are Gravius's spelling and are kept
    # (as in the published Siraya_Gospels original tier).
    replacements = {
        "\ufb00": "ff",
        "\ufb01": "fi",
        "\ufb02": "fl",
        "\ufb03": "ffi",
        "\ufb04": "ffl",
        "\u017f": "s",
        "\u2018": "'",
        "\u2019": "'",
        "\u02bc": "'",
        "`": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u00a0": " ",
    }
    for old, new in replacements.items():
        line = line.replace(old, new)
    line = unicodedata.normalize("NFC", line).translate(OCR_LOOKALIKES)
    # Drop non-ASCII symbols (OCR specks such as • and »), never letters.
    line = "".join(char for char in line if char.isascii() or unicodedata.category(char)[0] in "LM")
    line = re.sub(r"^[\W_]+", "", line)
    line = re.sub(r"^\s*[A-Za-z0-9/]{1,3}[.)]\s*", " ", line)
    line = re.sub(r"^\s*\(?[A-Za-z0-9/]+\)\s*", " ", line)
    line = re.sub(r"^[\W_]+", "", line)
    line = LEADING_CITATION_RE.sub(" ", line)
    line = BIBLE_REF_RE.sub(" ", line)
    line = line.replace("/", " ")
    line = line.replace("(", " ").replace(")", " ")
    line = re.sub(r"^\s*[A-Za-z]\d+[,.]?\s*", " ", line)
    line = re.sub(r"\b([A-Za-z])\d+\b", r"\1", line)
    line = re.sub(r"\b\d+([A-Za-z])", r"\1", line)
    line = re.sub(r"\([a-z]\)", " ", line, flags=re.IGNORECASE)
    line = re.sub(r"\b[a-z]\)", " ", line, flags=re.IGNORECASE)
    line = re.sub(r"^[\W_]+", "", line)
    line = re.sub(r"[_=~]{2,}", " ", line)
    line = re.sub(r"\s+[-=]+\s+", " ", line)
    line = line.replace("_", " ").replace("=", " ")
    line = line.replace("|", " ")
    line = line.replace("[", "").replace("]", "")
    line = line.replace("{", "").replace("}", "")
    line = line.replace("<", "").replace(">", "")
    line = re.sub(r"\b\d{1,3}[,.]?\b", " ", line)
    line = re.sub(r"(?<=[A-Za-z])\d+(?=[A-Za-z])", "", line)
    line = re.sub(r"(?<=[A-Za-z])\d+\b", "", line)
    line = re.sub(r"(?<=[A-Za-z])1(?=[A-Za-z])", "l", line)
    line = re.sub(r"\b1(?=[A-Za-z])", "l", line)
    line = re.sub(r"^\s*[a-z]\.?\s+(?=[A-Z])", " ", line)
    line = re.sub(r"[\"*#@^]+", " ", line)
    line = re.sub(r"\s+[-=]+\s+", " ", line)
    line = re.sub(r"\s+", " ", line).strip()
    # Leading junk goes; final punctuation and a line-end hyphen are printed text.
    line = line.lstrip(" .,:;!?/\\|-_~=()").rstrip(" /\\|_~=(")
    line = re.sub(r"\s+([,.;:?!])", r"\1", line)
    return line


def tokens(line: str) -> list[str]:
    return LATIN_TOKEN_RE.findall(line)


def source_score(tokens_: list[str]) -> int:
    score = 0
    for token in tokens_:
        lower = token.lower().strip(".-,'")
        if lower in PARTICLE_HINTS:
            score += 1
        if lower in SOURCE_HINTS:
            score += 3
        elif lower.startswith(SOURCE_PREFIXES):
            score += 2
        if "-an" in lower or "-en" in lower:
            score += 1
    return score


def dutch_score(tokens_: list[str]) -> int:
    return sum(1 for token in tokens_ if token.lower().strip(".-,'") in DUTCH_HINTS)


def classify(line: str) -> tuple[bool, str, int, int, list[str]]:
    normalized = normalize_line(line)
    flags: list[str] = []
    tokens_ = tokens(normalized)
    src_score = source_score(tokens_)
    nld_score = dutch_score(tokens_)
    lower = normalized.lower()

    if not normalized:
        return False, normalized, src_score, nld_score, ["empty"]
    if any(phrase in lower for phrase in DROP_PHRASES) and src_score < 4:
        return False, normalized, src_score, nld_score, ["front_matter_or_heading"]
    letter_count = sum(1 for char in normalized if char.isalpha())
    has_segmentation_or_apostrophe = any("-" in token or "'" in token for token in tokens_)
    source_like_short_line = (
        src_score >= 2
        or lower in {"amen"}
        or (src_score >= 1 and has_segmentation_or_apostrophe)
        or (letter_count >= 6 and bool(tokens_))
    )
    if len(normalized) < 12 and not source_like_short_line:
        return False, normalized, src_score, nld_score, ["too_short"]
    if len(tokens_) < 3 and not source_like_short_line:
        return False, normalized, src_score, nld_score, ["too_few_tokens"]
    if len(normalized) < 12 or len(tokens_) < 3:
        flags.append("short_source_line")
    if letter_count < 8 and not source_like_short_line:
        return False, normalized, src_score, nld_score, ["too_few_letters"]
    noisy = sum(1 for char in normalized if not (char.isalnum() or char.isspace() or char in "'-.,;:?!"))
    if noisy / max(len(normalized), 1) > 0.18:
        flags.append("noisy")
    if nld_score >= 2 and src_score < 4:
        return False, normalized, src_score, nld_score, ["probable_dutch"]
    if src_score < 2:
        flags.append("low_source_score")
    if normalized.endswith("-"):
        flags.append("ends_with_hyphen")
    if any(char in normalized for char in "\\_/"):
        flags.append("ocr_noise_marker")
    if nld_score:
        flags.append("possible_dutch_residue")
    return True, normalized, src_score, nld_score, flags


def collect_candidates(dpi: int, ocr_backend: str) -> tuple[list[Candidate], list[Candidate]]:
    require_command("pdftoppm")
    vision_ocr_bin = compile_vision_ocr() if ocr_backend == "vision" else None
    if ocr_backend == "tesseract":
        require_command("tesseract")
    kept: list[Candidate] = []
    rejected: list[Candidate] = []
    seq = 1
    reject_seq = 1

    for source in SOURCES:
        if not source.pdf_path.exists():
            raise FileNotFoundError(source.pdf_path)
        rendered_dir = render_pages(source, dpi)
        crop_dir = WORK_DIR / source.key / "crops"
        text_dir = WORK_DIR / source.key / f"ocr-text-{ocr_backend}"
        for page in range(source.start_page, source.end_page + 1):
            if page in source.repeated_pages:
                continue
            rendered = rendered_page_path(rendered_dir, page)
            if not rendered.exists():
                raise FileNotFoundError(rendered)
            for side in ("left", "right"):
                # The last continuation spread ends the Siraya source on the
                # left; its right crop is a Dutch register/index page.
                if source.key == "patar_continuation" and page == source.end_page and side == "right":
                    continue
                image_path = source_crop(rendered, crop_dir, source, page, side)
                text_path = text_dir / f"{source.key}-pdf{page:03d}-{side}.txt"
                text = ocr_image(image_path, text_path, dpi, ocr_backend, vision_ocr_bin)
                for index, raw_line in enumerate(join_hyphenated_lines(text), start=1):
                    is_kept, normalized, src_score, nld_score, flags = classify(raw_line)
                    candidate = Candidate(
                        seq=seq if is_kept else reject_seq,
                        source_key=source.key,
                        pdf_page=page,
                        side=side,
                        printed_page=source.printed_page(page, side),
                        line_index=index,
                        raw_line=raw_line,
                        source_line=normalized,
                        source_score=src_score,
                        dutch_score=nld_score,
                        flags=flags,
                    )
                    if is_kept:
                        kept.append(candidate)
                        seq += 1
                    else:
                        rejected.append(candidate)
                        reject_seq += 1
    # Repeated lines are kept: the catechism repeats its questions and answers.
    # Maintainer, 2026-12-14: "Catechisms repeat!"
    source_order = {source.key: index for index, source in enumerate(SOURCES)}
    side_order = {"left": 0, "right": 1}
    rejected.sort(
        key=lambda candidate: (
            source_order[candidate.source_key],
            candidate.pdf_page,
            side_order[candidate.side],
            candidate.line_index,
        )
    )
    for seq, candidate in enumerate(rejected, start=1):
        candidate.seq = seq
    return kept, rejected


def read_report(path: Path) -> list[Candidate]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return [
            Candidate(
                seq=int(row["seq"]),
                source_key=row["source_key"],
                pdf_page=int(row["pdf_page"]),
                side=row["side"],
                printed_page=int(row["printed_page"]),
                line_index=int(row["line_index"]),
                raw_line=row["raw_line"],
                source_line=row["source_line"],
                source_score=int(row["source_score"]),
                dutch_score=int(row["dutch_score"]),
                flags=[flag for flag in row["flags"].split(";") if flag],
            )
            for row in csv.DictReader(handle)
        ]


def write_report(path: Path, candidates: list[Candidate]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            [
                "seq",
                "source_key",
                "pdf_page",
                "side",
                "printed_page",
                "line_index",
                "source_score",
                "dutch_score",
                "flags",
                "source_line",
                "raw_line",
            ]
        )
        for candidate in candidates:
            writer.writerow(
                [
                    candidate.seq,
                    candidate.source_key,
                    candidate.pdf_page,
                    candidate.side,
                    candidate.printed_page,
                    candidate.line_index,
                    candidate.source_score,
                    candidate.dutch_score,
                    ";".join(candidate.flags),
                    candidate.source_line,
                    candidate.raw_line,
                ]
            )


def reading_text(reading: str) -> str:
    """A reading as record text: ``⏎`` marks a printed line break; a line-end
    hyphen is kept as printed and other breaks become a space."""
    text = reading.replace("-\u23ce", "-").replace("\u23ce", " ")
    return re.sub(r"\s+", " ", text).strip()


# Spacing around punctuation in the Siraya is made uniform: the print often sets a
# space before , ; : ? when it spreads a line, and the readings kept it on some pages
# and closed it up on others. Maintainer, 2026-12-15 (review page round 11): "A: Make
# the Siraya spacing uniform, as in the Dutch: no space before , ; : ? ! . ) and one
# space after , ; : (104 S)". "]" counts with ")": the shared cleaner writes it as ")".
SPACE_BEFORE_MARK = re.compile(r"\s+([,;:?!.)\]])")
NO_SPACE_AFTER_MARK = re.compile(r"([,;:])(?=[^\W\d_]|['\u2019(\[])")


def punctuation_spacing(text: str) -> str:
    """No space before , ; : ? ! . ) ] and one space after , ; : where a letter, an
    apostrophe (the glottal letter) or an opening bracket follows."""
    return NO_SPACE_AFTER_MARK.sub(r"\1 ", SPACE_BEFORE_MARK.sub(r"\1", text))


def apply_page_readings(candidates: list[Candidate]) -> tuple[int, set[str]]:
    """Replace record text with the word-by-word reading from the page images.

    Each reading row names the text it was read against (``ocr_text``); a row
    whose ``ocr_text`` no longer matches the record is refused. In a reading,
    ``⏎`` marks a printed line break inside one record: a line-end hyphen is
    kept as printed and other breaks become a space.

    Returns the number of readings applied and the ids of the records that
    are page furniture (``DROPPED_READING_KINDS``).
    """
    if not READINGS_PATH.exists():
        return 0, set()
    by_id = {f"s{candidate.seq:04d}": candidate for candidate in candidates}
    applied = 0
    refused = []
    furniture: set[str] = set()
    with READINGS_PATH.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE):
            candidate = by_id.get(row["s_id"])
            if candidate is None or candidate.source_line != row["ocr_text"]:
                refused.append(row["s_id"])
                continue
            if row["kind"] in DROPPED_READING_KINDS:
                furniture.add(row["s_id"])
                continue
            if row["kind"] not in APPLIED_READING_KINDS:
                continue
            candidate.source_line = reading_text(row["reading"])
            candidate.printed_lines = [part.strip() for part in row["reading"].split("\u23ce")]
            applied += 1
    if refused:
        raise SystemExit(f"{len(refused)} page readings no longer match their record: {refused[:20]}")
    return applied, furniture


@dataclass
class Record:
    s_id: str
    source: str
    text: str
    restored: bool = False
    # The printed lines the record holds, as read (a line-end hyphen is kept).
    lines: list[str] = field(default_factory=list)


SOURCE_BY_KEY = {source.key: source for source in SOURCES}
# OCR records listed out of printed order, checked on the Utrecht scan: each key
# is placed directly before its value. Maintainer, 2026-12-14: "Yes, please" (the first four);
# s1352/s1351 (B035L), s2447/s2446 (B054R) and s2750/s2749 (C006L) are later pairs of the
# same kind, found in the Dutch pass and checked on the scan.
PLACE_BEFORE = {"s1352": "s1351", "s2447": "s2446", "s2750": "s2749", "s3780": "s3779", "s5410": "s5409",
                "s6836": "s6835", "s7783": "s7782"}
# OCR records that glued a printed line to a later one, skipping the line between
# (the value). Each is cut at the reading's first line break: the first part keeps
# the id and goes before the skipped line; the rest becomes <skipped id>a after it.
# Maintainer, 2026-12-14 (review page round 6): "Split all three as shown".
SPLIT_AROUND = {"s2094": "s2093", "s3174": "s3173", "s5919": "s5918"}
COLUMN_SOURCE = {"B": "beginning", "C": "patar_continuation"}


def restored_lines() -> dict[str, list[dict[str, str]]]:
    """Printed lines that have no OCR record, by the id of the record they
    follow. Maintainer, 2026-12-14: "Restore all 613 as their own records";
    ``page_reading_additions.tsv`` gives each its ``new_id`` and
    ``insert_after`` (rows with no ``new_id`` are catchwords or lie on a
    repeated scan page and are not restored)."""
    by_anchor: dict[str, list[dict[str, str]]] = {}
    if not ADDITIONS_PATH.exists():
        return by_anchor
    with ADDITIONS_PATH.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE):
            if row["new_id"]:
                by_anchor.setdefault(row["insert_after"], []).append(row)
    for rows in by_anchor.values():
        rows.sort(key=lambda row: row["new_id"])
    return by_anchor


def restored_source(row: dict[str, str]) -> str:
    match = re.fullmatch(r"([BC])(\d{3})([LR])", row["column"])
    if not match:
        raise SystemExit(f"{row['new_id']}: unknown column {row['column']!r}")
    source = SOURCE_BY_KEY[COLUMN_SOURCE[match.group(1)]]
    page = int(match.group(2))
    side = "left" if match.group(3) == "L" else "right"
    line = re.sub(r"\s+", "_", row["lines"])
    return (
        f"{source.key}:pdf_page_{page}:{side}:folio_{source.folio(page, side)}:"
        f"printed_line_{line}; restored: a printed line with no OCR record"
    )


def build_records(candidates: list[Candidate]) -> tuple[list[Record], dict[str, int]]:
    """The records the XML holds, in printed order: OCR records with their page
    readings, minus the repeated scan page and the page furniture, plus the
    restored printed lines, each after the record it follows."""
    applied, furniture = apply_page_readings(candidates)
    restored = restored_lines()
    records: list[Record] = []
    counts = {"applied": applied, "furniture": 0, "repeated_page": 0, "restored": 0}
    # Folio 1 recto (scan B011R) lies before the OCR page range; its lines have
    # insert_after "(start)". Maintainer, 2026-12-15 (review page round 9):
    # "A: Restore folio 1 (7 blocks, as shown)".
    for row in restored.pop("(start)", []):
        records.append(Record(row["new_id"], restored_source(row), reading_text(row["reading"]), True,
                              [part.strip() for part in row["reading"].split("⏎")]))
        counts["restored"] += 1
    for candidate in candidates:
        sid = f"s{candidate.seq:04d}"
        source = SOURCE_BY_KEY[candidate.source_key]
        if candidate.pdf_page in source.repeated_pages:
            counts["repeated_page"] += 1
            continue
        if sid in furniture:
            counts["furniture"] += 1
            continue
        parts = [
            (
                f"{candidate.source_key}:pdf_page_{candidate.pdf_page}:{candidate.side}:"
                f"folio_{source.folio(candidate.pdf_page, candidate.side)}:"
                f"line_{candidate.line_index}"
            )
        ]
        if candidate.flags:
            parts.append(f"flags: {','.join(candidate.flags)}")
        records.append(Record(sid, "; ".join(parts), candidate.source_line,
                              lines=candidate.printed_lines or [candidate.source_line]))
        for row in restored.pop(sid, []):
            records.append(Record(row["new_id"], restored_source(row), reading_text(row["reading"]), True,
                                  [part.strip() for part in row["reading"].split("\u23ce")]))
            counts["restored"] += 1
    if restored:
        raise SystemExit(f"restored lines follow records that are not in the XML: {sorted(restored)[:20]}")
    raw = {}
    with READINGS_PATH.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE):
            if row["s_id"] in SPLIT_AROUND:
                raw[row["s_id"]] = row["reading"]
    for glued, skipped in SPLIT_AROUND.items():
        first, rest = raw[glued].split("\u23ce", 1)
        index = next(i for i, record in enumerate(records) if record.s_id == glued)
        record = records.pop(index)
        record.text = reading_text(first)
        record.lines = [first.strip()]
        target = next(i for i, other in enumerate(records) if other.s_id == skipped)
        records.insert(target, record)
        records.insert(target + 2, Record(
            f"{skipped}a",
            f"{record.source.split(';')[0]}; split: the later printed line(s) of {glued}",
            reading_text(rest),
            True,
            [part.strip() for part in rest.split("\u23ce")],
        ))
    counts["split"] = len(SPLIT_AROUND)
    for moved, before in PLACE_BEFORE.items():
        # A record moves with the restored lines that follow it.
        start = next(index for index, record in enumerate(records) if record.s_id == moved)
        end = start + 1
        while end < len(records) and records[end].restored and records[end].s_id.startswith(moved):
            end += 1
        block = records[start:end]
        del records[start:end]
        target = next(index for index, record in enumerate(records) if record.s_id == before)
        records[target:target] = block
    counts["reordered"] = len(PLACE_BEFORE)
    return records, counts


def frozen_records() -> tuple[list[Record], dict[str, int]]:
    """``build_records`` on the committed frozen OCR report (the ``--from-report`` build)."""
    candidates = read_report(REPORT_PATH)
    # The frozen report fixes which OCR lines are records; their text is
    # re-derived from raw OCR with the current normalize_line.
    for candidate in candidates:
        candidate.source_line = normalize_line(candidate.raw_line)
    return build_records(candidates)


BLOCKS_PATH = REPO_ROOT / "CodeAndDocs/dutch_blocks.tsv"
# Punctuation around a token, for comparing words (apostrophes are letters here).
TOKEN_EDGE = ".,;:?!()[]\""


def printed_line_keys(records: list[Record]) -> list[tuple[str, Record, str]]:
    """Every printed Siraya line in order, keyed as in the Dutch reading packets:
    the record id, or ``<id>:<n>`` for the n-th line of a record that holds several."""
    keyed = []
    for record in records:
        lines = record.lines or [record.text]
        for number, line in enumerate(lines, 1):
            keyed.append((record.s_id if len(lines) == 1 else f"{record.s_id}:{number}", record, line))
    return keyed


@dataclass
class Block:
    s_id: str
    source: str
    text: str
    dutch: str
    lines: list[str]


def read_blocks() -> list[dict[str, str]]:
    with BLOCKS_PATH.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE))


def build_blocks(records: list[Record]) -> tuple[list[Block], dict[str, int]]:
    """Group the printed lines into the blocks of ``dutch_blocks.tsv`` (a question,
    an answer, a heading or a paragraph, as the print sets it in both columns) and
    attach each block's Dutch. Maintainer, 2026-12-14 (review page round 7): "A: one
    record per block". The table must use every printed line once, in order."""
    keyed = printed_line_keys(records)
    rows = read_blocks()
    listed = [key for row in rows for key in row["siraya_keys"].split()]
    if listed != [key for key, _, _ in keyed]:
        missing = [key for key, _, _ in keyed if key not in set(listed)]
        raise SystemExit(f"{BLOCKS_PATH.name} does not use every printed line once, in order; missing {missing[:10]}")
    by_key = {key: (record, line) for key, record, line in keyed}
    blocks: list[Block] = []
    counts = {"blocks": 0, "with_dutch": 0, "dutch_without_siraya": 0}
    for row in rows:
        keys = row["siraya_keys"].split()
        if not keys:
            counts["dutch_without_siraya"] += 1
            continue
        first, last = by_key[keys[0]][0], by_key[keys[-1]][0]
        number = keys[0].split(":")[1] if ":" in keys[0] else "1"
        s_id = first.s_id if number == "1" else f"{first.s_id}_{number}"
        where = first.source.split(";")[0]
        if last is not first:
            where += f" to {last.source.split(';')[0]}"
        lines = [by_key[key][1] for key in keys]
        blocks.append(Block(s_id, f"{where}; Dutch: {row['dutch_source']}" if row["dutch"] else where,
                            punctuation_spacing(reading_text("\u23ce".join(lines))), row["dutch"], lines))
        counts["blocks"] += 1
        counts["with_dutch"] += bool(row["dutch"])
    ids = [block.s_id for block in blocks]
    if len(set(ids)) != len(ids):
        raise SystemExit("block ids are not unique")
    return blocks, counts


def broken_words(lines: list[str]):
    """Walk printed lines as words. Yields (written, hyphened, plain) per word:
    ``written`` is the word as printed (break hyphens kept, with its punctuation),
    ``hyphened`` and ``plain`` are None for a word no line break falls inside, else
    the word with and without its break hyphens (punctuation stripped)."""
    words = [line.split() for line in lines]
    carry = None  # (text so far with break hyphens, text without them)
    for index, line_words in enumerate(words):
        for position, word in enumerate(line_words):
            last = position == len(line_words) - 1
            breaks_here = last and word.endswith("-") and index + 1 < len(words) and words[index + 1]
            if carry is not None:
                carry = (carry[0] + word, carry[1] + (word[:-1] if breaks_here else word))
                if not breaks_here:
                    yield carry[0], carry[0].strip(TOKEN_EDGE), carry[1].strip(TOKEN_EDGE), carry[1]
                    carry = None
                continue
            if breaks_here:
                carry = (word, word[:-1])
                continue
            yield word, None, None, word


def hyphen_joins(lines_by_unit: list[list[str]]) -> tuple[set[tuple[str, str]], dict[str, int]]:
    """Words broken across printed lines at a hyphen whose standard-tier form drops
    the break hyphen: the book prints the word, unbroken, only without it.
    Maintainer, 2026-12-14 (review page round 7): "B: drop it in the standard tier
    where only the unhyphenated form is printed" ("this is done automatically anyway").

    Returns the set of (word with its break hyphens, word without them) that qualify,
    and counts. A word is "unbroken" when no line break falls inside it. The pair,
    not the hyphened spelling alone, decides: "ni-kapatei-an" is printed broken both
    after "ni-" and after "kapatei-", and the two breaks are judged separately."""
    unbroken: dict[str, int] = {}
    joined: list[tuple[str, str]] = []
    for lines in lines_by_unit:
        for written, hyphened, plain, _ in broken_words(lines):
            if hyphened is None:
                bare = written.strip(TOKEN_EDGE)
                unbroken[bare] = unbroken.get(bare, 0) + 1
            else:
                joined.append((hyphened, plain))
    pairs = {(h, p) for h, p in joined if not unbroken.get(h) and unbroken.get(p)}
    counts = {"joins": len(joined), "dropped": sum((h, p) in pairs for h, p in joined)}
    return pairs, counts


def standard_text(lines: list[str], pairs: set[tuple[str, str]]) -> str:
    """The text of these printed lines with the break hyphen dropped for the words in
    ``pairs`` (see hyphen_joins); with no pairs it equals reading_text of the lines."""
    out = []
    for written, hyphened, plain, written_plain in broken_words(lines):
        out.append(written_plain if hyphened is not None and (hyphened, plain) in pairs else written)
    return " ".join(out)


def write_xml(records: list[Record] | list[Block], xml_path: Path = XML_PATH) -> None:
    xml_path.parent.mkdir(parents=True, exist_ok=True)
    root = ET.Element(
        "TEXT",
        {
            "id": TEXT_ID,
            f"{{{XML_NS}}}lang": "fos",
            "source": "Basecamp card 8788920923 scans of Gravius 1662 't Formulier des Christendoms",
            "dialect": "Siraya",
            "copyright": "public domain",
            "citation": CITATION,
            "BibTeX_citation": BIBTEX,
        },
    )
    for record in records:
        sentence = ET.SubElement(root, "S", {"id": record.s_id, "source": record.source})
        form = ET.SubElement(sentence, "FORM", {"kindOf": "original"})
        form.text = record.text
        dutch = getattr(record, "dutch", "")
        if dutch:
            translation = ET.SubElement(sentence, "TRANSL", {
                f"{{{XML_NS}}}lang": "nld",
                "notes": "Dutch column, read from the Utrecht University Library copy",
            })
            translation.text = dutch
    tree = ET.ElementTree(root)
    ET.indent(tree, space="    ")
    tree.write(xml_path, encoding="utf-8", xml_declaration=True)


def write_summary(candidates: list[Candidate], rejected: list[Candidate], dpi: int, ocr_backend: str) -> None:
    flagged = sum(1 for candidate in candidates if candidate.flags)
    possible_dutch = sum(1 for candidate in candidates if "possible_dutch_residue" in candidate.flags)
    duplicate_rejections = sum(
        1
        for candidate in rejected
        if "duplicate_normalized_source_line" in candidate.flags
    )
    by_source = {
        source.key: sum(1 for candidate in candidates if candidate.source_key == source.key)
        for source in SOURCES
    }
    SUMMARY_PATH.write_text(
        "\n".join(
            [
                "# Extraction Summary",
                "",
                f"Source PDFs processed: {len(SOURCES)}",
                f"Render DPI: {dpi}",
                f"OCR backend: {ocr_backend}",
                f"Retained source records: {len(candidates)}",
                f"Rejected OCR lines: {len(rejected)}",
                f"Rejected repeated normalized source lines: {duplicate_rejections}",
                f"Retained records with review flags: {flagged}",
                f"Retained records with possible Dutch residue: {possible_dutch}",
                "",
                "## Retained Records By Source",
                "",
                *(f"- `{key}`: {count}" for key, count in by_source.items()),
                "",
                "## Notes",
                "",
                "- PDF text extraction returned only page breaks, so extraction uses rendered page images.",
                "- The first source PDF is processed from PDF page 12 through 54, folios 1 verso to 44 recto.",
                "- The continuation PDF is processed from PDF page 1 through 102, folios 44 verso to 144 verso (the right side of page 102 is the Dutch register and is skipped).",
                "- The final continuation spread's right crop is a Dutch register/index page and is intentionally skipped.",
                "- This stage OCRs only the Siraya column; the Dutch comes from `dutch_blocks.tsv`, read from the page images.",
                "- The filter is intentionally conservative and rejects Dutch/front-matter/noise lines for review.",
                "- The frozen OCR reports were made when the filter also rejected a line repeating an earlier one (flag `duplicate_normalized_source_line`). That step is gone: the catechism repeats its questions and answers. Those lines, and the other printed lines with no OCR record, are restored from `page_reading_additions.tsv`.",
                "- Continuation PDF page 68 photographs the spread of page 67 a second time; it is skipped and takes no folio. The `source` labels name the folio the book prints (on the right-hand page only): `folio_2r` is folio 2 recto, `folio_1v` the left-hand page before it. The `printed_page` column of the frozen reports counts pages from the scan and is not printed in the book.",
                "- Running headers, catchwords and records holding only OCR noise or a margin Bible reference are left out of the XML (their readings are kept in `page_readings.tsv`).",
                "",
                "## Outputs",
                "",
                f"- XML: `{XML_PATH.relative_to(REPO_ROOT)}`",
                f"- Retained-line report: `{REPORT_PATH.relative_to(REPO_ROOT)}`",
                f"- Rejected-line report: `{REJECTED_PATH.relative_to(REPO_ROOT)}`",
            ]
        )
        + "\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Build first-pass Gravius Siraya XML from scan OCR.")
    parser.add_argument("--dpi", type=int, default=DEFAULT_DPI)
    parser.add_argument("--xml", type=Path, default=XML_PATH, help="Where to write the XML (default: the repo's XML/).")
    parser.add_argument("--ocr-backend", choices=["auto", "vision", "tesseract"], default="auto")
    parser.add_argument(
        "--from-report",
        action="store_true",
        help="Rebuild XML deterministically from the committed frozen OCR reports.",
    )
    args = parser.parse_args()

    if args.from_report:
        ocr_backend = "vision"
        candidates = read_report(REPORT_PATH)
        rejected = read_report(REJECTED_PATH)
        # The frozen report fixes which OCR lines are records; their text is
        # re-derived from raw OCR with the current normalize_line.
        for candidate in candidates:
            candidate.source_line = normalize_line(candidate.raw_line)
    else:
        ocr_backend = resolve_ocr_backend(args.ocr_backend)
        candidates, rejected = collect_candidates(args.dpi, ocr_backend)
    if not candidates:
        raise RuntimeError("No source candidates survived filtering.")
    if not args.from_report:
        write_report(REPORT_PATH, candidates)
        write_report(REJECTED_PATH, rejected)
    records, counts = build_records(candidates)
    if BLOCKS_PATH.exists():
        blocks, block_counts = build_blocks(records)
        write_xml(blocks, args.xml)
        print(
            f"Grouped {sum(len(r.lines or [r.text]) for r in records)} printed lines into {block_counts['blocks']} blocks "
            f"from {BLOCKS_PATH.name}; {block_counts['with_dutch']} with Dutch; "
            f"{block_counts['dutch_without_siraya']} Dutch blocks have no Siraya counterpart"
        )
    else:
        write_xml(records, args.xml)
    print(f"Applied {counts['applied']} page readings from {READINGS_PATH.name}")
    print(
        f"Left out {counts['repeated_page']} records from the repeated scan page and "
        f"{counts['furniture']} page-furniture records; restored {counts['restored']} printed lines "
        f"from {ADDITIONS_PATH.name}"
    )
    write_summary(candidates, rejected, args.dpi, ocr_backend)
    print(f"Wrote {len(blocks) if BLOCKS_PATH.exists() else len(records)} records to {args.xml}")
    print(f"OCR backend: {ocr_backend}")
    if args.from_report:
        print(f"Rebuilt from frozen reports {REPORT_PATH} and {REJECTED_PATH}")
    else:
        print(f"Wrote reports to {REPORT_PATH} and {REJECTED_PATH}")


if __name__ == "__main__":
    main()
