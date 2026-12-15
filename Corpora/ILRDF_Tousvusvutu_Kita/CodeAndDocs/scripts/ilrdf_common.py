from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import os
import re
import time
import unicodedata
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urljoin, urlparse

import requests
import yaml
from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parents[2]
XML_NS = "http://www.w3.org/XML/1998/namespace"


PROCESSED_FILES = {
    "url_inventory": ROOT / "CodeAndDocs/Metadata/url_inventory.csv",
    "issues": ROOT / "CodeAndDocs/Metadata/issues.csv",
    "pages": ROOT / "CodeAndDocs/Metadata/pages.csv",
    "blocks": ROOT / "data/processed/page_text_blocks.jsonl",
    "articles": ROOT / "data/processed/articles.jsonl",
    "aligned": ROOT / "data/processed/aligned_units.jsonl",
    "vocab": ROOT / "data/processed/vocabulary_records.jsonl",
    "audio": ROOT / "CodeAndDocs/Metadata/audio_manifest.csv",
    "language_mapping": ROOT / "CodeAndDocs/Metadata/language_mapping.csv",
    "xml_index": ROOT / "CodeAndDocs/Metadata/xml_index.csv",
    "manifest": ROOT / "CodeAndDocs/Metadata/manifest.csv",
    "coverage_issue": ROOT / "CodeAndDocs/Metadata/coverage_by_issue.csv",
    "coverage_language": ROOT / "CodeAndDocs/Metadata/coverage_by_language.csv",
    "coverage_article_type": ROOT / "CodeAndDocs/Metadata/coverage_by_article_type.csv",
    "parse_errors": ROOT / "data/processed/parse_errors.csv",
    "parse_warnings": ROOT / "data/processed/parse_warnings.csv",
    "duplicates": ROOT / "data/processed/duplicates.csv",
    "overlap": ROOT / "data/processed/overlap_candidates.csv",
    "overlap_review": ROOT / "data/processed/overlap_review.csv",
    "article_export_contract_review": ROOT / "data/processed/article_export_contract_review.csv",
    "duplicate_form_cleanup": ROOT / "data/processed/duplicate_form_cleanup.csv",
    "duplicate_form_cleanup_review": ROOT / "data/processed/duplicate_form_cleanup_review.csv",
    "standard_form_marker_cleanup": ROOT / "data/processed/standard_form_marker_cleanup.csv",
    "v116_non_ascii_review": ROOT / "data/processed/v116_non_ascii_review.csv",
    "v122_punctuation_review": ROOT / "data/processed/v122_punctuation_review.csv",
    "v133_hyphen_review": ROOT / "data/processed/v133_hyphen_review.csv",
    "v137_source_review": ROOT / "data/processed/v137_source_review.csv",
    "unknown_dialect_review": ROOT / "data/processed/unknown_dialect_review.csv",
    "xml_dialect_contract_review": ROOT / "data/processed/xml_dialect_contract_review.csv",
    "text_metadata_contract_review": ROOT / "data/processed/text_metadata_contract_review.csv",
    "aligned_unit_export_scope_review": ROOT / "data/processed/aligned_unit_export_scope_review.csv",
    "xml_source_trace_review": ROOT / "data/processed/xml_source_trace_review.csv",
    "source_page_asset_review": ROOT / "data/processed/source_page_asset_review.csv",
    "visual_evidence_asset_review": ROOT / "data/processed/qc/2026-06-18/visual_evidence_asset_review.csv",
    "translation_coverage_review": ROOT / "data/processed/translation_coverage_review.csv",
    "vocabulary_export_policy_review": ROOT / "data/processed/vocabulary_export_policy_review.csv",
    "english_pdf_sidecar_review": ROOT / "data/processed/english_pdf_sidecar_review.csv",
    "sentence_tier_contract_review": ROOT / "data/processed/sentence_tier_contract_review.csv",
    "audio_link_contract_review": ROOT / "data/processed/audio_link_contract_review.csv",
    "source_order_review": ROOT / "data/processed/source_order_review.csv",
    "port_layout_readiness_review": ROOT / "data/processed/port_layout_readiness_review.csv",
    "completion_evidence_review": ROOT / "data/processed/completion_evidence_review.csv",
    "passoff_readiness_review": ROOT / "data/processed/passoff_readiness_review.csv",
    "page_acceptance_review": ROOT / "data/processed/qc/2026-06-18/page_acceptance_review.csv",
}

LANGUAGE_REGISTRY = ROOT / "CodeAndDocs/Metadata/language_registry.csv"
LANGUAGE_REGISTRY_FIELDS = {
    "pattern", "raw", "zh", "name", "iso", "dialect", "slug", "confidence"
}


