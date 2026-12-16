#!/usr/bin/env python3
"""Turn the saved 吳明義 web pages into the build's source: CodeAndDocs/source/namoh_entries.jsonl.

Why pages and not the API: the terms API drops every dialect label, and where the page shows several
entries that differ only in their label it returns one record for all of them. The page shows each
entry with its label(s), its root (詞幹), its senses, examples and synonyms (each synonym with its
own label). So the pages are the source; the API records are used only for what a page does not
say, and as a cross-check:
  - name: a page ignores letter case (/terms/Tingalaw shows 'tingalaw' and 'Tingalaw') and does not
    say which entry has which spelling. When the API has one spelling for the page, every entry gets
    it. Otherwise the entry gets the spelling of the API record with the same definitions, or of an
    API record with the same definitions on the same page when the API dropped this entry.
  - is_stem: the page heading carries （詞幹） for the page as a whole; per entry it comes from the
    matched API record (or its same-definition twin).
  - the one page the download could not fetch (status 0) is taken from its API record(s), marked
    basis "api"; those carry no labels.

Input:  --download DIR  (the raw download: pages.jsonl, pages/, namoh.jsonl; kept in Private/, never
        committed, refreshed by fetch_namoh.py + fetch_pages.py)
Output: --out FILE      one JSON object per entry, sorted by page key and position on the page:
  page_key, position      the page (lowercased headword) and the entry's place on it, from 0
  basis                   "page" or "api"
  name, name_basis        the headword spelling and how it was decided
  is_stem, root           API is_stem; the page's （詞幹: X） (null when absent)
  labels                  the entry's own labels, as the page writes them
  senses[]                definition, examples[{amis, zh}], synonyms[{type, text, labels}], unparsed
  api_record              index of the matched record in the API's distinct records, or null
and prints a report of what it matched and what it could not.
"""
import argparse
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_namoh as F  # noqa: E402


def norm(s):
    return " ".join(F.unmark(s or "").split())


def sense(d):
    out = {"definition": d.get("content"),
           "examples": [{"amis": x["content_amis"], "zh": x["content_zh"]} for x in d.get("examples", [])],
           "synonyms": [{"type": s["term_type"], "text": s["content"], "labels": s.get("dialects", [])}
                        for s in d.get("synonyms", [])]}
    if d.get("unparsed"):
        out["unparsed"] = d["unparsed"]
    return out


