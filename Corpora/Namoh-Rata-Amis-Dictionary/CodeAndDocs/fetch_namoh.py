#!/usr/bin/env python3
"""Pull the 吳明義阿美族語辭典 (Namoh Rata) entries from new-amis.moedict.tw.

Standard library only. Run it on a machine that can reach the site (the
FormosanBank container cannot). Every step is resumable: rerun the same
command and it skips what is already saved.

How it finds the entries (the site has no "list everything" page):
  1. `stats`   saves /statistics. Its 吳明義 table row gives the site's own
               count of entries (詞條數) and examples (例句數) to check against.
  2. `harvest` asks /api/v2/searches/<one Chinese character> for each
               character in a list. That endpoint returns every headword, in
               any dictionary, whose Chinese definition contains the
               character, with no result limit.
  3. `fetch`   asks /api/v2/terms/<headword> for every harvested headword and
               keeps the raw answer. It follows each 吳明義 entry's root
               (`stem`) and synonym links, so entries no search reached are
               still fetched. If the API refuses a headword (e.g. one with a
               '.' in it), it saves the HTML page /dictionaries/11/terms/<name>
               instead (11 = this dictionary's id on the site).
  4. `more-chars` lists every Chinese character seen in any saved answer
               (any dictionary) that has not been searched yet. `run` searches
               them and fetches again, until nothing new turns up.
  5. If entries are still short of /statistics, `run` searches every
               character in chars_sweep.txt (all 5,370 other characters in
               FormosanBank's Chinese translations) and repeats step 4.
  6. `html-records` parses the kept HTML pages (headwords the API refused,
               e.g. 'holam.', 'ni ... an') into namoh_html.jsonl.
  7. `report`  counts what was saved and compares it with /statistics. It
               counts distinct records: the terms API ignores letter case, so
               'A'ic and 'a'ic each return both entries and both get saved twice.

Known gap: the API omits the dialect labels the web page shows, both the entry's own
(e.g. walo: 北部阿美語; kaketus: 英語借詞) and those beside synonyms (e.g. talakes:
cepo' 馬太鞍語, tapad no oo' 南部阿美語). The API's "dialect" field is null on every
record. namoh.jsonl therefore does not have them.

`run --trial` does a small first pass (20 searches, 300 fetches) and reports.

Speed: the site closes the connection after every answer, so each request pays a
new TCP + TLS setup (about 1.1 s from here). --workers N (default 5) keeps N
requests in flight; each worker still waits --delay seconds between its own
requests. Only the main thread writes terms.jsonl / namoh.jsonl / searches, so
lines are never interleaved; their order follows completion, not the queue.

Output (all under --out, default ./out next to this script):
  statistics.html          the /statistics page as served
  searches/<hex>.json      raw answer of each character search
  terms.jsonl              one line per headword: name, HTTP status, raw body
  namoh.jsonl              only the 吳明義 records, one per line
  html/<hex>.html          HTML fallback pages for headwords the API refused
  namoh_html.jsonl         the 吳明義 entries parsed from those pages: plain text;
                           "dialects" lists the entry's dialect labels, and each
                           synonym's "dialects" its own (a synonym can have two)
  errors.tsv               every request that failed after retries
  report.txt               counts, and the comparison with /statistics
"""
import argparse
import collections
import json
import re
import sys
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

DICT_NAME = "吳明義阿美族語辭典"
DICT_ID = 11  # <option value="11">吳明義阿美族語辭典</option> in the site's layout
BASE_DEFAULT = "https://new-amis.moedict.tw"
WORKERS = 5   # set from --workers in main()
NOT_FOUND_NAMES = {"Awaay. 找不到。", "族語長度 4 以下是精確搜尋，結果較少。繼續輸入，開始模糊搜尋。"}
USER_AGENT = "dictionary-research-fetch/1.0 (stdlib urllib)"
CJK = re.compile(r"[㐀-鿿]")


class TooManyFailures(Exception):
    pass


