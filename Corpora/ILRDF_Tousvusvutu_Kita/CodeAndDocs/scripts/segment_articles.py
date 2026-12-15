from __future__ import annotations

import json
from pathlib import Path

import align_units
from ilrdf_common import (
    PROCESSED_FILES,
    classify_script,
    clean_text,
    detect_language,
    family_for_issue,
    han_count,
    issue_short,
    load_config,
    parse_args,
    read_csv,
    read_jsonl,
    rel,
    sha256_text,
    split_blocks,
    write_jsonl,
)


ROOT = Path(__file__).resolve().parents[2]


def flatten_toc(items: list[dict]) -> list[dict]:
    out = []
    for item in items:
        children = item.get("children") or []
        if children:
            out.extend(flatten_toc(children))
        else:
            caption = clean_text(str(item.get("caption", "")))
            if not caption or "目錄" in caption or caption.lower() in {"contents", "huomia"}:
                continue
            try:
                page = int(item.get("page", 0))
            except (TypeError, ValueError):
                continue
            out.append({"caption": caption, "page": max(1, page)})
    return out


def toc_articles(issue_id: str, family: str, max_page: int) -> list[dict]:
    toc_path = ROOT / "CodeAndDocs/Source/toc.json"
    items = json.loads(toc_path.read_text(encoding="utf-8")).get(issue_id, [])
    starts = sorted(flatten_toc(items), key=lambda x: x["page"])
    if not starts:
        return []
    articles = []
    for idx, item in enumerate(starts):
        start = item["page"]
        end = starts[idx + 1]["page"] - 1 if idx + 1 < len(starts) else max_page
        if end < start:
            end = start
        articles.append({"title": item["caption"], "start": start, "end": min(end, max_page)})
    return articles


def configured_articles(issue: dict, max_page: int) -> list[dict]:
    spans = issue.get("article_spans") or []
    articles = []
    for item in spans:
        try:
            start = int(item.get("start", 0))
            end = int(item.get("end", start))
        except (TypeError, ValueError):
            continue
        if not start:
            continue
        articles.append({
            "title": clean_text(str(item.get("title", ""))) or f"pages {start}-{end}",
            "start": max(1, start),
            "end": min(end or start, max_page),
            "language_label": clean_text(str(item.get("language_label", ""))),
        })
    return articles


def title_split(title: str) -> tuple[str, str]:
    title = clean_text(title)
    if not title:
        return "", ""
    if han_count(title):
        # Preserve the whole title in Chinese metadata when mixed; Formosan title
        # is only filled when the title is purely Latin/Formosan.
        return "", title
    return title, ""


def is_language_label_block(block: dict) -> bool:
    text = block.get("clean_text", "")
    lang = detect_language(text)
    if not lang:
        return False
    if han_count(text):
        return True
    if block.get("script_class") == "mixed":
        return True
    # Pure-Latin body text can coincidentally contain broad language names
    # such as Tao/Co, so only treat short label-like Latin blocks as labels.
    return len(text) <= 80 and block.get("likely_section_type") == "subtitle"


def choose_language(blocks: list[dict], title: str) -> dict | None:
    for b in blocks:
        if is_language_label_block(b):
            return detect_language(b.get("clean_text", ""))
    return detect_language(title)


def infer_page_languages(blocks: list[dict]) -> dict[int, dict]:
    explicit: dict[int, dict] = {}
    for b in sorted(blocks, key=lambda x: (int(x["page_number"]), int(x["block_order"]))):
        if not is_language_label_block(b):
            continue
        page = int(b["page_number"])
        explicit.setdefault(page, detect_language(b.get("clean_text", "")))

    inferred: dict[int, dict] = {}
    current = None
    for page in sorted({int(b["page_number"]) for b in blocks}):
        if page in explicit:
            current = explicit[page]
        if current:
            inferred[page] = current
    return inferred


def article_type_for(family: str) -> str:
    if family == "kita":
        return "learning_unit"
    if family == "ilrdf_news_excerpt":
        return "announcement_excerpt"
    if family == "tousvusvutu":
        return "feature_article"
    return "unknown"


