"""Tests for QC/utilities/standardize.py.

Standardize copies the `original` tier to a `standard` tier (with --copy)
or transliterates via a TSV mapping. It mutates XML in place, so all
tests work on a tmp_path copy of the fixture, never on the fixture
file itself.

CLI shape notes:
  --corpora_path is treated as a *collection* root: the script does
  os.listdir(corpora_path) to enumerate corpus directories, then walks
  each one for XML files. To point at a single fixture file, arrange
  tmp_path/ as the collection root and place the file in tmp_path/XML/.

  --tsv_path mode uses a column named "original" (not "source") as the
  lookup key; the target column is named via --target_column.
"""
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

STANDARDIZE = Path(__file__).resolve().parents[2] / "QC" / "utilities" / "standardize.py"
CONVERSION_TABLES = STANDARDIZE.parents[2] / "Orthographies" / "ConversionTables"


def _run_standardize(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(STANDARDIZE), *args],
        capture_output=True,
        text=True,
    )


def _standard_forms(xml_path: Path) -> list[str]:
    """All standard FORM texts in document order, across S, W, and M levels.

    standardize.py walks `.//FORM/..` so it operates on every element with a
    FORM child. The test helpers mirror that scope rather than restricting
    to sentence-level FORMs only.
    """
    root = ET.parse(xml_path).getroot()
    return [
        f.text
        for f in root.findall(".//FORM")
        if f.get("kindOf") == "standard" and f.text is not None
    ]


def _original_forms(xml_path: Path) -> list[str]:
    """All original FORM texts in document order, across S, W, and M levels."""
    root = ET.parse(xml_path).getroot()
    return [
        f.text
        for f in root.findall(".//FORM")
        if f.get("kindOf") == "original" and f.text is not None
    ]


def test_copy_adds_standard_tier_when_only_original_exists(tmp_path, fixtures_dir, copy_fixture):
    work = copy_fixture(fixtures_dir / "valid_original_only.xml", tmp_path)
    proc = _run_standardize(["--copy", "--corpora_path", str(tmp_path)])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    # standardize.py must add a standard tier at every element with a FORM
    # child (S, W, M) — not just at the sentence level.
    assert _standard_forms(work) == _original_forms(work)
    assert _standard_forms(work) == [
        "Halo, hapinangha.",
        "Nawhani kako tayni i toron.",
        "Nawhani",
        "Naw",
        "hani",
        "kako",
    ]


def test_copy_accepts_single_xml_corpora_path(tmp_path, fixtures_dir, copy_fixture):
    work = copy_fixture(fixtures_dir / "valid_original_only.xml", tmp_path)
    proc = _run_standardize(["--copy", "--corpora_path", str(work)])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    assert _standard_forms(work) == _original_forms(work)


def test_copy_overwrites_existing_standard_tier(tmp_path, fixtures_dir, copy_fixture):
    work = copy_fixture(fixtures_dir / "valid_both_tiers.xml", tmp_path)
    proc = _run_standardize(["--copy", "--corpora_path", str(tmp_path)])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    standard = _standard_forms(work)
    # No level (S, W, M) may retain the divergent "REPLACE ME *" content
    # — overwrite must happen at every level.
    assert not any("REPLACE ME" in s for s in standard), (
        f"some standard tier was not overwritten: {standard}"
    )
    assert standard == _original_forms(work)


def test_tsv_mapping_transforms_standard_tier(tmp_path, fixtures_dir, copy_fixture):
    work = copy_fixture(fixtures_dir / "valid_original_only.xml", tmp_path)
    tsv = fixtures_dir / "tiny_mapping.tsv"
    proc = _run_standardize([
        "--tsv_path", str(tsv),
        "--target_column", "target",
        "--corpora_path", str(tmp_path),
    ])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    standard = _standard_forms(work)
    # apply_standard runs per-element, doing substring .replace() on each
    # standard FORM. Only S_1's text contains the TSV's source tokens; the
    # other elements (S_2 sentence, W, Ms, W_2) pass through unchanged.
    assert standard == [
        "Hello, greeting.",
        "Nawhani kako tayni i toron.",
        "Nawhani",
        "Naw",
        "hani",
        "kako",
    ], f"expected mapped sentence in standard tier, got: {standard!r}"


def test_copy_preserves_UNCLEAR_child_when_creating_standard(
    tmp_path, fixtures_dir, copy_fixture
):
    """--copy must preserve <UNCLEAR/> children when adding a standard tier.

    Pins the 2026-06-08 fix to create_standard. Before that fix, the
    code did `standard_form.text = original_form.text`, which only
    copies text and silently dropped mixed-content children like
    <UNCLEAR/>. After --copy on an original-only FORM containing only
    <UNCLEAR/>, the resulting standard FORM must also contain
    <UNCLEAR/> (not be empty), otherwise V017 fires on it under the
    new schema.
    """
    work = copy_fixture(
        fixtures_dir / "valid_original_only_with_UNCLEAR.xml", tmp_path
    )
    proc = _run_standardize(["--copy", "--corpora_path", str(tmp_path)])
    assert proc.returncode == 0, (
        f"standardize --copy exited {proc.returncode}; "
        f"stdout={proc.stdout!r} stderr={proc.stderr!r}"
    )
    root = ET.parse(work).getroot()
    standard_forms = [
        f for f in root.findall(".//FORM") if f.get("kindOf") == "standard"
    ]
    assert len(standard_forms) == 1, (
        f"expected one standard FORM after --copy; got {len(standard_forms)}"
    )
    standard = standard_forms[0]
    assert standard.find("UNCLEAR") is not None, (
        f"standard FORM is missing <UNCLEAR/> child; serialization is "
        f"{ET.tostring(standard, encoding='unicode')!r}"
    )
    # And no spurious text content snuck in.
    assert (standard.text or "").strip() == "", (
        f"standard FORM should have no text content (UNCLEAR-only), got "
        f"{standard.text!r}"
    )


