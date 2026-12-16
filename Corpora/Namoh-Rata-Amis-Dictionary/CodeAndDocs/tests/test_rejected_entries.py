"""rejected_entries.tsv rows that name one source entry (round 5: affix-only entries, grammar formulas).

Each such row must still match its source entry (spelling and first definition), and the published
headword files must hold no S with that entry's id.
"""
import csv
import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parent
SOURCE = HERE / "source" / "namoh_entries.jsonl"


def rows():
    with open(HERE / "tables" / "rejected_entries.tsv", encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f, delimiter="\t") if r.get("entry")]


@pytest.mark.skipif(not SOURCE.exists(), reason="source not present")
def test_rows_match_the_source():
    L = [json.loads(l) for l in open(SOURCE, encoding="utf-8")]
    rs = rows()
    # 21 until round 18; round 19: affix-roots A brings back nipa, nisa, sali (and four rows without an
    # entry number), hw-odd A drops five formula headwords, formula-left r012 drops ni ... an, fafahiyan A
    # drops entry 3581: 21 - 3 + 7 = 25; round 20, affix-roots2 "A. Drop the 6 (your round-15 rule)": nipa, nisa
    # (and four rows without an entry number): 27
    assert len(rs) == 27
    names = {r["name"] for r in rs}
    assert "sali" not in names
    assert {"nipa", "nisa"} <= names
    assert {"aka ah pi+", "aka ka+", "aka pipa +", "pi ... an", "ta- ... -an", "ni ... an", "fafahiyan"} <= names
    for r in rs:
        e = L[int(r["entry"]) - 1]
        assert e["name"] == r["name"]
        assert (e["senses"][0]["definition"] or "") == r["definition"]


def test_dropped_entries_have_no_headword_S():
    files = sorted((ROOT / "XML").rglob("*_headwords.xml"))
    if not files:
        pytest.skip("XML not built")
    text = "".join(p.read_text(encoding="utf-8") for p in files)
    for r in rows():
        n = int(r["entry"])
        for d in ("Xiuguluan", "Southern", "Coastal", "Malan", "Hengchun", "unknown"):
            assert f'id="{d}-{n:05d}"' not in text, (r["name"], d)