class Client:
    """Thread-safe: each thread keeps its own --delay spacing; failures are counted across threads."""

    def __init__(self, base, delay, out):
        self.base = base.rstrip("/")
        self.delay = delay
        self.errors = out / "errors.tsv"
        self.consecutive_failures = 0
        self.lock = threading.Lock()
        self.local = threading.local()

    def get(self, path):
        """Return (status, body_text, final_url). status 0 = no HTTP answer."""
        url = self.base + path
        for attempt in range(4):
            last = getattr(self.local, "last", 0.0)
            pause = self.delay - (time.time() - last)
            if pause > 0:
                time.sleep(pause)
            self.local.last = time.time()
            try:
                req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=120) as r:
                    body = r.read().decode("utf-8", errors="replace")
                    with self.lock:
                        self.consecutive_failures = 0
                    return r.status, body, r.geturl()
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", errors="replace")
                if e.code < 500:  # 4xx is a real answer: do not retry
                    with self.lock:
                        self.consecutive_failures = 0
                    return e.code, body, url
                status, msg = e.code, body[:200]
            except Exception as e:  # timeout, refused, DNS
                status, msg = 0, repr(e)
            time.sleep(5 * (attempt + 1))
        with self.lock:
            self.consecutive_failures += 1
            with self.errors.open("a", encoding="utf-8") as f:
                f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')}\t{status}\t{url}\t{msg}".replace("\n", " ").replace("\r", " ") + "\n")
            if self.consecutive_failures >= 10:
                raise TooManyFailures(f"STOPPING: 10 requests in a row failed (last: {status} {url}). "
                                      f"The site may be down or refusing us. Rerun the same command later; finished work is kept.")
        return status, msg, url


def pooled(workers, items, task, on_result, limit=None):
    """Run task(item) on up to `workers` threads, calling on_result(item, result) in THIS thread as each
    finishes. `items` may grow while running (a deque the callback appends to). Stops after `limit` results."""
    done_n = 0
    pool = ThreadPoolExecutor(max_workers=workers)
    running = {}
    try:
        while True:
            while items and len(running) < workers and (limit is None or done_n + len(running) < limit):
                item = items.popleft()
                if item is None:
                    continue
                running[pool.submit(task, item)] = item
            if not running:
                break
            finished, _ = wait(running, return_when=FIRST_COMPLETED)
            for fut in finished:
                item = running.pop(fut)
                on_result(item, fut.result())   # re-raises TooManyFailures here
                done_n += 1
    except BaseException:
        pool.shutdown(wait=False, cancel_futures=True)
        raise
    pool.shutdown(wait=True)
    return done_n


# ---------------------------------------------------------------- saved state

def read_jsonl(path):
    rows = []
    if path.exists():
        with path.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rows.append(json.loads(line))
    return rows


def hexname(s):
    return "-".join(f"{ord(c):x}" for c in s)


def unhex(stem):
    return "".join(chr(int(h, 16)) for h in stem.split("-"))


def saved_searches(out):
    """{query: parsed list of {term, description}} for every saved search."""
    res = {}
    d = out / "searches"
    if d.exists():
        for p in d.glob("*.json"):
            rec = json.loads(p.read_text(encoding="utf-8"))
            items = []
            if rec["status"] == 200:
                try:
                    items = json.loads(rec["body"])
                except json.JSONDecodeError:
                    items = []
            res[unhex(p.stem)] = items if isinstance(items, list) else []
    return res


def names_from_search(items):
    return {it["term"] for it in items if it.get("term") and it["term"] not in NOT_FOUND_NAMES}


def harvested_names(out):
    names = set()
    for items in saved_searches(out).values():
        names |= names_from_search(items)
    return names


def unmark(s):
    """A synonym link's text without the site's display markup: "`'akong~" -> "'akong".
    The markup can sit INSIDE a word ("`m~`in~gkok" = mingkok, "Af`uli~`ka~" = Afulika), so the
    marks are deleted, not turned into spaces (the 2026-12-14 version did that, which queued
    "m in gkok" and never queued "mingkok")."""
    return " ".join(s.replace("`", "").replace("~", "").split())