def test_copy_does_not_inject_whitespace_into_partial_UNCLEAR(tmp_path):
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(
        corpus,
        "partial.xml",
        '<TEXT xml:lang="pwn" dialect="Eastern"><S id="1">'
        '<FORM kindOf="original">sa izua<UNCLEAR/></FORM>'
        "</S></TEXT>",
    )
    proc = _run_standardize(["--copy", "--corpora_path", str(corpus)])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    proc = _run_standardize(["--copy", "--corpora_path", str(corpus)])
    assert proc.returncode == 0, f"second run stderr: {proc.stderr}"
    root = ET.parse(work).getroot()
    forms = root.findall(".//FORM")
    assert len(forms) == 2
    assert ["".join(form.itertext()) for form in forms] == ["sa izua", "sa izua"]
    serialized = work.read_text(encoding="utf-8")
    assert "\n    <S id=\"1\">" in serialized
    assert "\n        <FORM" in serialized
    assert "sa izua<UNCLEAR/></FORM>" in serialized


def test_errors_when_no_original_tier(tmp_path, fixtures_dir, copy_fixture):
    work = copy_fixture(fixtures_dir / "valid_no_original_tier.xml", tmp_path)
    before = work.read_text()
    proc = _run_standardize(["--copy", "--corpora_path", str(tmp_path)])
    assert proc.returncode != 0, (
        f"expected non-zero exit; got returncode={proc.returncode}, "
        f"stdout={proc.stdout!r}, stderr={proc.stderr!r}"
    )
    combined = (proc.stderr + proc.stdout).lower()
    assert "no original" in combined or "missing original" in combined, (
        f"expected error message naming the missing original tier; "
        f"got stdout={proc.stdout!r}, stderr={proc.stderr!r}"
    )
    # Atomicity: the script should not mutate the file when it errors out.
    assert work.read_text() == before, (
        "standardize.py modified the input file even though it errored on "
        "missing original tier"
    )


def _write_corpus_xml(corpus_root: Path, name: str, xml_text: str) -> Path:
    """Place a standalone XML at corpus_root/XML/<name> and return its path.

    Mirrors the layout copy_fixture produces, but lets a test control the
    TEXT xml:lang/dialect attributes inline (which drive column resolution).
    """
    xml_dir = corpus_root / "XML"
    xml_dir.mkdir(parents=True, exist_ok=True)
    path = xml_dir / name
    path.write_text(xml_text, encoding="utf-8")
    return path


def test_auto_resolves_single_dialect_to_lone_column(tmp_path):
    """Single-dialect language: dialect attribute == the language name (e.g.
    "Yami"), which is not a TSV column. Without --target_column the script must
    use the lone value column ('standard') rather than warning or erroring.

    Regression for the 2026-06 bug where a single-dialect language with
    dialect="<language name>" failed column resolution.
    """
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(
        corpus,
        "y.xml",
        '<TEXT xml:lang="tao" dialect="Yami">'
        '<S id="1"><FORM kindOf="original">amaama</FORM></S></TEXT>',
    )
    tsv = tmp_path / "single.tsv"
    tsv.write_text("original\tstandard\na\tA\n", encoding="utf-8")
    proc = _run_standardize(["--tsv_path", str(tsv), "--corpora_path", str(corpus)])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    combined = (proc.stdout + proc.stderr).lower()
    assert "not found" not in combined, (
        f"single-dialect run should not warn about a missing dialect column: {combined!r}"
    )
    # The 'standard' column was applied: a -> A.
    assert _standard_forms(work) == ["AmAAmA"]


def test_auto_resolves_multi_dialect_to_dialect_column(tmp_path):
    """Multi-dialect language: the dialect attribute selects the column. With
    dialect="Coastal" and a TSV carrying both 'Coastal' and 'standard', the
    Coastal column must win over the 'standard' fallback.
    """
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(
        corpus,
        "a.xml",
        '<TEXT xml:lang="ami" dialect="Coastal">'
        '<S id="1"><FORM kindOf="original">amaama</FORM></S></TEXT>',
    )
    tsv = tmp_path / "multi.tsv"
    tsv.write_text("original\tCoastal\tstandard\na\tC\tA\n", encoding="utf-8")
    proc = _run_standardize(["--tsv_path", str(tsv), "--corpora_path", str(corpus)])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    assert "Using dialect-specific column: Coastal" in proc.stdout, (
        f"expected Coastal column selection; stdout: {proc.stdout!r}"
    )
    # The Coastal column was applied (a -> C), not 'standard' (a -> A).
    assert _standard_forms(work) == ["CmCCmC"]


# --- Accent handling during standardization -----------------------------------
#
# No Formosan orthography uses accents phonemically, so an accented vowel in the
# source (e.g. Glosbe marks stress: "máduk") is just the plain vowel wearing a
# diacritic. If the standard tier keeps the accent, a conversion-table entry
# keyed on the plain vowel never matches. standardize.py must therefore strip
# accents from the standard tier *before* applying the mapping — while leaving
# the original tier's spelling (accents included) untouched.

# A fake conversion table that rewrites every vowel to a distinct *unaccented*
# vowel. Targets are uppercase so the sequential substring .replace() in
# apply_standard cannot chain (an uppercase target is never a lowercase source).
_VOWEL_SHIFT_TSV = "original\tstandard\na\tU\ne\tO\ni\tA\no\tE\nu\tI\n"

# Accented lowercase vowels (acute on a e i o u, plus a breve u) — every vowel
# the table rewrites, each carrying a diacritic. If accents are stripped first,
# each becomes its plain vowel and then the table applies.
_ACCENTED_PHRASE = "áéíóú ŭ"
_EXPECTED_STANDARD = "UOAEI I"  # á→a→U é→e→O í→i→A ó→o→E ú→u→I  ŭ→u→I


def test_accents_are_stripped_before_mapping_is_applied(tmp_path):
    """An accented vowel must be standardized as if it were the plain vowel:
    the accent is removed, then the conversion table maps the bare vowel."""
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(
        corpus,
        "accented.xml",
        '<TEXT xml:lang="ami" dialect="unknown">'
        f'<S id="1"><FORM kindOf="original">{_ACCENTED_PHRASE}</FORM></S></TEXT>',
    )
    tsv = tmp_path / "vowel_shift.tsv"
    tsv.write_text(_VOWEL_SHIFT_TSV, encoding="utf-8")
    proc = _run_standardize(["--tsv_path", str(tsv), "--corpora_path", str(corpus)])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    assert _standard_forms(work) == [_EXPECTED_STANDARD], (
        "standard tier should have accents stripped AND the table applied to the "
        f"bare vowels; got {_standard_forms(work)!r}"
    )
    # No combining accent survives in the standard tier.
    import unicodedata
    decomposed = unicodedata.normalize("NFD", _standard_forms(work)[0])
    assert "́" not in decomposed and "̆" not in decomposed, (
        "standard tier still contains a combining acute/breve accent"
    )


