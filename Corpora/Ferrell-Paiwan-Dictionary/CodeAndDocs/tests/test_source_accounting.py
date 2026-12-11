"""Every source unit is accounted for: emitted, or rejected with a reason.

The source units are the rows of the two transcription tables the build reads:
one row per printed line of the Paiwan-English dictionary (ferrell_dictionary.tsv)
and one item per Paiwan citation in the grammar sketch (ferrell_sketch.jsonl).
Each must either have a record in XML/ or be listed in rejected.tsv with a reason
(an affix, a line printed twice and merged, a sketch word folded into a
dictionary entry, a sketch item that was not included).
"""
from pathlib import Path
import csv
import json
import re

from lxml import etree

HERE = Path(__file__).resolve().parent
CODE = HERE.parent                      # CodeAndDocs/
CORPUS = CODE.parent
SOURCE = CODE / "source"
REJECTED = CODE / "rejected.tsv"        # unit<TAB>reason, written by generate_xml.py
XML_DIR = CORPUS / "XML"

DICT_ROW = re.compile(r"_(p\d+_\d+)")
SKETCH_WORD = re.compile(r"_sketch_(.+)$")
SKETCH_FILE = "Ferrell_1982_Paiwan_Sketch_Sentences_"


def source_units() -> set[str]:
    units = set()
    with open(SOURCE / "ferrell_dictionary.tsv", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE):
            units.add("dict:" + row["id"])
    for line in (SOURCE / "ferrell_sketch.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            units.add("sketch:" + json.loads(line)["id"])
    return units


def emitted_units() -> set[str]:
    units = set()
    for path in XML_DIR.rglob("*.xml"):
        for s in etree.parse(str(path)).iter("S"):
            sid = s.get("id")
            if sid.startswith(SKETCH_FILE):
                units.add("sketch:" + sid[len(SKETCH_FILE):])
            elif SKETCH_WORD.search(sid):
                units.add("sketch:" + SKETCH_WORD.search(sid).group(1))
            else:
                units.add("dict:" + DICT_ROW.search(sid).group(1))
    return units


def rejected_units() -> dict[str, str]:
    with REJECTED.open(encoding="utf-8", newline="") as handle:
        return {row["unit"]: row["reason"] for row in csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE)}


def test_every_source_unit_is_emitted_or_rejected():
    units = source_units()
    emitted, rejected = emitted_units(), rejected_units()
    missing = sorted(units - emitted - set(rejected))
    assert not missing, f"{len(missing)} source units neither emitted nor rejected: {missing[:10]}"
    both = sorted(emitted & set(rejected))
    assert not both, f"emitted AND rejected: {both[:10]}"
    unknown = sorted((emitted | set(rejected)) - units)
    assert not unknown, f"not in the source at all: {unknown[:10]}"


def test_every_rejection_has_a_reason():
    empty = sorted(u for u, reason in rejected_units().items() if not reason.strip())
    assert not empty, f"rejected without a reason: {empty[:10]}"


def test_the_tables_have_the_extent_the_readme_states():
    """11,781 printed dictionary lines (pp. 53-364 and the addenda, p. 503) and 1,536 sketch items."""
    units = source_units()
    assert sum(1 for u in units if u.startswith("dict:")) == 11781
    assert sum(1 for u in units if u.startswith("sketch:")) == 1536
