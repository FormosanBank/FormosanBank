"""Read the swadesh_id registry (POL-069).

Two tab-separated files beside this module:

    swadesh_sets.tsv      set, corpora, key_source, description
    swadesh_registry.tsv  swadesh_id, set, label

Every `swadesh_id` an S or W carries (each value, when it holds several
comma-separated) must be a row of the registry (V174);
the registry lists each id once and every id is `<set>:<key>` with its set
in swadesh_sets.tsv (V175). Items that share an id are equivalents across
languages, dialects and corpora; V176 checks that their translations agree.
"""
from __future__ import annotations

import csv
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
REGISTRY = HERE / "swadesh_registry.tsv"
SETS = HERE / "swadesh_sets.tsv"

REGISTRY_COLUMNS = ["swadesh_id", "set", "label"]


def split_ids(value: str | None) -> list[str]:
    """The identifiers one swadesh_id attribute holds: one, or several comma-separated (an item that is the
    equivalent of different items under different meanings carries one per meaning; POL-069)."""
    return [v.strip() for v in (value or "").split(",") if v.strip()]
SETS_COLUMNS = ["set", "corpora", "key_source", "description"]


def read_tsv(path: Path, columns: list[str]) -> list[dict[str, str]]:
    """Rows of a registry TSV, each with its 2-based line number under '_line'.

    Raises ValueError when the header is not exactly `columns`.
    """
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        if reader.fieldnames != columns:
            raise ValueError(f"{path.name}: header {reader.fieldnames} is not {columns}")
        rows = []
        for line, row in enumerate(reader, start=2):
            row = {k: (v or "").strip() for k, v in row.items() if k is not None}
            row["_line"] = str(line)
            rows.append(row)
        return rows


@lru_cache(maxsize=4)
def registered_ids(registry: Path = REGISTRY) -> frozenset[str]:
    """Every swadesh_id the registry lists."""
    return frozenset(r["swadesh_id"] for r in read_tsv(registry, REGISTRY_COLUMNS))


def labels(registry: Path = REGISTRY) -> dict[str, str]:
    """swadesh_id -> its registry label (the first row, if listed twice)."""
    out: dict[str, str] = {}
    for r in read_tsv(registry, REGISTRY_COLUMNS):
        out.setdefault(r["swadesh_id"], r["label"])
    return out