@lru_cache(maxsize=1)
def language_registry() -> tuple[dict[str, str], ...]:
    rows = read_csv(LANGUAGE_REGISTRY)
    if not rows:
        raise ValueError(f"language registry is empty: {LANGUAGE_REGISTRY}")
    missing = LANGUAGE_REGISTRY_FIELDS - set(rows[0])
    if missing:
        raise ValueError(f"language registry lacks required columns: {sorted(missing)}")
    for row_number, row in enumerate(rows, start=2):
        empty = [field for field in LANGUAGE_REGISTRY_FIELDS if not row.get(field)]
        if empty:
            raise ValueError(
                f"language registry row {row_number} has empty fields: {sorted(empty)}"
            )
        try:
            re.compile(row["pattern"], re.I)
        except re.error as exc:
            raise ValueError(f"invalid language pattern on row {row_number}: {exc}") from exc
    return tuple(rows)


NAV_PATTERNS = [
    r"^Basic HTML Version$",
    r"^View Full Version$",
    r"^Table of Contents$",
    r"^Page \d+",
    r"^P\.\s*\d+$",
    r"^:::$",
    r"^跳到主要內容區塊$",
    r"^回首頁$",
    r"^網站導覽$",
    r"^Copyright",
    r"^瀏覽人次",
    r"^今日日期",
    r"^網頁更新日期",
    r"^電話：",
    r"^地址：",
    r"^常見問題$",
    r"^會員服務條款$",
    r"^隱私權政策$",
    r"^資訊安全政策$",
]


