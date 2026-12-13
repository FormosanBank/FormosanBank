"""Every source unit is accounted for: emitted, or rejected with a reason.

A unit is one row of the source export: (book, language, sentence number),
plus, for The Little Prince, the per-language title (title_ab), which the build
emits as S id="0". The source's own extent is 15 languages x 64 sentences for The Little Prince
and 15 x 147 for The Talking Leaf, the same sentences in every language; the
tests derive the units from the JSON and check XML/ against them, and check
that the committed CSVs are row-for-row the same data as the JSON.
"""
from pathlib import Path
import csv
import json
import re

import pytest
from lxml import etree

HERE = Path(__file__).resolve().parent
CODE = HERE.parent                      # CodeAndDocs/
CORPUS = CODE.parent
SOURCE = CODE / "source"
REJECTED = CODE / "rejected.tsv"
XML_DIR = CORPUS / "XML"

FILES = {"LittlePrince": "little_prince_formosan_ILRDC2015",
         "TalkingLeaf": "talking_leaves_formosan_ILRDC"}
EXTENT = {"LittlePrince": (15, 64), "TalkingLeaf": (15, 147)}


def load(book):
    return json.loads((SOURCE / f"{FILES[book]}.json").read_text(encoding="utf-8"))


def source_units() -> set[str]:
    units = set()
    for book in FILES:
        for entry in load(book):
            if book == "LittlePrince":
                units.add(f"{book}/{entry['language']}/0")
            for i, _ in enumerate(entry["rows"], 1):
                units.add(f"{book}/{entry['language']}/{i}")
    return units


def renumbered() -> dict[str, str]:
    """Published unit -> source unit, for sentences a decision gave a new id."""
    out = {}
    with (CODE / "decisions" / "source_decisions.tsv").open(encoding="utf-8", newline="") as h:
        for d in csv.DictReader(h, delimiter="\t"):
            if d["action"] == "renumber":
                out[f"{d['book']}/{d['language']}/{d['value']}"] = f"{d['book']}/{d['language']}/{d['s']}"
    return out


def emitted_units() -> set[str]:
    back = renumbered()
    ids = set()
    for path in XML_DIR.rglob("*.xml"):
        root = etree.parse(str(path)).getroot()
        _, book, lang = root.get("id").split("_", 2)
        for s in root.iter("S"):
            unit = f"{book}/{lang}/{s.get('id')}"
            ids.add(back.get(unit, unit))
    return ids


def rejected_units() -> dict[str, str]:
    if not REJECTED.exists():
        return {}
    with REJECTED.open(encoding="utf-8", newline="") as handle:
        return {row["unit"]: row["reason"] for row in csv.DictReader(handle, delimiter="\t")}


needs_source = pytest.mark.skipif(not SOURCE.exists(), reason="source not on disk")


@needs_source
def test_every_source_unit_is_emitted_or_rejected():
    units = source_units()
    emitted, rejected = emitted_units(), rejected_units()
    print(f"source {len(units)}, emitted {len(emitted)}, rejected {len(rejected)}")
    missing = sorted(units - emitted - set(rejected))
    assert not missing, f"{len(missing)} source units neither emitted nor rejected: {missing[:10]}"
    both = sorted(emitted & set(rejected))
    assert not both, f"emitted AND rejected: {both[:10]}"
    unknown = sorted((emitted | set(rejected)) - units)
    assert not unknown, f"not in the source at all: {unknown[:10]}"


def test_every_rejection_has_a_reason():
    empty = sorted(u for u, reason in rejected_units().items() if not reason.strip())
    assert not empty, f"rejected without a reason: {empty[:10]}"


@needs_source
@pytest.mark.parametrize("book", list(FILES))
def test_source_declares_the_same_extent(book):
    data = load(book)
    n_lang, n_rows = EXTENT[book]
    assert len(data) == n_lang
    assert all(len(e["rows"]) == n_rows for e in data)