def api_sense(d):
    return {"definition": d.get("content"),
            "examples": [{"amis": norm(x.get("content_amis")), "zh": x.get("content_zh")} for x in d.get("examples") or []],
            "synonyms": [{"type": s.get("term_type"), "text": norm(s.get("content")), "labels": []}
                         for s in d.get("synonyms") or []]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--download", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    dl = a.download

    api = []
    seen = set()
    for r in F.read_jsonl(dl / "namoh.jsonl"):
        k = F.record_key(r)
        if k not in seen:
            seen.add(k)
            api.append(r)
    by_key = collections.defaultdict(list)
    for i, r in enumerate(api):
        by_key[r["name"].lower()].append(i)

    def defs(descs, field):
        return [norm(d.get(field)) for d in descs or []]

    def sig_page(e, level):
        sig = [defs(e["descriptions"], "content")]
        if level >= 2:
            sig.append(e.get("stem") or None)
        if level >= 3:
            sig.append([[norm(x["content_amis"]) for x in d.get("examples", [])] for d in e["descriptions"]])
            sig.append([[norm(y["content"]) for y in d.get("synonyms", [])] for d in e["descriptions"]])
        return sig

    def sig_api(r, level):
        ds = r.get("descriptions") or []
        sig = [defs(ds, "content")]
        if level >= 2:
            sig.append(r.get("stem") or None)
        if level >= 3:
            sig.append([[norm(x.get("content_amis")) for x in d.get("examples") or []] for d in ds])
            sig.append([[norm(y.get("content")) for y in d.get("synonyms") or []] for d in ds])
        return sig

    C = collections.Counter()
    problems = []
    rows = []
    used_api = set()
    pages_done = set()
    for pg in F.read_jsonl(dl / "pages.jsonl"):
        key = pg["key"]
        pages_done.add(key)
        cands = by_key.get(key, [])
        spellings = sorted({api[i]["name"] for i in cands})
        if not pg.get("file"):
            for pos, i in enumerate(cands):
                r = api[i]
                used_api.add(i)
                rows.append({"page_key": key, "position": pos, "basis": "api", "name": r["name"],
                             "name_basis": "API record (page not fetched)", "is_stem": r.get("is_stem"),
                             "root": r.get("stem"), "labels": [],
                             "senses": [api_sense(d) for d in r.get("descriptions") or []], "api_record": i})
                C["entries from the API (page not fetched)"] += 1
            problems.append((key, "page not fetched", f"status {pg.get('status')}; {len(cands)} API record(s) used"))
            continue
        entries = F.parse_entry_html((dl / pg["file"]).read_text(encoding="utf-8"))
        # Match each page entry to an unused API record of this page. Entries on one page can have
        # identical definitions (caayay: two entries, roots caay and caayay), so match first on
        # definitions + root + examples + synonyms, then definitions + root, then definitions alone.
        unused = list(cands)
        match = [None] * len(entries)
        for level in (3, 2, 1):
            for pos, e in enumerate(entries):
                if match[pos] is not None:
                    continue
                want = sig_page(e, level)
                i = next((i for i in unused if sig_api(api[i], level) == want), None)
                if i is not None:
                    unused.remove(i)
                    match[pos] = i
        for pos, e in enumerate(entries):
            i = match[pos]
            twin = i
            if i is None:   # the API dropped this entry: a same-definition record on this page
                ed = defs(e["descriptions"], "content")
                twin = next((j for j in cands if defs(api[j].get("descriptions"), "content") == ed), None)
            if len(spellings) == 1:
                name, nb = spellings[0], "the only spelling the API has for this page"
            elif twin is not None:
                name = api[twin]["name"]
                nb = ("API record with the same definitions" if i is not None
                      else "API record with the same definitions on this page (API dropped this entry)")
            else:
                name, nb = None, "unresolved"
            if i is not None:
                used_api.add(i)
                C["entries matched to an API record"] += 1
            elif twin is not None:
                C["entries the API dropped (twin found)"] += 1
            else:
                C["entries with no same-definition API record"] += 1
                problems.append((key, f"entry {pos}", "no API record with the same definitions"))
            is_stem = api[twin]["is_stem"] if twin is not None else (e["is_stem"] if len(entries) == 1 else None)
            api_root = api[twin].get("stem") if twin is not None else None
            if twin is not None and (api_root or None) != (e.get("stem") or None):
                problems.append((key, f"entry {pos}", f"root differs: page {e.get('stem')!r}, API {api_root!r}"))
                C["root differs from API"] += 1
            rows.append({"page_key": key, "position": pos, "basis": "page", "page_file": pg["file"], "name": name, "name_basis": nb,
                         "is_stem": is_stem, "root": e.get("stem"), "labels": e["dialects"],
                         "senses": [sense(d) for d in e["descriptions"]], "api_record": i})
        for i in unused:
            problems.append((key, "API record", "not matched to any entry on its page: "
                             + " | ".join(defs(api[i].get("descriptions"), "content"))[:150]))
            C["API records not on their page"] += 1

    # Headwords the API refused (punctuation in the name, e.g. "'olac Sapipengec to takak."):
    # fetch_namoh.py saved their pages under html/. No API record exists, so the name is the
    # headword that was asked for and is_stem comes from the page heading.
    for t in F.read_jsonl(dl / "terms.jsonl"):
        fb = t.get("html_fallback")
        if not fb:
            continue
        key = t["name"].lower()
        if fb["redirected_away"]:
            problems.append((key, "API refused; page redirected away", fb["final_url"]))
            C["API-refused headwords whose page redirected away (no entry)"] += 1
            continue
        if key in pages_done:
            problems.append((key, "API refused but page also in pages/", "skipped the html/ copy"))
            continue
        pages_done.add(key)
        entries = F.parse_entry_html((dl / "html" / fb["file"]).read_text(encoding="utf-8"))
        for pos, e in enumerate(entries):
            rows.append({"page_key": key, "position": pos, "basis": "page", "page_file": "html/" + fb["file"],
                         "name": t["name"], "name_basis": "headword asked for (API refused it)",
                         "is_stem": e["is_stem"] if len(entries) == 1 else None, "root": e.get("stem"),
                         "labels": e["dialects"], "senses": [sense(d) for d in e["descriptions"]],
                         "api_record": None})
            C["entries from API-refused headwords' pages"] += 1

    rows.sort(key=lambda r: (r["page_key"], r["position"]))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    rep = a.out.with_name("extract_report.tsv")
    with rep.open("w", encoding="utf-8") as f:
        f.write("page_key\twhat\tdetail\n")
        for p in problems:
            f.write("\t".join(str(x).replace("\t", " ") for x in p) + "\n")
    n_s = sum(len(r["senses"]) for r in rows)
    n_x = sum(len(s["examples"]) for r in rows for s in r["senses"])
    n_y = sum(len(s["synonyms"]) for r in rows for s in r["senses"])
    print(f"extract_pages: {len(rows):,} entries ({len(api):,} distinct API records), "
          f"{n_s:,} senses, {n_x:,} examples, {n_y:,} synonym links -> {a.out}")
    for k, v in sorted(C.items()):
        print(f"  {k}: {v:,}")
    print(f"  problems listed in {rep}: {len(problems):,}")


if __name__ == "__main__":
    main()
