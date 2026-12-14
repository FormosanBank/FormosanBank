#!/usr/bin/env python3
"""Mark ePark's word lists and move each lesson's vocabulary into a word-list file.

ePark publishes some of its word lists as files of their own and others inside the
lesson files, after (or among) the lesson's sentences. A word list is a file whose
TEXT carries dictionary="yes", and a word list and the sentences it came with go in
separate files. This step, run on the built XML (Final_XML/ or XML/):

  * marks every file of xue_xi_ci_biao_learning_vocabulary (學習詞表) as a word list;
  * in five lesson sections, moves the rows the source itself marks as vocabulary
    into <Dialect>_<Language>_vocabulary.xml beside the lesson file, marked:
      - sheng_huo_hui_hua_pian_daily_conversation (生活會話篇),
        yue_du_shu_xie_pian_reading_writing (閱讀書寫篇),
        wen_hua_pian_cultural_section (文化篇): a row is vocabulary when its line
        in the source CSV (ePark_2/<section>/<edition> <name>.csv; the S id is the
        line number) has a word-audio link (".../word/..." or "..._V<n>.mp3");
      - ju_xing_pian_guo_zhong_sentence_patterns_junior_high (句型篇國中),
        ju_xing_pian_gao_zhong_sentence_patterns_senior_high (句型篇高中): a row is
        vocabulary when its source item (ePark_3/<section>/xml/<edition>/<file>.xml,
        S id "<file>_<autoId>") has typeId 1, "word";
  * gives a word-list entry bound="yes" when its original FORM begins or ends with a
    hyphen or is wholly in angle brackets (an affix ePark lists as vocabulary).

A moved record keeps its id and content; the new file copies the lesson file's TEXT
attributes, with "_vocabulary" added to its id. The step is idempotent: a second run
changes nothing.

    python split_word_lists.py --xml-dir ../XML
"""
from __future__ import annotations

import argparse
import copy
import csv
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

from lxml import etree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from epark_dialects import edition_names  # noqa: E402

VOCABULARY = "xue_xi_ci_biao_learning_vocabulary"
CSV_SECTIONS = {
    "sheng_huo_hui_hua_pian_daily_conversation": "生活會話篇",
    "yue_du_shu_xie_pian_reading_writing": "閱讀書寫篇",
    "wen_hua_pian_cultural_section": "文化篇",
}
ITEM_SECTIONS = {
    "ju_xing_pian_guo_zhong_sentence_patterns_junior_high": "1.句型篇國中",
    "ju_xing_pian_gao_zhong_sentence_patterns_senior_high": "2.句型篇高中",
}
WORD_AUDIO = re.compile(r"/word/|_V\d+\.mp3$")
SUFFIX = "_vocabulary"


def is_bound(sentence) -> bool:
    for form in sentence.findall("FORM"):
        if form.get("kindOf") == "original" and form.get("ver") is None:
            text = "".join(form.itertext()).strip()
            return text.startswith("-") or text.endswith("-") or (
                text.startswith("<") and text.endswith(">"))
    return False


def mark(root) -> None:
    root.set("dictionary", "yes")
    for sentence in root.findall("S"):
        if is_bound(sentence):
            sentence.set("bound", "yes")


TEXT_NODE = re.compile(r">([^<]*)<")


def write(tree_root, path: Path, frame: tuple[str, str, bool]) -> None:
    declaration, ending, quot = frame
    body = etree.tostring(tree_root, encoding="unicode")
    if quot:   # keep the file's own spelling of " in text as &quot;
        body = TEXT_NODE.sub(lambda m: ">" + m.group(1).replace('"', "&quot;") + "<", body)
    path.write_text(declaration + "\n" + body + ending, encoding="utf-8")


def frame_of(path: Path) -> tuple[str, str, bool]:
    """How the file is written, kept as found: its XML declaration line, whether it
    ends with a line break, and whether it spells " in text as &quot; (some ePark
    files were written by a library that does; lxml would write a bare ")."""
    text = path.read_text(encoding="utf-8")
    first = text.split("\n", 1)[0]
    declaration = first if first.startswith("<?xml") else "<?xml version='1.0' encoding='UTF-8'?>"
    quot = any("&quot;" in m.group(1) for m in TEXT_NODE.finditer(text))
    return declaration, "\n" if text.endswith("\n") else "", quot


