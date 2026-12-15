"""Write CodeAndDocs/Source/ from a fresh scrape (the last step of refresh_source.sh).

Reads the scrape's outputs:
  data/processed/page_text_blocks.jsonl     (extract_page_text.py)
  data/raw/html/ilrdf/<family>/<issue>/toc.json   (crawl_ebooks.py)
and writes:
  Source/blocks.jsonl   every block on a page the issue has (Metadata/pages.csv:
                        the e-book viewer serves pages past the end of some
                        issues: toʉsvʉsvʉtʉ 3 pp. 113-131, Kita 1 pp. 49-52,
                        Kita 2 pp. 53-54. In the scrape kept in git history
                        (896d87a^) 1,128 of their 1,173 blocks repeat an
                        earlier block word for word; they are dropped)
  Source/toc.json       each issue's table of contents, keyed by issue id
  Source/manifest.json  block counts and the SHA-256 of each input
Source/audio_controls.json is a reviewed record, not a scrape output: it is
kept as it is and only its hash is carried over.
With --check it writes nothing and reports whether Source/ would change.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "CodeAndDocs/Source"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--blocks", type=Path, default=ROOT / "data/processed/page_text_blocks.jsonl")
    ap.add_argument("--raw-html", type=Path, default=ROOT / "data/raw/html/ilrdf")
    ap.add_argument("--check", action="store_true", help="compare with Source/ and write nothing")
    args = ap.parse_args()

    pages = collections.defaultdict(set)
    with (ROOT / "CodeAndDocs/Metadata/pages.csv").open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            pages[row["issue_id"]].add(int(row["page_number"]))
    kept, dropped = [], collections.Counter()
    with args.blocks.open(encoding="utf-8") as handle:
        for line in handle:
            block = json.loads(line)
            if int(block["page_number"]) in pages.get(block["issue_id"], ()):
                kept.append(line if line.endswith("\n") else line + "\n")
            else:
                dropped[block["issue_id"]] += 1
    blocks_text = "".join(kept)

    toc = {}
    for path in sorted(args.raw_html.glob("*/*/toc.json")):
        toc[path.parent.name] = json.loads(path.read_text(encoding="utf-8"))
    old_toc = json.loads((SOURCE / "toc.json").read_text(encoding="utf-8"))
    toc = {k: toc[k] for k in old_toc if k in toc} | {k: v for k, v in toc.items() if k not in old_toc}
    toc_text = json.dumps(toc, ensure_ascii=False, indent=2) + "\n"

    counts = collections.Counter(json.loads(line)["issue_id"] for line in kept)
    old = json.loads((SOURCE / "manifest.json").read_text(encoding="utf-8"))
    manifest = dict(old)
    manifest["source_blocks"] = len(kept)
    manifest["issue_block_counts"] = {k: counts[k] for k in old["issue_block_counts"] if k in counts} | {
        k: v for k, v in counts.items() if k not in old["issue_block_counts"]}
    manifest["inputs"] = {
        "blocks.jsonl": hashlib.sha256(blocks_text.encode("utf-8")).hexdigest(),
        "toc.json": hashlib.sha256(toc_text.encode("utf-8")).hexdigest(),
        "audio_controls.json": hashlib.sha256((SOURCE / "audio_controls.json").read_bytes()).hexdigest(),
    }
    manifest_text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"

    print(f"snapshot_source: {len(kept)} blocks kept, dropped past the last page: {dict(dropped) or 'none'}")
    outputs = {"blocks.jsonl": blocks_text, "toc.json": toc_text, "manifest.json": manifest_text}
    for name, text in outputs.items():
        same = (SOURCE / name).read_text(encoding="utf-8") == text
        print(f"  Source/{name}: {'unchanged' if same else 'CHANGED'}")
        if not args.check and not same:
            (SOURCE / name).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
