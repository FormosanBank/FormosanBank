from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ilrdf_common import (
    CSV_FIELDS,
    PROCESSED_FILES,
    classify_script,
    clean_text,
    decode_search_config,
    detect_language,
    extract_basic_html_text,
    extract_main_content_text,
    family_for_issue,
    issue_raw_dir,
    issue_text_dir,
    likely_section_type,
    load_config,
    page_id,
    parse_args,
    read_csv,
    rel,
    split_blocks,
    write_csv,
    write_jsonl,
)


ROOT = Path(__file__).resolve().parents[2]
READER_CONFIG_RE = re.compile(r"var\s+readerConfig\s*=\s*(\{.*\})\s*;?\s*$", re.S)


def image_url_from_basic(html_text: str, page_url: str) -> str:
    soup = BeautifulSoup(html_text, "html.parser")
    img = soup.select_one(".use-as-video img") or soup.select_one(
        'img[src*="/thumb/"], img[src*="/large/"]'
    )
    if not img or not img.get("src"):
        return ""
    return urljoin(page_url, img["src"])


def reader_pages(text: str) -> list[dict]:
    match = READER_CONFIG_RE.search(text)
    if not match:
        return []
    try:
        reader = json.loads(match.group(1))
    except json.JSONDecodeError:
        return []
    return reader.get("pages") or []


def reader_page_image_urls(text: str, root_url: str) -> dict[int, str]:
    urls: dict[int, str] = {}
    for page_number, page in enumerate(reader_pages(text), start=1):
        # L9f retains an editor/import index after pages are inserted or moved.
        # Reader order is the page inventory, including pages without an image.
        image_path = page.get("Jyi") or page.get("backgroundImage") or page.get("thumbImg") or ""
        if image_path:
            urls[page_number] = urljoin(root_url, image_path)
    return urls


def prune_page_text_sidecars(text_dir: Path, valid_pages: set[int]) -> None:
    for path in text_dir.glob("page_*.txt"):
        match = re.fullmatch(r"page_(\d+)\.txt", path.name)
        if match and int(match.group(1)) not in valid_pages:
            path.unlink()


def reader_page_inventory(text: str) -> set[int]:
    return set(range(1, len(reader_pages(text)) + 1))


def process_page(issue_id: str, family: str, page_num: int, page_url: str, raw_path: Path, raw_text: str, image_url: str, blocks: list[dict], pages: list[dict]) -> None:
    text_dir = issue_text_dir(family, issue_id)
    text_dir.mkdir(parents=True, exist_ok=True)
    raw_text_path = text_dir / f"page_{page_num:03}.txt"
    raw_text_path.write_text(raw_text, encoding="utf-8")
    page_blocks = split_blocks(raw_text)
    has_formosan = False
    has_chinese = False
    has_english = False
    has_vocab = False
    has_audio = False
    warnings = []

    for order, block_text in enumerate(page_blocks, start=1):
        script_class = classify_script(block_text)
        section_type = likely_section_type(block_text, script_class)
        lang = detect_language(block_text)
        if script_class in {"formosan_latin", "mixed"} and section_type != "navigation":
            has_formosan = True
        if script_class == "chinese_han":
            has_chinese = True
        if script_class == "english_latin":
            has_english = True
        if section_type == "vocab_item":
            has_vocab = True
        if ".mp3" in block_text.lower() or ".wav" in block_text.lower() or ".m4a" in block_text.lower():
            has_audio = True
        if script_class == "mixed" and not lang:
            warnings.append("mixed_script_unmapped")
        blocks.append({
            "block_id": f"{page_id(issue_id, page_num)}_b{order:03}",
            "issue_id": issue_id,
            "page_number": page_num,
            "page_url": page_url,
            "block_order": order,
            "raw_text": block_text,
            "clean_text": clean_text(block_text),
            "script_class": script_class,
            "likely_section_type": section_type,
            "language_variety_candidate": lang["raw"] if lang else "",
            "parse_confidence": "0.85" if script_class in {"formosan_latin", "chinese_han"} else "0.55",
            "parse_warnings": ";".join(sorted(set(warnings))),
        })

    pages.append({
        "page_id": page_id(issue_id, page_num),
        "issue_id": issue_id,
        "page_number": page_num,
        "page_url": page_url,
        "image_url": image_url,
        "raw_html_path": rel(raw_path),
        "raw_text_path": rel(raw_text_path),
        "extracted_text_char_count": len(raw_text),
        "has_formosan_text": "yes" if has_formosan else "no",
        "has_chinese_text": "yes" if has_chinese else "no",
        "has_english_text": "yes" if has_english else "no",
        "has_vocab_table": "yes" if has_vocab else "no",
        "has_audio_link": "yes" if has_audio else "no",
        "parse_status": "ok" if page_blocks else "no_text",
        "parse_warnings": ";".join(sorted(set(warnings))),
    })


