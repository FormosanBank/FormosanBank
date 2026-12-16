#!/usr/bin/env python3
"""Recover the dialect labels the terms API drops, by reading every 吳明義 entry's web page.

Why: /api/v2/terms/<name> returns each entry's definitions, examples and synonyms, but not the
dialect labels the web page /dictionaries/11/terms/<name> shows: the entry's own (e.g. walo:
北部阿美語; kaketus: 英語借詞) and those beside synonyms (e.g. talakes: cepo' 馬太鞍語). The
API's "dialect" field is null on every record. A 50-page random sample (2026-12-14) found a label
on 8 of 55 entries and 8 of 31 synonyms, and otherwise matched the API exactly.

Steps (resumable: rerun the same command and it skips pages already saved):
  fetch   one page per distinct headword ignoring letter case (a page, like the API, shows every
          letter-case spelling: /terms/Tingalaw shows both 'tingalaw' and 'Tingalaw'). Saves the
          part of the page from <h1> to the end of the 吳明義 block as out/pages/<hex>.html and
          logs each request in out/pages.jsonl.
  merge   matches each distinct API record in namoh.jsonl to an entry on its page by its list of
          definitions, and writes out/namoh_merged.jsonl: the API record unchanged plus
            "dialects": [entry's own labels]            (from the page)
            each synonym's "dialects": [its labels]     (from the page)
            "page": "pages/<hex>.html"
          followed by the 50 namoh_html.jsonl entries the API refused (marked "source").
          Records it cannot match, or whose examples / synonyms differ from the page, are listed
          in out/merge_problems.tsv and are still written, without labels.
  run     fetch, then merge.

Uses fetch_namoh.py's client (same --delay per worker, --workers in flight, stop after 10 failures
in a row) and its HTML parser. Request failures go to out/pages/errors.tsv.
"""
import argparse
import collections
import json
import sys
import urllib.parse
from pathlib import Path

import fetch_namoh as F


def slice_page(page):
    a = page.find("<h1")
    b = page.find('<div id="select-dictionary"', a)
    return page[a:b] if a >= 0 and b > a else page


def distinct_lower_names(out):
    """One spelling per headword ignoring case, from the distinct API records (first one seen)."""
    seen = {}
    for r in F.read_jsonl(out / "namoh.jsonl"):
        seen.setdefault(r["name"].lower(), r["name"])
    return seen


def cmd_fetch(client, out, workers, limit):
    (out / "pages").mkdir(exist_ok=True)
    log = out / "pages.jsonl"
    done = {r["key"] for r in F.read_jsonl(log)}
    names = distinct_lower_names(out)
    todo = collections.deque(sorted(k for k in names if k not in done))
    print(f"pages: {len(names):,} headwords ignoring case; {len(done):,} already saved; {len(todo):,} to fetch", flush=True)
    n = 0

    def task(key):
        name = names[key]
        status, body, final = client.get(f"/dictionaries/{F.DICT_ID}/terms/" + urllib.parse.quote(name, safe=""))
        entry = {"key": key, "name": name, "status": status, "final_url": final}
        if status == 200:
            p = out / "pages" / (F.hexname(key) + ".html")
            p.write_text(slice_page(body), encoding="utf-8")
            entry["file"] = "pages/" + p.name
            entry["entries_on_page"] = len(F.parse_entry_html(body))
        return entry

    def on_result(key, entry):
        nonlocal n
        with log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        n += 1
        if n % 500 == 0:
            print(f"  {n:,} pages this run; {len(todo):,} left", flush=True)

    F.pooled(workers, todo, task, on_result, limit)
    print(f"fetch done: {n:,} pages this run, {len(todo):,} left", flush=True)


def norm(s):
    return " ".join(F.unmark(s or "").split())


