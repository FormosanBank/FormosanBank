"""Ferrell's cross-dialect equivalences -> swadesh_id sets (POL-069).

A swadesh_id says that the creator of a resource explicitly marked two or more items as
cross-language/dialect equivalents; it makes no claim about any other source (maintainer,
2026-12-15). Here the creator is Ferrell, and the items are records of this corpus only.

What counts as Ferrell marking two words as equivalent (maintainer, 2026-12-15, "All six ways",
"EXCEPT where a different meaning is provided for the variant"): a line whose definition, as
printed, names a word of another source in one of these ways

    (= {X} ...)                       `pitseq (= OD {pitsuq})`
    (W {X}), (OD variant {X}), (W -{X})   a source mark in front of the word
    (cf. {X} ibid.)                   "compare X, same meaning"; a bare (cf. {X}) is not counted
    (other dialects {X})
    (see variants T {X}, W {Y})
    ; W {X}                           a source mark and word outside brackets

"Another source": the mark printed in front of X, or else the marks X is printed with in the book
(Kulalao, Ferrell's unmarked data, if X has an unmarked line), differs from the line's own.
W and OD words count like the others (maintainer, 2026-12-15: "Yes: W and OD words get
identifiers like the rest"). A margin word filed under its lines' mark (find_headings_of_one_source)
counts as that source (maintainer, 2026-12-15: "Yes: tag them; the source the pointer names is
Ferrell's own statement"). Where X has several records, the source named and then the meaning
pick between them (maintainer, 2026-12-15: "Where there are multiple possible matches, uses
meaning to determine."); the maintainer's answers on single pairs are in
source/swadesh_rulings.tsv. Statements chain: if A = B and B = C, A, B and C are one set.

A set's id is `ferrell-paiwan:<line>`, the printed line of its first statement in book order; its
label (for the registry) is the English of its first Kulalao record, else of its first record with
a translation, else its words.
"""
from __future__ import annotations

import collections
import csv
import re
import unicodedata
from pathlib import Path

MARKS = {"W", "Q", "T", "OD"}
KINDS = {"=", "(MARK {X})", "cf. … ibid.", "other dialect(s)", "see variants", "bare MARK {X}"}
STOP = set("a an the to of be is are as in on at by for with sp gen thing one and or not from up out it its "
           "become have has min jap".split())


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s or "")


def marks_of(labels: str) -> frozenset:
    s = {x for x in re.split(r"[/,\s-]+", nfc(labels)) if x}
    return frozenset(s) if s else frozenset({"K"})


def printed_forms(form: str) -> list[str]:
    return [x.strip() for x in re.split(r"\s*[,:]\s*", re.sub(r"\s*\(\d\)$", "", nfc(form))) if x.strip()]


def singular(w: str) -> str:
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and re.search(r"(ches|shes|xes|sses)$", w):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def meaning(text: str) -> set[str]:
    """Content words, plurals folded (maintainer, 2026-12-15: "Notice "pepper" vs "peppers"")."""
    return {singular(w) for w in re.findall(r"[a-z]+", text.lower()) if w not in STOP and len(w) > 1}


def statements(rows: list[dict]) -> list[dict]:
    """Every place a line names a word of another source as its equivalent, as printed."""
    formmarks: dict[str, set] = collections.defaultdict(set)
    for r in rows:
        for h in printed_forms(r["form"]):
            formmarks[h] |= marks_of(r["labels"])
    out = []
    for r in rows:
        d = nfc(r["definition"])
        own = marks_of(r["labels"])

        def add(kind: str, x: str, mark: str | None) -> None:
            if mark:
                other = frozenset({mark})
            elif x in formmarks:
                other = frozenset({"K"}) if "K" in formmarks[x] else frozenset(formmarks[x])
            else:
                other = None
            cross = other is not None and other != own and not (other <= own and len(own) > 1)
            if cross and kind in KINDS:
                out.append({"line": r["id"], "own": own, "kind": kind, "target": x, "other": other,
                            "inline": bool(mark), "printed": f"{nfc(r['form'])} {d}"})

        for m in re.finditer(r"\(([^()]*)\)", d):
            body = m.group(1).strip()
            if "{" not in body:
                continue
            if body.startswith("="):
                kind = "="
            elif re.match(r"^cf\.", body, re.I):
                kind = "cf. … ibid." if "ibid" in body else "cf. (compare)"
            elif re.match(r"^see variants", body, re.I):
                kind = "see variants"
            elif re.match(r"^other dialects?", body, re.I):
                kind = "other dialect(s)"
            elif re.match(r"^(W|Q|T|OD)(\s+variants?)?\s*-?\{", body):
                kind = "(MARK {X})"
            else:
                continue
            # a mark applies to the words after it, until a ';' or the next mark
            cur = None
            for tok in re.finditer(r"(\bW\b|\bQ\b|\bT\b|\bOD\b|other dialects?:?|;|-?\{([^}]*)\})", body):
                t = tok.group(0)
                if t == ";":
                    cur = None
                elif t in MARKS:
                    cur = t
                elif t.startswith("other dialect"):
                    cur = "OD"
                elif tok.group(2) is not None:
                    add(kind, tok.group(2).lstrip("-"), cur)
        for m in re.finditer(r"(?:^|[;)]\s*)(W|Q|T|OD)\s*\{([^}]*)\}", re.sub(r"\([^()]*\)", "", d)):
            add("bare MARK {X}", m.group(2), m.group(1))
    return out


