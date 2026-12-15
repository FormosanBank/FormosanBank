#!/usr/bin/env python3
"""Write swadesh_id (POL-069) onto this corpus's S elements: the last data step of generate_xml.sh.

Set presidential-apology: the Presidential Office published the 2016 apology in each language as a translation of
one text. In 15 languages the corpus divides it into the same 33 sections (S 0-32), so S n gets
presidential-apology:n. Kanakanavu was divided separately into 29 sections; 25 of them are one section of the
others (KANAKANAVU below, matched by identical Mandarin). Kanakanavu S 9, 22, 26 and 27 each hold two sections
(9+10, 23+24, 28+29, 30+31) and get no id: card r10-kanapa chose "A. The 4 get no swadesh_id; the other 25
Kanakanavu S get theirs".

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


KANAKANAVU = {**{k: k for k in range(0, 9)}, **{k: k + 1 for k in range(10, 22)},
              **{k: k + 2 for k in range(23, 26)}, 28: 32}


def plan():
    for path in sorted(XML.rglob("*.xml")):
        if path.parent.name == "Kanakanavu":
            yield path, {str(k): f"presidential-apology:{v}" for k, v in KANAKANAVU.items()}
        else:
            yield path, {str(n): f"presidential-apology:{n}" for n in range(33)}

if __name__ == "__main__":
    main()
