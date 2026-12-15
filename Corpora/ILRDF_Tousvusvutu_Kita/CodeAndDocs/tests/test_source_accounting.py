"""Every source block is accounted for: in the XML, or left out with a reason.

The source is the committed e-book text, CodeAndDocs/Source/blocks.jsonl
(20,223 blocks). How a block counts as "in the XML" is written out in
scripts/source_accounting.py. Every block that is not in the XML must be a row
of Metadata/left_out_source_blocks.csv with its text and a reason, and a row
whose decision is "left out" must quote the maintainer's ruling. Rows whose
decision is "open" are waiting for an answer; test_no_open_decisions fails
until none is left.
"""
from __future__ import annotations

import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "CodeAndDocs/scripts"))

import source_accounting  # noqa: E402

LEFT_OUT = ROOT / "CodeAndDocs/Metadata/left_out_source_blocks.csv"


def left_out_rows() -> dict[str, dict]:
    with LEFT_OUT.open(encoding="utf-8", newline="") as handle:
        return {row["block_id"]: row for row in csv.DictReader(handle)}


class SourceAccountingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.blocks = {b["block_id"]: b for b in source_accounting.source_blocks()}
        cls.status = source_accounting.classify()
        cls.rows = left_out_rows()

    def test_source_has_the_extent_its_manifest_states(self) -> None:
        manifest = json.loads((ROOT / "CodeAndDocs/Source/manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(self.blocks), manifest["source_blocks"])
        counts: dict[str, int] = {}
        for block in self.blocks.values():
            counts[block["issue_id"]] = counts.get(block["issue_id"], 0) + 1
        self.assertEqual(counts, manifest["issue_block_counts"])

    def test_every_block_missing_from_the_xml_is_listed(self) -> None:
        missing = sorted(b for b, s in self.status.items() if s == "missing")
        unlisted = [b for b in missing if b not in self.rows]
        self.assertEqual(len(unlisted), 0, f"{len(unlisted)} source blocks neither in the XML nor listed: "
                         + "; ".join(f"{b} {self.blocks[b]['clean_text'][:50]!r}" for b in unlisted[:15]))

    def test_listed_blocks_are_still_missing(self) -> None:
        # A listed block the XML now carries is a stale row: delete it (or the
        # build has started emitting something the list says is left out).
        stale = [b for b, row in self.rows.items() if row["decision"] != "in XML" and self.status.get(b) != "missing"]
        self.assertEqual(len(stale), 0, f"{len(stale)} listed blocks are no longer missing: {stale[:15]}")

    def test_rows_match_the_source(self) -> None:
        unknown = [b for b in self.rows if b not in self.blocks]
        self.assertFalse(unknown, f"not source blocks: {unknown[:10]}")
        drifted = [b for b, row in self.rows.items() if b in self.blocks and row["text"] != self.blocks[b]["clean_text"]]
        self.assertFalse(drifted, f"text differs from the source: {drifted[:10]}")

    def test_every_left_out_row_has_a_reason_and_a_ruling(self) -> None:
        bad = []
        for b, row in self.rows.items():
            if row["decision"] == "open":
                continue
            if not row["reason"].strip():
                bad.append(f"{b}: no reason")
            if row["decision"] == "left out" and row["kind"] != "no-words" and not row["maintainer_words"].strip():
                bad.append(f"{b}: no ruling quoted")
        self.assertFalse(bad, "; ".join(bad[:15]))

    def test_no_open_decisions(self) -> None:
        open_rows = [b for b, row in self.rows.items() if row["decision"] == "open"]
        self.assertEqual(len(open_rows), 0, f"{len(open_rows)} left-out blocks still wait for a decision (cards "
                         + ", ".join(sorted({self.rows[b]['card'] for b in open_rows})) + ")")


class MatchingTest(unittest.TestCase):
    def test_pieces_split_scripts_blanks_and_answer_keys(self) -> None:
        self.assertEqual(source_accounting.pieces("Ans:1.pitasaw 2.niRaybautan"), ["pitasaw", "niraybautan"])
        self.assertEqual(source_accounting.pieces("keynapo/pinapo o ya?"), ["keynapo", "pinapooya"])
        self.assertEqual(source_accounting.pieces("e’e __________ sikopingila"), ["ee", "sikopingila"])
        self.assertEqual(source_accounting.pieces("詞根 cisal"), ["詞根", "cisal"])
        self.assertEqual(source_accounting.pieces("pitasaw1"), ["pitasaw"])
        self.assertEqual(source_accounting.pieces("44"), [])

    def test_tsou_barred_u_matches_plain_u(self) -> None:
        self.assertEqual(source_accounting.norm("tʉtʉʉkca"), source_accounting.norm("tutuukca"))

    def test_a_line_whose_words_occur_elsewhere_is_still_caught(self) -> None:
        # The Truku Chinese line "Nahaisulan 李昕，回鄉投入長照服務，" (toxsvxsvxtx02_p012_b019) was
        # dropped by the extraction and caught here although "Humhum" and "Nahaisulan" occur
        # elsewhere in issue 2; it is now restored (card acc-zho-line) and found.
        status = source_accounting.classify()
        self.assertEqual(status["toxsvxsvxtx02_p012_b019"], "text")
        # The issue 2 cover's Tsou line is left out (card acc-cover-tsvt2), though mav’ov’o and e’e
        # occur in issue 2's Tsou text.
        self.assertEqual(status["toxsvxsvxtx02_p001_b003"], "missing")


if __name__ == "__main__":
    unittest.main()
