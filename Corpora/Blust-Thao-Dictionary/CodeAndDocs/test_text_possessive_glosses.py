"""add_text_possessive_glosses.py: the published texts carry a standard gloss on exactly the possessive words its
table names, other glosses of the same forms are untouched, and it refuses input it was not written for."""
import collections
import csv
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
XML_DIR = ROOT / "XML" / "Thao"
SCRIPT = ROOT / "CodeAndDocs" / "add_text_possessive_glosses.py"
TABLE = ROOT / "CodeAndDocs" / "text_possessive_glosses.tsv"
sys.path.insert(0, str(ROOT / "CodeAndDocs"))
from add_text_possessive_glosses import key_form  # noqa: E402


def table_rows():
    with open(TABLE, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def text_words():
    for path in sorted(XML_DIR.glob("blust_2003_thao_text_*.xml")):
        for word in ET.parse(path).getroot().iter("W"):
            form = word.find('FORM[@kindOf="original"]')
            glosses = {t.get("kindOf") or "original": t.text for t in word.findall("TRANSL")}
            yield key_form(form.text if form is not None else ""), glosses


class TextPossessiveGlossesTests(unittest.TestCase):
    def test_table_is_the_fifteen_possessive_words(self):
        rows = table_rows()
        self.assertEqual(len(rows), 8)
        self.assertEqual(sum(int(r["count"]) for r in rows), 15)
        self.assertTrue(all(r["standard"].endswith(".POSS") and r["basis"] for r in rows))

    def test_published_texts_carry_each_row_the_stated_number_of_times(self):
        have = collections.Counter()
        for form, glosses in text_words():
            if (glosses.get("standard") or "").endswith("POSS"):
                have[(form, glosses["original"], glosses["standard"])] += 1
        want = collections.Counter({(r["form"], r["gloss"], r["standard"]): int(r["count"]) for r in table_rows()})
        self.assertEqual(have, want)

    def test_other_glosses_of_the_same_forms_have_no_standard_gloss(self):
        named = {(r["form"], r["gloss"]) for r in table_rows()}
        forms = {r["form"] for r in table_rows()}
        others = [(form, glosses) for form, glosses in text_words()
                  if form in forms and (form, glosses.get("original")) not in named]
        self.assertTrue(others, "expected the forms to occur with other glosses too (cicu 'he')")
        self.assertEqual([o for o in others if "standard" in o[1]], [])

    def test_refuses_a_count_that_does_not_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            for path in XML_DIR.glob("blust_2003_thao_text_*.xml"):
                text = path.read_text(encoding="utf-8")
                # undo the published standard glosses so the table applies afresh
                out = []
                for line in text.split("\n"):
                    if 'kindOf="standard">' in line and "POSS</TRANSL>" in line:
                        continue
                    out.append(line)
                (Path(tmp) / path.name).write_text("\n".join(out), encoding="utf-8")
            bad = Path(tmp) / "table.tsv"
            bad.write_text(TABLE.read_text(encoding="utf-8").replace("cicu\this\t3SG.POSS\t5", "cicu\this\t3SG.POSS\t4"),
                           encoding="utf-8")
            before = {p.name: p.read_bytes() for p in Path(tmp).glob("*.xml")}
            run = subprocess.run([sys.executable, str(SCRIPT), "--path", tmp, "--table", str(bad)],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("REFUSED cicu 'his': 5 words in the texts, the table says 4", run.stderr)
            self.assertEqual(before, {p.name: p.read_bytes() for p in Path(tmp).glob("*.xml")})
            good = subprocess.run([sys.executable, str(SCRIPT), "--path", tmp], capture_output=True, text=True)
            self.assertEqual(good.returncode, 0, good.stderr)
            self.assertIn("15 standard glosses", good.stdout)

    def test_refuses_words_already_glossed(self):
        with tempfile.TemporaryDirectory() as tmp:
            for path in XML_DIR.glob("blust_2003_thao_text_*.xml"):
                shutil.copy(path, Path(tmp) / path.name)
            run = subprocess.run([sys.executable, str(SCRIPT), "--path", tmp], capture_output=True, text=True)
            self.assertEqual(run.returncode, 1)
            self.assertIn("already has a standard gloss", run.stderr)


if __name__ == "__main__":
    unittest.main()
