"""The page extract (CodeAndDocs/source/namoh_entries.jsonl) holds every 吳明義 entry on the saved
web pages, once, with the labels the page shows.

The counts here come from the raw page text by plain string matching, not from the parser that
extract_pages.py uses, so a parser that silently drops an entry or a label fails here.
Tests that need the raw download (Private/download, never committed) skip without it.
"""
import collections
import html
import json
import re
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parent.parent
CORPUS = CODE.parent
DOWNLOAD = CORPUS / "Private" / "download"
EXTRACT = CODE / "source" / "namoh_entries.jsonl"

needs_download = pytest.mark.skipif(not (DOWNLOAD / "pages.jsonl").exists(), reason="raw download not on disk")


def read_jsonl(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


@pytest.fixture(scope="module")
def extract():
    return read_jsonl(EXTRACT)


@pytest.fixture(scope="module")
def raw_pages():
    """key -> list of entry blocks (raw HTML between one class="term-into" and the next)."""
    files = {r["key"]: r["file"] for r in read_jsonl(DOWNLOAD / "pages.jsonl") if r.get("file")}
    # headwords the API refused: their pages were saved under html/ by fetch_namoh.py
    for t in read_jsonl(DOWNLOAD / "terms.jsonl"):
        fb = t.get("html_fallback")
        if fb and not fb["redirected_away"]:
            files.setdefault(t["name"].lower(), "html/" + fb["file"])
    out = {}
    for key, f in files.items():
        page = (DOWNLOAD / f).read_text(encoding="utf-8")
        out[key] = re.split(r'<div class="term-into">', page)[1:]
    return out


def raw_labels(block):
    m = re.search(r'<div class="namoh-term_source">(.*?)</div>', block, re.S)
    if not m:
        return []
    return [" ".join(html.unescape(re.sub(r"<[^>]+>", "", s)).split())
            for s in re.findall(r"<span[^>]*>(.*?)</span>", m.group(1), re.S)
            if re.sub(r"<[^>]+>", "", s).strip()]


@needs_download
def test_every_entry_on_every_page_is_extracted_once(extract, raw_pages):
    want = {(k, i) for k, blocks in raw_pages.items() for i in range(len(blocks))}
    got = collections.Counter((e["page_key"], e["position"]) for e in extract if e["basis"] == "page")
    dup = [k for k, n in got.items() if n > 1]
    assert not dup, f"extracted twice: {dup[:10]}"
    assert set(got) == want, (f"missing {sorted(want - set(got))[:10]}; "
                              f"not on a page {sorted(set(got) - want)[:10]}")


@needs_download
def test_entry_labels_match_the_raw_page(extract, raw_pages):
    bad = []
    for e in extract:
        if e["basis"] != "page":
            continue
        want = raw_labels(raw_pages[e["page_key"]][e["position"]])
        if e["labels"] != want:
            bad.append((e["page_key"], e["position"], e["labels"], want))
    assert not bad, f"{len(bad)} entries whose labels differ from the page: {bad[:5]}"


@needs_download
def test_synonym_and_sense_counts_match_the_raw_page(extract, raw_pages):
    bad = []
    for e in extract:
        if e["basis"] != "page":
            continue
        block = raw_pages[e["page_key"]][e["position"]]
        ol = block.split("<ol", 1)[1] if "<ol" in block else ""
        raw_syn_labels = len(re.findall(r'class="bg-slate-400', block))
        got_syn_labels = sum(len(s.get("labels", [])) for d in e["senses"] for s in d.get("synonyms", []))
        raw_syn_marks = len(re.findall(r'class="bg-stone-500', block))
        got_syn_marks = sum(1 for d in e["senses"] if d.get("synonyms"))
        if raw_syn_labels != got_syn_labels or raw_syn_marks != got_syn_marks:
            bad.append((e["page_key"], e["position"], raw_syn_labels, got_syn_labels, raw_syn_marks, got_syn_marks))
    assert not bad, f"{len(bad)} entries: {bad[:5]}"


def test_every_entry_has_a_name_matching_its_page(extract):
    bad = [(e["page_key"], e["position"], e.get("name")) for e in extract
           if not e.get("name") or e["name"].lower() != e["page_key"].lower()]
    assert not bad, f"{len(bad)}: {bad[:10]}"


def test_nothing_unparsed_is_dropped(extract):
    """A sense part the parser did not recognise is kept under "unparsed"; list them so none is lost
    silently. The count is printed and must stay as recorded here until someone looks."""
    n = sum(len(d.get("unparsed", [])) for e in extract for d in e["senses"])
    print(f"unparsed sense parts: {n}")
    assert n == 0
