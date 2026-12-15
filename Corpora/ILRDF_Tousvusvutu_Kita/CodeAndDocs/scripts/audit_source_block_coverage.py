from __future__ import annotations

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

import align_units
from ilrdf_common import (
    PROCESSED_FILES,
    family_for_issue,
    han_count,
    latin_count,
    load_config,
    one_line_text,
    parse_args,
    read_jsonl,
    write_csv,
)


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_QC_DIR = ROOT / "data/processed/qc/2026-06-18"
AUDIT_CSV = DEFAULT_QC_DIR / "source_block_coverage_audit.csv"
SUMMARY_MD = DEFAULT_QC_DIR / "source_block_coverage_summary.md"

CSV_FIELDS = [
    "issue_id",
    "source_family",
    "page_number",
    "block_order",
    "block_id",
    "article_id",
    "script_class",
    "likely_section_type",
    "used_in_aligned_units",
    "classification",
    "action_required",
    "covered_by_unit_ids",
    "clean_text",
    "source_page_url",
]


def normalized(text: str) -> str:
    text = one_line_text(text).lower()
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", text).strip()


def compact(text: str) -> str:
    return re.sub(r"\s+", "", normalized(text))


def article_for_block(block: dict, articles: list[dict]) -> dict | None:
    issue_id = block.get("issue_id")
    page = int(block.get("page_number") or 0)
    matches = [
        article for article in articles
        if article.get("issue_id") == issue_id
        and int(article.get("page_start") or 0) <= page <= int(article.get("page_end") or 0)
    ]
    if not matches:
        return None
    return sorted(matches, key=lambda a: int(a.get("article_order") or 0))[0]


def build_used_index(units: list[dict]) -> tuple[dict[str, list[dict]], dict[str, list[dict]], dict[str, list[dict]]]:
    by_block: dict[str, list[dict]] = defaultdict(list)
    by_article: dict[str, list[dict]] = defaultdict(list)
    by_issue: dict[str, list[dict]] = defaultdict(list)
    for unit in units:
        by_article[unit.get("article_id", "")].append(unit)
        by_issue[unit.get("issue_id", "")].append(unit)
        for block_id in (unit.get("source_block_ids") or "").split("|"):
            if block_id:
                by_block[block_id].append(unit)
    return by_block, by_article, by_issue


def build_duplicate_review_index() -> dict[str, list[str]]:
    by_dropped_block: dict[str, list[str]] = defaultdict(list)
    path = PROCESSED_FILES["duplicate_form_cleanup_review"]
    if not path.exists():
        return by_dropped_block
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("action_required") != "no":
                continue
            if not row.get("classification", "").startswith("accepted_"):
                continue
            kept_unit_id = row.get("kept_unit_id") or row.get("dropped_unit_id") or ""
            for block_id in (row.get("dropped_source_block_ids") or "").split("|"):
                if block_id and kept_unit_id:
                    by_dropped_block[block_id].append(kept_unit_id)
    return by_dropped_block


def source_text_is_covered(text: str, units: list[dict]) -> list[str]:
    needle = compact(text)
    if not needle:
        return []
    covered = []
    for unit in units:
        haystack = compact(unit.get("formosan_unit_clean", ""))
        if needle == haystack or needle in haystack:
            covered.append(unit.get("unit_id", ""))
    return covered


def title_or_heading_match(text: str, article: dict | None, config: dict) -> bool:
    target = normalized(text)
    if not target:
        return False
    titles = []
    if article:
        titles.extend([
            article.get("article_title_formosan", ""),
            article.get("article_title_chinese", ""),
            article.get("issue_title_formosan", ""),
            article.get("issue_title_chinese", ""),
        ])
    issue = config.get("issues", {}).get(article.get("issue_id", "") if article else "", {})
    titles.extend([
        issue.get("issue_title_formosan", ""),
        issue.get("issue_title_chinese", ""),
        issue.get("theme_formosan", ""),
        issue.get("theme_chinese", ""),
    ])
    title_norms = [normalized(t) for t in titles if t]
    return any(target == title or target in title or title in target for title in title_norms)


