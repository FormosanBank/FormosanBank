"""Resolve reviewed identifiers without depending on alignment order."""

from pathlib import Path

from ilrdf_common import ROOT, read_csv, sha256_text, valid_xml_id


def source_key(unit: dict) -> tuple[str, tuple[str, ...], int]:
    components = unit["form_component_ids"]
    if isinstance(components, str):
        components = components.split("|")
    return unit["article_id"], tuple(components), int(unit["source_segment"])


def load_ids(
    units: list[dict], metadata: Path = ROOT / "CodeAndDocs/Metadata"
) -> tuple[dict[str, str], dict[str, str]]:
    text_rows = read_csv(metadata / "text_ids.csv")
    text_ids = {row["article_id"]: row["text_id"] for row in text_rows}
    if len(text_ids) != len(text_rows) or len(set(text_ids.values())) != len(text_rows):
        raise ValueError("duplicate reviewed TEXT identifiers")
    if set(text_ids) != {unit["article_id"] for unit in units}:
        raise ValueError("reviewed TEXT identifiers do not cover the current articles")

    rows = read_csv(metadata / "source_ids.csv")
    by_source = {source_key(row): row for row in rows}
    if len(by_source) != len(rows):
        raise ValueError("duplicate reviewed sentence source keys")
    ids = [row["sentence_id"] for row in rows]
    if len(set(ids)) != len(ids) or any(value != valid_xml_id(value) for value in ids):
        raise ValueError("invalid or duplicate reviewed sentence identifiers")
    if any(value != valid_xml_id(value) for value in text_ids.values()):
        raise ValueError("invalid reviewed TEXT identifier")

    sentence_ids = {}
    used = set()
    for unit in units:
        key = source_key(unit)
        row = by_source.get(key)
        if row is None:
            raise ValueError(f"source has no reviewed identifier: {unit['unit_id']}")
        if key in used or unit["unit_id"] in sentence_ids:
            raise ValueError(f"repeated aligned source: {unit['unit_id']}")
        if sha256_text(unit["formosan_unit_clean"]) != row["form_sha256"]:
            raise ValueError(f"source changed since identifier review: {unit['unit_id']}")
        used.add(key)
        sentence_ids[unit["unit_id"]] = row["sentence_id"]
    if used != set(by_source):
        raise ValueError("reviewed sentence identifiers were not consumed")

    by_component = {component: unit for unit in units for component in unit["form_component_ids"]}
    variants = {}
    for unit in units:
        if not unit.get("variant_of"):
            continue
        base = by_component.get(unit["variant_of"])
        if base is None or base.get("variant_of"):
            raise ValueError(f"optional reading has no base: {unit['unit_id']}")
        base_id = sentence_ids[base["unit_id"]]
        variants.setdefault(base_id, set()).add(sentence_ids[unit["unit_id"]])
    for base_id, readings in variants.items():
        expected = {base_id + ("-opt" if number == 2 else f"-opt{number}") for number in range(2, len(readings) + 2)}
        if readings != expected:
            raise ValueError(f"optional reading identifiers differ from their base: {base_id}")
    return text_ids, sentence_ids
