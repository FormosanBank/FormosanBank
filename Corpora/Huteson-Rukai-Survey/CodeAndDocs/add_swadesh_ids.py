#!/usr/bin/env python3
"""Write swadesh_id (POL-069) onto this corpus's S elements: the last data step of generate_xml.sh.

Set huteson-rukai: Huteson's Appendix B imitation tests for Maga and Tona give five sentences the same English
translation; those five are one item each, numbered 1-5 in Maga order (PAIRS below). The other sentences differ
between the two tests and get no id.

The maintainer's words (ePark decision page "ePark re-port: build questions", round 10, 2026-12-15): card
r10-sets chose "Approve these names and keys"; card r10-apply chose "B. A script in each corpus's CodeAndDocs",
note "To take into account each corpus's unique characteristics. But this should be one PR."; POL-069: "The
swadesh_id is a claim that the creator of some resource explicitly marked two or more items as being
cross-language/dialect equivalents."

The attribute is written into each S start tag as text, so nothing else in the file changes; running the step
again changes nothing. The build stops if a sentence this step expects is missing.
"""
import re
import sys
from pathlib import Path

XML = Path(__file__).resolve().parents[1] / "XML"
_S = re.compile(r'<S(?=[\s>])([^>]*?)\sid="([^"]*)"([^>]*)>')


def write_ids(path: Path, ids: dict[str, str]) -> int:
    """Give each S whose id is a key of `ids` that swadesh_id; return how many S carry one."""
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    seen = set()

    def tag(m: re.Match) -> str:
        before, sid, after = m.group(1), m.group(2), m.group(3)
        before = re.sub(r'\sswadesh_id="[^"]*"', "", before)
        after = re.sub(r'\sswadesh_id="[^"]*"', "", after)
        if sid not in ids:
            return f'<S{before} id="{sid}"{after}>'
        seen.add(sid)
        return f'<S{before} id="{sid}" swadesh_id="{ids[sid]}"{after}>'

    new = _S.sub(tag, text)
    missing = sorted(set(ids) - seen)
    if missing:
        sys.exit(f"{path}: no S with id {', '.join(missing)}")
    if new != text:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(new)
    return len(seen)


def main() -> None:
    total = files = 0
    for path, ids in plan():
        total += write_ids(path, ids)
        files += 1
    print(f"add_swadesh_ids: {total} S in {files} files carry a swadesh_id")


PAIRS = [("S_maga_002", "S_tona_001"), ("S_maga_004", "S_tona_003"), ("S_maga_008", "S_tona_007"),
         ("S_maga_011", "S_tona_010"), ("S_maga_012", "S_tona_012")]


def plan():
    rukai = XML / "Rukai"
    for k, name in ((0, "huteson_2003_rukai_maga_imitation_test.xml"), (1, "huteson_2003_rukai_tona_imitation_test.xml")):
        yield rukai / name, {pair[k]: f"huteson-rukai:{n}" for n, pair in enumerate(PAIRS, 1)}

if __name__ == "__main__":
    main()