@needs_source
@pytest.mark.parametrize("book", list(FILES))
def test_csv_is_the_json_flattened(book):
    """The CSV is committed beside the JSON; it must carry exactly the same rows."""
    data = load(book)
    with (SOURCE / f"{FILES[book]}.csv").open(encoding="utf-8", newline="") as h:
        rows = list(csv.DictReader(h))
    assert len(rows) == sum(len(e["rows"]) for e in data)
    it = iter(rows)
    for e in data:
        for i, r in enumerate(e["rows"], 1):
            c = next(it)
            assert c["language"] == e["language"] and int(c["sentence_no"]) == i
            ab = r["ab"] if book == "LittlePrince" else r["formosan"]
            zh = r["zh"] if book == "LittlePrince" else r["mandarin"]
            assert (c["formosan"], c["mandarin"]) == (ab, zh)


@needs_source
def test_original_tier_keeps_every_letter_of_the_source():
    """The published original FORM spells every word exactly as the source does.

    Runs after clean_xml, which legitimately rewrites punctuation (curly ->
    straight quotes, dashes, `!!` -> `!`, full-width -> ASCII). So compare only
    what carries spelling: letters, digits, and the letter-like marks ' ^ :
    (glottal stop, Amis epiglottal, Saisiyat/Tsou length), after NFKC and
    folding typographic apostrophes to '. Any dropped, added or changed letter
    fails. Excluded rows (rejected.tsv) are not in XML/ and are not compared.
    `replace` rows of decisions/source_decisions.tsv (maintainer rulings) are
    applied to the source first, so only a recorded decision may change a letter.
    """
    import unicodedata

    def letters(t):
        t = unicodedata.normalize("NFKC", t).translate(str.maketrans({"’": "'", "‘": "'"}))
        return "".join(c for c in t if unicodedata.category(c)[0] in "LNM" or c in "'^:")

    replaces = {}
    with (CODE / "decisions" / "source_decisions.tsv").open(encoding="utf-8", newline="") as h:
        for d in csv.DictReader(h, delimiter="\t"):
            if d["action"] == "replace":
                replaces.setdefault(f"{d['book']}/{d['language']}/{d['s']}", []).append((d["expected"], d["value"]))
    src = {}
    for book in FILES:
        for e in load(book):
            if book == "LittlePrince":
                src[f"{book}/{e['language']}/0"] = letters(e["title_ab"])
            for i, r in enumerate(e["rows"], 1):
                ab = r["ab"] if book == "LittlePrince" else r["formosan"]
                key = f"{book}/{e['language']}/{i}"
                for old, new in replaces.get(key, []):
                    ab = ab.replace(old, new)
                src[key] = letters(ab)
    bad = []
    back = renumbered()
    for path in XML_DIR.rglob("*.xml"):
        root = etree.parse(str(path)).getroot()
        _, book, lang = root.get("id").split("_", 2)
        for s in root.iter("S"):
            key = f"{book}/{lang}/{s.get('id')}"
            key = back.get(key, key)
            form = s.find("FORM[@kindOf='original']")
            # A string moved into FORM/@notes by a decision still counts: the
            # FORM text plus the note (without its label) must hold every letter.
            moved = (form.get("notes") or "").removeprefix("Translator's note: ")
            got = letters(form.text + moved)
            if got != src[key]:
                bad.append(f"{key}: source {src[key]!r} / XML {got!r}")
    assert not bad, f"{len(bad)} original FORMs differ from the source:\n" + "\n".join(bad[:10])


def test_tsou_note_is_on_both_tiers():
    root = etree.parse(str(XML_DIR / "Tsou" / "LittlePrince_Tsou.xml")).getroot()
    s = root.find("S[@id='31']")
    notes = [f.get("notes") for f in s.findall("FORM")]
    assert len(notes) == 2 and notes[0] and notes[0] == notes[1], notes
    assert all("下面數字" not in f.text for f in s.findall("FORM"))


