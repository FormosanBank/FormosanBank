#!/usr/bin/env python3
"""Dictionary headword history, reconstructed from git.

For every first-parent commit on the current branch that changed published
corpus XML and had at least one dictionary file (TEXT ``dictionary="yes"``),
one row per (language, dialect) and one row per language with its dialects
pooled (``dialect`` left empty). Columns:

    date, commit, language, dialect, headwords, unique_spellings

``headwords`` counts entries with a definition; ``unique_spellings`` counts
their distinct spellings (standard tier, original fallback). The rule is
``corpus_counts.dictionary_headwords``. A language's pooled row counts a
spelling once however many of its dialects have it, so it can be less than
the sum of its dialect rows. The total over all languages is the sum of the
pooled rows. The documentation site draws its dictionary figures from this
file (statistics/dictionary_history.csv).

    python QC/dictionary_history.py rebuild --csv statistics/dictionary_history.csv
    python QC/dictionary_history.py extend  --csv statistics/dictionary_history.csv

``extend`` resumes from the CSV's last commit. It rebuilds instead when there
is no CSV, when that commit is no longer an ancestor of HEAD, or when the
counting code (RULE_INPUTS) changed since it, because then the cached rows
were counted under other rules. Commits before the first dictionary file have
no rows. Each git blob is read once; only blobs that mention
``dictionary="yes"`` are parsed.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus_counts  # noqa: E402
import corpus_metrics  # noqa: E402  (git helpers; imported, not changed)

HISTORY_FIELDS = ("date", "commit", "language", "dialect", "headwords", "unique_spellings")
ALL_DIALECTS = ""  # the dialect value of a language's pooled row
UNKNOWN_DIALECT = "unknown"
# Cheap test before parsing: a file without this text cannot be a dictionary.
DICTIONARY_MARK = re.compile(rb"""dictionary\s*=\s*["']yes["']""")
# Code and data the counts depend on. If any changed since the cached tip,
# every row is recounted.
RULE_INPUTS = ("QC/corpus_counts.py", "QC/xml_forms.py", "QC/dictionary_history.py", "languages.csv")


def progress(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def record_for(content: bytes) -> dict | None:
    """Language, dialect and headword spellings of one file version; None if
    it is not a dictionary."""
    if not DICTIONARY_MARK.search(content):
        return None
    root = ET.fromstring(content)
    spellings = corpus_counts.dictionary_headwords(root)
    if spellings is None:
        return None
    code, dialect = root.get(corpus_counts.XML_LANG), root.get("dialect")
    language = corpus_counts.resolve_language(code, dialect)
    if language is None:
        language = f"Unknown ({code})" if code else "Unknown"
    return {"language": language, "dialect": dialect or UNKNOWN_DIALECT, "spellings": spellings}


def _listing(repo_root: Path, commit: str) -> dict[str, str]:
    """Published XML path -> blob id at ``commit``."""
    raw = corpus_metrics.run_git_bytes(["ls-tree", "-r", "-z", commit, "--", "Corpora"], repo_root).stdout
    out = {}
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        meta, _, path_bytes = entry.partition(b"\t")
        fields = meta.decode().split()
        path = path_bytes.decode("utf-8", errors="replace")
        if len(fields) >= 3 and fields[1] == "blob" and corpus_counts.is_published_xml(path):
            out[path] = fields[2]
    return out


class Walker:
    """Dictionary files (path -> record) advanced commit by commit, with a blob memo."""

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = Path(repo_root)
        self.memo: dict[str, dict | None] = {}
        self.state: dict[str, dict] = {}
        self.parse_errors = 0

    def _read(self, items: list[tuple[str, str]]) -> None:
        missing = [oid for _path, oid in items if oid not in self.memo]
        blobs = corpus_metrics.read_git_blobs(self.repo_root, missing) if missing else {}
        for path, oid in items:
            if oid in self.memo:
                continue
            try:
                self.memo[oid] = record_for(blobs[oid])
            except Exception as exc:  # malformed XML at some past commit
                progress(f"  parse error in {path} ({oid[:8]}): {exc}")
                self.parse_errors += 1
                self.memo[oid] = None
        for path, oid in items:
            if self.memo[oid] is None:
                self.state.pop(path, None)
            else:
                self.state[path] = self.memo[oid]

    def seed(self, commit: str) -> None:
        """Load the dictionary files as they were at ``commit``."""
        self.state = {}
        self._read(list(_listing(self.repo_root, commit).items()))

    def apply(self, commit: str) -> None:
        """Apply one commit's XML changes (against its first parent)."""
        changes = corpus_metrics.changed_xml_files(self.repo_root, commit)
        for change in changes:
            if change.status == "D":
                self.state.pop(change.path, None)
        self._read([
            (c.path, c.new_oid) for c in changes
            if c.status != "D" and c.new_oid and corpus_counts.is_published_xml(c.path)
        ])

    def rows(self, commit: str, date: str | None = None) -> list[dict]:
        headwords: dict[tuple[str, str], int] = defaultdict(int)
        spellings: dict[tuple[str, str], set[str]] = defaultdict(set)
        for record in self.state.values():
            for key in ((record["language"], record["dialect"]), (record["language"], ALL_DIALECTS)):
                headwords[key] += len(record["spellings"])
                spellings[key].update(record["spellings"])
        if not headwords:
            return []
        date = date or corpus_metrics.commit_date(self.repo_root, commit)
        return [
            {"date": date, "commit": commit, "language": language, "dialect": dialect,
             "headwords": headwords[(language, dialect)],
             "unique_spellings": len(spellings[(language, dialect)])}
            for language, dialect in sorted(headwords)
        ]


def _walk(walker: Walker, commits: list[str]) -> list[dict]:
    rows: list[dict] = []
    for index, commit in enumerate(commits, start=1):
        walker.apply(commit)
        commit_rows = walker.rows(commit)
        rows.extend(commit_rows)
        total = sum(r["headwords"] for r in commit_rows if r["dialect"] == ALL_DIALECTS)
        progress(f"[{index}/{len(commits)}] {commit[:9]} {total:,} headwords; "
                 f"{len(walker.memo):,} blobs read")
    return rows


def rebuild(repo_root: Path) -> list[dict]:
    """Rows for every XML-changing first-parent commit up to HEAD."""
    repo_root = Path(repo_root)
    commits = corpus_metrics.history_commits(repo_root, 0)
    progress(f"rebuild: {len(commits)} XML-changing commit(s)")
    return _walk(Walker(repo_root), commits)


def _rules_changed(repo_root: Path, tip: str) -> bool:
    proc = corpus_metrics.run_git_bytes(["diff", "--name-only", tip, "HEAD", "--", *RULE_INPUTS], repo_root)
    return bool(proc.stdout.strip())


def extend(repo_root: Path, csv_path: Path) -> list[dict]:
    """The cached rows plus rows for XML-changing commits after the cached tip."""
    repo_root = Path(repo_root)
    rows = load_csv(csv_path)
    tip = rows[-1]["commit"] if rows else ""
    if not tip or not corpus_metrics.is_ancestor(repo_root, tip):
        progress(f"extend: cached tip {tip[:9] or '(none)'} is not an ancestor of HEAD; rebuilding")
        return rebuild(repo_root)
    if _rules_changed(repo_root, tip):
        progress(f"extend: counting rules changed since {tip[:9]}; rebuilding")
        return rebuild(repo_root)
    commits = corpus_metrics.commits_after(repo_root, tip, 0)
    if not commits:
        progress("extend: no new XML-changing commits")
        return rows
    progress(f"extend: seeding from {tip[:9]}, adding {len(commits)} commit(s)")
    walker = Walker(repo_root)
    walker.seed(tip)
    return rows + _walk(walker, commits)


def load_csv(path: Path) -> list[dict]:
    if not Path(path).is_file():
        return []
    with open(path, newline="", encoding="utf-8") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def write_csv(rows: list[dict], path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=HISTORY_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows({field: str(row[field]) for field in HISTORY_FIELDS} for row in rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mode", choices=("rebuild", "extend"))
    parser.add_argument("--csv", type=Path, default=Path("statistics/dictionary_history.csv"))
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    rows = rebuild(args.repo) if args.mode == "rebuild" else extend(args.repo, args.csv)
    write_csv(rows, args.csv)
    progress(f"wrote {len(rows):,} row(s) to {args.csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
