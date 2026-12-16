#!/usr/bin/env python3
"""Check the swadesh_id registry and the items that share an id (POL-069).

An S or W with a `swadesh_id` is the same item as every other S or W, in any
language, dialect or corpus, that carries the same value. This runs the two
checks that need the whole bank rather than one file:

  V175 HARD  the registry (QC/validation/swadesh_registry.tsv) lists each id
             once, as <set>:<key>, with its set in swadesh_sets.tsv
  V176 SOFT  the items sharing an id have Mandarin or English translations
             that overlap at least 80% with the most common one

(V174, every id an XML file uses is registered, runs per file in
validate_xml.py.)

    python QC/validation/validate_swadesh.py                    # all of Corpora/
    python QC/validation/validate_swadesh.py --path <dir-or-file> ...

--path adds XML outside Corpora/ (e.g. a dev repo's output) to the published
items, so new items are compared with what is already in the bank; a file
under Corpora/ is never read twice. Exit 1 on any HARD finding unless
--no-exit-on-hard.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_HERE = Path(__file__).resolve()
sys.path.insert(0, str(_HERE.parents[2]))

from lxml import etree  # noqa: E402

from QC.validation._report import report_findings  # noqa: E402
from QC.validation._swadesh import (  # noqa: E402
    REGISTRY, REGISTRY_COLUMNS, SETS, SETS_COLUMNS, read_tsv, split_ids,
)
from QC.validation.rules.swadesh import (  # noqa: E402
    Item, language, v175_swadesh_registry_valid, v176_swadesh_translations_agree,
)

_XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
_MARK = b"swadesh_id="


def published_files(corpora: Path) -> list[Path]:
    """Every .xml under a corpus's XML/ folder."""
    if not corpora.is_dir():
        return []
    return sorted(p for c in corpora.iterdir() if (c / "XML").is_dir()
                  for p in (c / "XML").rglob("*.xml"))


def _translations(elem: etree._Element) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """Each language's translations of one element, the plain one before any `ver` variants."""
    by_lang: dict[str, list[tuple[bool, str]]] = {}
    for t in elem.findall("TRANSL"):
        text = "".join(t.itertext()).strip()
        if text and t.get(_XML_LANG):
            by_lang.setdefault(language(t.get(_XML_LANG)), []).append((t.get("ver") is not None, text))
    return tuple((lang, tuple(x for _v, x in sorted(ts, key=lambda p: p[0])))
                 for lang, ts in sorted(by_lang.items()))


def items_in(path: Path) -> list[Item]:
    """The S and W in one file that carry a swadesh_id (fast skip if none)."""
    if _MARK not in path.read_bytes():
        return []
    try:
        root = etree.parse(str(path)).getroot()
    except etree.XMLSyntaxError:
        return []  # validate_xml reports parse errors
    # an S or W with several comma-separated values is an item of each (POL-069)
    return [Item(swadesh_id=value, path=path,
                 location=f"{e.tag}[@id={e.get('id')!r}]",
                 translations=_translations(e),
                 several=len(split_ids(e.get("swadesh_id"))) > 1)
            for e in root.iter("S", "W") for value in split_ids(e.get("swadesh_id"))]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--corpora", type=Path, default=_HERE.parents[2] / "Corpora",
                        help="published corpora root (default: this checkout's Corpora/)")
    parser.add_argument("--path", type=Path, nargs="*", default=[],
                        help="extra XML files or folders to check with the published items")
    parser.add_argument("--registry", type=Path, default=REGISTRY)
    parser.add_argument("--sets", type=Path, default=SETS)
    parser.add_argument("--csv", type=Path, default=Path("logs") / "validate_swadesh_findings.csv",
                        help="where ALL findings are written as one CSV (overwritten per run)")
    parser.add_argument("--no-exit-on-hard", action="store_true")
    args = parser.parse_args(argv)

    files = {p.resolve() for p in published_files(args.corpora)}
    for extra in args.path:
        files |= {p.resolve() for p in ([extra] if extra.is_file() else extra.rglob("*.xml"))}
    items = [item for p in sorted(files) for item in items_in(p)]
    print(f"{len(items)} items carry a swadesh_id, in "
          f"{len({i.path for i in items})} of {len(files)} files; "
          f"{len({i.swadesh_id for i in items})} distinct ids.", file=sys.stderr)

    findings = v175_swadesh_registry_valid(read_tsv(args.registry, REGISTRY_COLUMNS),
                                           read_tsv(args.sets, SETS_COLUMNS))
    findings += v176_swadesh_translations_agree(items)
    has_hard = report_findings(findings, args.csv, file_count=len(files))
    return 1 if has_hard and not args.no_exit_on_hard else 0


if __name__ == "__main__":
    sys.exit(main())
