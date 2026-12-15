from __future__ import annotations

from pathlib import Path

from ilrdf_common import (
    CSV_FIELDS,
    PROCESSED_FILES,
    Fetcher,
    clean_text,
    ensure_dirs,
    extract_main_content_text,
    family_for_issue,
    inventory_row,
    is_probable_404,
    issue_raw_dir,
    load_config,
    merge_inventory,
    parse_args,
    parse_links,
    rel,
    save_response,
    source_site,
    write_csv,
)


def save_successful_response(result, path: Path) -> bool:
    if result.status != 200 or not result.content or is_probable_404(result.status, result.content):
        return False
    save_response(result, path)
    return True


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    ensure_dirs()
    fetcher = Fetcher(config)
    inventory = []

    robots_and_sitemaps = [
        "https://www.ilrdf.org.tw/robots.txt",
        "https://www.ilrdf.org.tw/sitemap.xml",
        "https://www.ep2go.net/robots.txt",
        "https://www.ep2go.net/sitemap.xml",
    ]
    for url in robots_and_sitemaps:
        result = fetcher.get(url)
        site = source_site(url)
        suffix = "robots.txt" if url.endswith("robots.txt") else "sitemap.xml"
        path = Path("data/raw/html") / site / suffix
        save_successful_response(result, Path(__file__).resolve().parents[2] / path)
        inventory.append(inventory_row(result, notes="robots/sitemap check"))

    index_rows = []
    for family, info in config["source_families"].items():
        url = info["index_url"]
        result = fetcher.get(url)
        path = issue_raw_dir("ilrdf", family, "_index") / "index.html"
        save_successful_response(result, path)
        inventory.append(inventory_row(result, source_family=family, discovered_from_url=url, notes="source family index"))

        if result.status == 200 and not is_probable_404(result.status, result.content):
            html_text = result.content.decode("utf-8", errors="replace")
            text_path = Path(__file__).resolve().parents[2] / "data/raw/text/pages" / family / "_index.txt"
            text_path.parent.mkdir(parents=True, exist_ok=True)
            text_path.write_text(extract_main_content_text(html_text), encoding="utf-8")
            for link in parse_links(html_text, result.final_url):
                inventory.append({
                    "url": link["url"],
                    "source_site": source_site(link["url"]),
                    "source_family": family,
                    "issue_id": "",
                    "discovered_from_url": url,
                    "link_text": link["text"],
                    "http_status": "",
                    "content_type": "",
                    "file_extension": Path(link["url"]).suffix.lower().lstrip("."),
                    "bytes": "",
                    "sha256": "",
                    "crawl_timestamp_utc": "",
                    "notes": "discovered link from index",
                })

    for url in config.get("announcement_pages", []):
        node = url.split("node=")[-1]
        issue_id = f"news_{node}"
        result = fetcher.get(url)
        path = issue_raw_dir("ilrdf", "ilrdf_news_excerpt", issue_id) / "page_001.html"
        save_successful_response(result, path)
        inventory.append(inventory_row(result, source_family="ilrdf_news_excerpt", issue_id=issue_id, discovered_from_url=url, notes="announcement/source page"))
        if result.status == 200 and not is_probable_404(result.status, result.content):
            html_text = result.content.decode("utf-8", errors="replace")
            text_path = Path(__file__).resolve().parents[2] / "data/raw/text/pages/ilrdf_news_excerpt" / issue_id / "page_001.txt"
            text_path.parent.mkdir(parents=True, exist_ok=True)
            text_path.write_text(extract_main_content_text(html_text), encoding="utf-8")
            for link in parse_links(html_text, result.final_url):
                inventory.append({
                    "url": link["url"],
                    "source_site": source_site(link["url"]),
                    "source_family": "ilrdf_news_excerpt",
                    "issue_id": issue_id,
                    "discovered_from_url": url,
                    "link_text": link["text"],
                    "http_status": "",
                    "content_type": "",
                    "file_extension": Path(link["url"]).suffix.lower().lstrip("."),
                    "bytes": "",
                    "sha256": "",
                    "crawl_timestamp_utc": "",
                    "notes": "discovered link from announcement page",
                })

    for issue_id, issue in config.get("issues", {}).items():
        family = issue.get("source_family", family_for_issue(issue_id, config))
        family_index = config["source_families"][family]["index_url"]
        index_rows.append({
            "issue_id": issue_id,
            "source_family": family,
            "issue_number": issue.get("issue_number", ""),
            "issue_title_formosan": issue.get("issue_title_formosan", ""),
            "issue_title_chinese": issue.get("issue_title_chinese", ""),
            "theme_formosan": issue.get("theme_formosan", ""),
            "theme_chinese": issue.get("theme_chinese", ""),
            "publication_year": issue.get("publication_year", ""),
            "publication_month": issue.get("publication_month", ""),
            "publication_date_if_known": "",
            "source_index_url": family_index,
            "e_book_root_url": issue.get("e_book_root_url", ""),
            "basic_html_index_url": issue.get("e_book_root_url", "").rstrip("/") + "/files/basic-html/index.html",
            "full_version_url": issue.get("e_book_root_url", ""),
            "english_version_url_if_any": issue.get("english_version_url_if_any", ""),
            "page_count_discovered": "",
            "page_count_expected_if_known": issue.get("expected_pages_if_known", ""),
            "has_audio": "",
            "has_vocabulary_sections": "",
            "has_english_version": "yes" if issue.get("english_version_url_if_any") else "no",
            "notes": "Seeded from FormosanBank task config; updated by crawl_ebooks.py.",
        })

    write_csv(PROCESSED_FILES["issues"], index_rows, CSV_FIELDS["issues"])
    merge_inventory(inventory)
    print(f"crawl_indexes: fetched/recorded {len(inventory)} URLs and wrote {rel(PROCESSED_FILES['issues'])}")


if __name__ == "__main__":
    main()