def load_search_pages(raw_dir: Path) -> tuple[Path | None, list[str]]:
    candidates = [raw_dir / "search_config.js", raw_dir / "book_config.js"]
    for path in candidates:
        if path.exists():
            pages = decode_search_config(path.read_text(encoding="utf-8-sig", errors="replace"))
            if pages:
                return path, pages
    return None, []


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    blocks: list[dict] = []
    pages: list[dict] = []

    for issue_id, issue in config.get("issues", {}).items():
        family = issue.get("source_family", family_for_issue(issue_id, config))
        raw_dir = issue_raw_dir("ilrdf", family, issue_id)
        root_url = issue.get("e_book_root_url", "")
        seen_pages = set()
        search_path, search_pages = load_search_pages(raw_dir)
        page_editor = raw_dir / "pageEditor.js"
        reader_text = page_editor.read_text(encoding="utf-8", errors="replace") if page_editor.exists() else ""
        image_urls = reader_page_image_urls(
            reader_text,
            root_url,
        ) if page_editor.exists() else {}
        authoritative_pages = reader_page_inventory(reader_text)

        for html_path in sorted(raw_dir.glob("page_*.html")):
            page_num = int(html_path.stem.split("_")[-1])
            if authoritative_pages and page_num not in authoritative_pages:
                continue
            html_text = html_path.read_text(encoding="utf-8", errors="replace")
            raw_text = extract_basic_html_text(html_text)
            page_url = urljoin(root_url, f"files/basic-html/page{page_num}.html")
            raw_path = html_path
            image_url = image_url_from_basic(html_text, page_url)
            if not split_blocks(raw_text) and search_path and page_num <= len(search_pages) and search_pages[page_num - 1].strip():
                raw_text = search_pages[page_num - 1]
                page_url = urljoin(root_url, f"files/search/{search_path.name}#page={page_num}")
                raw_path = search_path
                image_url = image_urls.get(page_num, image_url)
            process_page(issue_id, family, page_num, page_url, raw_path, raw_text, image_url, blocks, pages)
            seen_pages.add(page_num)

        if search_path:
            for idx, raw_text in enumerate(search_pages, start=1):
                # FlipHTML5 search indexes can contain stale entries copied from
                # other pages or books. The reader's own page inventory is the
                # authoritative bound when it is available.
                if authoritative_pages and idx not in authoritative_pages:
                    continue
                if idx in seen_pages and raw_text.strip():
                    continue
                if not raw_text.strip():
                    continue
                page_url = urljoin(root_url, f"files/search/{search_path.name}#page={idx}")
                process_page(
                    issue_id,
                    family,
                    idx,
                    page_url,
                    search_path,
                    raw_text,
                    image_urls.get(idx, ""),
                    blocks,
                    pages,
                )
                seen_pages.add(idx)

        if authoritative_pages:
            for page_num in sorted(authoritative_pages - seen_pages):
                process_page(
                    issue_id, family, page_num,
                    urljoin(root_url, f"index.html#p={page_num}"),
                    page_editor, "", image_urls.get(page_num, ""), blocks, pages,
                )
            prune_page_text_sidecars(issue_text_dir(family, issue_id), authoritative_pages)

    # Announcement/source pages are treated as one-page excerpt sources.
    news_root = ROOT / "data/raw/html/ilrdf/ilrdf_news_excerpt"
    if news_root.exists():
        for issue_dir in sorted(news_root.iterdir()):
            if not issue_dir.is_dir():
                continue
            html_path = issue_dir / "page_001.html"
            if not html_path.exists():
                continue
            html_text = html_path.read_text(encoding="utf-8", errors="replace")
            url_rows = [r for r in read_csv(PROCESSED_FILES["url_inventory"]) if r.get("issue_id") == issue_dir.name and r.get("http_status")]
            page_url = url_rows[0]["url"] if url_rows else ""
            raw_text = extract_main_content_text(html_text)
            process_page(issue_dir.name, "ilrdf_news_excerpt", 1, page_url, html_path, raw_text, "", blocks, pages)

    write_jsonl(PROCESSED_FILES["blocks"], blocks)
    write_csv(PROCESSED_FILES["pages"], pages, CSV_FIELDS["pages"])
    print(f"extract_page_text: wrote {len(pages)} page records and {len(blocks)} text blocks")


if __name__ == "__main__":
    main()
