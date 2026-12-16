"""Dictionary root rules (POL-065).

V165: root attributes only in dictionary="yes" files; standard_root and root_id need original_root.
V167 (HARD): every root has an S of its own, found through root_id, in the same corpus.
V168 (SOFT): the root is not inside the form (notation removed).
V169 (SOFT): an entry with several roots.
V170 (HARD): an entry that has the markup of a bound form and is not tagged bound="yes".
V171 (HARD): a homograph (another entry with the same form) as root.

Subprocess-invoked through validate_xml.py, the suite-wide convention.
"""
import csv
from pathlib import Path

from tests._helpers import run_qc_script

SCRIPT = "QC/validation/validate_xml.py"


def _rules(tmp_path: Path, text_attr: str, s_attr: str) -> set[str]:
    xml_dir = tmp_path / "XML"
    xml_dir.mkdir(parents=True, exist_ok=True)
    (xml_dir / "t.xml").write_text(
        f'<TEXT id="t1" citation="c" BibTeX_citation="b" copyright="CC BY 4.0" '
        f'xml:lang="pwn" dialect="Central" {text_attr}><S id="s1" {s_attr}>'
        f'<FORM kindOf="original">ta-qaɫá-n</FORM>'
        f'<FORM kindOf="standard">taqaljan</FORM></S></TEXT>',
        encoding="utf-8",
    )
    csv_path = tmp_path / "findings.csv"
    run_qc_script(SCRIPT, ["by_path", "--path", str(xml_dir),
                           "--csv", str(csv_path), "--no-exit-on-hard"])
    with open(csv_path, newline="", encoding="utf-8") as handle:
        return {row["rule_id"] for row in csv.DictReader(handle)}


def test_V165_silent_on_a_dictionary_entry_with_both_roots(tmp_path):
    rules = _rules(tmp_path, 'dictionary="yes"', 'original_root="qaɫa" standard_root="qalja"')
    assert "V165" not in rules and "V000" not in rules


def test_V165_silent_on_a_dictionary_entry_with_no_root(tmp_path):
    assert "V165" not in _rules(tmp_path, 'dictionary="yes"', "")


def test_V165_silent_on_an_ordinary_file(tmp_path):
    assert "V165" not in _rules(tmp_path, "", "")


def test_V165_fires_on_a_root_outside_a_dictionary_file(tmp_path):
    assert "V165" in _rules(tmp_path, "", 'original_root="qaɫa" standard_root="qalja"')


def test_V165_fires_on_standard_root_without_original_root(tmp_path):
    assert "V165" in _rules(tmp_path, 'dictionary="yes"', 'standard_root="qalja"')


def test_V165_fires_on_root_id_without_original_root(tmp_path):
    assert "V165" in _rules(tmp_path, 'dictionary="yes"', 'root_id="s1"')


# --- V167-V170: a small corpus of two dictionary files and one phrase file -------

_HEAD = ('<TEXT id="{tid}" citation="c" BibTeX_citation="b" copyright="CC BY 4.0" '
         'xml:lang="pwn" dialect="{dialect}" {attr}>')


def _entry(sid: str, form: str, root: str = "", root_id: str = "", extra_form: str = "") -> str:
    attrs = (f' original_root="{root}"' if root else "") + (f' root_id="{root_id}"' if root_id else "")
    return (f'<S id="{sid}"{attrs}><FORM kindOf="original">{form}</FORM>{extra_form}'
            f'<FORM kindOf="standard">{form}</FORM></S>')


