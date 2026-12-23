"""correct_text_glosses.py: the published texts carry exactly its three standard-tier glosses, and it refuses input
it was not written for."""
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
XML_DIR = ROOT / "XML" / "Thao"
SCRIPT = ROOT / "CodeAndDocs" / "correct_text_glosses.py"
EXPECTED = {
    "blust-text-t02-s025-w032": [("original", "was-seen"), ("standard", "those")],
    "blust-text-t02-s026-w002": [("original", "(when)"), ("standard", "was-seen")],
    "blust-text-t02-s026-w003": [("original", "was-seen"), ("standard", "those")],
}


class CorrectTextGlossesTests(unittest.TestCase):
    def test_published_texts_carry_exactly_the_three_corrections(self):
        found = {}
        for path in sorted(XML_DIR.glob("blust_2003_thao_text_*.xml")):
            for word in ET.parse(path).getroot().iter("W"):
                if word.find('TRANSL[@kindOf="standard"]') is not None:
                    found[word.get("id")] = [(t.get("kindOf"), t.text) for t in word.findall("TRANSL")]
        # the possessive words of text_possessive_glosses.tsv carry a standard gloss too (their own test:
        # test_text_possessive_glosses.py); every other standard gloss must be one of the three corrections
        possessive = {i for i, glosses in found.items() if glosses[1][1].endswith("POSS")}
        self.assertEqual({i: g for i, g in found.items() if i not in possessive}, EXPECTED)

    def test_refuses_a_word_already_corrected(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(XML_DIR / "blust_2003_thao_text_02.xml", Path(tmp) / "blust_2003_thao_text_02.xml")
            run = subprocess.run([sys.executable, str(SCRIPT), "--path", tmp], capture_output=True, text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("REFUSED", run.stderr)


if __name__ == "__main__":
    unittest.main()
