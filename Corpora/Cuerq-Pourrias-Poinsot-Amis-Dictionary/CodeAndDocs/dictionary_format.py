"""Put the head-word records into the dictionary format.

Called by build_amis_chinese_xml.py on the records of one build, before the files are written. After the
preliminaries (one-word example records become entries; the book's affixes and dotted frames go; the notes
"sense N" and "root: X" go, and the final ? or ! of a head word of several words), the entries and their roots are
made in thirteen steps, each a function below:

   1  head words: an entry for every head-word line; numbered and same-spelled head words stay separate; no roots yet
   2  a derived form (the form after the dash of `root - form`, or a later form of that line whose spelling
      contains the root) that is spelled like no entry, glottal stops aside, is an entry naming that root
   3  a derived form spelled exactly like an entry, with roughly the same definition, is merged into it
   4  a derived form spelled like an entry but for glottal stops is merged when the two are judged the same word
   5  the other derived forms are set aside
   6  equivalents (forms given after an equals sign, and forms glossed inside another word's line): a form names
      the line's root only if its spelling contains it; it is merged into an entry by the rules of step6(), or set
      aside
   7  a named root is mapped to the entry spelled exactly like it when their definitions overlap by a fifth, or,
      where they do not, when the pair is read as related in data/root_readings.tsv; the
      roots of data/near_root_links.tsv to a head word spelled slightly differently; an entry that becomes a root
      and names none is its own root
   8  the derived forms set aside in step 5 become entries
   9  step 6 again for the forms it set aside
  10  step 7 again for the roots not yet mapped
  11  the forms still set aside become entries
  12  step 7 again
  13  a root still unmapped gets a record with a form and no translation, one per spelling in each dialect

An entry that names no root and is the root of nothing has no root attributes. A phrase of several words is never a root: an entry
whose book root is one has no root attributes, and an entry of several words is never its own root. Every root_id
is checked to point to a head-word (dictionary) record.

"Roughly the same definition" (a third): the two share more than one Chinese character, and the shared characters
are at least a third of the characters of the shorter definition. "Overlap by a fifth": they share a character, and
the shared characters are at least a fifth of the shorter definition. Where a form could go to several entries, it
goes to the one whose definition overlaps most. A merge never repeats a definition. Forms are matched within their
own source label (S, N, F, T, Z, unmarked, Coastal; F, T and unmarked share one file pair but stay apart here); roots
are looked for under the entry's own label first, then under the others.

Every table row names an id and the text it expects; a row that no longer matches stops the build.
"""
from __future__ import annotations

import csv
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
CJK = re.compile(r"[㐀-鿿]")
#: Chinese grammatical words: sharing one of these does not relate two definitions
FUNCTION_WORDS = set("的了是不有在一之或和等地得被把使很某個要會可以如而與其所")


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
    """A spelling without its glottal stops."""
    return spell(text).replace("'", "").replace("^", "")


def loose(text: str) -> str:
    """A spelling as the root check compares it once glottal stops are set aside: no segmentation marks either."""
    return re.sub(r"[-<>]", "", bare(text))


def characters(rec) -> set[str]:
    return set(CJK.findall(" ".join(z for z, _ in rec.zho)))


def strength(a, b) -> float:
    x, y = characters(a), characters(b)
    return len(x & y) / min(len(x), len(y)) if x and y else 0.0


def definition(rec) -> frozenset[str]:
    """The record's definitions, each without its final punctuation."""
    return frozenset(t for t in (re.sub(r"[\s。.，,；;：:！!？?、]+$", "", z) for z, _ in rec.zho) if t)


def roughly_same(a, b) -> bool:
    """More than one shared Chinese character, at least a third of the shorter definition; or one identical sense,
    however short (2026-12-12: "Yes, identical one-character definitions should merge."; then "yes" to merging entries
    that share one identical sense when the rest fails the test)."""
    x, y = characters(a), characters(b)
    shared = x & y
    if bool(x and y) and len(shared) > 1 and len(shared) >= 0.33 * min(len(x), len(y)):
        return True
    return bool(definition(a) & definition(b))


