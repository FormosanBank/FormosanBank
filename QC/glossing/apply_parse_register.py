#!/usr/bin/env python3
"""Apply a corpus's parse register: the rows that change how a word is cut into morphemes.

Maintainer, 2026-12-30: "for now we're going to have to edit the original tier and then let it percolate through
standardization. This should be through a separate register. This mechanism needs to be documented with a policy
(the policy to use this special register when changing the parse itself)."

A source sometimes writes a word uncut that the same language's data cuts elsewhere (NTU Kanakanavu ``umara``
'take.AF' beside ``um-ara`` 'AF-take'), or cuts it in a different place. FormosanBank's layout gives a word one set
of morphemes for both tiers, so the cut cannot be changed in the standard tier alone. Until the layout allows that
(see the policy "Changing how a word is cut into morphemes" in POLICIES.md), the change is a row of
``Glossing/ParseRegister/<Corpus>.tsv``:

    file                the XML file, relative to the corpus's XML/ folder
    element             the id of the W element
    form_expected       the word as the build writes it before this step (original tier)
    form                the word as it is to be written, with its cut marks (- = ~ and <infix>)
    gloss_expected_eng  the word's English gloss before this step ('' if the word has none)
    gloss_eng           the English gloss to write, cut the same way as ``form``
    gloss_expected_zho  the same for the Chinese gloss
    gloss_zho
    basis               the ruling in the maintainer's words, or the counts that support the row

The step runs inside the corpus's build, on the original tier, BEFORE standardization: the standard forms, the
phonology and the standard glosses are then made from the new cut by the usual tools. For each row it

  * checks that the word and its glosses are what the row expects (punctuation that the build has not yet taken off
    the end of the word is carried over to the new form);
  * writes the new word and glosses;
  * replaces the word's morphemes with one per piece of the new form, each with its form and its piece of each gloss
    (skipped with ``--no-morphemes``, for a corpus whose build makes the morpheme tier from the word afterwards);
  * records what the source wrote in the ``notes`` of the word's FORM.

If any row does not match (no such file or word, a form or gloss that differs from what the row expects, a word that
already has a standard tier, or a form and gloss that are not cut into the same number of pieces) nothing is written
and the exit status is 1, with the rows named.

    python QC/glossing/apply_parse_register.py --path <the corpus's XML folder> \\
        --registry Glossing/ParseRegister/<Corpus>.tsv --write

``--prefix Stories/`` applies only the rows whose ``file`` starts with that text and looks for the rest of the path
under ``--path`` (for a build that makes each subcorpus in its own folder). Without ``--write`` it checks and reports.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

XMLLANG = "{http://www.w3.org/XML/1998/namespace}lang"
LANGS = ("eng", "zho")
COLUMNS = ["file", "element", "form_expected", "form", "gloss_expected_eng", "gloss_eng",
           "gloss_expected_zho", "gloss_zho", "basis"]
TRAILING = re.compile(r"[.,?!;:\"”’]+$")
ET.register_namespace("xml", "http://www.w3.org/XML/1998/namespace")


def load_registry(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE)
        if reader.fieldnames != COLUMNS:
            raise SystemExit(f"{path}: columns must be {COLUMNS}, found {reader.fieldnames}")
        rows = list(reader)
    seen = set()
    for n, row in enumerate(rows, start=2):
        if not all(row[c] for c in ("file", "element", "form_expected", "form", "basis")):
            raise SystemExit(f"{path} line {n}: file, element, form_expected, form and basis must not be empty")
        for lang in LANGS:
            if bool(row[f"gloss_expected_{lang}"]) != bool(row[f"gloss_{lang}"]):
                raise SystemExit(f"{path} line {n}: gloss_expected_{lang} and gloss_{lang} must both be filled or both empty")
        key = (row["file"], row["element"])
        if key in seen:
            raise SystemExit(f"{path} line {n}: a second row for {row['element']}")
        seen.add(key)
    return rows


def pieces(text: str) -> list[tuple[str, str]]:
    """The pieces of a cut word or gloss, in the order the morphemes are written, each with its kind:
    'infix' for <x>, 'clitic' for a piece after =, 'plain' otherwise. The parts of a root around an infix are one
    piece, and the infix comes before it: k<em>an -> [('infix', 'em'), ('plain', 'kan')]."""
    out: list[tuple[str, str]] = []
    for chunk in re.split(r"(?<=.)(?=[-=~])|(?<=[-=~])", text):
        if chunk in "-~":
            continue
        if chunk == "=":
            out.append(("=", ""))
            continue
        infixes = re.findall(r"<([^<>]*)>", chunk)
        root = re.sub(r"<[^<>]*>", "", chunk)
        out.extend(("infix", x) for x in infixes)
        if root:
            out.append(("plain", root))
    merged: list[tuple[str, str]] = []
    clitic = False
    for kind, value in out:
        if kind == "=":
            clitic = True
            continue
        merged.append(("clitic" if clitic and kind == "plain" else kind, value))
        clitic = False
    return merged


def morpheme_form(kind: str, value: str) -> str:
    return f"-{value}-" if kind == "infix" else f"={value}" if kind == "clitic" else value


def original(element: ET.Element, tag: str, lang: str | None = None) -> list[ET.Element]:
    """The element's own original-tier children of this tag: kindOf='original', or no kindOf, and no ver."""
    return [c for c in element.findall(tag)
            if c.get("kindOf") in (None, "original") and c.get("ver") is None
            and (lang is None or c.get(XMLLANG) == lang)]


