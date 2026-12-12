"""Keep the source's spelling variants that standardization makes identical.

The dictionary sometimes lists the same word twice with the same definition,
spelled differently, where the difference disappears in the standard tier
(mostly o/u: `cinco` / `cincu` 珍珠). The shared duplicate remover compares the
standard tier, so it would delete the second record and its spelling with it.
Maintainer, 2026-12-12: "These spelling variants that end up being identical on
the standard tier should end up as spelling variants on the original tier, using
the spelling variant tier procedure."

Run after standardize and add_phonology and before the duplicate remover. It
asks the remover which records it would delete (the remover's own plan, so the
two never disagree about what a duplicate is) and, for each one whose original
FORM differs from the record kept, folds it into the kept record the way the
`'` / `^` merges of dictionary_format.py do:

  * its original FORM becomes a `kindOf="original" ver="alt"` FORM, and its
    standard FORM a `kindOf="standard" ver="alt"` FORM (what standardize.py
    derives from the original variant);
  * notes on its FORM are added to the kept record's original FORM notes, and a
    note on a translation is added to the kept record's same translation, unless
    a note anywhere on the kept record already says it (brackets and full stops
    ignored: 〔日語借詞〕。 says 日語借詞);
  * a root_id naming it is pointed at the kept record;
  * the record is deleted.

Records whose original FORM is the same as the kept one's are left for the
duplicate remover, which deletes them as before.
"""
from __future__ import annotations

import argparse
import copy
import re
import sys
from pathlib import Path

from lxml import etree

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def load_remover(bank: Path):
    sys.path.insert(0, str(bank / "QC" / "cleaning"))
    import remove_duplicate_sentences as remover  # noqa: E402  (shared tool, used read-only)
    return remover


def base_form(s, kind: str):
    return next((f for f in s.findall("FORM") if f.get("kindOf") == kind and f.get("ver") is None), None)


def notes_of(element) -> list[str]:
    return [p.strip() for p in (element.get("notes") or "").split("|") if p.strip()]


def bare(note: str) -> str:
    """A note's words, without the brackets and full stop the source sometimes wraps it in."""
    return re.sub(r"[〔〕（）()。.\s]", "", note)


def add_notes(element, pieces: list[str], record) -> None:
    """Add the pieces the record does not already say anywhere (on any of its elements)."""
    have = notes_of(element)
    known = {bare(p) for e in record.iter() for p in notes_of(e)}
    new = []
    for piece in pieces:
        if bare(piece) and bare(piece) not in known:
            new.append(piece)
            known.add(bare(piece))
    if new:
        element.set("notes", " | ".join(have + new))


def insert_after_tier(s, element, kind: str) -> None:
    """Put a variant FORM after the last FORM or PHON of its tier, where the existing variants sit."""
    children = list(s)
    last = max(i for i, c in enumerate(children) if c.tag in ("FORM", "PHON") and c.get("kindOf") == kind)
    element.tail = children[last].tail
    s.insert(last + 1, element)


def fold(keep, gone, transl_key) -> list[str]:
    """Fold record `gone` into record `keep`; return the spellings added."""
    added = []
    original = base_form(gone, "original")
    add_notes(base_form(keep, "original"), notes_of(original), keep)
    spelled = ["".join(f.itertext()) for f in keep.findall("FORM") if f.get("kindOf") == "original"]
    if "".join(original.itertext()) not in spelled:      # a third spelling already folded in is not added twice
        for kind in ("original", "standard"):
            alt = copy.deepcopy(base_form(gone, kind))
            alt.attrib.pop("notes", None)
            alt.set("ver", "alt")
            insert_after_tier(keep, alt, kind)
        added.append("".join(original.itertext()))
    keep_transls = {transl_key(t): t for t in keep.findall("TRANSL")}
    for t in gone.findall("TRANSL"):
        target = keep_transls.get(transl_key(t))
        if target is None:
            raise SystemExit(f"{gone.get('id')}: translation {t.text!r} not on {keep.get('id')}; "
                             "the remover's plan should only pair records with the same translations")
        add_notes(target, notes_of(t), keep)
    return added


def run(path: Path, bank: Path) -> int:
    remover = load_remover(bank)
    plan = remover.plan_removals(str(path), scope="file", tier="standard")
    by_file: dict[str, list[tuple[str, str]]] = {}
    for f, sid, keep_f, keep_sid in plan:
        assert f == keep_f, "scope=file plans pair records within one file"
        by_file.setdefault(f, []).append((sid, keep_sid))
    folded = 0
    for f, pairs in sorted(by_file.items()):
        tree = etree.parse(f)
        root = tree.getroot()
        s_by_id = {s.get("id"): s for s in root.iter("S")}
        moved: dict[str, str] = {}
        for sid, keep_sid in pairs:
            gone, keep = s_by_id[sid], s_by_id[keep_sid]
            g, k = base_form(gone, "original"), base_form(keep, "original")
            norm = remover.normalize_for_comparison
            if norm("".join(g.itertext())) == norm("".join(k.itertext())):
                continue  # a true duplicate: the remover deletes it
            spellings = fold(keep, gone, remover._transl_key)
            gone.getparent().remove(gone)
            moved[sid] = keep_sid
            folded += 1
            print(f"spelling variant kept: {sid} {''.join(g.itertext())!r} -> {keep_sid} "
                  f"{''.join(k.itertext())!r} (alternative FORM added: {spellings})")
        if not moved:
            continue
        for s in root.iter("S"):
            ids = (s.get("root_id") or "").split(",")
            if any(i in moved for i in ids):
                s.set("root_id", ",".join(dict.fromkeys(moved.get(i, i) for i in ids)))
        survivors = set(moved.values())
        for keep_sid in survivors:
            keep = s_by_id[keep_sid]
            pointed_at = any(keep_sid in (s.get("root_id") or "").split(",") for s in root.iter("S"))
            if pointed_at and keep.get("root_id") is None:
                raise SystemExit(f"{keep_sid} is now another entry's root but has no root of its own; decide by hand")
        tree.write(f, pretty_print=False, encoding="utf-8", xml_declaration=True)
    print(f"spelling variants kept as alternative FORMs: {folded}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--path", required=True, type=Path, help="the staged XML folder")
    parser.add_argument("--bank", required=True, type=Path, help="the FormosanBank checkout")
    args = parser.parse_args(argv)
    return run(args.path, args.bank)


if __name__ == "__main__":
    sys.exit(main())