def share_content(a, b) -> bool:
    return bool((characters(a) & characters(b)) - FUNCTION_WORDS)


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


def same_roots(a, b, exact: bool = False) -> bool:
    """The two name the same roots (glottal stops aside unless `exact`); both must name one."""
    key = spell if exact else bare
    return bool(a.named) and sorted(map(key, a.named)) == sorted(map(key, b.named))


def overlap(a, b, share: float) -> bool:
    x, y = characters(a), characters(b)
    shared = x & y
    return bool(shared) and len(shared) >= share * min(len(x), len(y))


def add_roots(keep, roots: list[str], run) -> None:
    """A merged entry gains roots: of two roots where one contains the other, the shorter; otherwise both."""
    for root in roots:
        if root in keep.named:
            continue
        inside = [r for r in keep.named if bare(r) in bare(root) or bare(root) in bare(r)]
        if inside:
            old = inside[0]
            short = min([old, root], key=lambda r: len(bare(r)))
            keep.named[keep.named.index(old)] = short
            run.log("two named roots, one inside the other: the shorter", keep, f"{old}, {root}")
        else:
            keep.named.append(root)
            if len(keep.named) > 1:
                run.log("two named roots, neither inside the other: both", keep, ", ".join(keep.named))


class Run:
    """The state of one pass through the steps."""

    def __init__(self) -> None:
        self.report: list[dict] = []
        self.counts: Counter = Counter()
        self.entries: list = []
        self.by_exact: dict[tuple[str, str], list] = defaultdict(list)
        self.by_bare: dict[tuple[str, str], list] = defaultdict(list)
        self.judged: dict[tuple[str, str], dict] = {}
        self.used: set[tuple[str, str]] = set()
        self.unjudged: list[tuple] = []
        self.notes_for: dict[tuple[str, str, str], list[str]] = defaultdict(list)
        self.readings: dict[tuple[str, str], dict] = {}
        self.used_readings: set[tuple[str, str]] = set()
        self.unread: list[tuple] = []
        self.refused: list[tuple] = []

    def log(self, action: str, rec, detail: str = "") -> None:
        self.report.append({"action": action, "id": rec.sid, "file": rec.label, "form": rec.form, "detail": detail})
        self.counts[action] += 1

    def add(self, rec, step: int) -> None:
        rec.made_in = step
        self.entries.append(rec)
        self.by_exact[(rec.label, spell(rec.form))].append(rec)
        self.by_bare[(rec.label, bare(rec.form))].append(rec)

    def exact(self, rec) -> list:
        return [] if rec.numbered else [e for e in self.by_exact.get((rec.label, spell(rec.form)), []) if not e.numbered]

    def near(self, rec) -> list:
        """Entries spelled like `rec` but for glottal stops (not exactly like it)."""
        if rec.numbered:
            return []
        return [e for e in self.by_bare.get((rec.label, bare(rec.form)), []) if not e.numbered and spell(e.form) != spell(rec.form)]

    def same_word(self, rec, entry) -> bool:
        """Is `rec` the word `entry`, which is spelled like it but for glottal stops? Roughly the same definition:
        yes. Otherwise the pair's reading in data/glottal_judgments.tsv."""
        if roughly_same(rec, entry):
            return True
        key = (rec.sid, entry.sid)
        row = self.judged.get(key)
        if row is None:
            self.unjudged.append((rec, entry))
            return False
        if gate(row["form"]) != gate(rec.form) or gate(row["entry_form"]) != gate(entry.form):
            raise ValueError(f"glottal_judgments.tsv: {key} is not {row['form']!r} against {row['entry_form']!r}")
        self.used.add(key)
        return row["reading"] == "same"

    def related(self, rec, entry) -> bool:
        """The reading of data/root_readings.tsv for an entry and the entry spelled like its root, where their
        definitions do not overlap by a fifth."""
        key = (rec.sid, entry.sid)
        row = self.readings.get(key)
        if row is None:
            self.unread.append((rec, entry))
            return False
        if gate(row["form"]) != gate(rec.form) or gate(row["root_entry_form"]) != gate(entry.form):
            raise ValueError(f"root_readings.tsv: {key} is not {row['form']!r} under {row['root_entry_form']!r}")
        self.used_readings.add(key)
        if row["reading"] != "plausible":
            self.refused.append((rec, entry))
        return row["reading"] == "plausible"

    def merge(self, home, rec, action: str) -> None:
        merge_into(home, rec)
        add_roots(home, rec.named, self)
        if rec.origin in ("equiv", "sub") and spell(rec.line_head) and spell(rec.line_head) != spell(rec.form):
            self.notes_for[(rec.label, line_tag(rec.sid), spell(rec.line_head))].append(f"= {rec.form}")
        self.log(action, rec, home.sid)