def test_little_prince_titles_are_sentence_0():
    for e in load("LittlePrince"):
        root = etree.parse(str(XML_DIR / e["language"] / f"LittlePrince_{e['language']}.xml")).getroot()
        s0 = root.find("S[@id='0']")
        assert s0 is not None, e["language"]
        assert s0.find("TRANSL").text == "小王子"


def test_saisiyat_number_units_kept_in_standard():
    root = etree.parse(str(XML_DIR / "Saisiyat" / "TalkingLeaf_Saisiyat.xml")).getroot()
    std = root.find("S[@id='3']/FORM[@kindOf='standard']").text
    assert "3(億)7 siyen ban(萬)" in std, std
    assert "(聯合國)" not in std, std


def _std(lang, book, sid, kind="original"):
    root = etree.parse(str(XML_DIR / lang / f"{book}_{lang}.xml")).getroot()
    return root.find(f"S[@id='{sid}']/FORM[@kindOf='{kind}']").text


def test_bunun_126_quotes_are_double_quotes():
    text = _std("Bunun", "TalkingLeaf", 126)
    assert 'mas "patasan mapa\'a\'akvut tu sasaipuk" at mapatumantuk' in text, text


@pytest.mark.parametrize("lang,book,sid,expected", [
    ("Rukai", "TalkingLeaf", 17, "zuku - Cikesu"),
    ("Kanakanavu", "TalkingLeaf", 17, "cuku - Cikʉso"),
    ("Truku", "TalkingLeaf", 17, "da - dhiya"),
    ("Sakizaya", "TalkingLeaf", 17, "bibinacadan - Cikeso"),
    ("Sakizaya", "TalkingLeaf", 17, "Sayminul - i mata"),
    ("Saisiyat", "LittlePrince", 30, "Sa' - pongah"),
])
def test_dashes_stand_free(lang, book, sid, expected):
    assert expected in _std(lang, book, sid)


def test_saaroa_line_break_joins():
    with (CODE / "decisions" / "source_decisions.tsv").open(encoding="utf-8", newline="") as h:
        joins = [d for d in csv.DictReader(h, delimiter="\t") if d["action"] == "join_line_break"]
    assert len(joins) == 17
    for d in joins:
        left, _, right = d["expected"].partition("⏎")
        text = _std(d["language"], d["book"], d["s"]).replace("’", "'")
        joined = (left + right).replace("’", "'")
        assert re.search(r"(?<![^\W\d_])" + re.escape(joined) + r"(?![^\W\d_])", text), (d["s"], joined, text)


def test_atayal_talking_leaf_75b():
    """Maintainer, 2026-12-13: leave out S70; S75b = Atayal S76 with the Mandarin of S75 and S76."""
    root = etree.parse(str(XML_DIR / "Atayal" / "TalkingLeaf_Atayal.xml")).getroot()
    ids = [s.get("id") for s in root.iter("S")]
    assert "70" not in ids and "75" not in ids and "76" not in ids
    assert ids[ids.index("74") + 1] == "75b" and ids[ids.index("75b") + 1] == "77"
    s = root.find("S[@id='75b']")
    data = {e["language"]: e["rows"] for e in load("TalkingLeaf")}
    a = data["Atayal"]
    assert s.find("TRANSL").text == (" ".join(a[74]["mandarin"].split()) + " ".join(a[75]["mandarin"].split()))
    assert s.find("FORM[@kindOf='original']").text.startswith("mngungu qu Sali mha hazi")


def test_yami_little_prince_36_plain_m():
    # Pre-port page card 3 (2026-12-13): the source's U+FF2D FULLWIDTH LATIN CAPITAL LETTER M becomes M.
    root = etree.parse(str(XML_DIR / "Yami" / "LittlePrince_Yami.xml")).getroot()
    for kind in ("original", "standard"):
        assert _std("Yami", "LittlePrince", 36, kind).startswith("Manakenakem si.likeyatao")
        assert root.find(f"S[@id='36']/PHON[@kindOf='{kind}']").text.startswith("manakənakəm")
    assert all("Ｍ" not in p.read_text(encoding="utf-8") for p in XML_DIR.glob("*/*.xml"))
