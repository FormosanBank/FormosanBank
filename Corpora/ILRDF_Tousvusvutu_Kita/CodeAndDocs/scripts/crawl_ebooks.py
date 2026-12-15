from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urljoin

import requests

from ilrdf_common import (
    CSV_FIELDS,
    PROCESSED_FILES,
    Fetcher,
    FetchResult,
    decode_search_config,
    family_for_issue,
    inventory_row,
    is_probable_404,
    issue_raw_dir,
    load_config,
    merge_inventory,
    parse_args,
    parse_html_config,
    read_csv,
    rel,
    save_response,
    source_site,
    write_csv,
)


ROOT = Path(__file__).resolve().parents[2]


def save_if_ok(fetcher: Fetcher, url: str, path: Path, inventory: list[dict], family: str, issue_id: str, note: str, from_url: str = ""):
    result = fetcher.get(url)
    if result.status == 200 and result.content and not is_probable_404(result.status, result.content):
        save_response(result, path)
    inventory.append(inventory_row(result, source_family=family, issue_id=issue_id, discovered_from_url=from_url, notes=note))
    return result


def discover_search_config(fetcher: Fetcher, root_url: str, raw_dir: Path, inventory: list[dict], family: str, issue_id: str) -> tuple[str, list[str]]:
    candidates = [
        urljoin(root_url, "files/search/book_config.js"),
        urljoin(root_url, "files/search/search_config.js"),
    ]
    best_url = ""
    pages: list[str] = []
    for url in candidates:
        result = save_if_ok(fetcher, url, raw_dir / Path(url).name, inventory, family, issue_id, "search text JS probe", root_url)
        if result.status == 200 and not is_probable_404(result.status, result.content):
            text = result.content.decode("utf-8-sig", errors="replace")
            decoded = decode_search_config(text)
            if decoded:
                best_url = url
                pages = decoded
    return best_url, pages


def discover_html_config(fetcher: Fetcher, root_url: str, raw_dir: Path, inventory: list[dict], family: str, issue_id: str) -> dict:
    url = urljoin(root_url, "javascript/config.js")
    result = save_if_ok(fetcher, url, raw_dir / "config.js", inventory, family, issue_id, "flipbook config JS", root_url)
    if result.status != 200 or is_probable_404(result.status, result.content):
        return {}
    return parse_html_config(result.content.decode("utf-8-sig", errors="replace"))


def fetch_flipbook_sidecars(fetcher: Fetcher, root_url: str, raw_dir: Path, inventory: list[dict], family: str, issue_id: str) -> None:
    for rel_path, out_name in [
        ("files/pageEditor.js", "pageEditor.js"),
        ("files/textSvgConfig.js", "textSvgConfig.js"),
        ("slide_javascript/slideJS.js", "slideJS.js"),
    ]:
        url = urljoin(root_url, rel_path)
        save_if_ok(fetcher, url, raw_dir / out_name, inventory, family, issue_id, f"flipbook sidecar {rel_path}", root_url)


def fast_get(url: str, user_agent: str, timeout: int) -> FetchResult:
    try:
        response = requests.get(url, headers={"User-Agent": user_agent}, timeout=timeout, allow_redirects=True)
        return FetchResult(
            url=url,
            status=response.status_code,
            content_type=response.headers.get("content-type", ""),
            content=response.content,
            final_url=response.url,
            headers=dict(response.headers),
        )
    except requests.RequestException as exc:
        return FetchResult(url=url, status=0, content_type="", content=b"", final_url=url, headers={}, error=str(exc))


def crawl_basic_pages(fetcher: Fetcher, root_url: str, raw_dir: Path, inventory: list[dict], family: str, issue_id: str, config: dict, page_count_hint: int = 0) -> int:
    basic_index_url = urljoin(root_url, "files/basic-html/index.html")
    index_result = save_if_ok(fetcher, basic_index_url, raw_dir / "basic_index.html", inventory, family, issue_id, "basic-html index probe", root_url)
    if is_probable_404(index_result.status, index_result.content):
        page1_url = urljoin(root_url, "files/basic-html/page1.html")
        page1_result = fetcher.get(page1_url)
        inventory.append(inventory_row(page1_result, source_family=family, issue_id=issue_id, discovered_from_url=basic_index_url, notes="basic-html page1 existence probe after missing index"))
        if is_probable_404(page1_result.status, page1_result.content):
            return 0
        save_response(page1_result, raw_dir / "page_001.html")
    max_page = int(config["extraction"].get("max_page_probe", 220))
    stop_after = int(config["extraction"].get("stop_after_consecutive_404", 8))
    workers = int(config["extraction"].get("fast_max_workers", 16))
    target_count = page_count_hint or max_page
    found = 0
    user_agent = config["extraction"]["user_agent"]
    timeout = int(config["extraction"].get("timeout_seconds", 30))
    urls = [(page_num, urljoin(root_url, f"files/basic-html/page{page_num}.html")) for page_num in range(1, target_count + 1)]

    def handle_result(page_num: int, result: FetchResult, note: str) -> None:
        nonlocal found
        if result.status == 200 and not is_probable_404(result.status, result.content):
            save_response(result, raw_dir / f"page_{page_num:03}.html")
            inventory.append(inventory_row(result, source_family=family, issue_id=issue_id, discovered_from_url=basic_index_url, notes=note))
            found = max(found, page_num)
        else:
            inventory.append(inventory_row(result, source_family=family, issue_id=issue_id, discovered_from_url=basic_index_url, notes=f"{note} missing"))

    with ThreadPoolExecutor(max_workers=workers) as executor:
        future_map = {executor.submit(fast_get, url, user_agent, timeout): page_num for page_num, url in urls}
        for future in as_completed(future_map):
            handle_result(future_map[future], future.result(), "basic-html page fast-fetch")

    # Probe just past the inferred count to record the stop condition. This is
    # cheap and avoids hundreds of sequential misses.
    if found:
        sentinel_urls = [(n, urljoin(root_url, f"files/basic-html/page{n}.html")) for n in range(found + 1, found + stop_after + 1)]
        with ThreadPoolExecutor(max_workers=min(workers, stop_after)) as executor:
            future_map = {executor.submit(fast_get, url, user_agent, timeout): page_num for page_num, url in sentinel_urls}
            for future in as_completed(future_map):
                handle_result(future_map[future], future.result(), "basic-html sentinel probe")
    return found