def closest(pool: list, rec):
    return max(pool, key=lambda e: (strength(e, rec), -pool.index(e))) if pool else None


def preliminaries(records: list, run: Run) -> tuple[list, list]:
    by_id = {r.sid: r for r in records}
    for row in table("oneword_examples_to_entries.tsv"):
        rec = by_id.get(row["id"])
        texts = [z for z, _ in rec.zho] + [t for t, _ in rec.fra] if rec else []
        if rec is None or rec.kind != "examples" or gate(rec.form) != gate(row["form"]) or gate(row["translation"]) not in map(gate, texts):
            raise ValueError(f"oneword_examples_to_entries.tsv: {row['id']} is not the example {row['form']!r} {row['translation']!r}")
        rec.kind, rec.origin = "headwords", "head"
        run.log("example record moved to the head-word file", rec)
    gone: set[int] = set()
    for row in table("affix_removals.tsv"):
        rec = by_id.get(row["id"])
        if rec is None or rec.kind != "headwords" or gate(rec.form) != gate(row["form"]) or gate(rec.zho[0][0] if rec.zho else "") != gate(row["translation"]):
            raise ValueError(f"affix_removals.tsv: {row['id']} is not the entry {row['form']!r} {row['translation']!r}")
        gone.add(id(rec))
        run.log("removed: " + row["reason"], rec)
    records = [r for r in records if id(r) not in gone]
    heads = [r for r in records if r.kind == "headwords"]
    for rec in heads:
        sense = next((re.match(r"sense (\d+)", n) for n in rec.form_notes if n.startswith("sense ")), None)
        rec.sense = int(sense.group(1)) if sense else None      # the book's number on the word, or on its root
        rec.named, rec.targets, rec.made_in = [], [], 0
        rec.form_notes = [n for n in rec.form_notes if not n.startswith(("sense ", "root: "))]
        if len(rec.form.split()) > 1 and re.search(r"[?？!！]$", rec.form):
            old = rec.form
            rec.form = re.sub(r"\s*[?？!！]+$", "", rec.form)
            run.log("final ? or ! removed from a head word of several words", rec, old)
    return records, heads


def is_derived(rec) -> bool:
    root = spell(rec.line_root)
    if not root or root == spell(rec.form) or rec.origin == "equiv":
        return False
    return rec.origin == "direct" or (rec.origin == "sub" and bare(root) in bare(rec.form))


def is_head(rec) -> bool:
    return not is_derived(rec) and rec.origin in ("head", "direct", "")


def step1(heads: list, run: Run) -> None:
    for rec in heads:
        if is_head(rec):
            run.add(rec, 1)
            run.counts["01 head words" + (" numbered by the book" if rec.numbered else "")] += 1


def phrase(root: str) -> bool:
    """A root of several words. 2026-12-12: "multiword phrases shouldn't be roots"."""
    return bool(re.search(r"\s", root.strip()))


def named_root(rec, root: str, run: Run) -> list[str]:
    if phrase(root):
        run.log("the book names a phrase of several words as the root: no root", rec, root)
        return []
    return [root]


def step2(derived: list, run: Run) -> list:
    """Returns the derived forms that are spelled like an entry (for steps 3 to 5)."""
    rest = []
    for rec in derived:
        rec.named = named_root(rec, spell(rec.line_root), run)
        if run.exact(rec) or run.near(rec):
            rest.append(rec)
        else:
            run.add(rec, 2)
            run.counts["02 derived forms made entries (spelled like no entry)"] += 1
    return rest