def has_latin_source_shape(text: str) -> bool:
    if not text or han_count(text):
        return False
    if latin_count(text) < 3:
        return False
    return True


def english_reference_like(text: str) -> bool:
    lowered = normalized(text)
    english_words = {
        "the", "and", "language", "languages", "technology", "indigenous",
        "learning", "revitalization", "references", "used", "robot",
        "immersive", "breakthrough",
    }
    tokens = set(re.findall(r"[a-z]+", lowered))
    return len(tokens & english_words) >= 2


def classify_block(
    block: dict,
    article: dict | None,
    config: dict,
    included_families: set[str],
    used_by_block: dict[str, list[dict]],
    units_by_article: dict[str, list[dict]],
    units_by_issue: dict[str, list[dict]],
    duplicate_review_by_block: dict[str, list[str]],
    previous_block: dict | None,
    next_block: dict | None,
) -> tuple[str, str, list[str]]:
    block_id = block.get("block_id", "")
    text = align_units.formosan_block_text(block)
    text_one_line = one_line_text(text)
    issue_id = block.get("issue_id", "")
    family = "ilrdf_news_excerpt" if issue_id.startswith("news_") else family_for_issue(issue_id, config)

    if block_id in used_by_block:
        return "emitted_in_aligned_units", "no", [u.get("unit_id", "") for u in used_by_block[block_id]]
    if family not in included_families:
        return "outside_configured_xml_scope", "no", []
    if not text_one_line:
        return "empty_block", "no", []
    if block.get("script_class") == "page_number" or block.get("likely_section_type") in {"navigation", "page_number", "footer"}:
        return "navigation_page_number_or_footer", "no", []
    if article is None:
        return "outside_article_span_front_or_back_matter", "no", []
    if align_units.block_is_known_non_body_artifact(block):
        return "known_non_body_artifact", "no", []
    if block_id in duplicate_review_by_block:
        return "accepted_duplicate_source_text_removed_by_cleanup_review", "no", duplicate_review_by_block[block_id]
    covered = source_text_is_covered(text_one_line, units_by_article.get(article.get("article_id", ""), []))
    if covered:
        return "duplicate_source_text_already_emitted_in_article", "no", covered
    covered = source_text_is_covered(text_one_line, units_by_issue.get(issue_id, []))
    if covered:
        return "duplicate_source_text_already_emitted_in_issue", "no", covered
    if title_or_heading_match(text_one_line, article, config):
        return "article_or_issue_title_metadata", "no", []
    if align_units.is_language_label_text(text_one_line):
        return "language_label_metadata", "no", []
    if align_units.NOISE_RE.search(text_one_line):
        return "url_identifier_or_metadata_noise", "no", []
    if english_reference_like(text_one_line):
        return "english_reference_or_non_formosan_latin", "no", []
    if align_units.looks_like_layout_noise(text_one_line):
        return "layout_or_extraction_noise", "no", []
    if han_count(text_one_line) and latin_count(text_one_line):
        return "mixed_han_layout_or_label_not_split", "review", []
    if han_count(text_one_line):
        return "chinese_translation_or_metadata", "no", []
    if align_units.block_is_contextual_formosan_source(block, previous_block, next_block):
        return "unemitted_contextual_formosan_source_candidate", "review", []
    if has_latin_source_shape(text_one_line) and block.get("script_class") in {"formosan_latin", "unknown", "english_latin"}:
        return "unemitted_latin_source_shape_candidate", "review", []
    return "non_source_block", "no", []