CSV_FIELDS: dict[str, list[str]] = {
    "url_inventory": [
        "url", "source_site", "source_family", "issue_id", "discovered_from_url", "link_text",
        "http_status", "content_type", "file_extension", "bytes", "sha256",
        "crawl_timestamp_utc", "notes",
    ],
    "issues": [
        "issue_id", "source_family", "issue_number", "issue_title_formosan", "issue_title_chinese",
        "theme_formosan", "theme_chinese", "publication_year", "publication_month",
        "publication_date_if_known", "source_index_url", "e_book_root_url", "basic_html_index_url",
        "full_version_url", "english_version_url_if_any", "page_count_discovered",
        "page_count_expected_if_known", "has_audio", "has_vocabulary_sections", "has_english_version",
        "notes",
    ],
    "pages": [
        "page_id", "issue_id", "page_number", "page_url", "image_url", "raw_html_path",
        "raw_text_path", "extracted_text_char_count", "has_formosan_text", "has_chinese_text",
        "has_english_text", "has_vocab_table", "has_audio_link", "parse_status", "parse_warnings",
    ],
    "audio": [
        "audio_id", "issue_id", "article_id_if_known", "page_number_if_known", "source_url",
        "local_path", "file_format", "byte_size", "sha256", "duration_seconds_if_measured",
        "speaker_or_voice_actor_if_known", "language_variety_label_raw", "alignment_granularity",
        "download_status", "notes",
    ],
    "language_mapping": [
        "language_variety_label_raw", "language_variety_zh", "language_name_en_if_present",
        "FormosanBank_language_name", "ISO_639_3", "glottocode_if_known",
        "official_42_dialect_name_if_applicable", "dialect_attribute_value",
        "mapping_confidence", "mapping_notes",
    ],
    "xml_index": [
        "xml_file", "text_id", "sentence_id", "source_family", "issue_id", "issue_number",
        "article_id", "unit_id", "page_number_start", "page_number_end",
        "language_variety_label_raw", "FormosanBank_language_name", "iso_639_3", "dialect",
        "article_title_formosan", "article_title_chinese", "source_page_urls", "raw_html_paths",
        "source_block_ids", "source_input_path", "audio_source_pages",
        "alignment_granularity", "formosan_sha256", "chinese_sha256", "english_sha256_if_any",
        "pair_sha256", "parse_confidence",
    ],
    "manifest": [
        "file_path", "file_type", "source_url", "source_site", "source_family", "issue_id",
        "article_id", "page_number", "language_variety_label_raw", "sha256", "bytes",
        "created_at_utc", "notes",
    ],
    "coverage_issue": [
        "source_family", "issue_id", "issue_number", "issue_title_chinese", "publication_year",
        "pages_discovered", "pages_fetched", "pages_with_extractable_text", "pages_with_formosan_text",
        "pages_with_chinese_text", "articles_detected", "aligned_units_created",
        "vocab_records_created", "audio_files_discovered", "audio_files_downloaded",
        "xml_files_created", "parse_failures", "notes",
    ],
    "coverage_language": [
        "language_variety_label_raw", "FormosanBank_language_name", "ISO_639_3", "issues_present",
        "articles_found", "aligned_units", "vocab_records", "audio_records", "xml_files_created",
        "mapping_confidence", "notes",
    ],
    "coverage_article_type": ["article_type", "articles_found", "aligned_units", "xml_files_created", "notes"],
    "parse_errors": ["stage", "issue_id", "page_number", "article_id", "url", "error_type", "message", "timestamp_utc"],
    "parse_warnings": ["stage", "issue_id", "page_number", "article_id", "unit_id", "warning_type", "message", "timestamp_utc"],
    "duplicates": ["record_type", "record_id", "duplicate_of", "duplicate_type", "confidence", "hash_type", "hash_value", "notes"],
    "overlap": ["record_type", "record_id", "source_repo", "source_file", "overlap_type", "confidence", "hash_type", "hash_value", "notes"],
    "overlap_review": [
        "record_type", "record_id", "local_issue_id", "local_article_id",
        "page_number_start", "page_number_end", "local_xml_file",
        "local_sentence_id", "local_language", "local_dialect",
        "source_repo", "source_file", "matched_sentence_id",
        "overlap_type", "confidence", "hash_type", "local_formosan",
        "local_chinese", "matched_formosan", "matched_chinese",
        "classification", "reason", "action_required",
    ],
    "article_export_contract_review": [
        "article_id", "issue_id", "source_family", "article_order",
        "page_start", "page_end", "language_variety_label_raw",
        "FormosanBank_language_name", "iso_639_3", "dialect",
        "article_title_chinese", "aligned_unit_count",
        "xml_index_row_count", "xml_file_count", "xml_file",
        "classification", "reason", "action_required",
        "formosan_excerpt", "chinese_excerpt", "evidence_paths",
    ],
    "duplicate_form_cleanup": ["article_id", "dropped_unit_id", "kept_unit_id", "formosan_unit_clean", "dropped_chinese_unit_clean", "kept_chinese_unit_clean", "reason"],
    "duplicate_form_cleanup_review": [
        "article_id", "dropped_unit_id", "kept_unit_id", "page_number_start",
        "page_number_end", "formosan_unit_clean", "dropped_chinese_unit_clean",
        "kept_chinese_unit_clean", "dropped_source_block_ids",
        "kept_source_block_ids", "classification", "reason", "action_required",
    ],
    "standard_form_marker_cleanup": [
        "xml_file", "sentence_id", "article_id", "unit_id", "page_number_start",
        "page_number_end", "original_form", "previous_standard_form",
        "cleaned_standard_form", "marker_actions", "reason",
    ],
    "v116_non_ascii_review": [
        "xml_file", "sentence_id", "article_id", "unit_id", "page_number_start",
        "page_number_end", "language", "dialect", "language_variety_label_raw",
        "element", "kindOf", "character", "unicode_name", "character_count",
        "current_language_orthography_table", "other_orthography_table_languages",
        "classification", "reason", "source_evidence_field",
        "source_context", "text_excerpt",
    ],
    "v122_punctuation_review": [
        "xml_file", "sentence_id", "article_id", "unit_id", "page_number_start",
        "page_number_end", "language", "dialect", "language_variety_label_raw",
        "element", "kindOf", "xml_lang", "punctuation_chars",
        "punctuation_count", "source_matched_chars",
        "source_evidence_field", "source_context",
        "original_same_punctuation_present", "classification", "reason",
        "text_excerpt",
    ],
    "v133_hyphen_review": [
        "xml_file", "sentence_id", "article_id", "unit_id", "page_number_start",
        "page_number_end", "language", "dialect", "language_variety_label_raw",
        "hyphen_count", "hyphen_space_count", "hyphenated_tokens",
        "hyphen_in_ortho113", "classification", "reason",
        "source_evidence_field", "source_context", "original_form",
        "standard_form",
    ],
    "v137_source_review": [
        "xml_file", "sentence_id", "article_id", "unit_id", "page_number_start",
        "page_number_end", "language", "dialect", "element", "kindOf", "xml_lang",
        "match_text", "classification", "reason", "standard_exact_match_present",
        "source_evidence_field", "source_context", "text_excerpt",
    ],
    "unknown_dialect_review": [
        "xml_file", "text_id", "source_family", "issue_id", "issue_number",
        "article_id", "page_number_start", "page_number_end",
        "language_variety_label_raw", "FormosanBank_language_name", "iso_639_3",
        "dialect", "mapping_confidence", "source_page_urls",
        "article_title_chinese", "classification", "reason", "action_required",
    ],
    "xml_dialect_contract_review": [
        "xml_file", "text_id", "xml_lang", "FormosanBank_language_name",
        "dialect", "valid_dialect_values", "language_variety_label_raw",
        "unknown_review_classification", "source_family", "issue_id",
        "article_id", "classification", "reason", "action_required",
        "evidence_paths",
    ],
    "text_metadata_contract_review": [
        "xml_file", "expected_xml_file", "text_id", "expected_text_id",
        "source_family", "issue_id", "issue_number", "article_id",
        "article_order", "xml_lang", "expected_xml_lang", "dialect",
        "expected_dialect", "language_variety_label_raw",
        "FormosanBank_language_name", "citation", "expected_citation",
        "BibTeX_citation", "expected_BibTeX_citation", "copyright",
        "expected_copyright", "source", "expected_source",
        "xml_index_sentence_count", "xml_sentence_count", "classification",
        "reason", "action_required", "evidence_paths",
    ],
    "aligned_unit_export_scope_review": [
        "unit_id", "issue_id", "source_family", "article_id",
        "page_number_start", "page_number_end", "unit_order",
        "language_variety_label_raw", "FormosanBank_language_name",
        "iso_639_3", "dialect", "xml_index_row_count",
        "xml_file", "sentence_id", "classification", "reason",
        "action_required", "formosan_excerpt", "chinese_excerpt",
        "evidence_paths",
    ],
    "xml_source_trace_review": [
        "xml_file", "text_id", "sentence_id", "unit_id", "source_family",
        "xml_index_row_count", "aligned_unit_present", "issue_id",
        "article_id", "page_number_start", "page_number_end",
        "source_block_ids", "source_block_count", "source_block_pages",
        "original_match", "translation_match", "standard_form_present",
        "phon_present", "zho_translation_count", "english_transl_count", "audio_count",
        "source_blocks_classified_emitted", "source_block_page_span_ok",
        "classification", "reason", "action_required", "xml_original_form",
        "aligned_formosan", "xml_zho_translation", "aligned_chinese",
    ],
    "source_page_asset_review": [
        "page_id", "issue_id", "source_family", "page_number",
        "page_url", "image_url", "raw_html_path", "raw_html_exists",
        "raw_text_path", "raw_text_exists", "raw_text_bytes",
        "extracted_text_char_count", "parse_status", "has_formosan_text",
        "has_chinese_text", "page_acceptance_row_count",
        "page_acceptance_status", "page_acceptance_evidence_level",
        "page_acceptance_action_required", "classification", "reason",
        "action_required", "evidence_paths",
    ],
    "visual_evidence_asset_review": [
        "review_id", "review_source", "issue_id", "source_family",
        "page_number", "page_id", "visual_source", "review_status",
        "visual_action_required", "evidence_bundle_id", "evidence_files",
        "evidence_file_count", "evidence_bytes", "evidence_sha256s",
        "classification", "reason", "action_required", "evidence_paths",
    ],
    "translation_coverage_review": [
        "unit_id", "issue_id", "source_family", "article_id",
        "page_number_start", "page_number_end", "unit_type",
        "alignment_method", "parse_warnings", "xml_index_row_count",
        "xml_file", "sentence_id", "xml_zho_translation_count",
        "aligned_chinese_present", "translation_match",
        "classification", "reason", "action_required",
        "formosan_excerpt", "xml_zho_translation", "aligned_chinese",
        "evidence_paths",
    ],
    "vocabulary_export_policy_review": [
        "vocab_id", "issue_id", "source_family", "article_id",
        "page_number", "source_block_ids", "source_block_classifications",
        "source_block_actions", "shared_unit_ids", "shared_xml_unit_ids",
        "shared_outside_scope_unit_ids", "classification", "reason",
        "action_required", "formosan_excerpt", "chinese_excerpt",
        "evidence_paths",
    ],
    "english_pdf_sidecar_review": [
        "row_type", "issue_id", "page_number", "english_version_url",
        "source_pdf_path", "source_pdf_exists", "source_pdf_sha256",
        "source_pdf_sha256_actual", "source_pdf_sha256_matches",
        "raw_text_path", "raw_text_exists", "raw_text_bytes",
        "text_char_count", "text_char_count_actual", "text_sha256",
        "text_sha256_actual", "text_sha256_matches",
        "issue_page_row_count", "issue_nonblank_page_count",
        "xml_eng_translation_count", "classification", "reason",
        "action_required", "evidence_paths",
    ],
    "sentence_tier_contract_review": [
        "xml_file", "text_id", "sentence_id",
        "form_original_count", "form_standard_count",
        "phon_original_count", "phon_standard_count",
        "unexpected_form_kindOf", "unexpected_phon_kindOf",
        "empty_form_tiers", "empty_phon_tiers",
        "classification", "reason", "action_required",
        "evidence_paths",
    ],
    "audio_link_contract_review": [
        "row_type", "xml_file", "text_id", "sentence_id", "unit_id",
        "issue_id", "article_id", "page_number_start", "page_number_end",
        "audio_id", "audio_file", "audio_url", "manifest_row_count",
        "manifest_page_audio_count", "xml_audio_row_count", "manifest_page_number", "manifest_article_id",
        "download_status", "local_path", "local_path_exists",
        "duration_seconds_if_measured", "page_span_overlap",
        "classification", "reason", "action_required", "evidence_paths",
    ],
    "source_order_review": [
        "xml_file", "sentence_id", "unit_id", "article_id", "issue_id",
        "unit_order", "page_number_start", "page_number_end",
        "alignment_method", "parse_warnings", "source_block_ids",
        "source_key_count", "first_source_key", "last_source_key",
        "unit_block_order_status", "article_sequence_status",
        "visual_review_evidence", "classification", "reason",
        "action_required",
    ],
    "port_layout_readiness_review": [
        "gate_id", "gate_category", "gate_name", "status",
        "private_import_blocker", "public_release_blocker", "action_required",
        "evidence_paths", "reason", "decision",
    ],
    "completion_evidence_review": [
        "requirement_id", "requirement_category", "requirement", "status",
        "private_import_blocker", "public_release_blocker", "action_required",
        "evidence_paths", "evidence_summary", "remaining_work",
    ],
    "passoff_readiness_review": [
        "gate_id", "gate_category", "gate_name", "status",
        "private_import_blocker", "public_release_blocker", "action_required",
        "evidence_paths", "reason", "decision",
    ],
    "page_acceptance_review": [
        "issue_id", "source_family", "page_number", "page_id", "article_ids",
        "spot_check_priority", "evidence_level", "acceptance_status",
        "visual_review_id", "visual_decision", "visual_notes", "action_required",
        "reason", "raw_blocks", "emitted_blocks", "emitted_units",
        "review_required_blocks", "block_classification_summary", "page_url",
        "image_url", "raw_text_path",
    ],
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="CodeAndDocs/scripts/config.yaml")
    parser.add_argument("--force", action="store_true")
    return parser.parse_args()