def try_derived(rec, run: Run, step: str) -> bool:
    """Steps 3 and 4 for one derived form."""
    home = closest([e for e in run.exact(rec) if roughly_same(e, rec)], rec)
    if home is not None:
        run.merge(home, rec, f"{step} derived form merged into the entry of the same spelling (roughly the same definition)")
        return True
    if not run.exact(rec):
        home = closest([e for e in run.near(rec) if run.same_word(rec, e)], rec)
        if home is not None:
            run.merge(home, rec, f"{step} derived form merged into an entry spelled like it but for glottal stops")
            return True
    return False


def step3_4_5(rest: list, run: Run) -> list:
    aside = []
    for rec in rest:
        if not try_derived(rec, run, "03-04"):
            aside.append(rec)
            run.counts["05 derived forms set aside"] += 1
    return aside


def try_equivalent(rec, run: Run, step: str) -> bool:
    """Step 6 for one form: merge it into an entry, or not."""
    exact, near = run.exact(rec), run.near(rec)
    if rec.named:
        pools = [("a1 same spelling and same root", [e for e in exact if same_roots(e, rec, exact=True)]),
                 ("a2 same spelling and root but for glottal stops, roughly the same definition",
                  [e for e in exact + near if same_roots(e, rec) and roughly_same(e, rec)]),
                 ("a3 same spelling, the entry names no root, roughly the same definition",
                  [e for e in exact if not e.named and roughly_same(e, rec)]),
                 ("a4 an entry with no root spelled like it but for glottal stops, judged the same word",
                  [e for e in near if not e.named and not exact and run.same_word(rec, e)])]
    else:
        pools = [("b1 same spelling, the entry names no root, roughly the same definition", [e for e in exact if not e.named and roughly_same(e, rec)]),
                 ("b2 same spelling, the entry names a root, roughly the same definition", [e for e in exact if e.named and roughly_same(e, rec)]),
                 ("b3 an entry spelled like it but for glottal stops, judged the same word",
                  [e for e in near if not exact and run.same_word(rec, e)])]
    for name, pool in pools:
        home = closest(pool, rec)
        if home is not None:
            run.merge(home, rec, f"{step} equivalent merged: {name}")
            return True
    return False


def equivalent_root(rec, run: Run) -> None:
    root = spell(rec.line_root)
    rec.named = named_root(rec, root, run) if root and bare(root) in bare(rec.form) and root != spell(rec.form) else []


def step6(equivalents: list, run: Run) -> list:
    aside = []
    for rec in equivalents:
        equivalent_root(rec, run)
        if not try_equivalent(rec, run, "06"):
            aside.append(rec)
            run.counts["06 equivalents set aside"] += 1
    return aside


def step7(links: dict, by_id: dict, run: Run, step: str) -> None:
    """Map the roots not yet mapped."""
    labels = sorted({e.label for e in run.entries})
    for rec in list(run.entries):
        while len(rec.targets) < len(rec.named):
            rec.targets.append(None)
        for k, root in enumerate(rec.named):
            if rec.targets[k] is not None:
                continue
            found = [e for label in dict.fromkeys([rec.label, "unmarked", *labels])
                     for e in run.by_exact.get((label, root), []) if e is not rec]
            target = None
            numbered = [e for e in found if e.numbered and rec.sense is not None and e.sense == rec.sense]
            if numbered:
                target = numbered[0]
                run.counts[f"{step} root mapped by the book's number"] += 1
            else:
                for label in dict.fromkeys(e.label for e in found):
                    tier = [e for e in found if e.label == label]
                    passed = [e for e in tier if not e.zho or not rec.zho or overlap(e, rec, 0.2)]
                    good = passed or [e for e in tier if run.related(rec, e)]
                    if good:
                        target = closest(good, rec) if passed else good[0]
                        run.counts[f"{step} root mapped to the entry spelled like it: " + ("definitions overlap by a fifth" if passed else "read as related")] += 1
                        break
                if target is None and not found and root in links:
                    target = by_id[links[root]["entry_id"]]
                    links[root]["used"] = True
                    run.counts[f"{step} root linked to a head word spelled slightly differently"] += 1
            rec.targets[k] = target
            if target is not None and not target.named and not getattr(target, "own_root", False) and not phrase(target.form):
                target.own_root = True
                run.counts[f"{step} entry that is a root and names none: its own root"] += 1


