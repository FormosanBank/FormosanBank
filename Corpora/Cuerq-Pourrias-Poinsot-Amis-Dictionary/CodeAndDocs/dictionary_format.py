"""Put the head-word records into the dictionary format.

Called by build_amis_chinese_xml.py on the records of one build, before the files are written. In order it

  1. moves the one-word records of data/oneword_examples_to_entries.tsv from the example files to the head-word
     files, with their ids;
  2. removes the entries of data/affix_removals.tsv (the book's affixes and frames written with dots);
  3. removes the notes "sense N" and "root: X" (the root becomes an attribute), and the final ? or ! of a
     head word of several words;
  4. drops a record made from an equals sign (`A = B：definition` gives B the definition of A) when B has another
     record with roughly the same definition, noting "= B" on A; where B appears only as an equivalent, in several
     lines, records with roughly the same definition become one;
  5. combines the records of a word the book prints more than once when their definitions are roughly the same;
  6. gives each entry its root: the word printed before the dash of its line, for a form printed right after the
     dash, and for a form printed elsewhere in the line when its spelling contains that word; no root for a form
     given only after an equals sign; itself, for a head word printed with no root. A root with no entry of its
     own gets a record with a form and no translation.

"Roughly the same definition": the two records share more than one Chinese character, and the shared characters
are at least a third of the characters of the shorter definition.

Every table row names an id and the text it expects; a row that no longer matches stops the build.
"""
from __future__ import annotations

import csv
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
CJK = re.compile(r"[㐀-鿿]")