def _corpus_findings(tmp_path: Path, central: str, unknown: str = "", phrases: str = "") -> dict[str, list[str]]:
    """Run validate_xml on <tmp>/Corpus/XML/Paiwan/ and return rule id -> messages."""
    xml_dir = tmp_path / "Corpus" / "XML" / "Paiwan"
    xml_dir.mkdir(parents=True, exist_ok=True)
    (xml_dir / "central.xml").write_text(
        _HEAD.format(tid="c", dialect="Central", attr='dictionary="yes"') + central + "</TEXT>", encoding="utf-8")
    if unknown:
        (xml_dir / "unknown.xml").write_text(
            _HEAD.format(tid="u", dialect="unknown", attr='dictionary="yes"') + unknown + "</TEXT>", encoding="utf-8")
    if phrases:
        (xml_dir / "phrases.xml").write_text(
            _HEAD.format(tid="p", dialect="Central", attr="") + phrases + "</TEXT>", encoding="utf-8")
    csv_path = tmp_path / "findings.csv"
    run_qc_script(SCRIPT, ["by_path", "--path", str(tmp_path / "Corpus" / "XML"),
                           "--csv", str(csv_path), "--no-exit-on-hard"])
    out: dict[str, list[str]] = {}
    with open(csv_path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            out.setdefault(row["rule_id"], []).append(row["message"] + " @ " + row["location"])
    return out


def test_root_rules_silent_on_a_well_formed_dictionary(tmp_path):
    """A self-rooted heading, a derived form, an infixed form, a root record with
    no translation, and a root that lives in another file of the corpus."""
    found = _corpus_findings(
        tmp_path,
        central=(_entry("c1", "kan", "kan", "c1")
                 + _entry("c2", "k&lt;m&gt;an", "kan", "c1")
                 + _entry("c3", "ta-qaɫá-n", "qaɫa", "c4")
                 + _entry("c4", "qaɫa", "qaɫa", "c4")),
        unknown=_entry("u1", "tji-bungu", "bungu", "u2") + _entry("u2", "bungu", "bungu", "u2")
                + _entry("u3", "pa-kan", "kan", "c1"))
    for rule in ("V000", "V165", "V167", "V168", "V169", "V170"):
        assert rule not in found, found.get(rule)


def test_V167_fires_when_the_root_has_no_entry(tmp_path):
    found = _corpus_findings(tmp_path, central=_entry("c1", "ma-kan", "kan", "nowhere"))
    assert any("not the id of an entry in a dictionary file" in m for m in found["V167"])


def test_V167_fires_when_root_id_names_an_entry_with_another_form(tmp_path):
    found = _corpus_findings(tmp_path, central=_entry("c1", "kim", "kim", "c1") + _entry("c2", "ma-kan", "kan", "c1"))
    assert any("not the root 'kan'" in m for m in found["V167"])


def test_V167_fires_on_original_root_without_root_id(tmp_path):
    found = _corpus_findings(tmp_path, central=_entry("c1", "kan", "kan"))
    assert any("without root_id" in m for m in found["V167"])


def test_V167_fires_when_the_two_lists_differ_in_length(tmp_path):
    found = _corpus_findings(tmp_path, central=_entry("c1", "kup", "kup", "c1") + _entry("c2", "inekup", "kup, nekup", "c1"))
    assert any("names 2 root(s) and root_id 1" in m for m in found["V167"])


def test_V167_fires_on_a_root_with_a_space(tmp_path):
    """A multi-word phrase is never a root, even when an entry has that form."""
    found = _corpus_findings(
        tmp_path, central=_entry("c1", "ɫaku a", "ɫaku a", "c1") + _entry("c2", "ma-ɫaku-a", "ɫaku a", "c1"))
    assert sum("has a space" in m for m in found["V167"]) == 2, found.get("V167")


def test_V167_accepts_the_space_after_the_comma_between_two_roots(tmp_path):
    found = _corpus_findings(
        tmp_path, central=_entry("c1", "kup", "kup", "c1") + _entry("c2", "nekup", "nekup", "c2")
                          + _entry("c3", "inekup", "kup, nekup", "c1, c2"))
    assert not any("has a space" in m for m in found.get("V167", [])), found.get("V167")


def test_V167_fires_on_a_root_in_a_file_that_is_not_a_dictionary(tmp_path):
    """A record in a phrase or sentence file is not an entry and is never a root."""
    found = _corpus_findings(
        tmp_path, central=_entry("c1", "ɫ&lt;m&gt;aku-a", "ɫaku a", "p1"),
        phrases='<S id="p1"><FORM kindOf="original">ɫaku a</FORM><FORM kindOf="standard">ljaku a</FORM></S>')
    assert any("not the id of an entry in a dictionary file" in m for m in found["V167"]), found.get("V167")


def test_V167_a_sentence_with_the_roots_spelling_does_not_override_a_link(tmp_path):
    """Safolu: root 'efer links to the entry ^efer; a one-word example sentence 'efer is not an entry."""
    _settings(tmp_path, GLOTTAL)
    found = _corpus_findings(
        tmp_path,
        central=_entry("c1", "^efer", "^efer", "c1") + _entry("c2", "pa'efer", "'efer", "c1"),
        phrases='<S id="p1"><FORM kindOf="original">\'efer</FORM><FORM kindOf="standard">\'efer</FORM></S>')
    assert "V167" not in found, found.get("V167")


def test_V167_accepts_a_root_spelled_as_a_variant_form(tmp_path):
    found = _corpus_findings(
        tmp_path,
        central=_entry("c1", "kineḍi", "kineḍi", "c1", '<FORM kindOf="original" ver="alt">kinḍi</FORM>')
                + _entry("c2", "kinḍi-an", "kinḍi", "c1"))
    assert "V167" not in found


def test_V167_ignores_segmentation_markup_on_either_side(tmp_path):
    """A bound root entry -aisu is the root "aisu"; a root written a-rara is the entry arara."""
    found = _corpus_findings(
        tmp_path,
        central=(_entry("c1", "-aisu", "aisu", "c1") + _entry("c2", "m-aisu", "aisu", "c1")
                 + _entry("c3", "arara", "arara", "c3") + _entry("c4", "ma-arara", "a-rara", "c3")
                 + _entry("c5", "k&lt;m&gt;an", "kman", "c5")))
    assert "V167" not in found, found.get("V167")


def test_V167_keeps_capitals(tmp_path):
    """Cawi' (a place) is not the root of a word whose root is cawi'."""
    found = _corpus_findings(
        tmp_path, central=_entry("c1", "Cawi'", "Cawi'", "c1") + _entry("c2", "mi-cawi'", "cawi'", "c1"))
    assert any("not the root \"cawi'\"" in m for m in found["V167"]), found.get("V167")


def _capitals_setting(tmp_path: Path, reason: str = "the source writes ordinary words with a capital") -> None:
    code = tmp_path / "Corpus" / "CodeAndDocs"
    code.mkdir(parents=True, exist_ok=True)
    (code / "qc_settings.json").write_text(
        '{"V167_root_match_ignores_capitals": {"reason": "%s"}}' % reason, encoding="utf-8")


def test_V167_capitals_setting_accepts_a_root_that_differs_only_in_capitals(tmp_path):
    _capitals_setting(tmp_path)
    found = _corpus_findings(
        tmp_path, central=_entry("c1", "Brah", "Brah", "c1") + _entry("c2", "m-brah", "brah", "c1")
                          + _entry("c3", "s&lt;m&gt;brah", "-Brah", "c1"))
    assert "V167" not in found, found.get("V167")


def test_V167_capitals_setting_still_refuses_another_form(tmp_path):
    _capitals_setting(tmp_path)
    found = _corpus_findings(tmp_path, central=_entry("c1", "Brah", "Brah", "c1") + _entry("c2", "m-kan", "kan", "c1"))
    assert any("not the root 'kan'" in m for m in found["V167"])


def test_V167_capitals_setting_lets_capitals_decide_when_both_spellings_are_entries(tmp_path):
    """Cawi' (a place) and cawi' are both entries: the root cawi' is the lower-case one."""
    _capitals_setting(tmp_path)
    found = _corpus_findings(
        tmp_path,
        central=(_entry("c1", "Cawi'", "Cawi'", "c1") + _entry("c2", "cawi'", "cawi'", "c2")
                 + _entry("c3", "mi-cawi'", "cawi'", "c1") + _entry("c4", "pa-cawi'", "cawi'", "c2")))
    assert len(found["V167"]) == 1, found["V167"]
    assert "exact spelling decides" in found["V167"][0] and "'c3'" in found["V167"][0]


def test_V167_capitals_setting_looks_for_the_other_spelling_in_the_same_language_only(tmp_path):
    """A corpus of several languages: an Amis entry brah is not the other spelling of a Paiwan root."""
    _capitals_setting(tmp_path)
    xml_dir = tmp_path / "Corpus" / "XML" / "Amis"
    xml_dir.mkdir(parents=True)
    head = _HEAD.format(tid="a", dialect="Central", attr='dictionary="yes"').replace('xml:lang="pwn"', 'xml:lang="ami"')
    (xml_dir / "a.xml").write_text(head + _entry("a1", "brah", "brah", "a1") + "</TEXT>", encoding="utf-8")
    found = _corpus_findings(
        tmp_path, central=_entry("c1", "Brah", "Brah", "c1") + _entry("c2", "m-brah", "brah", "c1"))
    assert "V167" not in found, found.get("V167")


def test_V167_capitals_setting_never_folds_a_capital_that_is_a_letter(tmp_path):
    """Kavalan R and r are different letters (Orthographies/Ortho113/Kavalan.tsv)."""
    _capitals_setting(tmp_path)
    xml_dir = tmp_path / "Corpus" / "XML" / "Kavalan"
    xml_dir.mkdir(parents=True)
    head = _HEAD.format(tid="k", dialect="Kavalan", attr='dictionary="yes"').replace('xml:lang="pwn"', 'xml:lang="ckv"')
    (xml_dir / "k.xml").write_text(
        head + _entry("k1", "Rasa", "Rasa", "k1") + _entry("k2", "m-rasa", "rasa", "k1")
        + _entry("k3", "Banu", "Banu", "k3") + _entry("k4", "m-banu", "banu", "k3") + "</TEXT>", encoding="utf-8")
    found = _corpus_findings(tmp_path, central=_entry("c1", "kan", "kan", "c1"))
    assert len(found["V167"]) == 1, found["V167"]
    assert "not the root 'rasa'" in found["V167"][0]


def test_V167_capitals_setting_needs_a_reason(tmp_path):
    _capitals_setting(tmp_path, reason=" ")
    found = _corpus_findings(tmp_path, central=_entry("c1", "Brah", "Brah", "c1") + _entry("c2", "m-brah", "brah", "c1"))
    assert any("needs a reason" in m for m in found["V167"])
    assert any("not the root 'brah'" in m for m in found["V167"])


def _settings(tmp_path: Path, *names: str) -> None:
    code = tmp_path / "Corpus" / "CodeAndDocs"
    code.mkdir(parents=True, exist_ok=True)
    (code / "qc_settings.json").write_text(
        "{" + ", ".join('"%s": {"reason": "how the source names its roots"}' % name for name in names) + "}",
        encoding="utf-8")


GLOTTAL = "V167_root_match_ignores_glottal_marks"
CAPITALS = "V167_root_match_ignores_capitals"


def test_V167_keeps_glottal_marks_without_the_setting(tmp_path):
    found = _corpus_findings(tmp_path, central=_entry("c1", "'alofo^", "'alofo^", "c1") + _entry("c2", "ci-'alofo-ay", "'alofo", "c1"))
    assert any("not the root" in m for m in found["V167"])


def test_V167_glottal_setting_accepts_a_root_that_differs_only_in_glottal_marks(tmp_path):
    """Root 'alofo for the entry 'alofo^; root tai for the entry ta'i; root 'akong for the entry akong."""
    _settings(tmp_path, GLOTTAL)
    found = _corpus_findings(
        tmp_path,
        central=(_entry("c1", "'alofo^", "'alofo^", "c1") + _entry("c2", "ci-'alofo-ay", "'alofo", "c1")
                 + _entry("c3", "ta'i", "ta'i", "c3") + _entry("c4", "mu-tai", "tai", "c3")
                 + _entry("c5", "akong", "akong", "c5") + _entry("c6", "ma-'akong", "'akong", "c5")))
    assert "V167" not in found, found.get("V167")


def test_V167_glottal_setting_still_refuses_another_form_and_keeps_capitals(tmp_path):
    _settings(tmp_path, GLOTTAL)
    found = _corpus_findings(
        tmp_path,
        central=(_entry("c1", "ta'i", "ta'i", "c1") + _entry("c2", "mu-kan", "kan", "c1")
                 + _entry("c3", "Brah", "Brah", "c3") + _entry("c4", "m-brah", "brah", "c3")))
    assert len(found["V167"]) == 2, found["V167"]


def test_V167_glottal_setting_lets_the_exact_spelling_decide_when_both_are_entries(tmp_path):
    """amo and 'amo are both entries: the root amo is the entry amo."""
    _settings(tmp_path, GLOTTAL)
    found = _corpus_findings(
        tmp_path,
        central=(_entry("c1", "'amo", "'amo", "c1") + _entry("c2", "amo", "amo", "c2")
                 + _entry("c3", "amo-su", "amo", "c1") + _entry("c4", "amo-si", "amo", "c2")))
    assert len(found["V167"]) == 1, found["V167"]
    assert "exact spelling decides" in found["V167"][0] and "'c3'" in found["V167"][0]


def test_V167_both_settings_together(tmp_path):
    _settings(tmp_path, CAPITALS, GLOTTAL)
    found = _corpus_findings(tmp_path, central=_entry("c1", "Ta'i", "Ta'i", "c1") + _entry("c2", "mu-tai", "tai", "c1"))
    assert "V167" not in found, found.get("V167")


def test_V167_glottal_setting_needs_a_reason(tmp_path):
    code = tmp_path / "Corpus" / "CodeAndDocs"
    code.mkdir(parents=True)
    (code / "qc_settings.json").write_text('{"%s": {}}' % GLOTTAL, encoding="utf-8")
    found = _corpus_findings(tmp_path, central=_entry("c1", "ta'i", "ta'i", "c1") + _entry("c2", "mu-tai", "tai", "c1"))
    assert any("needs a reason" in m for m in found["V167"])
    assert any("not the root 'tai'" in m for m in found["V167"])


def test_V168_reports_one_edit_and_more_than_one_edit(tmp_path):
    found = _corpus_findings(
        tmp_path,
        central=(_entry("c1", "djaɫaw", "djaɫaw", "c1")
                 + _entry("c2", "djaɫav-u", "djaɫaw", "c1")          # w -> v before a suffix
                 + _entry("c3", "sepátj", "sepátj", "c3")
                 + _entry("c4", "ma-ka-si-m-atj-eɫ", "sepátj", "c3")))
    messages = found["V168"]
    assert len(messages) == 2
    assert any("within one edit" in m and "c2" in m for m in messages)
    assert any("not within one edit" in m and "c4" in m for m in messages)


def test_V168_accepts_a_root_split_by_an_infix_of_up_to_two_letters(tmp_path):
    """POL-065, maintainer 2026-12-16: the root may break into two pieces, both in the form, with no
    more than two letters between them (cengaw in comengaw, kamkam in kalamkam); three letters
    between the pieces is still a finding."""
    found = _corpus_findings(
        tmp_path,
        central=(_entry("c1", "cengaw", "cengaw", "c1")
                 + _entry("c2", "comengaw", "cengaw", "c1")           # c + om + engaw: 2 letters
                 + _entry("c3", "kamkam", "kamkam", "c3")
                 + _entry("c4", "kalamkam", "kamkam", "c3")           # ka + la + mkam: 2 letters
                 + _entry("c5", "kalaxmkam", "kamkam", "c3")))        # ka + lax + mkam: 3 letters
    messages = found.get("V168", [])
    assert len(messages) == 1, messages
    assert "c5" in messages[0]


def test_V169_fires_on_an_entry_with_two_roots(tmp_path):
    found = _corpus_findings(
        tmp_path,
        central=(_entry("c1", "kup", "kup", "c1") + _entry("c2", "nekup", "nekup", "c2")
                 + _entry("c3", "inekup", "kup, nekup", "c1, c2")))
    assert len(found["V169"]) == 1 and "2 roots" in found["V169"][0]
    assert "V167" not in found


def test_V170_fires_on_affix_markup(tmp_path):
    found = _corpus_findings(
        tmp_path,
        central=(_entry("c1", "ka-") + _entry("c2", "-an") + _entry("c3", "&lt;m&gt;")
                 + _entry("c4", "k&lt;m&gt;an") + _entry("c5", "ka-kan-an")))
    flagged = " ".join(found["V170"])
    assert len(found["V170"]) == 3
    assert "'c1'" in flagged and "'c2'" in flagged and "'c3'" in flagged


def test_V170_is_hard_and_silent_on_a_tagged_bound_form(tmp_path):
    """Maintainer, 2026-12-11: "- and <> are allowed in headwords only if they are tagged as bound"."""
    xml_dir = tmp_path / "XML"
    xml_dir.mkdir(parents=True, exist_ok=True)
    tagged = _entry("c2", "ki-").replace('<S id="c2"', '<S id="c2" bound="yes"')
    plain = _entry("c3", "acay").replace('<S id="c3"', '<S id="c3" bound="yes"')   # bound, no markup (Blust)
    (xml_dir / "d.xml").write_text(
        _HEAD.format(tid="d", dialect="Central", attr='dictionary="yes"') + _entry("c1", "-ngida")
        + tagged + plain + "</TEXT>", encoding="utf-8")
    csv_path = tmp_path / "findings.csv"
    run_qc_script(SCRIPT, ["by_path", "--path", str(xml_dir), "--csv", str(csv_path), "--no-exit-on-hard"])
    with open(csv_path, newline="", encoding="utf-8") as handle:
        rows = [row for row in csv.DictReader(handle)]
    assert [(row["severity"], row["location"]) for row in rows if row["rule_id"] == "V170"] == [("HARD", "S[@id='c1']")]
    assert not [row for row in rows if row["rule_id"] in ("V000", "V165")]


def test_V165_fires_on_bound_outside_a_dictionary_file(tmp_path):
    xml_dir = tmp_path / "XML"
    xml_dir.mkdir(parents=True, exist_ok=True)
    (xml_dir / "p.xml").write_text(
        _HEAD.format(tid="p", dialect="Central", attr="")
        + _entry("p1", "kan").replace('<S id="p1"', '<S id="p1" bound="yes"') + "</TEXT>", encoding="utf-8")
    csv_path = tmp_path / "findings.csv"
    run_qc_script(SCRIPT, ["by_path", "--path", str(xml_dir), "--csv", str(csv_path), "--no-exit-on-hard"])
    with open(csv_path, newline="", encoding="utf-8") as handle:
        messages = [row["message"] for row in csv.DictReader(handle) if row["rule_id"] == "V165"]
    assert len(messages) == 1 and "bound" in messages[0]


def test_root_rules_do_not_run_outside_dictionary_files(tmp_path):
    xml_dir = tmp_path / "XML"
    xml_dir.mkdir(parents=True, exist_ok=True)
    (xml_dir / "t.xml").write_text(
        _HEAD.format(tid="t", dialect="Central", attr="") + '<S id="s1"><FORM kindOf="original">ka-</FORM>'
        '<FORM kindOf="standard">ka-</FORM></S></TEXT>', encoding="utf-8")
    csv_path = tmp_path / "findings.csv"
    run_qc_script(SCRIPT, ["by_path", "--path", str(xml_dir), "--csv", str(csv_path), "--no-exit-on-hard"])
    with open(csv_path, newline="", encoding="utf-8") as handle:
        rules = {row["rule_id"] for row in csv.DictReader(handle)}
    assert not rules & {"V167", "V168", "V169", "V170"}


def test_V171_fires_when_the_root_is_another_entry_with_the_same_form(tmp_path):
    """kina "mother" and kina "bees": the second must not name the first as its root."""
    found = _corpus_findings(tmp_path, central=_entry("c1", "kina", "kina", "c1") + _entry("c2", "kina", "kina", "c1"))
    assert len(found["V171"]) == 1 and "'c2'" in found["V171"][0]
    assert "V167" not in found


def test_V171_fires_across_files_of_one_corpus(tmp_path):
    found = _corpus_findings(tmp_path, central=_entry("c1", "ruvu", "ruvu", "c1"),
                             unknown=_entry("u1", "ruvu", "ruvu", "c1"))
    assert len(found["V171"]) == 1 and "'u1'" in found["V171"][0]


def test_V171_silent_when_homographs_are_their_own_roots_or_share_another_root(tmp_path):
    found = _corpus_findings(
        tmp_path,
        central=(_entry("c1", "kina", "kina", "c1") + _entry("c2", "kina", "kina", "c2")
                 + _entry("c3", "naw", "naw", "c3")
                 + _entry("c4", "djanaw", "naw", "c3") + _entry("c5", "djanaw", "naw", "c3")))
    assert "V171" not in found and "V167" not in found

