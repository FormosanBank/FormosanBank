"""The built XML carries the round-21 rulings (2026-12-16 decision page, round 21): links inside one dialect file
count for swadesh_id whenever the two S's subdialect lists differ (sw-subdialect "C. Also those, and links with a
general word"), and the cidem root stays its own S (dup-roots "A. As I marked; unmarked rows: as proposed (★)";
the proposal for cidem was "undo").

These read the committed XML/, so they check what is published, not the build's code.
"""
import csv
import glob
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

CORPUS = Path(__file__).resolve().parent.parent.parent
HERE = CORPUS / "CodeAndDocs"


@pytest.fixture(scope="module")
def S():
    """S id -> S element, headwords files only"""
    out = {}
    for f in glob.glob(str(CORPUS / "XML" / "Amis" / "*_headwords.xml")):
        for s in ET.parse(f).getroot().iter("S"):
            out[s.get("id")] = s
    return out


def forms(s):
    return [f.text for f in s.findall("FORM[@kindOf='original']")]


def ids(s):
    return set(filter(None, (s.get("swadesh_id") or "").split(",")))


def test_partial_overlap_links_count(S):
    # deko (秀姑巒) 同 ekong (太巴塱, 秀姑巒): one file, subdialects overlap in part
    assert forms(S["Xiuguluan-03095"])[0] == "deko" and forms(S["Xiuguluan-03360"])[0] == "ekong"
    assert ids(S["Xiuguluan-03095"]) & ids(S["Xiuguluan-03360"])


def test_registry_rows():
    with open(HERE / "swadesh_rows.tsv", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    assert len(rows) == 1717


def test_cidem_root_kept_apart(S):
    cidem, cedem = S["Xiuguluan-02161"], S["Xiuguluan-01895"]
    assert forms(cidem) == ["cidem"] and cidem.get("root_id") == "Xiuguluan-02161"
    assert forms(cedem) == ["cedem"]
    assert "尖端，尖銳。" not in [t.text for t in cedem.findall("TRANSL")]
    # the joined macidem pair names both roots (plan A)
    mac = S["Xiuguluan-10551"]
    assert forms(mac)[0] == "macidem"
    assert mac.get("original_root") == "cidem,cedem"
    assert mac.get("root_id") == "Xiuguluan-02161,Xiuguluan-01895"