def test_explicit_diacritic_letter_mapping_precedes_accent_cleanup(tmp_path):
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(
        corpus,
        "saisiyat.xml",
        '<TEXT xml:lang="xsy" dialect="Saisiyat">'
        '<S id="1"><FORM kindOf="original">söwäy má</FORM></S></TEXT>',
    )
    tsv = tmp_path / "source_letters.tsv"
    tsv.write_text(
        "original\tstandard\nö\to:e\nä\tae\na\tA\n",
        encoding="utf-8",
    )

    proc = _run_standardize(
        ["--tsv_path", str(tsv), "--corpora_path", str(corpus)]
    )

    assert proc.returncode == 0, proc.stderr
    assert _standard_forms(work) == ["so:ewaey mA"]


@pytest.mark.parametrize(
    ("lang", "dialect", "table", "source", "expected"),
    [
        ("xsy", "Saisiyat", "Saisiyat_Tsuchida_113.tsv", "βŋöäʔš’", "bngo:eae'S"),
        ("bnn", "Zhuoqun", "Bunun_Huang_113.tsv", "ʔaðaŋ", "'azang"),
        ("dru", "Wutai", "Rukai_Li_113.tsv", "a:TDeꟈə", "aatrdrédhe"),
        ("pzh", "Pazeh", "Pazeh_Tsuchida_113.tsv", "du?ay", "du'ay"),
        ("trv", "Tegudaya", "Seediq_Ochiai_113.tsv", "ŋuy", "nguy"),
    ],
)
def test_reviewed_source_conversion_tables(
    tmp_path,
    lang: str,
    dialect: str,
    table: str,
    source: str,
    expected: str,
):
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(
        corpus,
        "source.xml",
        f'<TEXT xml:lang="{lang}" dialect="{dialect}">'
        f'<S id="1"><FORM kindOf="original">{source}</FORM></S></TEXT>',
    )

    proc = _run_standardize(
        [
            "--tsv_path",
            str(CONVERSION_TABLES / table),
            "--corpora_path",
            str(corpus),
        ]
    )

    assert proc.returncode == 0, proc.stderr
    assert _standard_forms(work) == [expected]


def test_standardization_leaves_original_tier_accents_untouched(tmp_path):
    """Stripping accents is a standard-tier operation only: the original tier
    must keep its exact source spelling, diacritics and all."""
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(
        corpus,
        "accented.xml",
        '<TEXT xml:lang="ami" dialect="unknown">'
        f'<S id="1"><FORM kindOf="original">{_ACCENTED_PHRASE}</FORM></S></TEXT>',
    )
    tsv = tmp_path / "vowel_shift.tsv"
    tsv.write_text(_VOWEL_SHIFT_TSV, encoding="utf-8")
    proc = _run_standardize(["--tsv_path", str(tsv), "--corpora_path", str(corpus)])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    assert _original_forms(work) == [_ACCENTED_PHRASE], (
        "original tier must be byte-for-byte preserved (accents included); "
        f"got {_original_forms(work)!r}"
    )


# --- --remove_accents mode: copy + delete accents (no TSV, no dialectal conv) --
#
# For a corpus whose dialect is unknown or mixed we cannot apply a dialect-
# specific conversion table, but we can still produce a standard tier by
# removing accents (the one dialect-independent normalization, since no Formosan
# orthography uses accents phonemically). --remove_accents is that mode: like
# --copy, but it deletes accents from the standard tier.


def test_remove_accents_mode_deletes_accents_without_a_tsv(tmp_path):
    """--remove_accents creates the standard tier as the original with accents
    removed, requiring no TSV and doing no dialectal letter conversion."""
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(
        corpus,
        "acc.xml",
        '<TEXT xml:lang="trv" dialect="Truku">'
        '<S id="1"><FORM kindOf="original">máduk dálix dourŭk</FORM></S></TEXT>',
    )
    proc = _run_standardize(["--remove_accents", "--corpora_path", str(corpus)])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    # accents gone; every base letter (including o/u) left exactly as written
    assert _standard_forms(work) == ["maduk dalix douruk"], (
        f"expected accent-free copy with no letter conversion; got {_standard_forms(work)!r}"
    )


def test_remove_accents_mode_leaves_original_tier_untouched(tmp_path):
    """--remove_accents is a standard-tier operation only; original keeps accents."""
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(
        corpus,
        "acc.xml",
        '<TEXT xml:lang="trv" dialect="Truku">'
        '<S id="1"><FORM kindOf="original">máduk dálix</FORM></S></TEXT>',
    )
    proc = _run_standardize(["--remove_accents", "--corpora_path", str(corpus)])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    assert _original_forms(work) == ["máduk dálix"]


# --- Capital-letter variant derivation via the source orthography profile -----
#
# standardize.py applies conversion-table rules with literal, case-sensitive
# str.replace, so a rule "o -> u" never converts sentence-initial "O". These
# tests wire derive_case_variants into --tsv_path mode: when the table's
# filename resolves to a real source profile, rules are expanded with
# Title-case/ALL-CAPS variants (suppressed where the profile declares the
# capital a distinct phonemic grapheme). Non-conforming filenames or a
# missing profile fall back to the exact old (no-derivation) behavior.


def _write_case_fixture(tmp_path, xml_text):
    """Build Orthographies/{ConversionTables,Ortho94}/ + a collection root.

    Table rules: o->u, ng->ŋ, t->c. Profile declares T a distinct
    grapheme, so t must not spawn a T variant.
    Returns (table_path, collection_root, xml_path).
    """
    conv = tmp_path / "Orthographies" / "ConversionTables"
    prof = tmp_path / "Orthographies" / "Ortho94"
    conv.mkdir(parents=True)
    prof.mkdir(parents=True)
    table = conv / "Amis_94_113.tsv"
    table.write_text(
        "original\tstandard\no\tu\nng\tŋ\nt\tc\n", encoding="utf-8"
    )
    prof.joinpath("Amis.tsv").write_text(
        "letter\tstandard\nT\tʈ\no\to\nng\tŋ\nt\tt\n",
        encoding="utf-8",
    )
    collection = tmp_path / "collection"
    xml_dir = collection / "XML"
    xml_dir.mkdir(parents=True)
    xml_path = xml_dir / "doc.xml"
    xml_path.write_text(xml_text, encoding="utf-8")
    return table, collection, xml_path