def write_summary(rows: list[dict]) -> None:
    classification_counts = Counter(row["classification"] for row in rows)
    action_counts = Counter(row["action_required"] for row in rows)
    issue_review_counts = Counter(row["issue_id"] for row in rows if row["action_required"] == "review")
    review_rows = [row for row in rows if row["action_required"] == "review"]

    lines = [
        "# Source Block Coverage Audit",
        "",
        f"- raw blocks audited: {len(rows)}",
        f"- blocks requiring review: {action_counts.get('review', 0)}",
        "",
        "## Classification Counts",
        "",
    ]
    for classification, count in classification_counts.most_common():
        lines.append(f"- {classification}: {count}")
    lines.extend(["", "## Review Counts By Issue", ""])
    if issue_review_counts:
        for issue_id, count in issue_review_counts.most_common():
            lines.append(f"- {issue_id}: {count}")
    else:
        lines.append("- none")
    lines.extend(["", "## Review Rows", ""])
    if review_rows:
        for row in review_rows[:200]:
            text = row["clean_text"]
            if len(text) > 180:
                text = text[:177] + "..."
            lines.append(
                f"- {row['block_id']} ({row['issue_id']} p.{row['page_number']}, "
                f"{row['classification']}): {text}"
            )
        if len(review_rows) > 200:
            lines.append(f"- ... {len(review_rows) - 200} additional review rows in CSV")
    else:
        lines.append("- none")
    SUMMARY_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    included_families = set(config.get("xml", {}).get("include_source_families") or [])
    blocks = read_jsonl(PROCESSED_FILES["blocks"])
    articles = read_jsonl(PROCESSED_FILES["articles"])
    units = read_jsonl(PROCESSED_FILES["aligned"])
    used_by_block, units_by_article, units_by_issue = build_used_index(units)
    duplicate_review_by_block = build_duplicate_review_index()

    by_issue_page: dict[tuple[str, int], list[dict]] = defaultdict(list)
    for block in blocks:
        by_issue_page[(block.get("issue_id", ""), int(block.get("page_number") or 0))].append(block)
    for page_blocks in by_issue_page.values():
        page_blocks.sort(key=lambda b: int(b.get("block_order") or 0))

    rows = []
    for block in sorted(blocks, key=lambda b: (b.get("issue_id", ""), int(b.get("page_number") or 0), int(b.get("block_order") or 0))):
        issue_id = block.get("issue_id", "")
        page_number = int(block.get("page_number") or 0)
        page_blocks = by_issue_page[(issue_id, page_number)]
        idx = page_blocks.index(block)
        previous_block = page_blocks[idx - 1] if idx > 0 else None
        next_block = page_blocks[idx + 1] if idx + 1 < len(page_blocks) else None
        article = article_for_block(block, articles)
        family = "ilrdf_news_excerpt" if issue_id.startswith("news_") else family_for_issue(issue_id, config)
        classification, action_required, covered_by = classify_block(
            block,
            article,
            config,
            included_families,
            used_by_block,
            units_by_article,
            units_by_issue,
            duplicate_review_by_block,
            previous_block,
            next_block,
        )
        rows.append({
            "issue_id": issue_id,
            "source_family": family,
            "page_number": page_number,
            "block_order": block.get("block_order", ""),
            "block_id": block.get("block_id", ""),
            "article_id": article.get("article_id", "") if article else "",
            "script_class": block.get("script_class", ""),
            "likely_section_type": block.get("likely_section_type", ""),
            "used_in_aligned_units": "yes" if block.get("block_id", "") in used_by_block else "no",
            "classification": classification,
            "action_required": action_required,
            "covered_by_unit_ids": "|".join(covered_by),
            "clean_text": one_line_text(block.get("clean_text", "")),
            "source_page_url": block.get("page_url", ""),
        })

    write_csv(AUDIT_CSV, rows, CSV_FIELDS)
    write_summary(rows)
    print(f"audit_source_block_coverage: wrote {AUDIT_CSV} and {SUMMARY_MD}")


if __name__ == "__main__":
    main()