def linked_names(rec):
    """Root and synonym headwords named inside one 吳明義 record (synonyms carry `word~ markup,
    which the terms API answers with not_found, so it is stripped)."""
    names = set()
    if rec.get("stem"):
        names.add(unmark(rec["stem"]))
    for d in rec.get("descriptions") or []:
        for s in d.get("synonyms") or []:
            if s.get("content"):
                names.add(unmark(s["content"]))
    names.discard("")
    return names


# ---------------------------------------------------------------- steps

def parse_stats(html):
    """The three numbers in the statistics table row whose name cell is DICT_NAME.

    Only <tr> blocks are searched: the page layout also names the dictionary
    in a dropdown (<option value="11">), which must not be read as a count.
    """
    for row in re.split(r"<tr\b", html)[1:]:
        row = row.split("</tr>")[0]
        cells = [re.sub(r"<[^>]+>", " ", c) for c in re.findall(r"<td\b[^>]*>(.*?)</td>", row, flags=re.S)]
        cells = [re.sub(r"\s+", " ", c).strip() for c in cells]
        if cells and DICT_NAME in cells[0]:
            nums = [c.replace(",", "") for c in cells[1:4]]
            if all(n.isdigit() for n in nums) and len(nums) == 3:
                return {"terms": int(nums[0]), "examples": int(nums[1]), "synonyms": int(nums[2])}
    return None


def cmd_stats(client, out):
    status, body, _ = client.get("/statistics")
    if status != 200:
        sys.exit(f"STOPPING: could not fetch {client.base}/statistics (status {status}: {body[:150]}). "
                 f"Without it there is no completeness check, and the site is probably unreachable. Nothing else was requested.")
    (out / "statistics.html").write_text(body, encoding="utf-8")
    print(f"/statistics -> HTTP {status}, {len(body):,} characters saved to {out / 'statistics.html'}")
    row = parse_stats(body)
    print(f"吳明義 row as parsed: {row if row else 'NOT FOUND (send me statistics.html)'}")
    return row


def cmd_harvest(client, out, chars, max_queries):
    (out / "searches").mkdir(exist_ok=True)
    done = set(saved_searches(out))
    todo = [c for c in dict.fromkeys(chars) if c not in done]
    if max_queries is not None:
        todo = todo[:max_queries]
    names = harvested_names(out)
    before = len(names)
    print(f"harvest: {len(done):,} strings already searched, {len(todo):,} to search now")
    k = 0

    def task(ch):
        return client.get("/api/v2/searches/" + urllib.parse.quote(ch, safe=""))

    def on_result(ch, res):
        nonlocal k, names
        status, body, _ = res
        (out / "searches" / (hexname(ch) + ".json")).write_text(
            json.dumps({"q": ch, "status": status, "body": body}, ensure_ascii=False), encoding="utf-8")
        hits = set()
        if status == 200:
            try:
                items = json.loads(body)
                hits = names_from_search(items if isinstance(items, list) else [])
            except json.JSONDecodeError:
                pass
        new = len(hits - names)
        names |= hits
        k += 1
        print(f"  {k}/{len(todo)} '{ch}' -> HTTP {status}, {len(hits):,} headwords ({new:,} new); distinct so far: {len(names):,}")

    pooled(WORKERS, collections.deque(todo), task, on_result)
    print(f"harvest done: distinct headwords {before:,} -> {len(names):,}")
    return len(names) - before


