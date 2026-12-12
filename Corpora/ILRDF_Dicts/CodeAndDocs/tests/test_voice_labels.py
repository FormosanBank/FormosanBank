"""The built headword files carry ILRDF's focus label as ``voice`` on the original FORM,
and the standard FORM's voice comes from it.

These read the committed XML, so a build that loses the labels (as one did, writing
voice on a single entry) fails here.
"""
import pathlib
import re
import xml.etree.ElementTree as ET

import pytest

XML = pathlib.Path(__file__).resolve().parents[2] / "XML"
STANDARD = {"主事": "AV", "受事": "PV", "處所": "LV", "受惠": "OV", "工具": "OV", "受益": "OV"}
#: Thao has no OV: its 工具 stays as the source writes it (the conversion table's Thao exception).
NOT_STANDARDIZED = {"Thao": {"工具"}}


def forms(language):
    root = ET.parse(XML / language / f"{language}_dictionary.xml").getroot()
    for s in root.iter("S"):
        base = {f.get("kindOf"): f for f in s.findall("FORM") if f.get("ver") is None}
        yield s, base.get("original"), base.get("standard")


@pytest.mark.parametrize("language, at_least", [("Atayal", 3000), ("Bunun", 3000), ("Tsou", 3000),
                                                ("Kavalan", 1500), ("Thao", 700), ("Saaroa", 700)])
def test_focus_labels_are_on_the_original_form(language, at_least):
    labelled = sum(1 for _, original, _ in forms(language) if original is not None and original.get("voice"))
    assert labelled >= at_least, f"{language}: only {labelled} entries carry a focus label"


@pytest.mark.parametrize("language, form, label", [("Kavalan", "paRamesan", "使役.受事"),
                                                   ("Atayal", "minshtoq", "主事"),
                                                   ("Thao", "finlhuqan", "受事.處所"),
                                                   ("Thao", "flhuflhuqan", "處所.工具")])
def test_known_entries_carry_their_label(language, form, label):
    found = [original.get("voice") for _, original, _ in forms(language)
             if original is not None and original.text == form]
    assert label in found, f"{language} {form}: labels {found}"


@pytest.mark.parametrize("language", ["Atayal", "Bunun", "Kavalan", "Thao", "Tsou"])
def test_standard_voice_follows_the_original_label(language):
    standardized = 0
    for s, original, standard in forms(language):
        if standard is None or standard.get("voice") is None:
            continue
        assert original is not None and original.get("voice"), f"{s.get('id')}: standard voice with no original label"
        source = re.split(r"[./]", original.get("voice"))
        target = re.split(r"[./]", standard.get("voice"))
        assert len(source) == len(target), s.get("id")
        # a label with a standard voice is converted; any other is kept as the source writes it
        kept = NOT_STANDARDIZED.get(language, set())
        assert [piece if piece in kept else STANDARD.get(piece, piece) for piece in source] == target, s.get("id")
        assert any(piece in ("AV", "PV", "LV", "OV") for piece in target), s.get("id")
        standardized += 1
    assert standardized > 500, f"{language}: only {standardized} entries have a standard voice"