def edition_of(path: Path, editions: dict[str, str]) -> str:
    edition = editions.get(path.stem)
    if edition is None:
        raise SystemExit(f"{path}: no ePark edition is named {path.stem!r}")
    return edition


def csv_word_rows(section: str, edition: str) -> set[int]:
    matches = sorted((HERE / "ePark_2" / section).glob(f"{edition} *.csv"))
    if len(matches) != 1:
        raise SystemExit(f"ePark_2/{section}: expected one CSV for edition {edition}, found {len(matches)}")
    with matches[0].open(encoding="utf-8") as handle:
        return {i for i, row in enumerate(csv.reader(handle)) if row and WORD_AUDIO.search(row[-1])}


def item_word_keys(section: str) -> set[str]:
    keys = set()
    for path in sorted((HERE / "ePark_3" / section / "xml").glob("*/*.xml")):
        for item in ET.parse(path).getroot().iter("item"):
            if item.findtext("typeId") == "1":
                keys.add(f"{path.stem}_{item.findtext('autoId')}")
    return keys


def split_file(path: Path, is_word, stats: dict) -> None:
    target = path.with_name(path.stem + SUFFIX + ".xml")
    frame = frame_of(path)
    root = etree.parse(str(path)).getroot()
    words = [s for s in root.findall("S") if is_word(s)]
    if not words:
        stats["lesson files with no vocabulary left"] = stats.get("lesson files with no vocabulary left", 0) + 1
        return
    if target.exists():
        raise SystemExit(f"{path}: {len(words)} vocabulary rows remain but {target.name} already exists")
    # Whitespace: an element's tail travels with it, so after the move each file's
    # last child gets the tail that closed the original file (the line break before
    # </TEXT>), and every other child keeps the indentation it had.
    if len(words) == len(root):
        raise SystemExit(f"{path}: every row is vocabulary; nothing would be left of the lesson file")
    closing = root[-1].tail
    inner = root.text                    # the indentation before each <S>
    new = etree.Element("TEXT", attrib=dict(root.attrib), nsmap=root.nsmap)
    new.set("id", root.get("id") + SUFFIX)
    new.text = root.text
    for sentence in words:
        root.remove(sentence)
        moved = copy.deepcopy(sentence)
        moved.tail = inner
        new.append(moved)
    new[-1].tail = closing
    if len(root):
        root[-1].tail = closing
    mark(new)
    write(root, path, frame)
    write(new, target, frame)
    stats["records moved"] = stats.get("records moved", 0) + len(words)
    stats["word-list files written"] = stats.get("word-list files written", 0) + 1


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--xml-dir", type=Path, default=HERE.parent / "XML")
    args = parser.parse_args()
    xml_dir = args.xml_dir.resolve()
    editions = {name.strip("_"): number for number, name in edition_names().items()}
    stats: dict[str, int] = {}

    for path in sorted((xml_dir / VOCABULARY).glob("*/*.xml")):
        frame = frame_of(path)
        root = etree.parse(str(path)).getroot()
        if root.get("dictionary") == "yes":
            continue
        mark(root)
        write(root, path, frame)
        stats["learning-vocabulary files marked"] = stats.get("learning-vocabulary files marked", 0) + 1

    for section, source in CSV_SECTIONS.items():
        for path in sorted((xml_dir / section).glob("*/*.xml")):
            if path.stem.endswith(SUFFIX):
                continue
            rows = csv_word_rows(source, edition_of(path, editions))
            split_file(path, lambda s, rows=rows: int(re.match(r"\d+", s.get("id")).group()) in rows, stats)

    for section, source in ITEM_SECTIONS.items():
        keys = item_word_keys(source)
        for path in sorted((xml_dir / section).glob("*/*.xml")):
            if path.stem.endswith(SUFFIX):
                continue
            split_file(path, lambda s: "_".join(s.get("id").split("_")[:2]) in keys, stats)

    for key in sorted(stats):
        print(f"{key}: {stats[key]}")


if __name__ == "__main__":
    main()