def cmd_fetch(client, out, max_fetches):
    terms_path = out / "terms.jsonl"
    namoh_path = out / "namoh.jsonl"
    (out / "html").mkdir(exist_ok=True)
    fetched = {r["name"] for r in read_jsonl(terms_path)}
    want = harvested_names(out)
    for rec in read_jsonl(namoh_path):
        want |= linked_names(rec)
    queue = collections.deque(sorted(want - fetched))
    queued = set(queue)
    print(f"fetch: {len(fetched):,} headwords already fetched, {len(queue):,} queued"
          + (f" (this run stops after {max_fetches})" if max_fetches is not None else ""))
    n = new_namoh = 0

    def task(name):   # network only (plus this headword's own HTML file); runs on a worker thread
        status, body, _ = client.get("/api/v2/terms/" + urllib.parse.quote(name, safe=""))
        entry = {"name": name, "status": status, "body": body}
        data = None
        if status == 200:
            try:
                data = json.loads(body)
            except json.JSONDecodeError:
                data = None
        if data is None:
            # API refused or answered with something that is not JSON: keep the HTML page instead.
            hstatus, hbody, final = client.get(f"/dictionaries/{DICT_ID}/terms/" + urllib.parse.quote(name, safe=""))
            hp = out / "html" / (hexname(name) + ".html")
            hp.write_text(hbody, encoding="utf-8")
            entry["html_fallback"] = {"status": hstatus, "final_url": final, "file": hp.name,
                                      "redirected_away": not final.rstrip("/").endswith(urllib.parse.quote(name, safe=""))}
        return entry, data

    class Pending(collections.deque):   # skips names fetched since they were queued
        def popleft(self):
            while self:
                name = super().popleft()
                if name not in fetched:
                    return name
            return None

    pending = Pending(queue)

    def on_result(name, res):   # main thread: the only writer
        nonlocal n, new_namoh
        entry, data = res
        with terms_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        fetched.add(name)
        n += 1
        if isinstance(data, list):
            for rec in data:
                if rec.get("dictionary") == DICT_NAME:
                    new_namoh += 1
                    with namoh_path.open("a", encoding="utf-8") as f:
                        f.write(json.dumps({"queried_name": name, **rec}, ensure_ascii=False) + "\n")
                    for link in linked_names(rec) - fetched - queued:
                        pending.append(link)
                        queued.add(link)
        if n % 200 == 0:
            print(f"  {n:,} fetched this run; 吳明義 records this run: {new_namoh:,}; queue left: {len(pending):,}")

    pooled(WORKERS, pending, task, on_result, max_fetches)
    print(f"fetch done: {n:,} fetched this run, {new_namoh:,} 吳明義 records this run, {len(pending):,} still queued")
    return n


def cmd_more_chars(out):
    """Every Chinese character in any saved answer (any dictionary) not yet searched."""
    done = set(saved_searches(out))
    seen = collections.Counter()
    for items in saved_searches(out).values():
        for it in items:
            seen.update(CJK.findall(it.get("description") or ""))
    for r in read_jsonl(out / "terms.jsonl"):
        if r["status"] != 200:
            continue
        try:
            data = json.loads(r["body"])
        except json.JSONDecodeError:
            continue
        for rec in data if isinstance(data, list) else []:
            # content fields only: the "dictionary" and "dialect" names would add pointless searches
            for d in rec.get("descriptions") or []:
                seen.update(CJK.findall((d.get("content") or "") + (d.get("content_zh") or "")))
                for e in d.get("examples") or []:
                    seen.update(CJK.findall(e.get("content_zh") or ""))
    chars = [c for c, _ in seen.most_common() if c not in done]
    (out / "next_chars.txt").write_text("\n".join(chars) + "\n", encoding="utf-8")
    print(f"more-chars: {len(chars):,} characters seen in saved answers but never searched (list in {out / 'next_chars.txt'})")
    return chars


def record_key(r):
    return (r.get("name"), r.get("stem"), json.dumps(r.get("descriptions"), ensure_ascii=False, sort_keys=True))


def content_counts(records):
    return {"descriptions": sum(len(r.get("descriptions") or []) for r in records),
            "examples": sum(len(d.get("examples") or []) for r in records for d in r.get("descriptions") or []),
            "synonyms": sum(len(d.get("synonyms") or []) for r in records for d in r.get("descriptions") or [])}


def namoh_counts(out):
    """Counts over DISTINCT records. The terms API matches names regardless of letter case, so
    the query 'A'ic returns both the 'a'ic and the 'A'ic entries, and each such entry is saved
    once per spelling queried; counting every saved line would count it twice."""
    namoh = read_jsonl(out / "namoh.jsonl")
    uniq = {}
    for r in namoh:
        uniq.setdefault(record_key(r), r)
    return {"records": len(namoh), "distinct": len(uniq), **content_counts(list(uniq.values()))}