def table(name: str) -> list[dict[str, str]]:
    with (DATA / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def spell(text: str) -> str:
    """A form with the typed apostrophe variants made one letter."""
    return (text or "").replace("’", "'").replace("‘", "'").replace("ʼ", "'").strip()


def gate(text: str) -> str:
    """Text as the tables compare it: the tables were written from the published files, where the shared cleaning
    has already normalized punctuation width and spacing."""
    text = unicodedata.normalize("NFKC", spell(text))
    return re.sub(r"\s+", "", re.sub("[“”„‟]", '"', text).replace("…", "..."))


def line_tag(sid: str) -> str:
    """The source-line part of an id: L01234, or L01234-s1 for a line split in parts."""
    m = re.search(r"-(L\d{5}(?:-s\d+)?)-", sid)
    return m.group(1) if m else sid


def bare(text: str) -> str:
    return spell(text).replace("'", "")


def characters(rec) -> set[str]:
    return set(CJK.findall(" ".join(z for z, _ in rec.zho)))


def roughly_same(a, b) -> bool:
    x, y = characters(a), characters(b)
    shared = x & y
    return bool(x and y) and len(shared) > 1 and len(shared) >= 0.33 * min(len(x), len(y))


def components(items: list, same) -> list[list]:
    parent = list(range(len(items)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if same(items[i], items[j]):
                parent[find(j)] = find(i)
    groups: dict[int, list] = defaultdict(list)
    for i, item in enumerate(items):
        groups[find(i)].append(item)
    return list(groups.values())


def merge_into(keep, other) -> None:
    for pair in other.zho:
        if pair not in keep.zho:
            keep.zho.append(pair)
    keep.form_notes += [n for n in other.form_notes if n not in keep.form_notes]
    keep.alt_forms += [a for a in [other.form, *other.alt_forms] if spell(a) != spell(keep.form) and a not in keep.alt_forms]
    keep.other += [o for o in other.other if o not in keep.other]
    keep.fra += [f for f in other.fra if f not in keep.fra]
    keep.printed_roots += [r for r in other.printed_roots if r not in keep.printed_roots]
    keep.no_root = keep.no_root and other.no_root


def apply(records: list) -> tuple[list, list[dict]]:
    report: list[dict] = []

    def log(action: str, rec, detail: str = "") -> None:
        report.append({"action": action, "id": rec.sid, "file": rec.label, "form": rec.form, "detail": detail})

    by_id = {r.sid: r for r in records}

    # 1. one-word example records become entries
    for row in table("oneword_examples_to_entries.tsv"):
        rec = by_id.get(row["id"])
        texts = [z for z, _ in rec.zho] + [t for t, _ in rec.fra] if rec else []
        if rec is None or rec.kind != "examples" or gate(rec.form) != gate(row["form"]) or gate(row["translation"]) not in map(gate, texts):
            raise ValueError(f"oneword_examples_to_entries.tsv: {row['id']} is not the example {row['form']!r} {row['translation']!r}")
        rec.kind, rec.origin = "headwords", "head"
        log("example record moved to the head-word file", rec)

    # 2. affixes and dotted frames
    gone: set[int] = set()
    for row in table("affix_removals.tsv"):
        rec = by_id.get(row["id"])
        if rec is None or rec.kind != "headwords" or gate(rec.form) != gate(row["form"]) or gate(rec.zho[0][0] if rec.zho else "") != gate(row["translation"]):
            raise ValueError(f"affix_removals.tsv: {row['id']} is not the entry {row['form']!r} {row['translation']!r}")
        gone.add(id(rec))
        log("removed: " + row["reason"], rec)
    records = [r for r in records if id(r) not in gone]

    heads = [r for r in records if r.kind == "headwords"]

    # 3. notes that become attributes or go; final ? and ! of a head word of several words
    for rec in heads:
        rec.printed_roots = []          # roots the book prints for this record
        rec.no_root = False             # True: the line names a root, but not for this form
        root = spell(rec.line_root)
        rec.form_notes = [n for n in rec.form_notes if not n.startswith(("sense ", "root: "))]
        if len(rec.form.split()) > 1 and re.search(r"[?？!！]$", rec.form):
            old = rec.form
            rec.form = re.sub(r"\s*[?？!！]+$", "", rec.form)
            log("final ? or ! removed from a head word of several words", rec, old)
        if not root:
            continue
        if rec.origin == "direct":
            rec.printed_roots = [root]
        elif rec.origin == "sub" and bare(root) in bare(rec.form):
            rec.printed_roots = [root]
        else:                            # after an equals sign, or elsewhere without the root in its spelling
            rec.no_root = True
            log("no root: " + ("given after an equals sign" if rec.origin == "equiv" else "its spelling does not contain the line's root"), rec, root)

    # 4. equivalents
    by_word: dict[tuple[str, str], list] = defaultdict(list)
    for rec in heads:
        if not rec.numbered:
            by_word[(rec.label, spell(rec.form))].append(rec)
    notes_for: dict[tuple[str, str], list[str]] = defaultdict(list)     # (line tag, head form) -> "= B"
    dropped: set[int] = set()
    for (label, word), recs in sorted(by_word.items()):
        equiv = [r for r in recs if r.origin == "equiv"]
        other = [r for r in recs if r.origin != "equiv"]
        if other:
            for r in equiv:
                if any(roughly_same(r, o) for o in other):
                    dropped.add(id(r))
                    notes_for[(line_tag(r.sid), spell(r.line_head))].append(f"= {r.form}")
                    log("equivalent not repeated: the word has a record with roughly the same definition", r, r.line_head)
                else:
                    r.apart = True       # a different definition: kept, never combined
        elif len(equiv) > 1:
            for group in components(sorted(equiv, key=lambda r: r.sid), roughly_same):
                for r in group[1:]:
                    merge_into(group[0], r)
                    dropped.add(id(r))
                    log("combined: given as an equivalent in several lines with roughly the same definition", r, group[0].sid)
    for rec in heads:
        extra = notes_for.get((line_tag(rec.sid), spell(rec.form)))
        if extra and id(rec) not in dropped:
            rec.form_notes += [n for n in dict.fromkeys(extra) if n not in rec.form_notes]
    heads = [r for r in heads if id(r) not in dropped]

    # 5. words printed more than once
    by_word = defaultdict(list)
    for rec in heads:
        if not rec.numbered and rec.origin != "equiv":
            by_word[(rec.label, spell(rec.form))].append(rec)
    dropped = set()
    for (label, word), recs in sorted(by_word.items()):
        if len(recs) < 2:
            continue
        for group in components(sorted(recs, key=lambda r: r.sid), roughly_same):
            for r in group[1:]:
                merge_into(group[0], r)
                dropped.add(id(r))
                log("combined: printed more than once with roughly the same definition", r, group[0].sid)
            if len(group) > 1:
                roots = group[0].printed_roots
                if len(roots) > 1 and all(bare(a) in bare(b) or bare(b) in bare(a) for a in roots for b in roots):
                    shortest = min(roots, key=lambda r: (len(bare(r)), roots.index(r)))
                    log("two printed roots, one inside the other: the shorter root", group[0], ", ".join(roots))
                    group[0].printed_roots = [shortest]
                elif len(roots) > 1:
                    log("two printed roots, neither inside the other: both", group[0], ", ".join(roots))
    heads = [r for r in heads if id(r) not in dropped]

    # 6. roots
    links = {spell(r["root"]): r for r in table("near_root_links.tsv")}
    by_id = {r.sid: r for r in heads}
    for root, row in links.items():
        target = by_id.get(row["entry_id"])
        if target is None or gate(target.form) != gate(row["entry_form"]):
            raise ValueError(f"near_root_links.tsv: {row['entry_id']} is not the entry {row['entry_form']!r}")
    entries_of: dict[str, list] = defaultdict(list)
    for rec in heads:
        entries_of[spell(rec.form)].append(rec)
    made: dict[tuple[str, str], object] = {}
    new: list = []
    used_links: set[str] = set()
    for rec in sorted(heads, key=lambda r: r.sid):
        if rec.no_root and not rec.printed_roots:
            continue
        if re.search("[,，]", rec.form):          # a comma cannot be written inside the root attributes
            log("no root written: the form contains a comma", rec)
            continue
        if not rec.printed_roots:
            rec.roots, rec.root_ids = [spell(rec.form)], [rec.sid]
            continue
        roots, ids = [], []
        for root in rec.printed_roots:
            if root == spell(rec.form):
                target = rec
            else:
                found = [r for r in entries_of.get(root, []) if r is not rec]
                # the word before the dash is a head word of the book: where the spelling has one record that is
                # the head word of its own line, that record is the root's entry, whatever else is spelled like it
                own_line = [r for r in found if r.origin == "head"]
                found = own_line or found
                same_file = [r for r in found if r.label == rec.label]
                plain = [r for r in found if r.label == "unmarked"]
                pool = same_file or plain or found
                if len(pool) > 1:
                    log("no root written: the root is spelled like several entries", rec, f"{root}: " + ", ".join(r.sid for r in pool))
                    roots = None
                    break
                if pool:
                    target = pool[0]
                elif root in links:
                    target = by_id[links[root]["entry_id"]]
                    used_links.add(root)
                    log("root linked to a head word spelled slightly differently", rec, f"{root} -> {target.form}")
                else:
                    key = (rec.label, root)
                    if key not in made:
                        stem = f"{rec.label}-{line_tag(rec.sid)}-r"
                        number = sum(1 for other in made.values() if other.sid.startswith(stem)) + 1
                        made[key] = type(rec)(rec.label, "headwords", f"{stem}{number:02d}", root, [], [], origin="root")
                        made[key].roots, made[key].root_ids = [root], [made[key].sid]
                        made[key].printed_roots, made[key].no_root = [], False
                        new.append(made[key])
                        log("record added for a root with no entry", made[key], f"first named by {rec.form}")
                    target = made[key]
            roots.append(root)
            ids.append(target.sid)
        if roots is None:
            continue
        rec.roots, rec.root_ids = roots, ids
        if len(roots) > 1:
            log("several roots", rec, ", ".join(roots))
    missing = set(links) - used_links
    if missing:
        raise ValueError(f"near_root_links.tsv: no entry names the root(s) {sorted(missing)}")
    kept = {id(r) for r in heads}
    return [r for r in records if r.kind != "headwords" or id(r) in kept] + new, report


def write_report(report: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, ["action", "id", "file", "form", "detail"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(report)


def sync_roots(xml_dir: Path) -> int:
    """After the shared cleaning: a root attribute takes the cleaned spelling of the entry it names, where the two
    differ only in what the cleaning normalizes (punctuation width, apostrophe variants, spacing)."""
    import xml.etree.ElementTree as ET
    files = sorted(xml_dir.rglob("*_headwords.xml"))
    trees = {path: ET.parse(path) for path in files}
    form_of = {}
    for tree in trees.values():
        for s in tree.getroot().iter("S"):
            form = s.find("FORM[@kindOf='original']")
            form_of[s.get("id")] = form.text or ""
    changed = 0
    for path, tree in trees.items():
        touched = False
        for s in tree.getroot().iter("S"):
            if s.get("original_root") is None:
                continue
            roots, ids = s.get("original_root").split(","), s.get("root_id").split(",")
            new = [form_of[i] if gate(form_of[i]) == gate(r) and "," not in form_of[i] else r for r, i in zip(roots, ids)]
            if new != roots:
                s.set("original_root", ",".join(new))
                changed += 1
                touched = True
        if touched:
            tree.write(path, encoding="utf-8", xml_declaration=True)
    return changed


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Align root attributes with the cleaned spelling of the entries they name.")
    parser.add_argument("--sync-roots", type=Path, required=True, metavar="XML_DIR")
    print(f"dictionary_format: {sync_roots(parser.parse_args().sync_roots)} root attribute(s) aligned with the cleaned spelling")
