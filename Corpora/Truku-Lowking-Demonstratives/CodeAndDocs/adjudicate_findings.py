#!/usr/bin/env python3
"""Require zero HARD findings and disposition every current diagnostic."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
# FormosanBank is never pinned (maintainer 2026-11-29: "We only record what was used to build.
# That's it. Nothing else. We do not pin. Ever"); the commit used is only recorded.
REASONS = {
    "V060": (
        "reviewed_source_limit",
        "The source supplies no segmentation for these sentences, chiefly appendix dialogue, abstract, schema, and inline records; no W tier was invented.",
    ),
    "V148": (
        "reviewed_source_limit",
        "The book prints no gloss line for these sentences (appendix transcript lines, the Truku abstract, inline prose examples); no word tier was invented. Maintainer, port audit card V1 (2026-11-29): \"Record: the book prints no gloss line for them\".",
    ),
    "V114": (
        "reviewed_retained",
        "Layout around <UNCLEAR/>: a FORM that is only <UNCLEAR/> is written on its own line, and one space remains before a second <UNCLEAR/> in a sentence (port audit step 3, accepted 2026-11-30).",
    ),
    "V141": (
        "reviewed_source_limit",
        "ex111_turn01_s3: the book's sentence line stops before its last two gloss lines; the word tier follows the gloss lines (port audit step 3, accepted 2026-11-30).",
    ),
    "V153": (
        "reviewed_validator_limit",
        "The shared validator reads a ~ between two Chinese characters as a placeholder; here 重疊~X is reduplication (dissertation footnote 18), so form and gloss agree. Maintainer, port audit card V153 (2026-11-30): \"Record these 33 as a known validator limitation\". The rest follow the book.",
    ),
    "V154": (
        "reviewed_derived_tier",
        "All in the standard gloss tier: Leipzig codes written under xml:lang=\"zho\" (the bank-wide POL-036 / V085 issue); no original gloss is affected.",
    ),
    "V061": (
        "reviewed_source_limit",
        "The printed analysis either lacks a safe morpheme/gloss alignment or uses source reduplication notation that the validator does not count as a boundary.",
    ),
    "V065": (
        "reviewed_source_limit",
        "The source supplies no independent word gloss or no safe word-to-gloss mapping for these W tiers; no gloss was invented.",
    ),
    "V116": (
        "reviewed_retained",
        "The characters are source-attested prosody, ellipsis, accented text, or the Truku vowel `ʉ`, preserved in immutable reviewed tiers.",
    ),
    "V122": (
        "reviewed_retained",
        "Parentheses and slashes occur in source translations or analysis notation, not as unexpanded sentence-FORM alternatives.",
    ),
    "V144": (
        "reviewed_source_limit",
        "Forty-two canonical source records have unequal printed segmentation and gloss rows; safe tiers and exact full strings are retained without guessed mappings.",
    ),
    "V147": (
        "reviewed_derived_tier",
        "The original Ortho94 PHON tier mechanically preserves legacy tilde variants; the separate standard PHON tier uses the current Ortho113 mapping.",
    ),
}


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists() or not path.stat().st_size:
        return []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


def warning_lines(path: Path) -> list[str]:
    if not path.exists():
        return []
    return [
        line.strip()
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines()
        if "WARNING" in line or "UserWarning" in line
    ]


def finding_count(row: dict[str, str]) -> int:
    value = row.get("count", "1")
    return int(value) if value.isdigit() else 1


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--qc-dir", type=Path, required=True)
    args = parser.parse_args()
    qc_dir = args.qc_dir if args.qc_dir.is_absolute() else ROOT / args.qc_dir

    findings: dict[str, list[dict[str, str]]] = {}
    for name in ("validate_xml", "validate_text", "validate_glosses"):
        rows = read_csv(qc_dir / f"{name}.csv")
        require(
            not any(row.get("severity") == "HARD" for row in rows),
            f"HARD findings remain in {name}.csv",
        )
        unexpected = sorted(
            {row.get("rule_id", "") for row in rows if row.get("rule_id") not in REASONS}
        )
        require(not unexpected, f"Unadjudicated rules in {name}.csv: {unexpected}")
        findings[name] = rows

    duplicates: dict[str, list[dict[str, str]]] = {}
    for tier in ("original", "standard"):
        rows = read_csv(qc_dir / f"duplicate_{tier}.csv")
        # Repeats in texts and dialogues are kept (maintainer, 2026-11-29: "If by 'folding'
        # you mean excluding repeats, that applies to examle sentences. It does not apply to
        # texts or dialogues."); the duplicate check reports them SOFT.
        require(all(row.get("severity") == "SOFT" for row in rows), f"HARD {tier}-tier duplicate rows")
        duplicates[tier] = rows

    registry_rows = read_csv(qc_dir / "validate_registries.csv")
    require(
        all(
            row.get("severity") == "SOFT" and row.get("rule_id") == "V153"
            for row in registry_rows
        ),
        "Unexpected shared-registry finding",
    )

    exits = read_csv(qc_dir / "exit_codes.csv")
    require(exits and all(row["exit_code"] == "0" for row in exits), "A QC command failed")
    dependency = json.loads((qc_dir / "public_dependency.json").read_text(encoding="utf-8"))
    require(
        "immutable tier failures: 0"
        in (qc_dir / "verify_reviewed_delivery.stdout.txt").read_text(encoding="utf-8"),
        "Complete reviewed-ledger delivery audit did not pass",
    )
    require(
        "source alignment audit failures: 0"
        in (qc_dir / "source_alignment.stdout.txt").read_text(encoding="utf-8"),
        "Appendix source-alignment audit did not pass",
    )
    require(
        "source spot check failures: 0"
        in (qc_dir / "source_spot_checks.stdout.txt").read_text(encoding="utf-8"),
        "Distributed source checks did not pass",
    )
    source_page_log = qc_dir / "source_page_lines.stdout.txt"
    if source_page_log.exists():
        require(
            "source page-line audit failures: 0" in source_page_log.read_text(encoding="utf-8"),
            "Appendix page-line audit did not pass",
        )

    conversion_report = (qc_dir / "conversion_table_validation.md").read_text(encoding="utf-8")
    require(
        "Result: PASS" in conversion_report
        and "warning=0, mismatch=0, unknown_source=0, untokenizable=0" in conversion_report,
        "Truku conversion-table audit did not pass cleanly",
    )
    port_lines = (qc_dir / "port_readiness.stdout.txt").read_text(encoding="utf-8").splitlines()
    require(not any(" HARD:" in line for line in port_lines), "Port-readiness HARD finding remains")
    port_warns = [line for line in port_lines if " WARN:" in line]
    require(
        len(port_warns) == 1 and port_warns[0].startswith("P006 WARN:"),
        f"Unexpected port-readiness warnings: {port_warns}",
    )

    root = ET.parse(ROOT / "XML/Truku/lowking_2019_truku_demonstratives.xml").getroot()
    totals = Counter(
        {
            tag: len(root.findall(f".//{tag}"))
            for tag in ("S", "W", "M", "FORM", "PHON", "TRANSL", "AUDIO", "UNCLEAR")
        }
    )
    require(
        totals
        == Counter(
            {
                "S": 606,
                "W": 3462,
                "M": 3137,
                "FORM": 14447,
                "PHON": 14410,
                "TRANSL": 6102,
                "AUDIO": 0,
                "UNCLEAR": 92,
            }
        ),
        f"Unexpected XML counts: {dict(totals)}",
    )
    structured_nodes = root.findall("S") + root.findall(".//W") + root.findall(".//M")
    for node in structured_nodes:
        require(len(node.findall("FORM[@kindOf='original']")) == 1, "Original FORM count drift")
        require(len(node.findall("FORM[@kindOf='standard']")) == 1, "Standard FORM count drift")
        require(len(node.findall("PHON[@kindOf='original']")) == 1, "Original PHON count drift")
        require(len(node.findall("PHON[@kindOf='standard']")) == 1, "Standard PHON count drift")

    adjudication_rows: list[list[object]] = []
    rule_counts: Counter[tuple[str, str, str]] = Counter()
    for validator, rows in findings.items():
        for row in rows:
            rule_counts[(validator, row["severity"], row["rule_id"])] += finding_count(row)
    for (validator, severity, rule_id), count in sorted(rule_counts.items()):
        status, reason = REASONS[rule_id]
        adjudication_rows.append([validator, severity, rule_id, count, status, reason])

    cleaner_rows = read_csv(qc_dir / "cleaner_warnings.csv")
    require(
        len(cleaner_rows) == 4
        and all(row.get("rule_id") == "c002" for row in cleaner_rows),
        "Unexpected cleaner warning set",
    )
    adjudication_rows.append(
        [
            "clean_xml",
            "WARN",
            "c002",
            len(cleaner_rows),
            "reviewed_retained",
            "Four source curly apostrophes in ex136_turn01 are intentional original transcription characters.",
        ]
    )
    if registry_rows:
        adjudication_rows.append(
            [
                "validate_registries",
                "SOFT",
                "V153",
                len(registry_rows),
                "reviewed_dependency_only",
                "The finding concerns the current FormosanBank Seediq rules sidecar, not this corpus delivery.",
            ]
        )
    adjudication_rows.append(
        [
            "validate_port_readiness",
            "WARN",
            "P006",
            1,
            "reviewed_passed",
            "The referenced Seediq_94_113 table was audited for Truku in this run: PASS with zero warning or mismatch.",
        ]
    )

    diagnostic_warnings: dict[str, int] = {}
    for tier in ("original", "standard"):
        for validator in ("validate_orthography", "validate_vocabulary"):
            name = f"{validator}_{tier}"
            count = len(warning_lines(qc_dir / f"{name}.stdout.txt")) + len(
                warning_lines(qc_dir / f"{name}.stderr.txt")
            )
            diagnostic_warnings[name] = count
            if count:
                adjudication_rows.append(
                    [
                        name,
                        "WARN",
                        "source_domain_distribution",
                        count,
                        "reviewed_retained",
                        "The demonstrative-focused dissertation, analytical examples, and dialogue differ from the broad reference corpus; immutable source tiers passed full ledger comparison.",
                    ]
                )

    with (qc_dir / "findings_adjudication.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["validator", "severity", "rule_id", "count", "status", "reason"])
        writer.writerows(adjudication_rows)

    all_findings = [row for rows in findings.values() for row in rows]
    summary = {
        "audit_date": "2026-08-16",
        "basecamp_modified": False,
        "build_mode": (qc_dir / "build_mode.txt").read_text(encoding="utf-8").strip(),
        "card_id": "8176962283",
        "corpus": "Lowking 2019 Truku demonstratives",
        "publication_status": "development repository only; no publication action taken",
        "source_pdf_pages": 298,
        "reviewed_relevant_pages": 205,
        "independent_source_checks": 40,
        "reviewed_raw_main_records": 411,
        "reviewed_appendix_records": 233,
        "xml_counts": dict(totals),
        "hard_findings": 0,
        "soft_findings": sum(finding_count(row) for row in all_findings)
        + sum(finding_count(row) for row in registry_rows),
        "diagnostic_warning_lines": diagnostic_warnings,
        "port_readiness_hard": 0,
        "port_readiness_warn": 1,
        "unresolved_findings": 0,
        "validator_rule_counts": {
            f"{validator}:{rule_id}": count
            for (validator, _severity, rule_id), count in sorted(rule_counts.items())
        },
        "duplicate_rows": {tier: len(rows) for tier, rows in duplicates.items()},
        "public_dependency": {
            "formosanbank_commit": dependency.get("before_commit"),
        },
    }
    with (qc_dir / "qc_summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(
        f"Adjudicated {summary['soft_findings']} SOFT rows, "
        f"{sum(diagnostic_warnings.values()) + len(cleaner_rows) + 1} warning rows/lines, "
        "zero HARD and zero unresolved findings."
    )


if __name__ == "__main__":
    main()