# ---------------------------------------------------------------- HTML entry pages

class Node:
    def __init__(self, tag, attrs):
        self.tag, self.attrs, self.children = tag, dict(attrs), []

    def cls(self):
        return (self.attrs.get("class") or "").split()


VOID = {"br", "img", "input", "meta", "link", "hr", "source", "area", "base", "col", "embed", "param", "track", "wbr"}


class TreeBuilder(HTMLParser):
    """Minimal HTML -> tree of Node / str (standard library only)."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", [])
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs)
        self.stack[-1].children.append(n)
        if tag not in VOID:
            self.stack.append(n)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].children.append(Node(tag, attrs))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def text_of(x):
    parts = []

    def walk(n):
        if isinstance(n, str):
            parts.append(n)
        else:
            for c in n.children:
                walk(c)
    walk(x)
    return " ".join("".join(parts).split())


def nodes(n, pred):
    if isinstance(n, Node):
        if pred(n):
            yield n
        for c in n.children:
            yield from nodes(c, pred)


def elements(n):
    return [c for c in n.children if isinstance(c, Node)]


def split_at_br(children):
    """Children of one element, cut into runs at each <br>."""
    runs = [[]]
    for c in children:
        if isinstance(c, Node) and c.tag == "br":
            runs.append([])
        else:
            runs[-1].append(c)
    return runs


def _wrap(run):
    n = Node("#run", [])
    n.children = run
    return n


def parse_entry_html(page):
    """The 吳明義 entries on one /dictionaries/11/terms/<name> page, in the shape of the API's records
    but as plain text: no `word~ link markup. Unlike the API, each synonym keeps the dialect label the
    page shows beside it (the API drops it). Anything in a definition this parser does not recognise
    goes to "unparsed" rather than being silently dropped."""
    tb = TreeBuilder()
    tb.feed(page)
    block = next(nodes(tb.root, lambda n: n.attrs.get("id") == f"dictionary-{DICT_ID}"), None)
    if block is None:
        return []
    h1 = next(nodes(tb.root, lambda n: n.tag == "h1"), None)
    # The heading is the headword as bare text, then <span>（詞幹）</span> if the headword is itself a
    # stem (the API's is_stem: true), then a bookmark button.
    name = " ".join("".join(c for c in h1.children if isinstance(c, str)).split()) if h1 else None
    is_stem = any(text_of(sp) == "（詞幹）" for sp in elements(h1)) if h1 else None
    # A page, like the API, ignores letter case: /terms/Tingalaw shows both the 'tingalaw' and the
    # 'Tingalaw' entries, and nothing on the page says which spelling each one has. So the heading
    # is recorded as each entry's name only when the page has a single entry.
    n_entries = sum(1 for el in elements(block) if "term-into" in el.cls())
    recs, rec = [], None
    for el in elements(block):
        if "term-into" in el.cls():
            rec = {"dictionary": DICT_NAME, "dialects": [], "name": name if n_entries == 1 else None,
                   "page_heading": name, "entries_on_page": n_entries,
                   "is_stem": is_stem if n_entries == 1 else None, "descriptions": []}
            recs.append(rec)
            for sp in nodes(el, lambda n: n.tag == "span"):
                t = text_of(sp)
                if t.startswith("（詞幹:"):
                    rec["stem"] = t[len("（詞幹:"):].rstrip("）").strip()
                elif t and "text-slate-400" in sp.cls():
                    rec["label"] = t
        elif rec is not None and "namoh-term_source" in el.cls():
            rec["dialects"] = [text_of(sp) for sp in nodes(el, lambda n: n.tag == "span") if text_of(sp)]
        elif rec is not None and el.tag == "ol":
            for li in (c for c in elements(el) if c.tag == "li"):
                d: dict = {"content": None}
                for part in elements(li):
                    stem_tag = next((c for c in elements(part) if "bg-stone-500" in c.cls()), None)
                    if part.tag == "p" and stem_tag is not None:
                        rest = [c for c in part.children if c is not stem_tag]
                        for run in split_at_br(rest):
                            dia = [c for c in run if isinstance(c, Node) and "bg-slate-400" in c.cls()]
                            words = [c for c in run if not any(c is x for x in dia)
                                     and not (isinstance(c, Node) and c.tag == "span" and not text_of(c))]
                            t = text_of(_wrap(words))
                            if t:
                                s = {"term_type": text_of(stem_tag), "content": t}
                                if dia:
                                    s["dialects"] = [text_of(x) for x in dia]
                                d.setdefault("synonyms", []).append(s)
                    elif part.tag == "p" and d["content"] is None:
                        d["content"] = text_of(part)
                    elif part.tag == "ul":
                        for ex in (c for c in elements(part) if c.tag == "li"):
                            runs = split_at_br(ex.children)
                            d.setdefault("examples", []).append(
                                {"content_amis": text_of(_wrap(runs[0])),
                                 "content_zh": text_of(_wrap([c for r in runs[1:] for c in r])) or None})
                    else:
                        d.setdefault("unparsed", []).append(text_of(part))
                rec["descriptions"].append(d)
    return recs


def cmd_html_records(out):
    """Parse the kept HTML pages (API refused the headword, page not redirected) into namoh_html.jsonl.
    Rewrites that file from scratch each time; namoh.jsonl is never touched."""
    rows = []
    for r in read_jsonl(out / "terms.jsonl"):
        fb = r.get("html_fallback")
        if not fb or fb["redirected_away"]:
            continue
        for rec in parse_entry_html((out / "html" / fb["file"]).read_text(encoding="utf-8")):
            rows.append({"queried_name": r["name"], "source": "html/" + fb["file"], **rec})
    with (out / "namoh_html.jsonl").open("w", encoding="utf-8") as f:
        for rec in rows:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    c = content_counts(rows)
    print(f"html-records: {len(rows):,} 吳明義 entries from HTML pages -> {out / 'namoh_html.jsonl'}; "
          f"definitions {c['descriptions']:,}, examples {c['examples']:,}, synonyms {c['synonyms']:,}")
    return rows


def cmd_report(out):
    terms = read_jsonl(out / "terms.jsonl")
    by_status = collections.Counter(r["status"] for r in terms)
    fallbacks = [r for r in terms if "html_fallback" in r]
    c = namoh_counts(out)
    h = read_jsonl(out / "namoh_html.jsonl")
    hc = {"entries": len(h), **content_counts(h)}
    tot = {k: c[k] + hc[k] for k in ("descriptions", "examples", "synonyms")}
    tot["entries"] = c["distinct"] + hc["entries"]
    lines = [
        f"strings searched:             {len(saved_searches(out)):,}",
        f"distinct headwords harvested: {len(harvested_names(out)):,}",
        f"headwords fetched:            {len(terms):,}   by API HTTP status: {dict(sorted(by_status.items()))}",
        f"HTML fallbacks:               {len(fallbacks):,}   (redirected away = no 吳明義 entry: "
        f"{sum(1 for r in fallbacks if r['html_fallback']['redirected_away']):,})",
        f"吳明義 records saved (API):    {c['records']:,} lines in namoh.jsonl, {c['distinct']:,} distinct "
        f"({c['records'] - c['distinct']:,} lines repeat a record: the API ignores letter case)",
        f"吳明義 entries from HTML pages: {hc['entries']:,} in namoh_html.jsonl (run html-records to rebuild)",
        "counts below are over distinct records:      API + HTML = total",
        f"吳明義 entries:                {c['distinct']:,} + {hc['entries']:,} = {tot['entries']:,}",
        f"吳明義 definitions:            {c['descriptions']:,} + {hc['descriptions']:,} = {tot['descriptions']:,}",
        f"吳明義 example sentences:      {c['examples']:,} + {hc['examples']:,} = {tot['examples']:,}",
        f"吳明義 synonym links:          {c['synonyms']:,} + {hc['synonyms']:,} = {tot['synonyms']:,}",
    ]
    parsed = {r["source"] for r in h}
    for r in fallbacks:
        if not r["html_fallback"]["redirected_away"]:
            mark = "parsed" if "html/" + r["html_fallback"]["file"] in parsed else "NOT PARSED"
            lines.append(f"  HTML page kept for {r['name']!r} (API status {r['status']}, {mark}): html/{r['html_fallback']['file']}")
    sp = out / "statistics.html"
    row = parse_stats(sp.read_text(encoding="utf-8")) if sp.exists() else None
    lines.append(f"/statistics 吳明義 row:        {row}")
    if row:
        for label, k, rk in (("entries", "entries", "terms"), ("examples", "examples", "examples"),
                             ("synonyms", "synonyms", "synonyms")):
            lines.append(f"  {label + ':':10}saved {tot[k]:,} of {row[rk]:,} ({tot[k] / max(row[rk], 1):.2%})")
    err = out / "errors.tsv"
    lines.append(f"failed requests logged:       {sum(1 for _ in err.open(encoding='utf-8')) if err.exists() else 0}")
    text = "\n".join(lines)
    (out / "report.txt").write_text(text + "\n", encoding="utf-8")
    print(text)
    return row, c


def converge(client, out):
    for rnd in range(1, 51):
        print(f"\n=== round {rnd}")
        cmd_fetch(client, out, None)
        extra = cmd_more_chars(out)
        if not extra:
            print("no unsearched characters left in saved answers")
            return
        cmd_harvest(client, out, extra, None)


def cmd_run(client, out, chars, sweep_chars, trial):
    row = cmd_stats(client, out)
    if trial:
        cmd_harvest(client, out, chars, 20)
        cmd_fetch(client, out, 300)
        cmd_report(out)
        return
    cmd_harvest(client, out, chars, None)
    converge(client, out)
    got = namoh_counts(out)["distinct"]
    if row and got < row["terms"]:
        print(f"\n{got:,} of {row['terms']:,} entries after the cheap rounds: sweeping {len(sweep_chars):,} more characters")
        cmd_harvest(client, out, sweep_chars, None)
        converge(client, out)
    cmd_html_records(out)
    cmd_report(out)


def main():
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["run", "stats", "harvest", "fetch", "more-chars", "html-records", "report"])
    ap.add_argument("--trial", action="store_true", help="with run: 20 searches + 300 fetches, then report")
    ap.add_argument("--base", default=BASE_DEFAULT)
    ap.add_argument("--out", type=Path, default=here / "out")
    ap.add_argument("--chars", type=Path, default=here / "chars_top400.txt",
                    help="first search list (default: 400 most common characters in our Amis dictionaries' Chinese)")
    ap.add_argument("--sweep", type=Path, default=here / "chars_sweep.txt",
                    help="last-resort search list (default: the other 5,370 characters in FormosanBank's Chinese)")
    ap.add_argument("--delay", type=float, default=1.0, help="seconds between requests (default 1.0)")
    ap.add_argument("--max", type=int, default=None, help="cap on searches (harvest) or fetches (fetch)")
    ap.add_argument("--workers", type=int, default=5, help="requests in flight at once (default 5)")
    a = ap.parse_args()
    global WORKERS
    WORKERS = max(1, a.workers)
    a.out.mkdir(parents=True, exist_ok=True)
    client = Client(a.base, a.delay, a.out)

    def load(p):
        return [l.strip() for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []

    try:
        dispatch(a, client, load)
    except TooManyFailures as e:
        sys.exit(str(e))


def dispatch(a, client, load):
    if a.command == "run":
        cmd_run(client, a.out, load(a.chars), load(a.sweep), a.trial)
    elif a.command == "stats":
        cmd_stats(client, a.out)
    elif a.command == "harvest":
        cmd_harvest(client, a.out, load(a.chars), a.max)
    elif a.command == "fetch":
        cmd_fetch(client, a.out, a.max)
    elif a.command == "more-chars":
        cmd_more_chars(a.out)
    elif a.command == "html-records":
        cmd_html_records(a.out)
    elif a.command == "report":
        cmd_report(a.out)


if __name__ == "__main__":
    main()
