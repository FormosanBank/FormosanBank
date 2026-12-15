"""Apply reviewed source-column boundaries and search-index mirror evidence."""

from __future__ import annotations

import hashlib
import json
import csv
from functools import lru_cache
from pathlib import Path


METADATA = Path(__file__).resolve().parents[1] / "Metadata"


def check_hash(block: dict, expected: str) -> None:
    actual = hashlib.sha256(block["clean_text"].encode()).hexdigest()
    if actual != expected:
        raise ValueError(f"source block changed since review: {block['block_id']}")


@lru_cache(maxsize=1)
def component_rows() -> dict[str, dict]:
    rows = [json.loads(line) for line in (METADATA / "source_block_components.jsonl").read_text().splitlines()]
    result = {row["block_id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("duplicate source component decisions")
    for row in rows:
        for part in row["parts"]:
            if part["role"] not in {"form", "translation", "metadata"} or not part["text"]:
                raise ValueError(f"invalid source component: {row['block_id']}")
            if not isinstance(part.get("notes", ""), str):
                raise ValueError(f"source notes must be text: {row['block_id']}")
    return result


@lru_cache(maxsize=1)
def mirror_rows() -> dict[str, dict]:
    groups = json.loads((METADATA / "source_search_mirrors.json").read_text())
    return {pair["alias"]: pair for group in groups for pair in group["blocks"]}


def canonical_block_id(block_id: str) -> str:
    rows = mirror_rows()
    visited = set()
    while block_id in rows:
        if block_id in visited:
            raise ValueError(f"cyclic source mirror: {block_id}")
        visited.add(block_id)
        block_id = rows[block_id]["canonical"]
    return block_id


def distinct_source_blocks(blocks: list[dict]) -> list[dict]:
    """Collapse only matching positions in explicitly reviewed spread mirrors."""
    seen = set()
    result = []
    for block in blocks:
        block_id = block["block_id"]
        mirror = mirror_rows().get(block_id)
        if mirror:
            check_hash(block, mirror["sha256"])
        canonical = canonical_block_id(block_id)
        if canonical not in seen:
            result.append(block)
            seen.add(canonical)
    return result


def reviewed_components(block: dict) -> list[dict] | None:
    row = component_rows().get(block["block_id"])
    if row is None:
        return None
    check_hash(block, row["source_sha256"])
    has_translation = any(part["role"] == "translation" for part in row["parts"])
    result = []
    for index, part in enumerate(row["parts"]):
        child = dict(block)
        child.update(
            clean_text=part["text"],
            reviewed_role=part["role"],
            component_key=f"{canonical_block_id(block['block_id'])}:{index}",
            source_notes=part.get("notes", ""),
            starts_unit=part["role"] == "form" and has_translation and not part.get("continue_form"),
            ends_unit=part.get("ends_unit", False),
            # Reading order: a line the extraction put after the text it heads
            # (e.g. a heading printed at the top of a page, extracted last).
            place_before=row.get("place_before", ""),
        )
        result.append(child)
    return result


@lru_cache(maxsize=1)
def layout_groups() -> tuple[dict, ...]:
    return tuple(json.loads((METADATA / "source_layout_groups.json").read_text()))


def layout_components(article_id: str, blocks: list[dict], evidence_blocks: list[dict]) -> list[dict]:
    active = {block["block_id"] for block in blocks}
    groups = [group for group in layout_groups() if group["article_id"] == article_id and active.intersection(group["block_ids"])]
    by_block = {block_id: group for group in groups for block_id in group["block_ids"]}
    if len(by_block) != sum(len(group["block_ids"]) for group in groups):
        raise ValueError(f"overlapping reviewed layouts: {article_id}")
    source = {block["block_id"]: block for block in evidence_blocks}
    for group in groups:
        for block_id in group["block_ids"]:
            if block_id not in source:
                raise ValueError(f"missing reviewed layout source: {block_id}")
            check_hash(source[block_id], group["block_sha256"][block_id])
    emitted = set()
    result = []
    for block in blocks:
        group = by_block.get(block["block_id"])
        if not group:
            result.append(block)
            continue
        if group["group_id"] in emitted:
            continue
        emitted.add(group["group_id"])
        for index, entry in enumerate(group["entries"]):
            entry_id = entry.get("entry_id", str(index))
            entry_blocks = entry.get("source_block_ids", group["block_ids"])
            if not set(entry_blocks).issubset(group["block_ids"]):
                raise ValueError(f"entry source outside reviewed layout: {group['group_id']}:{entry_id}")
            for role in ("form", "translation"):
                if not entry.get(role):
                    continue
                child = dict(block)
                pages = [int(source[block_id]["page_number"]) for block_id in entry_blocks]
                child.update(
                    clean_text=entry[role], reviewed_role=role,
                    component_key=f"{group['group_id']}:{entry_id}:{role}",
                    source_block_ids=entry_blocks,
                    page_number=min(pages), source_page_end=max(pages),
                    starts_unit=role == "form", source_notes=entry.get("notes", ""),
                    ends_unit=role == "translation" or not entry.get("translation"),
                    translation_alternates=entry.get("translation_alternates", []) if role == "form" else [],
                    form_alternates=entry.get("form_alternates", []) if role == "form" else [],
                    translation_language=entry.get("translation_language", "zho"),
                    variant_of=entry.get("variant_of", ""),
                    words=entry.get("words", []) if role == "form" else [],
                )
                result.append(child)
    return result


def source_component_key(block: dict) -> str:
    return block.get("component_key", canonical_block_id(block["block_id"]))


def validate_inputs(blocks: list[dict], articles: list[dict]) -> None:
    source = {block["block_id"]: block for block in blocks}
    if len(source) != len(blocks):
        raise ValueError("duplicate source block IDs")
    for row in component_rows().values():
        check_hash(source[row["block_id"]], row["source_sha256"])
    for alias, row in mirror_rows().items():
        check_hash(source[alias], row["sha256"])
        if source[alias]["clean_text"] != source[canonical_block_id(alias)]["clean_text"]:
            raise ValueError(f"source mirror differs from its canonical occurrence: {alias}")
    by_article = {article["article_id"]: article for article in articles}
    for group in layout_groups():
        article = by_article[group["article_id"]]
        names = [entry["entry_id"] for entry in group["entries"]]
        if len(names) != len(set(names)):
            raise ValueError(f"duplicate layout entry IDs: {group['group_id']}")
        for bid in group["block_ids"]:
            block = source[bid]
            check_hash(block, group["block_sha256"][bid])
            if block["issue_id"] != article["issue_id"] or not int(article["page_start"]) <= int(block["page_number"]) <= int(article["page_end"]):
                raise ValueError(f"layout source outside its article: {bid}")
        for entry in group["entries"]:
            if not isinstance(entry.get("notes", ""), str):
                raise ValueError(f"source notes must be text: {group['group_id']}:{entry['entry_id']}")
            words = entry.get("words", [])
            if words and " ".join(word["form"] for word in words) != entry["form"]:
                raise ValueError(f"source word tiers differ from FORM: {group['group_id']}:{entry['entry_id']}")
            for word in words:
                morphemes = word.get("morphemes", [])
                if morphemes and "".join(morph["form"] for morph in morphemes) != word["form"]:
                    raise ValueError(f"source morphemes differ from word: {group['group_id']}:{entry['entry_id']}")
    validate_corrections(source)


def validate_corrections(source: dict[str, dict]) -> None:
    with (METADATA / "source_corrections.csv").open(newline="", encoding="utf-8") as handle:
        corrections = list(csv.DictReader(handle))
    for correction in corrections:
        rows = [row for row in component_rows().values() if row.get("preserved_correction") == correction["unit_id"]]
        if len(rows) != 1:
            raise ValueError(f"missing or repeated preserved correction: {correction['unit_id']}")
        row = rows[0]
        original = source[row["block_id"]]["clean_text"]
        corrected = " ".join(part["text"] for part in row["parts"] if part["role"] == "form")
        baseline = correction["source_text"]
        if hashlib.sha256(baseline.encode()).hexdigest() != correction["source_text_sha256"] or baseline.count(original) != 1 or baseline.replace(original, corrected, 1) != correction["corrected_text"]:
            raise ValueError(f"reviewed correction changed: {correction['unit_id']}")