def load_config(path: str | Path) -> dict[str, Any]:
    with open(ROOT / path if not Path(path).is_absolute() else path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def ensure_dirs() -> None:
    dirs = [
        "data/raw/html/ilrdf",
        "data/raw/html/ep2go",
        "data/raw/rendered_html",
        "data/raw/text/pages",
        "data/raw/assets/images",
        "data/raw/assets/audio",
        "data/raw/assets/pdf",
        "data/raw/assets/epub",
        "data/raw/headers",
        "data/processed",
        "data/logs",
        "XML",
    ]
    for d in dirs:
        (ROOT / d).mkdir(parents=True, exist_ok=True)


def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def rel(path: Path | str) -> str:
    p = Path(path)
    try:
        # Keep the corpus locator when an isolated audit links a raw cache.
        return str(Path(os.path.abspath(p)).relative_to(ROOT))
    except ValueError:
        return str(p)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    out = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: Iterable[dict[str, Any]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fields})


def append_warning(stage: str, issue_id: str = "", page_number: Any = "", article_id: str = "", unit_id: str = "", warning_type: str = "", message: str = "") -> None:
    path = PROCESSED_FILES["parse_warnings"]
    rows = read_csv(path)
    rows.append({
        "stage": stage,
        "issue_id": issue_id,
        "page_number": page_number,
        "article_id": article_id,
        "unit_id": unit_id,
        "warning_type": warning_type,
        "message": message,
        "timestamp_utc": now_utc(),
    })
    write_csv(path, rows, CSV_FIELDS["parse_warnings"])