def build_article(issue_id: str, family: str, issue: dict, order: int, title: str, start: int, end: int, blocks: list[dict], inferred_langs: dict[int, dict] | None = None, language_label: str = "") -> dict:
    raw_span_blocks = [
        b for b in blocks
        if start <= int(b["page_number"]) <= end and b["script_class"] not in {"navigation", "page_number"}
    ]
    span_blocks = [
        child
        for b in raw_span_blocks
        for child in align_units.split_mixed_source_block(b)
    ]
    lang = detect_language(language_label) if language_label else choose_language(span_blocks, title)
    lang_inferred = False
    if not lang and inferred_langs:
        for page in range(start, end + 1):
            if page in inferred_langs:
                lang = inferred_langs[page]
                lang_inferred = True
                break
    title_formosan, title_chinese = title_split(title)
    if not title_chinese:
        chinese_titles = [b["clean_text"] for b in span_blocks[:8] if b["script_class"] == "chinese_han" and len(b["clean_text"]) < 80]
        title_chinese = chinese_titles[0] if chinese_titles else ""
    if not title_formosan:
        formosan_titles = [b["clean_text"] for b in span_blocks[:8] if b["script_class"] == "formosan_latin" and len(b["clean_text"]) < 100]
        title_formosan = formosan_titles[0] if formosan_titles else ""

    raw_combined = "\n".join(b["raw_text"] for b in raw_span_blocks)
    formosan_lines = [
        align_units.formosan_block_text(b) for b in span_blocks
        if b["script_class"] in {"formosan_latin", "mixed"}
        and not han_count(align_units.formosan_block_text(b))
        and not is_language_label_block(b)
    ]
    chinese_lines = [b["clean_text"] for b in span_blocks if b["script_class"] == "chinese_han"]
    page_urls = sorted({b["page_url"] for b in raw_span_blocks if b.get("page_url")})
    audio_like = [b["block_id"] for b in raw_span_blocks if ".mp3" in b["clean_text"].lower() or ".wav" in b["clean_text"].lower() or ".m4a" in b["clean_text"].lower()]
    article_id = f"{family}_{issue_id}_{order:03}"
    if family == "tousvusvutu":
        article_id = f"tsvt_{issue_short(issue_id)}_{order:03}"
    elif family == "kita":
        article_id = f"kita_{issue_short(issue_id)}_{order:03}"
    elif family == "ilrdf_news_excerpt":
        article_id = f"news_{issue_id.replace('news_', '')}_{order:03}"

    warnings = []
    if not lang:
        warnings.append("language_mapping_uncertain")
    if lang_inferred:
        warnings.append("language_inferred_from_neighboring_page")
    if not chinese_lines:
        warnings.append("no_chinese_counterpart_detected")
    if not formosan_lines:
        warnings.append("no_formosan_text_detected")

    return {
        "article_id": article_id,
        "source_family": family,
        "issue_id": issue_id,
        "issue_number": issue.get("issue_number", ""),
        "issue_title_formosan": issue.get("issue_title_formosan", ""),
        "issue_title_chinese": issue.get("issue_title_chinese", ""),
        "article_order": order,
        "article_title_formosan": title_formosan,
        "article_title_chinese": title_chinese,
        "article_title_english_if_present": "",
        "language_variety_label_raw": lang["raw"] if lang else "",
        "language_variety_zh": lang["zh"] if lang else "",
        "language_name_en_if_present": lang["name"] if lang else "",
        "FormosanBank_language_name": lang["name"] if lang else "",
        "ISO_639_3": lang["iso"] if lang else "",
        "glottocode_if_known": "",
        "dialect_attribute_value": lang["dialect"] if lang else "",
        "author_or_contributor_raw": "",
        "translator_raw": "",
        "reviewer_raw": "",
        "voice_actor_raw": "",
        "page_start": start,
        "page_end": end,
        "source_page_urls": "|".join(page_urls),
        "raw_text_combined": raw_combined,
        "formosan_text_raw": "\n".join(formosan_lines),
        "formosan_text_clean": "\n".join(formosan_lines),
        "chinese_text_raw": "\n".join(chinese_lines),
        "chinese_text_clean": "\n".join(chinese_lines),
        "english_text_raw_if_present": "",
        "english_text_clean_if_present": "",
        "has_chinese_counterpart": "yes" if chinese_lines else "no",
        "has_english_counterpart": "no",
        "has_audio": "yes" if audio_like else "no",
        "audio_ids": "",
        "has_vocab_or_examples": "yes" if any("vocab" in b.get("likely_section_type", "") for b in span_blocks) else "no",
        "article_type": article_type_for(family),
        "parse_confidence": "0.76" if lang_inferred and formosan_lines else ("0.82" if lang and formosan_lines and chinese_lines else "0.45"),
        "parse_warnings": ";".join(warnings),
    }


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    corrections = {}
    for row in read_csv(ROOT / "CodeAndDocs/Metadata/article_corrections.csv"):
        key = row["article_id"]
        if key in corrections:
            raise ValueError(f"duplicate article correction: {key}")
        corrections[key] = row
    registry = read_csv(ROOT / "CodeAndDocs/Metadata/language_registry.csv")
    # Each article's language and dialect come from its printed heading
    # (Metadata/article_headings.csv, written by make_article_headings.py).
    # Maintainer, 2026-12-12: "Yes, take the language and dialect from the
    # article's own heading given in the source."
    headings = {row["article_id"]: row for row in read_csv(ROOT / "CodeAndDocs/Metadata/article_headings.csv")}
    applied = set()
    blocks = read_jsonl(PROCESSED_FILES["blocks"])
    by_issue: dict[str, list[dict]] = {}
    for b in blocks:
        by_issue.setdefault(b["issue_id"], []).append(b)

    articles: list[dict] = []
    for issue_id, iblocks in sorted(by_issue.items()):
        family = "ilrdf_news_excerpt" if issue_id.startswith("news_") else family_for_issue(issue_id, config)
        issue = config.get("issues", {}).get(issue_id, {"issue_number": "", "issue_title_chinese": issue_id})
        max_page = max(int(b["page_number"]) for b in iblocks)
        inferred_langs = infer_page_languages(iblocks)
        candidates = [] if family == "ilrdf_news_excerpt" else configured_articles(issue, max_page) or toc_articles(issue_id, family, max_page)
        candidates.extend(configured_articles({"article_spans": issue.get("additional_article_spans", [])}, max_page))
        if not candidates:
            # Page-level fallback keeps provenance precise when article boundaries
            # cannot be read from the flipbook table of contents.
            for page_num in sorted({int(b["page_number"]) for b in iblocks}):
                candidates.append({"title": f"{issue_id} page {page_num}", "start": page_num, "end": page_num})
        for order, item in enumerate(candidates, start=1):
            article = build_article(issue_id, family, issue, order, item["title"], item["start"], item["end"], iblocks, inferred_langs, item.get("language_label", ""))
            heading = headings.get(article["article_id"])
            if heading:
                block_text = {b["block_id"]: b["clean_text"] for b in iblocks}
                ids = heading["block_ids"].split("|")
                if any(i not in block_text for i in ids) or sha256_text(" ".join(block_text[i] for i in ids)) != heading["heading_sha256"]:
                    raise ValueError(f"article heading changed in the source: {article['article_id']}")
                matches = [row for row in registry if (row["name"], row["dialect"]) == (heading["language"], heading["dialect"])]
                if len(matches) != 1:
                    raise ValueError(f"article heading lacks a unique language mapping: {article['article_id']}")
                # "raw" round-trips through detect_language for every pair; "zh" does not
                # for Central Paiwan ("中排灣語（文樂）" reads as plain Paiwan).
                article = build_article(issue_id, family, issue, order, item["title"], item["start"], item["end"], iblocks, inferred_langs, matches[0]["raw"])
                if (article["FormosanBank_language_name"], article["dialect_attribute_value"]) != (heading["language"], heading["dialect"]):
                    raise ValueError(f"article heading resolved to the wrong language: {article['article_id']}")
            elif family != "ilrdf_news_excerpt":
                article["parse_warnings"] = ";".join(filter(None, [article["parse_warnings"], "no_printed_language_heading"]))
            correction = corrections.get(article["article_id"])
            if correction:
                matches = [row for row in registry if (row["name"], row["dialect"]) == (correction["language"], correction["dialect"])]
                if len(matches) != 1:
                    raise ValueError(f"article correction lacks a unique language mapping: {article['article_id']}")
                start, end = int(correction["new_page_start"]), int(correction["new_page_end"])
                if not 1 <= start <= end <= max_page:
                    raise ValueError(f"article correction is outside the source inventory: {article['article_id']}")
                article = build_article(issue_id, family, issue, order, item["title"], start, end, iblocks, inferred_langs, matches[0]["zh"])
                if (article["FormosanBank_language_name"], article["dialect_attribute_value"]) != (correction["language"], correction["dialect"]):
                    raise ValueError(f"article correction resolved to the wrong language: {article['article_id']}")
                applied.add(article["article_id"])
            if article["raw_text_combined"].strip():
                articles.append(article)

    if applied != set(corrections):
        raise ValueError(f"unapplied article corrections: {sorted(set(corrections) - applied)}")
    write_jsonl(PROCESSED_FILES["articles"], articles)
    print(f"segment_articles: wrote {len(articles)} article/unit records")


if __name__ == "__main__":
    main()