def step8(aside: list, run: Run) -> None:
    for rec in aside:
        if not try_derived(rec, run, "08"):
            run.add(rec, 8)
            run.counts["08 set-aside derived forms made entries"] += 1


def step9(aside: list, run: Run) -> list:
    left = []
    for rec in aside:
        if not try_equivalent(rec, run, "09"):
            left.append(rec)
    return left


def step11(left: list, run: Run) -> None:
    for rec in left:
        if not try_equivalent(rec, run, "11"):
            run.add(rec, 11)
            run.counts["11 set-aside equivalents made entries"] += 1


# The dialect of each source label (build_amis_chinese_xml.FILE_DIALECT; a test keeps the two the same). unmarked, F
# and T are all Xiuguluan, and their records are written to one file pair.
FILE_DIALECT = {"S": "unknown", "N": "Southern", "F": "Xiuguluan", "T": "Xiuguluan",
                "unmarked": "Xiuguluan", "Z": "Sakizaya", "Coastal": "Coastal"}
FILE_ORDER = ("unmarked", "F", "T", "N", "S", "Z", "Coastal")


def step13(run: Run) -> list:
    """One root record per spelling per dialect (2026-12-11: "Confirm that we don't have cases with 2 same-spelling
    roots that lack definitions. Those should be merged"; "cross-dialect repeats are fine. Those are separate
    dictionaries anyway."). The record takes the label unmarked if an unmarked entry names the root, otherwise the
    label of the first entry, in source order, that names it."""
    def order(r) -> tuple:
        m = re.match(r"L(\d{5})", line_tag(r.sid))
        return (int(m.group(1)) if m else 0, line_tag(r.sid), FILE_ORDER.index(r.label), r.sid)
    naming: dict[tuple[str, str], list] = defaultdict(list)
    for rec in sorted((e for e in run.entries if e.named), key=order):
        for k, (root, target) in enumerate(zip(rec.named, rec.targets)):
            if target is None:
                naming[(FILE_DIALECT.get(rec.label, rec.label), root)].append((rec, k))
    new: list = []
    used_ids: set[str] = set()
    for (dialect, root), uses in sorted(naming.items(), key=lambda kv: order(kv[1][0][0])):
        home = next((r for r, _ in uses if r.label == "unmarked"), uses[0][0])
        stem = f"{home.label}-{line_tag(home.sid)}-r"
        number = 1
        while f"{stem}{number:02d}" in used_ids:
            number += 1
        made = type(home)(home.label, "headwords", f"{stem}{number:02d}", root, [], [], origin="root")
        made.named, made.targets, made.sense, made.made_in = [], [], None, 13
        used_ids.add(made.sid)
        new.append(made)
        twin = bool(run.by_exact.get((home.label, root)))
        files = sorted({r.label for r, _ in uses}, key=FILE_ORDER.index)
        run.log("13 root record made" + (": spelled like an entry whose definition does not overlap" if twin else ""),
                made, f"first named by {home.form}" + (f"; named in the files {', '.join(files)}" if len(files) > 1 else ""))
        if len(files) > 1:
            run.counts["13 root record named from several files of one dialect"] += 1
        for rec, k in uses:
            rec.targets[k] = made
    return new


def write_roots(run: Run, new: list) -> None:
    for rec in new:
        rec.roots, rec.root_ids = [spell(rec.form)], [rec.sid]
    for rec in run.entries:
        if rec.named:
            pairs = [(t.form if t.origin != "root" and loose(t.form) != loose(r) else r, t.sid) for r, t in zip(rec.named, rec.targets)]
            if any(re.search("[,，]", r) for r, _ in pairs):
                run.log("no root written: a comma cannot be written inside the root attributes", rec)
                continue
            rec.roots, rec.root_ids = [spell(r) for r, _ in pairs], [i for _, i in pairs]
            if len(pairs) > 1:
                run.log("several roots", rec, ", ".join(rec.roots))
            run.counts["entries that name a root"] += 1
        elif getattr(rec, "own_root", False) and not re.search("[,，]", rec.form):
            rec.roots, rec.root_ids = [spell(rec.form)], [rec.sid]
            run.counts["entries their own root"] += 1
        else:
            run.counts["entries with no root attributes"] += 1