_CASE_XML = (
    '<?xml version="1.0"?>\n'
    '<TEXT id="t" xml:lang="ami">\n'
    '  <S id="s1"><FORM kindOf="original">O to ngi NGA Ti</FORM></S>\n'
    "</TEXT>\n"
)


def test_case_variants_applied_from_conforming_table(tmp_path):
    table, collection, xml_path = _write_case_fixture(tmp_path, _CASE_XML)
    proc = _run_standardize([
        "--tsv_path", str(table),
        "--target_column", "standard",
        "--corpora_path", str(collection),
    ])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    # o->u converts 'o' and (derived) 'O'; ng->ŋ converts 'ngi' and
    # (derived ALL-CAPS) 'NGA' -> 'ŊA'; t->c converts lowercase 't'
    # ('to' became 'tu' after o->u, then 'cu') but the profile's phonemic
    # 'T' in 'Ti' must survive untouched.
    assert _standard_forms(xml_path) == ["U cu ŋi ŊA Ti"]


def test_nonconforming_table_name_warns_and_derives_nothing(tmp_path):
    table, collection, xml_path = _write_case_fixture(tmp_path, _CASE_XML)
    plain = table.with_name("tiny_mapping.tsv")
    table.rename(plain)
    proc = _run_standardize([
        "--tsv_path", str(plain),
        "--target_column", "standard",
        "--corpora_path", str(collection),
    ])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    assert "Warning:" in proc.stdout and "NOT be derived" in proc.stdout
    # Status quo: lowercase rules apply, capitals pass through.
    assert _standard_forms(xml_path) == ["O cu ŋi NGA Ti"]


def test_missing_profile_warns_and_derives_nothing(tmp_path):
    table, collection, xml_path = _write_case_fixture(tmp_path, _CASE_XML)
    (tmp_path / "Orthographies" / "Ortho94" / "Amis.tsv").unlink()
    proc = _run_standardize([
        "--tsv_path", str(table),
        "--target_column", "standard",
        "--corpora_path", str(collection),
    ])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    assert "Warning:" in proc.stdout and "NOT be derived" in proc.stdout
    assert _standard_forms(xml_path) == ["O cu ŋi NGA Ti"]


def test_profile_missing_letter_column_warns_and_derives_nothing(tmp_path):
    """A present-but-malformed profile (no 'letter' column) must degrade
    the same way a missing profile does, not silently derive with zero
    suppression."""
    table, collection, xml_path = _write_case_fixture(tmp_path, _CASE_XML)
    (tmp_path / "Orthographies" / "Ortho94" / "Amis.tsv").write_text(
        "grapheme\tstandard\nT\tʈ\no\to\nng\tŋ\nt\tt\n",
        encoding="utf-8",
    )
    proc = _run_standardize([
        "--tsv_path", str(table),
        "--target_column", "standard",
        "--corpora_path", str(collection),
    ])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    assert "Warning:" in proc.stdout and "NOT be derived" in proc.stdout
    assert "not found" not in proc.stdout
    # Status quo: lowercase rules apply, capitals pass through.
    assert _standard_forms(xml_path) == ["O cu ŋi NGA Ti"]


# --- Null-morpheme unit removal -----------------------------------------------
#
# Null morphemes are written as ∅ (U+2205) in both original and standard tiers.
# In the S-level standard FORM, they are meaningless — a null morpheme position
# in a sentence-level representation adds no information and breaks downstream
# tokenization. They are removed as a unit: ∅- (prefix marker + hyphen),
# -∅ (suffix marker + hyphen), or standalone ∅ (inter-word null).
# W/M tiers retain ∅ because the morpheme tier is where a null is meaningful.
# --copy mode is a pure duplication and must never remove anything.

_NULL_XML = (
    '<TEXT id="T_NULL" citation="t" BibTeX_citation="@t{t}" copyright="t" '
    'xml:lang="szy" dialect="unknown">'
    '<S id="1"><FORM kindOf="original">∅-sitangah kero-∅ ∅ misa</FORM>'
    '<W id="1-W1"><FORM kindOf="original">∅-sitangah</FORM>'
    '<M id="1-W1-M1"><FORM kindOf="original">∅</FORM></M>'
    '<M id="1-W1-M2"><FORM kindOf="original">sitangah</FORM></M>'
    "</W></S></TEXT>"
)


def test_remove_accents_strips_null_units_from_S_standard_only(tmp_path):
    """Non-copy modes remove null units (∅-, -∅, standalone ∅) from the
    S-level standard FORM before any other transformation; W/M standard
    FORMs and the original tier retain them."""
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(corpus, "n.xml", _NULL_XML)
    proc = _run_standardize(["--remove_accents", "--corpora_path", str(corpus)])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    root = ET.parse(work).getroot()
    assert root.findtext("./S/FORM[@kindOf='standard']") == "sitangah kero misa"
    assert root.findtext("./S/W/FORM[@kindOf='standard']") == "∅-sitangah"
    assert root.findtext("./S/W/M/FORM[@kindOf='standard']") == "∅"
    assert (
        root.findtext("./S/FORM[@kindOf='original']") == "∅-sitangah kero-∅ ∅ misa"
    )


def test_tsv_mode_strips_null_units_from_S_standard(tmp_path):
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(corpus, "n.xml", _NULL_XML)
    tsv = tmp_path / "map.tsv"
    tsv.write_text("original\ttarget\nkero\tkiro\n", encoding="utf-8")
    proc = _run_standardize([
        "--tsv_path", str(tsv),
        "--target_column", "target",
        "--corpora_path", str(corpus),
    ])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    root = ET.parse(work).getroot()
    assert root.findtext("./S/FORM[@kindOf='standard']") == "sitangah kiro misa"
    assert root.findtext("./S/W/FORM[@kindOf='standard']") == "∅-sitangah"
    assert root.findtext("./S/W/M/FORM[@kindOf='standard']") == "∅"