def probe_mirror(fetcher: Fetcher, mirror_url: str, family: str, issue_id: str, inventory: list[dict]) -> None:
    if not mirror_url:
        return
    raw_dir = issue_raw_dir("ep2go", family, issue_id)
    raw_dir.mkdir(parents=True, exist_ok=True)
    probes = [
        mirror_url,
        mirror_url.rstrip("/") + "/files/basic-html/index.html" if not mirror_url.endswith("index.html") else mirror_url.replace("index.html", "files/basic-html/index.html"),
        mirror_url.rstrip("/") + "/files/basic-html/page1.html" if not mirror_url.endswith("index.html") else mirror_url.replace("index.html", "files/basic-html/page1.html"),
    ]
    for i, url in enumerate(dict.fromkeys(probes), start=1):
        result = fetcher.get(url)
        if result.status == 200 and result.content and not is_probable_404(result.status, result.content):
            save_response(result, raw_dir / f"mirror_probe_{i}.html")
        inventory.append(inventory_row(result, source_family=family, issue_id=issue_id, discovered_from_url=mirror_url, notes="ep2go mirror investigation probe"))


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    fetcher = Fetcher(config)
    inventory: list[dict] = []
    issue_updates: dict[str, dict] = {r["issue_id"]: r for r in read_csv(PROCESSED_FILES["issues"])}

    for issue_id, issue in config.get("issues", {}).items():
        family = issue.get("source_family", family_for_issue(issue_id, config))
        root_url = issue["e_book_root_url"]
        raw_dir = issue_raw_dir("ilrdf", family, issue_id)
        raw_dir.mkdir(parents=True, exist_ok=True)

        root_result = save_if_ok(fetcher, root_url, raw_dir / "index.html", inventory, family, issue_id, "e-book root", root_url)
        config_obj = discover_html_config(fetcher, root_url, raw_dir, inventory, family, issue_id)
        fetch_flipbook_sidecars(fetcher, root_url, raw_dir, inventory, family, issue_id)
        search_url, search_pages = discover_search_config(fetcher, root_url, raw_dir, inventory, family, issue_id)
        probe_mirror(fetcher, issue.get("ep2go_root_url", ""), family, issue_id, inventory)

        page_count_hint = max(len(search_pages), int(config_obj.get("meta", {}).get("pageCount") or 0), int(issue.get("expected_pages_if_known") or 0))
        basic_count = crawl_basic_pages(fetcher, root_url, raw_dir, inventory, family, issue_id, config, page_count_hint=page_count_hint)
        page_count = max(basic_count, len(search_pages), int(config_obj.get("meta", {}).get("pageCount") or 0))
        ols = config_obj.get("ols") or []
        if ols:
            (raw_dir / "toc.json").write_text(__import__("json").dumps(ols, ensure_ascii=False, indent=2), encoding="utf-8")

        row = issue_updates.get(issue_id, {})
        row.update({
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
            "source_index_url": config["source_families"][family]["index_url"],
            "e_book_root_url": root_url,
            "basic_html_index_url": urljoin(root_url, "files/basic-html/index.html") if basic_count else "",
            "full_version_url": root_url,
            "english_version_url_if_any": issue.get("english_version_url_if_any", ""),
            "page_count_discovered": page_count,
            "page_count_expected_if_known": issue.get("expected_pages_if_known", ""),
            "has_audio": "",
            "has_vocabulary_sections": "",
            "has_english_version": "yes" if issue.get("english_version_url_if_any") else "no",
            "notes": f"root_status={root_result.status}; basic_pages={basic_count}; search_pages={len(search_pages)}; search_url={search_url}; toc_items={len(ols)}",
        })
        issue_updates[issue_id] = row

    rows = [issue_updates[k] for k in sorted(issue_updates.keys())]
    write_csv(PROCESSED_FILES["issues"], rows, CSV_FIELDS["issues"])
    merge_inventory(inventory)
    print(f"crawl_ebooks: investigated {len(config.get('issues', {}))} issues; wrote {len(inventory)} URL inventory rows")


if __name__ == "__main__":
    main()
