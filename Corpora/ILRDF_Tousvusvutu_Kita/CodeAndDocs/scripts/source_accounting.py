"""Which source blocks reach the XML, and which are left out.

The source is Source/blocks.jsonl: every text block of the 7 magazine issues'
e-book pages and 5 ILRDF news pages (20,223 blocks; Source/manifest.json).
A block counts as in the XML when either
  1. the build cites its block id (Metadata/xml_index.csv, source_block_ids), or
  2. every piece of its text is found in an XML file of the same issue.
     A "piece" is a run of Chinese characters or a run of anything else, split
     further at "/", "／", "___" (exercise blanks) and wide gaps, after removing
     "Ans:" and item numbers "1.". Matching ignores case, spaces, punctuation
     and digits (footnote numbers are glued to words in the e-book text) and
     reads ʉ as u (the e-book text of toʉsvʉsvʉtʉ 4 lost the ʉ the print has).
     It looks in FORM and TRANSL text and notes, and in each file's sentences
     run together (a block can end in the middle of one sentence and start
     the next).
A block with no letters or Chinese characters (page numbers, "1", "%") has
no text to carry.
Every other block must be listed in Metadata/left_out_source_blocks.csv with
the reason it is left out. tests/test_source_accounting.py checks both ways.
"""
from __future__ import annotations

import collections
import csv
import glob
import json
import re
import unicodedata
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
CJK_RUN = r"[㐀-鿿豈-﫿]+|[^㐀-鿿豈-﫿]+"


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower().replace("ʉ", "u")
    text = re.sub(r"\d", "", text)
    return "".join(ch for ch in text if ch.isalnum())


def pieces(text: str) -> list[str]:
    text = re.sub(r"\bAns\s*[:：]\s*|\b\d+\.\s*", "  ", text)
    out = []
    for part in re.split(r"/|／|_{2,}|\s{2,}", text):
        out += [norm(run) for run in re.findall(CJK_RUN, part)]
    return [p for p in out if p]


def source_blocks(root: Path = ROOT) -> list[dict]:
    with (root / "CodeAndDocs/Source/blocks.jsonl").open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle]


def cited_ids_and_issues(root: Path = ROOT) -> tuple[set[str], dict[str, set[str]]]:
    cited, issues = set(), collections.defaultdict(set)
    with (root / "CodeAndDocs/Metadata/xml_index.csv").open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            cited.update(x for x in re.split(r"[;|,\s]+", row["source_block_ids"]) if x)
            issues[row["xml_file"]].add(row["issue_id"])
    return cited, issues


def issue_text(root: Path = ROOT) -> dict[str, str]:
    _, issues = cited_ids_and_issues(root)
    per = collections.defaultdict(list)
    for path in sorted(glob.glob(str(root / "XML/**/*.xml"), recursive=True)):
        rel = str(Path(path).relative_to(root))
        tree = ET.parse(path).getroot()
        texts = []
        for el in tree.iter():
            if el.tag in ("FORM", "TRANSL") and el.text:
                texts.append(norm(el.text))
            if el.get("notes"):
                texts.append(norm(el.get("notes")))
        sentences = list(tree.iter("S"))
        texts.append("".join(norm(f.text or "") for s in sentences for f in s.findall("FORM") if f.get("kindOf") == "original"))
        for lang in ("zho", "eng"):
            texts.append("".join(norm(t.text or "") for s in sentences for t in s.findall("TRANSL") if t.get(XML_LANG) == lang))
        for issue in issues.get(rel, ()):
            per[issue].append("\x00".join(texts))
    return {issue: "\x00".join(chunks) for issue, chunks in per.items()}


def classify(root: Path = ROOT) -> dict[str, str]:
    """block_id -> 'cited' | 'text' | 'no-text' | 'missing'."""
    cited, _ = cited_ids_and_issues(root)
    text = issue_text(root)
    out = {}
    for block in source_blocks(root):
        if block["block_id"] in cited:
            out[block["block_id"]] = "cited"
            continue
        parts = pieces(block["clean_text"])
        if not parts:
            out[block["block_id"]] = "no-text"
        elif all(p in text.get(block["issue_id"], "") for p in parts):
            out[block["block_id"]] = "text"
        else:
            out[block["block_id"]] = "missing"
    return out


if __name__ == "__main__":
    counts = collections.Counter(classify().values())
    for key in ("cited", "text", "no-text", "missing"):
        print(f"{key}\t{counts[key]}")