def test_copy_mode_retains_null_units_in_S_standard(tmp_path):
    """--copy is a pure duplication: the standard tier keeps null units."""
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(corpus, "n.xml", _NULL_XML)
    proc = _run_standardize(["--copy", "--corpora_path", str(corpus)])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    root = ET.parse(work).getroot()
    assert (
        root.findtext("./S/FORM[@kindOf='standard']") == "∅-sitangah kero-∅ ∅ misa"
    )


_RECONSTRUCTION_XML = (
    '<TEXT id="T_RECON" citation="t" BibTeX_citation="@t{t}" copyright="t" '
    'xml:lang="trv" dialect="unknown">'
    '<S id="1"><FORM kindOf="original">tgbukuy *-ʔ, *-h, ma *-∅ kero-∅</FORM>'
    "</S></TEXT>"
)


def test_remove_null_units_keeps_asterisked_reconstruction_labels(tmp_path):
    """'*-∅' is a reconstruction label, not a null morpheme.

    The asterisk marks a Neogrammarian reconstruction and the '∅' names the
    reconstructed segment, so the pair is the label's content. Stripping it
    left a bare '*' that means nothing (SEALS33 S25). A real null unit in
    the same sentence must still go, and the reconstruction hyphen must
    survive C012, which skips '∅'-adjacent hyphens.
    """
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(corpus, "r.xml", _RECONSTRUCTION_XML)
    proc = _run_standardize(["--remove_accents", "--corpora_path", str(corpus)])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    root = ET.parse(work).getroot()
    assert (
        root.findtext("./S/FORM[@kindOf='standard']")
        == "tgbukuy *-ʔ, *-h, ma *-∅ kero"
    )


def test_remove_null_units_keeps_asterisked_null_without_hyphen(tmp_path):
    """The guard covers '*∅' as well as '*-∅'."""
    corpus = tmp_path / "corpus"
    xml = (
        '<TEXT id="T_RECON2" citation="t" BibTeX_citation="@t{t}" copyright="t" '
        'xml:lang="trv" dialect="unknown">'
        '<S id="1"><FORM kindOf="original">*∅ ∅ x</FORM></S></TEXT>'
    )
    work = _write_corpus_xml(corpus, "r2.xml", xml)
    proc = _run_standardize(["--remove_accents", "--corpora_path", str(corpus)])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    root = ET.parse(work).getroot()
    assert root.findtext("./S/FORM[@kindOf='standard']") == "*∅ x"
# --- C012: hyphen handling in S-level standard FORM ---------------------------
#
# standardize.py applies C012 to the S-level standard FORM in all modes EXCEPT
# --copy (pure duplication, 2026-08-09 ruling): strip hyphens for languages
# where '-' is not a letter, preserve them for Bunun (bnn) and Thao (ssf).
# Null units are removed by remove_null_units() BEFORE C012 (see the null
# tests above); C012 additionally never strips a '∅'-adjacent hyphen.
# W and M standard FORMs must NOT be touched (they carry morpheme segmentation).
# These tests use --remove_accents as the lightest C012-running mode.


def _write_collection(tmp_path, xml_text: str) -> Path:
    d = tmp_path / "XML"
    d.mkdir(parents=True, exist_ok=True)
    (d / "t.xml").write_text(xml_text, encoding="utf-8")
    return tmp_path


def _std_text(tmp_path):
    tree = ET.parse(tmp_path / "XML" / "t.xml")
    return tree.find(".//S/FORM[@kindOf='standard']").text


AMIS = ('<TEXT id="t" citation="c" copyright="c" xml:lang="ami">'
        '<S id="S1"><FORM kindOf="original">mkan-ku-nhapuy</FORM>'
        '<W id="W1"><M id="M1"><FORM kindOf="original">x</FORM></M></W></S></TEXT>')
BUNUN = ('<TEXT id="t" citation="c" copyright="c" xml:lang="bnn">'
         '<S id="S1"><FORM kindOf="original">ma-baliv-an</FORM>'
         '<W id="W1"><M id="M1"><FORM kindOf="original">x</FORM></M></W></S></TEXT>')
THAO = ('<TEXT id="t" citation="c" copyright="c" xml:lang="ssf">'
        '<S id="S1"><FORM kindOf="original">qa-li-ka-tu</FORM>'
        '<W id="W1"><M id="M1"><FORM kindOf="original">x</FORM></M></W></S></TEXT>')


def test_standardize_strips_hyphens_for_non_letter_language(tmp_path):
    root = _write_collection(tmp_path, AMIS)
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents"])
    assert proc.returncode == 0, proc.stderr
    assert _std_text(root) == "mkankunhapuy"


def test_standardize_preserves_hyphens_for_bunun(tmp_path):
    root = _write_collection(tmp_path, BUNUN)
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents"])
    assert proc.returncode == 0, proc.stderr
    assert _std_text(root) == "ma-baliv-an"


def test_standardize_preserves_hyphens_for_thao(tmp_path):
    root = _write_collection(tmp_path, THAO)
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents"])
    assert proc.returncode == 0, proc.stderr
    assert _std_text(root) == "qa-li-ka-tu"


def test_standardize_hard_remove_strips_bunun(tmp_path):
    root = _write_collection(tmp_path, BUNUN)
    proc = _run_standardize(
        ["--corpora_path", str(root), "--remove_accents", "--hard-remove-segmentation"])
    assert proc.returncode == 0, proc.stderr
    assert _std_text(root) == "mabalivan"


def test_standardize_removes_infix_null_unit_before_C012(tmp_path):
    """An infix null unit ('ka-∅-en') is removed by remove_null_units()
    (one bridging hyphen goes with the marker), then C012 strips the
    remaining segmentation hyphen. Input uses the canonical ∅: glyph
    normalization (ø/Ø → ∅) is clean_xml's job and runs earlier in the
    pipeline; standardize never sees legacy marker glyphs."""
    xml = ('<TEXT id="t" citation="c" copyright="c" xml:lang="ami">'
           '<S id="S1"><FORM kindOf="original">ka-∅-en</FORM>'
           '<W id="W1"><M id="M1"><FORM kindOf="original">x</FORM></M></W></S></TEXT>')
    root = _write_collection(tmp_path, xml)
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents"])
    assert proc.returncode == 0, proc.stderr
    assert _std_text(root) == "kaen"