def append_error(stage: str, issue_id: str = "", page_number: Any = "", article_id: str = "", url: str = "", error_type: str = "", message: str = "") -> None:
    path = PROCESSED_FILES["parse_errors"]
    rows = read_csv(path)
    rows.append({
        "stage": stage,
        "issue_id": issue_id,
        "page_number": page_number,
        "article_id": article_id,
        "url": url,
        "error_type": error_type,
        "message": message,
        "timestamp_utc": now_utc(),
    })
    write_csv(path, rows, CSV_FIELDS["parse_errors"])


def source_site(url: str) -> str:
    host = urlparse(url).netloc.lower()
    if "ilrdf.org.tw" in host:
        return "ilrdf"
    if "ep2go.net" in host:
        return "ep2go"
    if host:
        return "external_asset"
    return "other"


def family_for_issue(issue_id: str, config: dict[str, Any] | None = None) -> str:
    if config and issue_id in config.get("issues", {}):
        return config["issues"][issue_id].get("source_family", "unknown")
    if issue_id.startswith("tox"):
        return "tousvusvutu"
    if issue_id.startswith("Kita"):
        return "kita"
    if issue_id.startswith("news_"):
        return "ilrdf_news_excerpt"
    return "unknown"


def issue_short(issue_id: str) -> str:
    if issue_id.startswith("toxsvxsvxtx"):
        return issue_id.replace("toxsvxsvxtx", "")
    if issue_id.startswith("Kita"):
        return issue_id.replace("Kita", "").zfill(2)
    return issue_id


def family_prefix(family: str) -> str:
    if family == "tousvusvutu":
        return "ILRDF_Tousvusvutu"
    if family == "kita":
        return "ILRDF_Kita"
    if family == "ilrdf_news_excerpt":
        return "ILRDF_NewsExcerpt"
    return "ILRDF"


def filename_prefix(family: str) -> str:
    if family == "tousvusvutu":
        return "ILRDF_Tousvusvutu"
    if family == "kita":
        return "ILRDF_Kita"
    if family == "ilrdf_news_excerpt":
        return "ILRDF_NewsExcerpt"
    return "ILRDF"


def is_probable_404(status: int, body: bytes) -> bool:
    if status == 404:
        return True
    if status >= 400:
        return True
    sample = body[:1000].decode("utf-8", errors="ignore").lower()
    return "<title>404" in sample or "404 not found" in sample


@dataclass
class FetchResult:
    url: str
    status: int
    content_type: str
    content: bytes
    final_url: str
    headers: dict[str, str]
    error: str = ""


