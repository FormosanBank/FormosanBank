#!/usr/bin/env python3
"""Join a clitic that the source wrote as a word of its own to the word it belongs to.

NTU sometimes puts a clitic in the next cell ('pan' 'a', glossed 'bottle' '=DIST.NOM';
'bukui=' 'na'). The maintainer decided such pairs one by one on the "Case or Voice
Label: Decisions" page (2026-12-26); each row of clitic_word_joins.tsv is one pair
and quotes his answer.

For each row the host word takes the joined FORM given in the table: by default the
host, a space and the clitic with its '=' ('pan =a'), which keeps the source's
spelling as two words (his words: "use our system for writing headword + clitic as
two words, in order to preserve the source's spelling as two words"); the table may
give another joined form ('bukui=na', where the source left the '=' on the host).
The host's gloss in each language takes the clitic's gloss after it, joined with
'='. The clitic's morphemes move into the host with new ids (<host id>M<n>); a
morpheme form is written with its '='. The clitic's W is removed.

It runs after the builder has numbered the words and after the prune, so no other W
or M changes its id (POL-037); the removed W and M ids are listed in
../withdrawn_ids.tsv. The sentence-level FORM is not touched. The step fails,
writing nothing, when a row's words are missing, are not neighbours in that order,
or do not hold the forms the table expects. Idempotent: a pair already joined is
skipped.

A row whose `sign` is '-' joins a piece of one word that the source typed in two
cells ('ta' and '-qanas-an', one word ta-qanas-an with one gloss LOC-basket-LOC):
the glosses are joined with '-', the morphemes keep their forms, and the two words
are written as one in the sentence FORM as well ('ta qanasan' -> 'taqanasan'). A
row's `note`, if any, is written in the joined word's FORM notes.

    python join_clitic_words.py --xml_dir <dir> [--table <tsv>]
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drop_punctuation_words import remove_keep_layout  # noqa: E402

XL = "{http://www.w3.org/XML/1998/namespace}lang"
PUNCT = ".,?!;:"
COLUMNS = ["host_w_id", "clitic_w_id", "host_form", "clitic_form", "joined_form", "sign", "note", "reviewer", "rationale"]
SIGNS = "-=<>~"


def text(el) -> str:
    return "".join(el.itertext()).strip()


def join(host, clitic, row, counts) -> None:
    for form in host.findall("FORM"):
        if len(form):
            raise ValueError(f"{row['host_w_id']}: FORM has child elements")
        form.text = row["joined_form"]
        if row["note"]:
            form.set("notes", " ".join(x for x in (form.get("notes"), row["note"]) if x))
    sign = row["sign"]
    cg = {t.get(XL): text(t) for t in clitic.findall("TRANSL")}
    for t in host.findall("TRANSL"):
        add = cg.get(t.get(XL), "")
        if add and not len(t):
            t.text = text(t) + (add if add.startswith(sign) else sign + add)
    n = len(host.findall("M"))
    for m in clitic.findall("M"):
        if not n:           # the host has no morphemes of its own: none are made up for it
            break
        m.set("id", f"{row['host_w_id']}M{n}")
        n += 1
        for form in m.findall("FORM"):
            if sign == "=" and form.text and not form.text.startswith("="):
                form.text = "=" + form.text
        for t in m.findall("TRANSL"):
            if t.text and t.text.startswith("="):
                t.text = t.text[1:]
        host.append(m)
        counts["M moved into the host"] += 1
    if sign == "-":         # one word in the sentence text too
        strip = str.maketrans("", "", SIGNS)
        two = row["host_form"].translate(strip) + " " + row["clitic_form"].translate(strip)
        s_el = host.getparent()
        hits = [f for f in s_el.findall("FORM") if (f.text or "").count(two) == 1]
        if len(hits) != len(s_el.findall("FORM")) or not hits:
            raise ValueError(f"{row['host_w_id']}: {two!r} is not in the sentence FORM exactly once")
        for f in hits:
            f.text = f.text.replace(two, two.replace(" ", ""))
        counts["sentence FORM rewritten"] += 1
    remove_keep_layout(clitic)
    counts["W joined"] += 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--xml_dir", required=True, type=Path)
    ap.add_argument("--table", type=Path, default=Path(__file__).with_name("clitic_word_joins.tsv"))
    args = ap.parse_args(argv)
    with args.table.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        if reader.fieldnames != COLUMNS:
            raise SystemExit(f"{args.table.name}: header must be {COLUMNS}")
        rows = {r["clitic_w_id"]: r for r in reader}
    bad = [r["clitic_w_id"] for r in rows.values() if r["sign"] not in ("=", "-")]
    if bad:
        raise SystemExit(f"{args.table.name}: sign must be = or -: {bad}")
    hosts = {r["host_w_id"]: r for r in rows.values()}
    counts, pending, seen = Counter(), [], set()
    for path in sorted(args.xml_dir.rglob("*.xml")):
        raw = path.read_bytes()
        tree = etree.parse(str(path))
        changed = False
        for s in tree.getroot().iter("S"):
            ws = s.findall("W")
            for k, w in enumerate(ws):
                row = rows.get(w.get("id"))
                if row is None:
                    continue
                host = ws[k - 1] if k else None
                if host is None or host.get("id") != row["host_w_id"]:
                    raise SystemExit(f"{row['clitic_w_id']}: the word before it is not {row['host_w_id']}")
                hf = {text(f) for f in host.findall("FORM")}
                cf = {text(f) for f in w.findall("FORM")}
                # the clitic may still carry the sentence's punctuation here; it goes onto the joined word
                tails = {f[len(f.rstrip(PUNCT)):] for f in cf}
                if hf != {row["host_form"]} or {f.rstrip(PUNCT) for f in cf} != {row["clitic_form"]} or len(tails) != 1:
                    raise SystemExit(f"{row['clitic_w_id']}: expected {row['host_form']!r} + {row['clitic_form']!r}, found {hf} + {cf}")
                join(host, w, dict(row, joined_form=row["joined_form"] + tails.pop()), counts)
                seen.add(row["clitic_w_id"])
                changed = True
            for w in ws:        # already joined on an earlier run
                row = hosts.get(w.get("id"))
                if row and row["clitic_w_id"] not in seen and {text(f).rstrip(PUNCT) for f in w.findall("FORM")} == {row["joined_form"]}:
                    seen.add(row["clitic_w_id"])
                    counts["already joined"] += 1
        if changed:
            pending.append((path, raw, tree))
    missing = sorted(set(rows) - seen)
    if missing and any(args.xml_dir.rglob("*.xml")):
        here = {w.get("id") for p in args.xml_dir.rglob("*.xml") for w in etree.parse(str(p)).getroot().iter("W")}
        # a table row for a subcorpus that is not in this work dir is not an error
        missing = [m for m in missing if rows[m]["host_w_id"] in here]
        if missing:
            raise SystemExit(f"clitic_word_joins.tsv: host present but clitic word not found: {missing}")
    for path, raw, tree in pending:
        decl = raw.split(b"?>", 1)[0] + b"?>\n" if raw.startswith(b"<?xml") else b""
        body = etree.tostring(tree.getroot(), encoding="unicode").encode("utf-8")
        path.write_bytes(decl + body + (b"\n" if raw.endswith(b"\n") else b""))
    for key in sorted(counts):
        print(f"  {key}: {counts[key]}")
    print(f"files rewritten: {len(pending)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