def test_standardize_leaves_WM_standard_segmentation(tmp_path):
    xml = ('<TEXT id="t" citation="c" copyright="c" xml:lang="ami">'
           '<S id="S1"><FORM kindOf="original">a-b</FORM>'
           '<W id="W1"><FORM kindOf="original">a-b</FORM>'
           '<M id="M1"><FORM kindOf="original">a-b</FORM></M></W></S></TEXT>')
    root = _write_collection(tmp_path, xml)
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents"])
    assert proc.returncode == 0, proc.stderr
    tree = ET.parse(root / "XML" / "t.xml")
    assert tree.find(".//S/FORM[@kindOf='standard']").text == "ab"        # S stripped
    assert tree.find(".//W/FORM[@kindOf='standard']").text == "a-b"       # W kept
    assert tree.find(".//M/FORM[@kindOf='standard']").text == "a-b"       # M kept


# --- C012/C022: warnings CSV --------------------------------------------------
#
# standardize.py must write a standardize_warnings.csv under --corpora_path
# that contains c012 rows for Bunun/Thao hyphens that are preserved and c022
# rows for '*' characters found in the standard FORM.


def _warnings_csv(tmp_path):
    p = tmp_path / "standardize_warnings.csv"
    return p.read_text(encoding="utf-8") if p.exists() else ""


def test_standardize_warns_c012_on_preserved_bunun(tmp_path):
    root = _write_collection(tmp_path, BUNUN)
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents"])
    assert proc.returncode == 0, proc.stderr
    assert "c012" in _warnings_csv(root)


def test_standardize_warns_c022_on_star_in_standard(tmp_path):
    xml = ('<TEXT id="t" citation="c" copyright="c" xml:lang="ami">'
           '<S id="S1"><FORM kindOf="original">ka*en</FORM>'
           '<W id="W1"><M id="M1"><FORM kindOf="original">x</FORM></M></W></S></TEXT>')
    root = _write_collection(tmp_path, xml)
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents"])
    assert proc.returncode == 0, proc.stderr
    assert "c022" in _warnings_csv(root)


def test_standardize_keeps_digit_flanked_hyphen(tmp_path):
    """C012: segmentation hyphens stripped but digit-flanked hyphens kept."""
    xml = ('<TEXT id="t" citation="c" copyright="c" xml:lang="ami">'
           '<S id="S1"><FORM kindOf="original">ka-en 2020-07-31 3:2-5</FORM>'
           '<W id="W1"><M id="M1"><FORM kindOf="original">x</FORM></M></W></S></TEXT>')
    root = _write_collection(tmp_path, xml)
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents"])
    assert proc.returncode == 0, proc.stderr
    assert _std_text(root) == "kaen 2020-07-31 3:2-5"


def test_standardize_skips_c012_for_unsegmented_sentence(tmp_path):
    """C012 must NOT fire on an S with no <M> descendant (e.g. running prose)."""
    xml = ('<TEXT id="t" citation="c" copyright="c" xml:lang="ami">'
           '<S id="S1"><FORM kindOf="original">Proto-Austronesian ka-en</FORM></S></TEXT>')
    root = _write_collection(tmp_path, xml)
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents"])
    assert proc.returncode == 0, proc.stderr
    assert _std_text(root) == "Proto-Austronesian ka-en"


# --- C012: infix brackets (2026-11-08) ---------------------------------------
#
# Infix brackets on a word -- ASCII k<um>a'en (POL-014) or the guillemets a
# source prints, k‹um›a'en -- are segmentation markup, stripped from the
# S-level standard FORM wherever C012 runs, keeping the infix. Where C012 does
# not run (no M tier: running prose), they are left alone.

def _infix_xml(sentence, word="x", lang="ami", with_m=True):
    m = '<M id="M1"><FORM kindOf="original">x</FORM></M>' if with_m else ""
    return ('<TEXT id="t" citation="c" copyright="c" xml:lang="%s">'
            '<S id="S1"><FORM kindOf="original">%s</FORM>'
            '<W id="W1"><FORM kindOf="original">%s</FORM>%s</W></S></TEXT>'
            % (lang, sentence, word, m))


def test_c012_strips_ascii_infix_brackets(tmp_path):
    root = _write_collection(tmp_path, _infix_xml("ka-k&lt;um&gt;a'en-an ni ofad."))
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents"])
    assert proc.returncode == 0, proc.stderr
    assert _std_text(root) == "kakuma'enan ni ofad."


def test_c012_strips_guillemet_infix_brackets(tmp_path):
    root = _write_collection(tmp_path, _infix_xml("q‹um›uni=isu tangi?", lang="ckv"))
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents"])
    assert proc.returncode == 0, proc.stderr
    assert _std_text(root) == "qumuniisu tangi?"


def test_c012_strips_infix_brackets_where_hyphen_is_a_letter(tmp_path):
    """Thao keeps '-' as a letter; its infix brackets still go."""
    root = _write_collection(tmp_path, _infix_xml("masa q&lt;m&gt;aʃiʃi ðaʃuq.", lang="ssf"))
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents"])
    assert proc.returncode == 0, proc.stderr
    assert _std_text(root) == "masa qmaʃiʃi ðaʃuq."


def test_c012_leaves_infix_brackets_in_unsegmented_prose(tmp_path):
    """No M tier (e.g. a Wikipedia article about infixes): untouched."""
    xml = ('<TEXT id="t" citation="c" copyright="c" xml:lang="tay">'
           '<S id="S1"><FORM kindOf="original">say t‹m›aroq cikay</FORM></S></TEXT>')
    root = _write_collection(tmp_path, xml)
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents"])
    assert proc.returncode == 0, proc.stderr
    assert _std_text(root) == "say t‹m›aroq cikay"


def test_c012_infix_brackets_kept_on_word_tier(tmp_path):
    root = _write_collection(tmp_path, _infix_xml("k&lt;um&gt;a'en", word="k&lt;um&gt;a'en"))
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents"])
    assert proc.returncode == 0, proc.stderr
    tree = ET.parse(root / "XML" / "t.xml")
    assert tree.find(".//S/FORM[@kindOf='standard']").text == "kuma'en"
    assert tree.find(".//W/FORM[@kindOf='standard']").text == "k<um>a'en"