def read_rulings(path: Path) -> dict[tuple[str, str], dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return {(c["line"], nfc(c["target"])): c for c in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}


def assign(entries: list, stmts: list[dict], rulings: dict, source_of, gloss_of, to_form,
           report: collections.Counter, lists: dict) -> dict[int, str]:
    """Return {id(record): swadesh_id}. source_of(e) is 'K', 'Q', 'T', 'W' or 'OD'."""
    words = [e for e in entries if not e.key.startswith("Phrases")]
    by_line: dict[str, list] = collections.defaultdict(list)
    by_form: dict[str, list] = collections.defaultdict(list)
    for e in words:
        if e.row:
            by_line[e.row].append(e)
        by_form[e.form].append(e)
    used = set()
    edges = []
    for s in stmts:
        k = (s["line"], nfc(s["target"]))
        what = f'{s["line"]} {s["printed"]}  ->  {s["target"]}'
        ruling = rulings.get(k)
        if ruling:
            used.add(k)
        if ruling and ruling["ruling"] in ("different meaning", "leave out", "not yet answered"):
            report[f"swadesh: statements left out ({ruling['ruling']}, swadesh_rulings.tsv)"] += 1
            lists["swadesh: statements left out by swadesh_rulings.tsv"].append({"statement": what, "ruling": ruling["ruling"]})
            continue
        L, T = by_line.get(s["line"], []), by_form.get(to_form(s["target"]), [])
        if not L or not T:
            report["swadesh: statements with no record at one end"] += 1
            lists["swadesh: statements with no record at one end"].append(what)
            continue
        # a statement is about the word printed on the line, not the margin word of a cross-listing
        # `mayar : saɫumayar crayfish; Q {taɫumayar}`, which has a record of its own made for it
        L = [e for e in L if not e.id.endswith("_root")]
        L = [e for e in L if source_of(e) in s["own"]] or L
        T = [e for e in T if source_of(e) in s["other"]] or T
        if ruling and ruling["ruling"] == "this record":
            T = [e for e in T if e.row == ruling["record"]]
            if len(T) != 1:
                raise SystemExit(f"swadesh_rulings.tsv: {k} names record {ruling['record']}, which is not one of {s['target']}'s records")
        elif len(T) > 1:
            ref = set().union(*[meaning(" ".join(gloss_of(e))) for e in L])
            score = {id(e): len(ref & meaning(" ".join(gloss_of(e)))) for e in T}
            best = max(score.values())
            if best:
                T = [e for e in T if score[id(e)] == best]
            elif len({tuple(gloss_of(e)) for e in T}) > 1:
                report["swadesh: statements whose word has several records that meaning cannot choose between"] += 1
                lists["swadesh: statements whose word has several records that meaning cannot choose between"].append(
                    {"statement": what, "records": [e.sid for e in T]})
                continue
        # the source the statement names decides the other word's source
        ls = {source_of(e) for e in L}
        ts = set(s["other"]) if s["inline"] else {source_of(e) for e in T}
        if ls & ts:
            report["swadesh: statements whose two words are from one source once filed (not cross-dialect)"] += 1
            lists["swadesh: statements whose two words are from one source once filed"].append(what)
            continue
        report["swadesh: statements used"] += 1
        for a in L:
            for b in T:
                edges.append((a, b, s["line"]))
    unused = sorted(set(rulings) - used)
    if unused:
        raise SystemExit(f"swadesh_rulings.tsv: rows that match no statement: {unused}")
    parent: dict[int, int] = {}
    rec: dict[int, object] = {}

    def find(x: int) -> int:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    first_line: dict[int, str] = {}
    for a, b, line in edges:
        rec[id(a)], rec[id(b)] = a, b
        ra, rb = find(id(a)), find(id(b))
        if ra != rb:
            parent[ra] = rb
    for a, b, line in edges:
        r = find(id(a))
        first_line[r] = min(first_line.get(r, line), line)
    groups: dict[int, list] = collections.defaultdict(list)
    for x in rec:
        groups[find(x)].append(rec[x])
    out: dict[int, str] = {}
    for r, members in sorted(groups.items(), key=lambda kv: first_line[kv[0]]):
        sid = "ferrell-paiwan:" + first_line[r]
        kul = [e for e in members if source_of(e) == "K" and gloss_of(e)]
        label = (gloss_of(kul[0]) if kul else next((gloss_of(e) for e in members if gloss_of(e)), [""]))[0]
        if not label:
            # no record of the set prints a meaning: the label is its words
            label = " / ".join(dict.fromkeys(e.form for e in members))
            lists["swadesh sets with no translation (label = the words)"].append(sid)
        for e in members:
            out[id(e)] = sid
        lists["swadesh sets"].append({"swadesh_id": sid, "label": label,
                                      "records": [f"{e.sid} {e.form} ({source_of(e)})" for e in members]})
    report["swadesh: sets"] = len(groups)
    report["swadesh: records given a swadesh_id"] = len(out)
    return out