def cmd_merge(out):
    pages = {r["key"]: r for r in F.read_jsonl(out / "pages.jsonl")}
    uniq = {}
    for r in F.read_jsonl(out / "namoh.jsonl"):
        uniq.setdefault(F.record_key(r), r)
    by_key = collections.defaultdict(list)
    for r in uniq.values():
        by_key[r["name"].lower()].append(r)

    C = collections.Counter()
    problems = []
    merged = []
    for key in sorted(by_key):
        api = by_key[key]
        pg = pages.get(key)
        html = []
        if pg and pg.get("file"):
            html = F.parse_entry_html((out / pg["file"]).read_text(encoding="utf-8"))
        else:
            for r in api:
                problems.append((key, r["name"], "no page", pg["status"] if pg else "not fetched"))
        unused = list(html)
        for r in api:
            rec = json.loads(json.dumps(r))   # copy
            rec.pop("queried_name", None)
            defs = [norm(d.get("content")) for d in r.get("descriptions") or []]
            h = next((x for x in unused if [norm(d.get("content")) for d in x["descriptions"]] == defs), None)
            if h is None:
                if html:
                    problems.append((key, r["name"], "no entry on the page with the same definitions", " | ".join(defs)[:200]))
                C["unmatched"] += 1
                merged.append(rec)
                continue
            unused.remove(h)
            ok = True
            for hd, ad in zip(h["descriptions"], rec.get("descriptions") or []):
                he, ae = hd.get("examples", []), ad.get("examples") or []
                if [norm(e["content_amis"]) for e in he] != [norm(e["content_amis"]) for e in ae] or \
                   [e["content_zh"] for e in he] != [e.get("content_zh") for e in ae]:
                    ok = False
                    problems.append((key, r["name"], "examples differ from the page", f"page {len(he)}, API {len(ae)}"))
                hs, as_ = hd.get("synonyms", []), ad.get("synonyms") or []
                if [norm(s["content"]) for s in hs] != [norm(s["content"]) for s in as_]:
                    ok = False
                    problems.append((key, r["name"], "synonyms differ from the page",
                                     f"page {[s['content'] for s in hs]} API {[norm(s['content']) for s in as_]}"))
            if not ok:
                C["matched_but_differs"] += 1
                merged.append(rec)
                continue
            C["matched"] += 1
            rec["dialects"] = h["dialects"]
            rec["page"] = pg["file"]
            if h["dialects"]:
                C["entries_with_dialects"] += 1
            for hd, ad in zip(h["descriptions"], rec.get("descriptions") or []):
                for hs, as_ in zip(hd.get("synonyms", []), ad.get("synonyms") or []):
                    as_["dialects"] = hs.get("dialects", [])
                    C["synonyms"] += 1
                    if as_["dialects"]:
                        C["synonyms_with_dialects"] += 1
            merged.append(rec)
        for x in unused:
            problems.append((key, x.get("page_heading"), "entry on the page has no API record", " | ".join(d.get("content") or "" for d in x["descriptions"])[:200]))
            C["page_only"] += 1
    html_only = F.read_jsonl(out / "namoh_html.jsonl")
    with (out / "namoh_merged.jsonl").open("w", encoding="utf-8") as f:
        for rec in merged + html_only:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    with (out / "merge_problems.tsv").open("w", encoding="utf-8") as f:
        f.write("headword_lower\tname\tproblem\tdetail\n")
        for p in problems:
            f.write("\t".join(str(x).replace("\t", " ").replace("\n", " ") for x in p) + "\n")
    label_counts = collections.Counter()
    for rec in merged:
        label_counts.update(rec.get("dialects") or [])
        for d in rec.get("descriptions") or []:
            for s in d.get("synonyms") or []:
                label_counts.update(s.get("dialects") or [])
    lines = [
        f"API records (distinct): {len(uniq):,}; pages logged: {len(pages):,} "
        f"(HTTP {dict(collections.Counter(p['status'] for p in pages.values()))})",
        f"matched to a page entry, everything agrees: {C['matched']:,}",
        f"matched by definitions but examples/synonyms differ (no labels added): {C['matched_but_differs']:,}",
        f"not matched (no labels added): {C['unmatched']:,}",
        f"entries on pages with no API record: {C['page_only']:,}",
        f"entries with a dialect label: {C['entries_with_dialects']:,} of {C['matched']:,}",
        f"synonyms with a dialect label: {C['synonyms_with_dialects']:,} of {C['synonyms']:,}",
        f"written: namoh_merged.jsonl = {len(merged):,} API records + {len(html_only):,} HTML-only entries; "
        f"merge_problems.tsv = {len(problems):,} lines",
        "labels used (entry + synonym):",
        *[f"  {v:7,}  {k}" for k, v in label_counts.most_common()],
    ]
    text = "\n".join(lines)
    (out / "merge_report.txt").write_text(text + "\n", encoding="utf-8")
    print(text, flush=True)


def main():
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["run", "fetch", "merge"])
    ap.add_argument("--base", default=F.BASE_DEFAULT)
    ap.add_argument("--out", type=Path, default=here / "out")
    ap.add_argument("--delay", type=float, default=1.0, help="seconds between one worker's requests (default 1.0)")
    ap.add_argument("--workers", type=int, default=5, help="requests in flight at once (default 5)")
    ap.add_argument("--max", type=int, default=None, help="cap on pages fetched this run")
    a = ap.parse_args()
    (a.out / "pages").mkdir(parents=True, exist_ok=True)
    client = F.Client(a.base, a.delay, a.out / "pages")   # its errors.tsv goes to out/pages/
    try:
        if a.command in ("run", "fetch"):
            cmd_fetch(client, a.out, max(1, a.workers), a.max)
        if a.command in ("run", "merge"):
            cmd_merge(a.out)
    except F.TooManyFailures as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