def test_c012_leaves_free_standing_angle_brackets(tmp_path):
    """Brackets that do not touch a word are not infix notation."""
    root = _write_collection(tmp_path, _infix_xml("taininia &lt;ahlaina&gt;? a &gt; b"))
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents"])
    assert proc.returncode == 0, proc.stderr
    assert _std_text(root) == "taininia <ahlaina>? a > b"


# --- C012: --segmented-without-m-tier (opt-in, off by default) ----------------
#
# The M tier is C012's proxy for "this sentence is morpheme-segmented". A
# corpus can be segmented and publish no M analysis (MontgomeryTexts,
# Nowbucyang-Truku-Thesis); the flag is the opt-in for that shape. It must
# stay off by default -- an S-level hyphen is not always segmentation.

UNSEGMENTED_AMIS = (
    '<TEXT id="t" citation="c" copyright="c" xml:lang="ami">'
    '<S id="S1"><FORM kindOf="original">na-romoal tangsor</FORM>'
    '<W id="W1"><FORM kindOf="original">na-romoal</FORM></W></S></TEXT>')


def test_segmented_without_m_tier_strips_hyphens_when_asked(tmp_path):
    """With the flag, C012 fires on an M-less S that carries segmentation."""
    root = _write_collection(tmp_path, UNSEGMENTED_AMIS)
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents",
                             "--segmented-without-m-tier"])
    assert proc.returncode == 0, proc.stderr
    assert _std_text(root) == "naromoal tangsor"


def test_segmented_without_m_tier_is_off_by_default(tmp_path):
    """Same input, no flag: the hyphen survives, as it does on main."""
    root = _write_collection(tmp_path, UNSEGMENTED_AMIS)
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents"])
    assert proc.returncode == 0, proc.stderr
    assert _std_text(root) == "na-romoal tangsor"


def test_segmented_without_m_tier_leaves_W_segmentation_alone(tmp_path):
    """C012 is S-level only; the flag does not change that."""
    root = _write_collection(tmp_path, UNSEGMENTED_AMIS)
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents",
                             "--segmented-without-m-tier"])
    assert proc.returncode == 0, proc.stderr
    tree = ET.parse(root / "XML" / "t.xml")
    assert tree.find(".//W/FORM[@kindOf='standard']").text == "na-romoal"


def test_segmented_without_m_tier_still_honours_hyphen_as_letter(tmp_path):
    """Bunun writes '-' as a letter, so the flag must not override C011."""
    xml = ('<TEXT id="t" citation="c" copyright="c" xml:lang="bnn">'
           '<S id="S1"><FORM kindOf="original">ma-baliv-an</FORM></S></TEXT>')
    root = _write_collection(tmp_path, xml)
    proc = _run_standardize(["--corpora_path", str(root), "--remove_accents",
                             "--segmented-without-m-tier"])
    assert proc.returncode == 0, proc.stderr
    assert _std_text(root) == "ma-baliv-an"
    assert "c012" in _warnings_csv(root)


def test_copy_mode_is_pure_duplication_no_C012(tmp_path):
    """--copy performs NO cleaning at all (2026-08-09 ruling): segmentation
    hyphens survive in the S-level standard FORM verbatim. V133/V120 flag
    them SOFT until the corpus is re-standardized with a conversion table."""
    root = _write_collection(tmp_path, AMIS)
    proc = _run_standardize(["--corpora_path", str(root), "--copy"])
    assert proc.returncode == 0, proc.stderr
    assert _std_text(root) == "mkan-ku-nhapuy"



# --- POL-028 variants: the standard tier derives its own (2026-09-09) --------

_VARIANT_XML = (
    '<TEXT id="T_VAR" citation="t" BibTeX_citation="@t{t}" copyright="t" '
    'xml:lang="tay" dialect="unknown">'
    '<S id="1">'
    '<FORM kindOf="original">náku-yakuyab</FORM>'
    '<FORM kindOf="original" ver="alt">áku-yakuyab</FORM>'
    "</S></TEXT>"
)


def _forms(work):
    root = ET.parse(work).getroot()
    return [
        (f.get("kindOf"), f.get("ver"), f.text)
        for f in root.find("./S").findall("FORM")
    ]


@pytest.mark.parametrize("original_variant_first", [False, True])
@pytest.mark.parametrize("standard_order", ["missing", "base-first", "variant-first"])
def test_standard_variant_is_derived_from_the_original_variant(
    tmp_path, original_variant_first, standard_order
):
    """A ver="alt" original gets a ver="alt" standard, transliterated.

    POL-028 (revised 2026-09-09): variants exist for both tiers, and the
    standard tier is derived (POL-002), so its variants are derived too.
    """
    root = ET.fromstring(_VARIANT_XML)
    sentence = root.find("S")
    if original_variant_first:
        base = sentence[0]
        sentence.remove(base)
        sentence.append(base)
    if standard_order != "missing":
        versions = [None, "alt"] if standard_order == "base-first" else ["alt", None]
        for version in versions:
            form = ET.SubElement(sentence, "FORM", kindOf="standard")
            if version is not None:
                form.set("ver", version)
            form.text = "stale"
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(corpus, "v.xml", ET.tostring(root, encoding="unicode"))
    originals = _original_forms(work)
    expected = [
        ("original", None, "náku-yakuyab"),
        ("original", "alt", "áku-yakuyab"),
        ("standard", None, "naku-yakuyab"),
        ("standard", "alt", "aku-yakuyab"),
    ]
    for _ in range(2):
        proc = _run_standardize(["--remove_accents", "--corpora_path", str(corpus)])
        assert proc.returncode == 0, proc.stderr
        assert _original_forms(work) == originals
        assert sorted(_forms(work), key=lambda f: (f[0], f[1] or "")) == expected


def test_variant_without_original_base_cannot_supply_the_standard_base(tmp_path):
    root = ET.fromstring(_VARIANT_XML)
    sentence = root.find("S")
    sentence.remove(sentence[0])
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(corpus, "v.xml", ET.tostring(root, encoding="unicode"))
    before = work.read_bytes()
    proc = _run_standardize(["--copy", "--corpora_path", str(corpus)])
    assert proc.returncode == 1
    assert "no original" in proc.stderr
    assert work.read_bytes() == before


