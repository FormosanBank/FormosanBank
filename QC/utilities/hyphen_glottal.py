#!/usr/bin/env python3
"""Hyphens that stand for a glottal stop: a reference of spellings, and the rule standardize.py applies with it.

Background (Bunun). The 2005 orthography (Ortho94) prints '-' as a syllable separator, and its own examples
(tan-a', ta-aza 'listen') are words the 2024 orthography (Ortho113, Bunun note 1) says have a glottal stop:
"現在若發音為喉塞音則應回歸喉塞音字母「’」，如郡群的[taʔaða]「聽」寫為 ta'aza 而非 ta-aza". A source written the
older way therefore has hyphens that are glottal stops and hyphens that are not (Junqun sa-ia, written saia by
every text that writes the glottal stop with '). Which is which is decided word by word, from how texts that do
write the glottal stop with ' spell the same word in the same dialect.

The rule (maintainer, 2026-12-16, ePark decision card r15-bunun-hyphen, note): "Where the same dialect's
reference writes ' at least thrice as often as -; everything else unchanged. Beyond that, treat as Ortho94. Wire
this in for other Bunun_94_113 conversions (will require a new flag or something on the standardizer)."

So, for a word of the standard tier with a hyphen between two letters: A = how often the reference of the file's
dialect writes the word with every such hyphen replaced by ', H = how often it writes the word with the hyphens.
If A >= RATIO * H and A > 0, the hyphens become '. Otherwise the word is left as it is. Comparison ignores case;
the word keeps its own case.

The reference (build it with this script) is a TSV: dialect, word, count. It counts the whole words of the
original sentence FORM (the source's spelling) of every file of one language whose text writes ' at least
--min-apostrophes times and a hyphen inside a word at most --max-hyphens times per 1000 words, i.e. texts that
write the glottal stop with ' and rarely use the hyphen. A word is a run of letters with ' or - inside it.

    python QC/utilities/hyphen_glottal.py --language bnn --corpora_path Corpora --out <reference.tsv>

standardize.py applies it with --hyphen-glottal-reference <reference.tsv> (only together with --tsv_path).
"""
import argparse
import collections
import csv
import glob
import os
import re
import sys
import xml.etree.ElementTree as ET

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
WORD = re.compile(r"[^\W\d_](?:[\w'\-]*[\w'])?")
INNER_HYPHEN = re.compile(r"(?<=[^\W\d_])-(?=[^\W\d_])")
APOSTROPHES = "'’ʼ"
DEFAULT_RATIO = 3


def _words(text):
    return [m.group(0).lower().strip("-") for m in WORD.finditer(text or "")]


def _sentences(path, language):
    """(dialect, original sentence FORM text) for every S of `language` in one file."""
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError:
        return
    lang0, dial0 = root.get(XML_LANG), root.get("dialect")
    for s in root.iter("S"):
        if s.get(XML_LANG, lang0) != language:
            continue
        forms = [f for f in s.findall("FORM") if f.get("kindOf") == "original"] or \
                [f for f in s.findall("FORM") if f.get("kindOf") is None]
        if forms and forms[0].text:
            yield s.get("dialect", dial0) or "", forms[0].text


def build_reference(corpora_path, language, min_apostrophes=10.0, max_hyphens=10.0, exclude=()):
    """Return (Counter keyed (dialect, word), list of (file, words, apostrophes, hyphens, used))."""
    counts, files = collections.Counter(), []
    paths = sorted(glob.glob(os.path.join(corpora_path, "**", "*.xml"), recursive=True))
    for path in paths:
        if "/CodeAndDocs/" in path.replace(os.sep, "/") or any(x in path for x in exclude):
            continue
        with open(path, "rb") as fh:
            head = fh.read(4000)
            if f'xml:lang="{language}"'.encode() not in head and f"xml:lang='{language}'".encode() not in head:
                continue
        sents = list(_sentences(path, language))
        n = sum(len(t.split()) for _, t in sents)
        if not n:
            continue
        ap = sum(t.count(c) for _, t in sents for c in APOSTROPHES)
        hy = sum(len(INNER_HYPHEN.findall(t)) for _, t in sents)
        used = 1000 * ap / n >= min_apostrophes and 1000 * hy / n <= max_hyphens
        files.append((path, n, ap, hy, used))
        if used:
            for dialect, text in sents:
                for w in _words(text.replace("’", "'").replace("ʼ", "'")):
                    counts[(dialect, w)] += 1
    return counts, files


def write_reference(counts, out):
    with open(out, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["dialect", "word", "count"])
        for (d, word), n in sorted(counts.items()):
            w.writerow([d, word, n])


def load_reference(path):
    """{dialect: {word: count}} from a reference TSV."""
    ref = collections.defaultdict(dict)
    with open(path, encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            ref[row["dialect"]][row["word"]] = int(row["count"])
    return ref


def convert_word(word, counts, ratio=DEFAULT_RATIO, count_solid=False):
    """The word with its letter-hyphen-letter hyphens made ' when the reference says so; else the word.
    count_solid: also count the solid spelling (hyphens dropped) against ' (off: the rule as ruled)."""
    if not INNER_HYPHEN.search(word):
        return word
    key = word.lower()
    a = counts.get(INNER_HYPHEN.sub("'", key), 0)
    h = counts.get(key, 0) + (counts.get(INNER_HYPHEN.sub("", key), 0) if count_solid else 0)
    if a > 0 and a >= ratio * h:
        return INNER_HYPHEN.sub("'", word)
    return word


def convert_text(text, counts, ratio=DEFAULT_RATIO, count_solid=False):
    """Apply convert_word to every word of a text; returns (new text, number of words changed)."""
    changed = 0

    def one(m):
        nonlocal changed
        w = m.group(0)
        core = w.strip("-")
        lead = w[:len(w) - len(w.lstrip("-"))]
        trail = w[len(w.rstrip("-")):]
        new = convert_word(core, counts, ratio, count_solid)
        if new != core:
            changed += 1
        return lead + new + trail

    return WORD.sub(one, text), changed


def apply_to_element(element, reference, dialect, ratio=DEFAULT_RATIO, count_solid=False):
    """Convert the standard FORMs of an S or W element (M keeps its segmentation). Returns words changed."""
    if element.tag not in ("S", "W"):
        return 0
    counts = reference.get(dialect or "", {})
    if not counts:
        return 0
    n = 0
    for form in element.findall("FORM[@kindOf='standard']"):
        if form.text:
            form.text, k = convert_text(form.text, counts, ratio, count_solid)
            n += k
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--language", required=True, help="ISO 639-3 code, e.g. bnn")
    ap.add_argument("--corpora_path", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--min-apostrophes", type=float, default=10.0, help="per 1000 words (default 10)")
    ap.add_argument("--max-hyphens", type=float, default=10.0, help="per 1000 words (default 10)")
    ap.add_argument("--exclude", nargs="*", default=[], help="skip files whose path contains any of these")
    a = ap.parse_args(argv)
    counts, files = build_reference(a.corpora_path, a.language, a.min_apostrophes, a.max_hyphens, a.exclude)
    write_reference(counts, a.out)
    used = [f for f in files if f[4]]
    print(f"{len(files)} files of {a.language}; {len(used)} in the reference "
          f"({sum(f[1] for f in used):,} words); {len(counts):,} (dialect, word) rows -> {a.out}")
    for path, n, ap_, hy, u in files:
        print(f"  {'USED' if u else 'left out':8} {n:7} words  ' {1000 * ap_ / n:6.1f}/1000  - {1000 * hy / n:6.1f}/1000  {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