class Fetcher:
    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": config["extraction"]["user_agent"]})
        self.rate = float(config["extraction"].get("rate_limit_seconds", 0.75))
        self.timeout = int(config["extraction"].get("timeout_seconds", 30))
        self.max_retries = int(config["extraction"].get("max_retries", 5))
        self.last_request = 0.0

    def wait(self) -> None:
        elapsed = time.monotonic() - self.last_request
        if elapsed < self.rate:
            time.sleep(self.rate - elapsed)

    def get(self, url: str) -> FetchResult:
        delay = 1.0
        last_error = ""
        for attempt in range(self.max_retries):
            self.wait()
            self.last_request = time.monotonic()
            try:
                response = self.session.get(url, timeout=self.timeout, allow_redirects=True)
                return FetchResult(
                    url=url,
                    status=response.status_code,
                    content_type=response.headers.get("content-type", ""),
                    content=response.content,
                    final_url=response.url,
                    headers=dict(response.headers),
                )
            except requests.RequestException as exc:
                last_error = str(exc)
                if attempt < self.max_retries - 1:
                    time.sleep(delay)
                    delay *= 2
        return FetchResult(url=url, status=0, content_type="", content=b"", final_url=url, headers={}, error=last_error)


def save_headers(url: str, headers: dict[str, str]) -> str:
    if not headers:
        return ""
    path = ROOT / "data/raw/headers" / f"{sha256_text(url)}.headers.json"
    durable_headers = stable_response_headers(headers)
    path.write_text(
        json.dumps({"url": url, "headers": durable_headers}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return rel(path)


def stable_response_headers(headers: dict[str, str]) -> dict[str, str]:
    """Keep source-relevant response metadata without request-time noise."""
    allowed = {
        "accept-ranges",
        "content-disposition",
        "content-length",
        "content-type",
        "etag",
        "last-modified",
    }
    return {
        key: value
        for key, value in sorted(headers.items(), key=lambda item: item[0].lower())
        if key.lower() in allowed
    }


def durable_response_content(result: FetchResult) -> bytes:
    """Remove request-time HTML noise and omit transient error-page bodies."""
    if is_probable_404(result.status, result.content):
        return b""
    if not result.content:
        return result.content
    if urlparse(result.url).path.endswith("/robots.txt"):
        text = result.content.decode("utf-8", errors="replace")
        return ("\n".join(text.splitlines()).rstrip() + "\n").encode("utf-8")
    if urlparse(result.url).path.endswith("/sitemap.xml"):
        try:
            root = ET.fromstring(result.content)
        except ET.ParseError:
            return result.content
        namespace = root.tag.removesuffix("urlset").strip("{}")
        loc_tag = f"{{{namespace}}}loc" if namespace else "loc"
        root[:] = sorted(root, key=lambda child: child.findtext(loc_tag, default=""))
        if namespace:
            ET.register_namespace("", namespace)
        return ET.tostring(root, encoding="utf-8", xml_declaration=True)
    if "html" not in result.content_type.lower():
        return result.content
    text = result.content.decode("utf-8", errors="replace")
    stable = re.sub(
        r'(<input\b[^>]*\bname=["\']vc["\'][^>]*\bvalue=["\'])[^"\']*(["\'])',
        r"\1[dynamic]\2",
        text,
        flags=re.I,
    )
    stable = re.sub(
        r"瀏覽人次：[\d,]+(&nbsp;網頁更新日期：[^&<\r\n]+)&nbsp;今日日期：\d{4}/\d{2}/\d{2}",
        r"瀏覽人次：[dynamic]\1&nbsp;今日日期：[dynamic]",
        stable,
    )
    if stable != text:
        stable = re.sub(
            r"(?m)^[^\r\n]*\[dynamic\][^\r\n]*\r?$",
            lambda match: match.group(0).rstrip(" \t\r"),
            stable,
        )
    return stable.encode("utf-8") if stable != text else result.content


def inventory_row(result: FetchResult, source_family: str = "", issue_id: str = "", discovered_from_url: str = "", link_text: str = "", notes: str = "") -> dict[str, Any]:
    path = urlparse(result.final_url or result.url).path
    ext = Path(path).suffix.lower().lstrip(".")
    durable_content = durable_response_content(result)
    return {
        "url": result.url,
        "source_site": source_site(result.url),
        "source_family": source_family,
        "issue_id": issue_id,
        "discovered_from_url": discovered_from_url,
        "link_text": link_text,
        "http_status": result.status,
        "content_type": result.content_type,
        "file_extension": ext,
        "bytes": len(durable_content),
        "sha256": sha256_bytes(durable_content) if durable_content else "",
        "crawl_timestamp_utc": now_utc(),
        "notes": notes or result.error,
    }


def merge_inventory(rows: list[dict[str, Any]]) -> None:
    existing = read_csv(PROCESSED_FILES["url_inventory"])
    keyed: dict[tuple[str, str], dict[str, Any]] = {}
    for row in existing:
        keyed[(row.get("url", ""), row.get("issue_id", ""))] = row
    latest_rows: dict[tuple[str, str], dict[str, Any]] = {}
    for row in rows:
        latest_rows[(row.get("url", ""), row.get("issue_id", ""))] = row
    compare_fields = [field for field in CSV_FIELDS["url_inventory"] if field != "crawl_timestamp_utc"]
    for row in latest_rows.values():
        key = (row.get("url", ""), row.get("issue_id", ""))
        previous = keyed.get(key)
        if previous and str(previous.get("http_status", "")) == "200" and str(row.get("http_status", "")) in {"", "0"}:
            continue
        if previous and all(str(previous.get(field, "")) == str(row.get(field, "")) for field in compare_fields):
            row = dict(row)
            row["crawl_timestamp_utc"] = previous.get("crawl_timestamp_utc", "")
        keyed[key] = row
    write_csv(PROCESSED_FILES["url_inventory"], keyed.values(), CSV_FIELDS["url_inventory"])


def save_response(result: FetchResult, path: Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(durable_response_content(result))
    save_headers(result.url, result.headers)
    return rel(path)


def clean_text(text: str, collapse_newlines: bool = False) -> str:
    text = html.unescape(text)
    text = text.replace("\ufeff", "")
    text = text.replace("\u00a0", " ")
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    if collapse_newlines:
        text = re.sub(r"\n+", "\n", text)
    return text.strip()


def one_line_text(text: str) -> str:
    text = clean_text(text, collapse_newlines=True)
    text = re.sub(r"\s*\n\s*", " ", text)
    text = re.sub(r" {2,}", " ", text)
    return text.strip()


def is_navigation(text: str) -> bool:
    t = clean_text(text, collapse_newlines=True)
    if not t:
        return True
    for pattern in NAV_PATTERNS:
        if re.search(pattern, t):
            return True
    return False


def han_count(text: str) -> int:
    return len(re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff]", text))


def latin_count(text: str) -> int:
    return len(re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿʉʔʕɁɂɐ-ʯ]", text))


def classify_script(text: str) -> str:
    t = clean_text(text)
    if is_navigation(t):
        return "navigation"
    if re.fullmatch(r"(P\.\s*)?\d+", t):
        return "page_number"
    han = han_count(t)
    latin = latin_count(t)
    total_letters = han + latin
    if total_letters == 0:
        return "unknown"
    if han and latin:
        if han / total_letters > 0.55:
            return "chinese_han"
        if han / total_letters < 0.15:
            return "mixed"
        return "mixed"
    if han:
        return "chinese_han"
    if latin:
        if looks_english(t):
            return "english_latin"
        return "formosan_latin"
    return "unknown"


def looks_english(text: str) -> bool:
    t = text.lower()
    words = re.findall(r"[a-z]+", t)
    if len(words) < 4:
        return False
    common = {"the", "and", "of", "to", "in", "for", "with", "language", "languages", "learning", "technology", "foundation", "issue", "page", "download"}
    hits = sum(1 for w in words if w in common)
    return hits >= max(2, len(words) * 0.18)


def likely_section_type(text: str, script_class: str) -> str:
    t = clean_text(text)
    if script_class in {"navigation", "page_number"}:
        return script_class
    if detect_language(t):
        return "subtitle"
    if re.search(r"目錄|huomia|binkgun|Table of Contents", t, re.I):
        return "navigation"
    if re.search(r"詞彙|單詞|vocab|例句|註記|note", t, re.I):
        return "vocab_item"
    if script_class == "chinese_han":
        return "chinese_translation"
    if script_class == "formosan_latin":
        return "article_body"
    return "unknown"


def detect_language(text: str) -> dict[str, str] | None:
    t = clean_text(text)
    if not t:
        return None
    matches = []
    for item in language_registry():
        if re.search(item["pattern"], t, re.I):
            matches.append(item)
    if not matches:
        return None
    # Avoid treating broad lists of several languages as a single article label.
    unique_names = {m["name"] for m in matches}
    if len(unique_names) > 2 and len(t) > 30:
        return None
    return matches[0]


def all_language_mapping_rows() -> list[dict[str, str]]:
    rows = []
    seen = set()
    for item in language_registry():
        key = (item["raw"], item["iso"], item["dialect"])
        if key in seen:
            continue
        seen.add(key)
        rows.append({
            "language_variety_label_raw": item["raw"],
            "language_variety_zh": item["zh"],
            "language_name_en_if_present": item["name"],
            "FormosanBank_language_name": item["name"],
            "ISO_639_3": item["iso"],
            "glottocode_if_known": "",
            "official_42_dialect_name_if_applicable": item["dialect"],
            "dialect_attribute_value": item["dialect"],
            "mapping_confidence": item["confidence"],
            "mapping_notes": "Mapped from ILRDF label patterns; glottocode omitted unless independently verified.",
        })
    return rows


def slugify(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = re.sub(r"[^A-Za-z0-9]+", "_", value).strip("_").lower()
    return value or "unknown"


def mapped_language_slug(label: str = "", language_name: str = "", dialect: str = "") -> str:
    haystack = " ".join(x for x in [label, language_name, dialect] if x)
    for item in language_registry():
        if label and label == item["raw"]:
            return item["slug"]
        # Language and dialect must both match: two languages share the dialect
        # name "Southern" (Amis, Paiwan). Maintainer, 2026-12-12: "Fix the
        # file-name rule (language and dialect must both match)".
        if dialect and dialect != "unknown" and dialect == item["dialect"] and (not language_name or language_name == item["name"]):
            return item["slug"]
        if haystack and re.search(item["pattern"], haystack, re.I):
            return item["slug"]
    return slugify(dialect or language_name or label)


def parse_links(html_text: str, base_url: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(html_text, "html.parser")
    links = []
    for a in soup.find_all("a"):
        href = a.get("href")
        if not href:
            continue
        links.append({"url": urljoin(base_url, href), "text": clean_text(a.get_text(" ", strip=True))})
    return links


def extract_basic_html_text(html_text: str) -> str:
    soup = BeautifulSoup(html_text, "html.parser")
    code = soup.select_one("pre code")
    if code:
        return clean_text(code.get_text("\n"), collapse_newlines=True)
    container = soup.select_one(".text-container")
    if container:
        return clean_text(container.get_text("\n"), collapse_newlines=True)
    content = soup.select_one("#content_alt") or soup.body or soup
    return clean_text(content.get_text("\n"), collapse_newlines=True)


def extract_main_content_text(html_text: str) -> str:
    soup = BeautifulSoup(html_text, "html.parser")
    content = soup.select_one("#content_alt") or soup.select_one(".content") or soup.body or soup
    return clean_text(content.get_text("\n"), collapse_newlines=True)


def split_blocks(text: str) -> list[str]:
    text = clean_text(text, collapse_newlines=True)
    parts: list[str] = []
    for line in text.splitlines():
        line = clean_text(line)
        if not line or is_navigation(line):
            continue
        # Drop long runs of decorative whitespace already collapsed by clean_text.
        parts.append(line)
    return parts


def decode_search_config(js_text: str) -> list[str]:
    m = re.search(r"var\s+textForPages\s*=\s*(\[.*?\])\s*;?\s*$", js_text, re.S)
    if not m:
        return []
    raw = m.group(1)
    try:
        arr = json.loads(raw)
    except json.JSONDecodeError:
        # A few older files include JS escapes that are still valid after trimming
        # trailing comments/assignments; this keeps parsing conservative.
        arr = json.loads(raw.rstrip(";"))
    pages = []
    for value in arr:
        if value is None:
            pages.append("")
            continue
        soup = BeautifulSoup(str(value).replace("<br>", "\n").replace("<br/>", "\n").replace("<br />", "\n"), "html.parser")
        pages.append(clean_text(soup.get_text("\n"), collapse_newlines=True))
    return pages


def parse_html_config(js_text: str) -> dict[str, Any]:
    m = re.search(r"var\s+htmlConfig\s*=\s*(\{.*\})\s*;?\s*$", js_text, re.S)
    if not m:
        return {}
    raw = m.group(1)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {}


def load_issue_config(issue_id: str, config: dict[str, Any]) -> dict[str, Any]:
    return config.get("issues", {}).get(issue_id, {})


def issue_raw_dir(site: str, family: str, issue_id: str) -> Path:
    return ROOT / "data/raw/html" / site / family / issue_id


def issue_text_dir(family: str, issue_id: str) -> Path:
    return ROOT / "data/raw/text/pages" / family / issue_id


def page_id(issue_id: str, page_number: int | str) -> str:
    return f"{issue_id}_p{str(page_number).zfill(3)}"


def valid_xml_id(value: str) -> str:
    value = re.sub(r"[^A-Za-z0-9_.-]+", "_", value)
    value = value.strip("._-")
    if not value or not re.match(r"[A-Za-z_]", value):
        value = f"ID_{value}"
    return value


def compact_attr(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def contains_han(text: str) -> bool:
    return han_count(text) > 0


def source_url_for_issue(issue_id: str, config: dict[str, Any]) -> str:
    issue = load_issue_config(issue_id, config)
    return issue.get("e_book_root_url") or issue.get("source_index_url") or ""


def raw_html_paths_for_pages(issue_id: str, pages: Iterable[int]) -> list[str]:
    paths = []
    for p in pages:
        for site in ["ilrdf", "ep2go"]:
            for fam in ["tousvusvutu", "kita", "ilrdf_news_excerpt", "unknown"]:
                candidate = ROOT / "data/raw/html" / site / fam / issue_id / f"page_{int(p):03}.html"
                if candidate.exists():
                    paths.append(rel(candidate))
    return sorted(set(paths))


def text_hash(text: str) -> str:
    return sha256_text(clean_text(text, collapse_newlines=True))


def normalize_for_overlap(text: str) -> str:
    text = clean_text(text, collapse_newlines=True)
    text = re.sub(r"\s+", "", text)
    return text.lower()