def test_standard_variants_are_regenerated_not_accumulated(tmp_path):
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(corpus, "v.xml", _VARIANT_XML)
    for _ in range(3):
        proc = _run_standardize(
            ["--remove_accents", "--corpora_path", str(corpus)])
        assert proc.returncode == 0, proc.stderr
    kinds = [(k, v) for k, v, _ in _forms(work)]
    assert kinds.count(("standard", "alt")) == 1


def test_surplus_standard_variant_is_removed(tmp_path):
    """A standard variant the original no longer has varies from nothing."""
    xml = (
        '<TEXT id="T_VAR2" citation="t" BibTeX_citation="@t{t}" copyright="t" '
        'xml:lang="tay" dialect="unknown">'
        '<S id="1">'
        '<FORM kindOf="original">naku</FORM>'
        '<FORM kindOf="standard">naku</FORM>'
        '<FORM kindOf="standard" ver="alt">stale</FORM>'
        "</S></TEXT>"
    )
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(corpus, "v.xml", xml)
    proc = _run_standardize(["--remove_accents", "--corpora_path", str(corpus)])
    assert proc.returncode == 0, proc.stderr
    assert ("standard", "alt") not in [(k, v) for k, v, _ in _forms(work)]


def test_legacy_alternate_kindOf_is_left_alone(tmp_path):
    """The deprecated spelling is migration's business, not standardize's."""
    xml = (
        '<TEXT id="T_VAR3" citation="t" BibTeX_citation="@t{t}" copyright="t" '
        'xml:lang="tay" dialect="unknown">'
        '<S id="1">'
        '<FORM kindOf="original">naku</FORM>'
        '<FORM kindOf="alternate">aku</FORM>'
        "</S></TEXT>"
    )
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(corpus, "v.xml", xml)
    proc = _run_standardize(["--remove_accents", "--corpora_path", str(corpus)])
    assert proc.returncode == 0, proc.stderr
    assert ("alternate", None, "aku") in _forms(work)


# --- POL-065: standard_root is derived from original_root ---------------------

def _roots(xml_path: Path) -> list[tuple[str | None, str | None]]:
    return [(s.get("original_root"), s.get("standard_root"))
            for s in ET.parse(xml_path).getroot().iter("S")]


_ROOT_XML = (
    '<TEXT xml:lang="pwn" dialect="Central" dictionary="yes">'
    '<S id="1" original_root="qaɫa"><FORM kindOf="original">ta-qaɫá-n</FORM></S>'
    '<S id="2" original_root="tjakeḍus" standard_root="STALE"><FORM kindOf="original">se-tjakeḍus</FORM></S>'
    '<S id="3" standard_root="ORPHAN"><FORM kindOf="original">qaɫa</FORM></S>'
    '</TEXT>'
)


def test_standard_root_is_converted_like_the_form(tmp_path):
    """The root goes through the same table, accent cleanup and C012 as the FORM;
    a stale standard_root is overwritten; one with no original_root is removed."""
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(corpus, "d.xml", _ROOT_XML)
    tsv = tmp_path / "t.tsv"
    tsv.write_text("original\tstandard\nɫ\tlj\nḍ\tdr\n", encoding="utf-8")
    proc = _run_standardize(["--tsv_path", str(tsv), "--corpora_path", str(corpus),
                             "--segmented-without-m-tier"])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    assert _standard_forms(work) == ["taqaljan", "setjakedrus", "qalja"]
    assert _roots(work) == [("qaɫa", "qalja"), ("tjakeḍus", "tjakedrus"), (None, None)]


def test_standard_root_in_copy_mode_is_a_copy(tmp_path):
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(corpus, "d.xml", _ROOT_XML)
    proc = _run_standardize(["--copy", "--corpora_path", str(corpus)])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    assert _roots(work) == [("qaɫa", "qaɫa"), ("tjakeḍus", "tjakeḍus"), (None, None)]


def test_no_root_attribute_is_invented(tmp_path):
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(
        corpus, "p.xml",
        '<TEXT xml:lang="pwn" dialect="Central"><S id="1"><FORM kindOf="original">qaɫa</FORM></S></TEXT>')
    proc = _run_standardize(["--copy", "--corpora_path", str(corpus)])
    assert proc.returncode == 0
    assert _roots(work) == [(None, None)]


# --- POL-067: the standard FORM mirrors the original FORM's subdialect ----------

def _subdialects(xml_path: Path) -> list[tuple[str, str | None, str | None]]:
    return [(f.get("kindOf"), f.get("ver"), f.get("subdialect"))
            for f in ET.parse(xml_path).getroot().iter("FORM")]


def test_standard_form_gets_the_original_subdialect(tmp_path):
    """New standard FORMs, their variants, and an existing standard FORM with a
    stale value all end up with the original's subdialect."""
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(
        corpus, "d.xml",
        '<TEXT xml:lang="pwn" dialect="unknown">'
        '<S id="1"><FORM kindOf="original" subdialect="W">kitsia</FORM>'
        '<FORM kindOf="original" ver="alt" subdialect="W">kaitsia</FORM></S>'
        '<S id="2"><FORM kindOf="original" subdialect="OD">lautia</FORM>'
        '<FORM kindOf="standard" subdialect="STALE">x</FORM></S>'
        '<S id="3"><FORM kindOf="original">qaɫa</FORM>'
        '<FORM kindOf="standard" subdialect="STALE">x</FORM></S>'
        '</TEXT>')
    proc = _run_standardize(["--copy", "--corpora_path", str(corpus)])
    assert proc.returncode == 0, f"stderr: {proc.stderr}"
    assert _subdialects(work) == [
        ("original", None, "W"), ("original", "alt", "W"), ("standard", None, "W"), ("standard", "alt", "W"),
        ("original", None, "OD"), ("standard", None, "OD"),
        ("original", None, None), ("standard", None, None),
    ]


def test_no_subdialect_is_invented(tmp_path):
    corpus = tmp_path / "corpus"
    work = _write_corpus_xml(
        corpus, "p.xml",
        '<TEXT xml:lang="pwn" dialect="Central"><S id="1"><FORM kindOf="original">qaɫa</FORM></S></TEXT>')
    proc = _run_standardize(["--copy", "--corpora_path", str(corpus)])
    assert proc.returncode == 0
    assert _subdialects(work) == [("original", None, None), ("standard", None, None)]