def apply_row(word: ET.Element, row: dict, make_morphemes: bool) -> str | None:
    """Change one word in place. Returns an error text, or None."""
    if any(c.get("kindOf") == "standard" for c in word.iter()):
        return "the word already has a standard tier: this step runs before standardization"
    forms = original(word, "FORM")
    if len(forms) != 1 or len(forms[0]):
        return f"{len(forms)} original FORMs, or a FORM that holds an element"
    form = forms[0]
    text = (form.text or "").strip()
    tail = ""
    if text != row["form_expected"]:
        m = TRAILING.search(text)
        if not (m and text[:m.start()] == row["form_expected"]):
            return f"the word is {text!r}, not {row['form_expected']!r}"
        tail = m.group(0)
    new_pieces = pieces(row["form"])
    glosses, was = {}, [f"{row['form_expected']}"]
    for lang in LANGS:
        expected = row[f"gloss_expected_{lang}"]
        found = original(word, "TRANSL", lang)
        if not expected:
            if found:
                return f"the word has a {lang} gloss ({(found[0].text or '')!r}) and the row expects none"
            continue
        if len(found) != 1 or len(found[0]) or (found[0].text or "").strip() != expected:
            got = [(t.text or "") for t in found]
            return f"the {lang} gloss is {got!r}, not {expected!r}"
        gloss_pieces = pieces(row[f"gloss_{lang}"])
        if make_morphemes and [k for k, _ in gloss_pieces] != [k for k, _ in new_pieces]:
            return (f"{row['form']!r} and its {lang} gloss {row[f'gloss_{lang}']!r} are not cut the same way "
                    f"({len(new_pieces)} and {len(gloss_pieces)} pieces, or a different kind of cut)")
        glosses[lang] = (found[0], gloss_pieces)
        was.append(f"{lang} {expected}")
    form.text = row["form"] + tail
    note = "source writes this word " + "; ".join(was)
    form.set("notes", f"{form.get('notes')}; {note}" if form.get("notes") else note)
    for lang, (element, _) in glosses.items():
        element.text = row[f"gloss_{lang}"]
    if not make_morphemes:
        return None
    old = word.findall("M")
    # morpheme ids go on as the word's first morpheme id did (…M0, …m01); a word with none is numbered <word id>M0, M1
    first = re.search(r"^(.*?)(\d+)$", old[0].get("id") or "") if old else None
    stem, start, width = (first.group(1), int(first.group(2)), len(first.group(2))) if first else (f"{word.get('id')}M", 0, 1)
    for m in old:
        word.remove(m)
    indent = (word[-1].tail if len(word) else None)
    for n, (kind, value) in enumerate(new_pieces):
        m = ET.SubElement(word, "M", {"id": f"{stem}{start + n:0{width}d}"})
        f = ET.SubElement(m, "FORM", {"kindOf": "original"} if form.get("kindOf") else {})
        f.text = morpheme_form(kind, value)
        for lang, (element, gloss_pieces) in glosses.items():
            t = ET.SubElement(m, "TRANSL", {XMLLANG: lang, **({"kindOf": "original"} if element.get("kindOf") else {})})
            t.text = gloss_pieces[n][1]
        m.tail = indent
    return None


def apply_rows(xml_root: Path, rows: list[dict], prefix: str = "", make_morphemes: bool = True):
    trees: dict[Path, ET.ElementTree] = {}
    index: dict[Path, dict[str, list[ET.Element]]] = {}
    errors: list[str] = []
    done = 0
    for n, row in enumerate(rows, start=2):
        if not row["file"].startswith(prefix):
            continue
        where = f"line {n} ({row['element']})"
        path = xml_root / row["file"][len(prefix):]
        if path not in trees:
            if not path.is_file():
                errors.append(f"{where}: no file {row['file']}")
                continue
            trees[path] = ET.parse(path)
            by_id: dict[str, list[ET.Element]] = {}
            for el in trees[path].iter("W"):
                by_id.setdefault(el.get("id"), []).append(el)
            index[path] = by_id
        hits = index[path].get(row["element"], [])
        if len(hits) != 1:
            errors.append(f"{where}: {len(hits)} W elements with this id")
            continue
        error = apply_row(hits[0], row, make_morphemes)
        if error:
            errors.append(f"{where}: {error}")
        else:
            done += 1
    return trees, errors, done


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--path", required=True, help="the folder the row's file paths are under")
    ap.add_argument("--registry", required=True, help="Glossing/ParseRegister/<Corpus>.tsv")
    ap.add_argument("--prefix", default="", help="apply only rows whose file starts with this, and drop it from the path")
    ap.add_argument("--no-morphemes", action="store_true",
                    help="change the word and its glosses only; the corpus's build makes the morphemes afterwards")
    ap.add_argument("--write", action="store_true", help="write the changes (default: check and report only)")
    args = ap.parse_args(argv)

    rows = load_registry(Path(args.registry))
    trees, errors, done = apply_rows(Path(args.path), rows, args.prefix, not args.no_morphemes)
    if errors:
        print("apply_parse_register: STOP, these rows do not match the data; nothing written:", file=sys.stderr)
        for e in errors:
            print("  " + e, file=sys.stderr)
        return 1
    if args.write:
        for path, tree in trees.items():
            tree.write(path, encoding="UTF-8", xml_declaration=True)
    print(f"apply_parse_register: {'WROTE' if args.write else 'checked (not written)'} {done} words "
          f"in {len(trees)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