def run_steps(records: list) -> tuple[Run, list, list, dict]:
    run = Run()
    records, heads = preliminaries(records, run)
    run.judged = {(r["id"], r["entry_id"]): r for r in table("glottal_judgments.tsv")}
    run.readings = {(r["id"], r["root_entry_id"]): r for r in table("root_readings.tsv")}
    links = {spell(r["root"]): dict(r) for r in table("near_root_links.tsv")}
    by_id = {r.sid: r for r in heads}
    for root, row in links.items():
        target = by_id.get(row["entry_id"])
        if target is None or gate(target.form) != gate(row["entry_form"]):
            raise ValueError(f"near_root_links.tsv: {row['entry_id']} is not the entry {row['entry_form']!r}")
    ordered = sorted(heads, key=lambda r: r.sid)
    step1(ordered, run)
    aside5 = step3_4_5(step2([r for r in ordered if is_derived(r)], run), run)
    aside6 = step6([r for r in ordered if not is_derived(r) and not is_head(r)], run)
    step7(links, by_id, run, "07")
    step8(aside5, run)
    left9 = step9(aside6, run)
    step7(links, by_id, run, "10")
    step11(left9, run)
    step7(links, by_id, run, "12")
    new = step13(run)
    write_roots(run, new)
    for rec in run.entries:
        extra = run.notes_for.get((rec.label, line_tag(rec.sid), spell(rec.form)))
        if extra:
            rec.form_notes += [n for n in dict.fromkeys(extra) if n not in rec.form_notes]
    return run, records, new, links


def apply(records: list) -> tuple[list, list[dict]]:
    run, records, new, links = run_steps(records)
    if run.unjudged:
        lines = "\n".join(f"  {r.sid}\t{r.form}\t{t.sid}\t{t.form}" for r, t in run.unjudged[:20])
        raise ValueError(f"glottal_judgments.tsv: {len(run.unjudged)} pair(s) have no reading, e.g.\n{lines}")
    unused = set(run.judged) - run.used
    if unused:
        raise ValueError(f"glottal_judgments.tsv: {len(unused)} row(s) match no pair the build compares, e.g. {sorted(unused)[:5]}")
    run.unread = list({(id(r), id(t)): (r, t) for r, t in run.unread}.values())
    if run.unread:
        lines = "\n".join(f"  {r.sid}\t{r.form}\t{t.sid}\t{t.form}" for r, t in run.unread[:20])
        raise ValueError(f"root_readings.tsv: {len(run.unread)} pair(s) fail the overlap test and have no reading, e.g.\n{lines}")
    unused = set(run.readings) - run.used_readings
    if unused:
        raise ValueError(f"root_readings.tsv: {len(unused)} row(s) match no pair the build compares, e.g. {sorted(unused)[:5]}")
    missing = [r for r, row in links.items() if not row.get("used")]
    if missing:
        raise ValueError(f"near_root_links.tsv: no entry names the root(s) {sorted(missing)}")
    kept = {id(r) for r in run.entries}
    dictionary_ids = {r.sid for r in run.entries} | {r.sid for r in new}
    stray = [(r.sid, i) for r in [*run.entries, *new] for i in r.root_ids if i not in dictionary_ids]
    if stray:
        raise ValueError(f"root_id outside the head-word (dictionary) files: {stray[:10]}")
    run.report.append({"action": "COUNTS", "id": "", "file": "", "form": "", "detail": "; ".join(f"{k}: {v}" for k, v in sorted(run.counts.items()))})
    return [r for r in records if r.kind != "headwords" or id(r) in kept] + new, run.report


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
