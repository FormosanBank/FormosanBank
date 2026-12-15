"""Rebuild aligned source units from the committed extraction and decisions."""

import hashlib
import json
import shutil

import align_units
import segment_articles
import source_components
from ilrdf_common import ROOT, PROCESSED_FILES, read_jsonl


def main() -> None:
    source = ROOT / "CodeAndDocs/Source"
    manifest = json.loads((source / "manifest.json").read_text())
    for name, expected in manifest["inputs"].items():
        path = source / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"source snapshot differs from review: {path}")
    PROCESSED_FILES["blocks"].parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source / "blocks.jsonl", PROCESSED_FILES["blocks"])
    segment_articles.main()
    source_components.validate_inputs(read_jsonl(PROCESSED_FILES["blocks"]), read_jsonl(PROCESSED_FILES["articles"]))
    align_units.main()


if __name__ == "__main__":
    main()
