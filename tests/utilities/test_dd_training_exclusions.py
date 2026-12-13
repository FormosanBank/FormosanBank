"""training_exclusions.tsv: labelled files the dialect detector must not train on."""
import fnmatch
from pathlib import Path

import pytest

from QC.utilities.dialect_detector.data import (
    iter_labeled_documents, load_training_exclusions,
)

REPO = Path(__file__).resolve().parents[2]
CORP = REPO / "Corpora"
NTU = CORP / "NTU_Paiwan_ASR" / "XML"


def _write(root: Path, rel: str, dialect: str):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f'<TEXT xml:lang="pwn" dialect="{dialect}">'
                 f'<S id="1"><FORM kindOf="standard">lala</FORM></S></TEXT>',
                 encoding="utf-8")


def test_matching_files_are_left_out_with_a_warning(tmp_path):
    _write(tmp_path, "C/XML/read_1.xml", "Eastern")
    _write(tmp_path, "C/XML/talk_1.xml", "Eastern")
    with pytest.warns(RuntimeWarning, match="1 labelled file"):
        docs, _ = iter_labeled_documents(tmp_path, "pwn", exclusions=["C/XML/read_*.xml"])
    assert [d.path.name for d in docs] == ["talk_1.xml"]


def test_the_shipped_list_parses_and_every_row_has_a_reason():
    pats = load_training_exclusions()
    assert pats, "training_exclusions.tsv is missing or empty"
    tsv = Path(load_training_exclusions.__defaults__[0])
    rows = tsv.read_text(encoding="utf-8").splitlines()[1:]
    assert all(len(r.split("\t")) == 2 and r.split("\t")[1].strip() for r in rows)


@pytest.mark.skipif(not NTU.exists(), reason="NTU_Paiwan_ASR not present")
def test_patterns_match_every_ntu_asr_file():
    # Maintainer 2026-12-13: NTU ASR is excluded from dialect training as a whole
    # (its dialect attribute is the speaker's, not the text's); it stays in the
    # language-detection training set, which does not apply this list.
    files = {p.relative_to(CORP).as_posix() for p in NTU.rglob("*.xml")}
    pats = [p for p in load_training_exclusions() if p.startswith("NTU_Paiwan_ASR/")]
    matched = {f for f in files if any(fnmatch.fnmatchcase(f, pat) for pat in pats)}
    assert files, "no NTU_Paiwan_ASR files found; has the corpus layout changed?"
    assert matched == files, sorted(files - matched)[:10]
