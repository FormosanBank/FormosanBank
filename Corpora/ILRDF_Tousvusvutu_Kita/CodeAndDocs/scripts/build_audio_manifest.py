"""Validate the reviewed page-audio manifest without altering source media."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

from ilrdf_common import ROOT, PROCESSED_FILES, read_csv, sha256_file, sha256_text
from source_ids import source_key


def load_reviewed_audio() -> list[dict[str, str]]:
    source_dir = ROOT / "CodeAndDocs/Source"
    source_manifest = json.loads((source_dir / "manifest.json").read_text())
    controls_path = source_dir / "audio_controls.json"
    if sha256_file(controls_path) != source_manifest["inputs"][controls_path.name]:
        raise ValueError("audio control snapshot differs from review")
    controls = json.loads(controls_path.read_text())
    reviewed = {row["audio_id"]: row for row in controls["reviewed_records"]}
    if len(reviewed) != len(controls["reviewed_records"]):
        raise ValueError("duplicate audio control decisions")
    rows = read_csv(PROCESSED_FILES["audio"])
    if len(rows) != len(reviewed) or {row["audio_id"] for row in rows} != set(reviewed):
        raise ValueError("audio manifest differs from reviewed control inventory")
    for row in rows:
        decision = reviewed[row["audio_id"]]
        pages = decision["pages"]
        span = str(pages[0]) if len(pages) == 1 else f"{min(pages)}-{max(pages)}"
        expected = dict(issue_id=decision["issue_id"], source_url=decision["source_url"],
                        page_number_if_known=span, article_id_if_known=decision["article_id"],
                        language_variety_label_raw=decision["language_label"])
        if any(row[key] != value for key, value in expected.items()):
            raise ValueError(f"audio source association changed: {row['audio_id']}")
        local = Path(row["local_path"])
        if local.is_absolute() or ".." in local.parts or not row["source_url"].startswith("https://"):
            raise ValueError(f"invalid audio locator: {row['audio_id']}")
        if len(row["sha256"]) != 64 or int(row["byte_size"]) <= 0 or float(row["duration_seconds_if_measured"]) <= 0:
            raise ValueError(f"missing audio asset evidence: {row['audio_id']}")
    return rows


def load_unit_audio_pages(units: list[dict]) -> dict[str, list[int]]:
    metadata = ROOT / "CodeAndDocs/Metadata"
    rows = read_csv(metadata / "audio_unit_pages.csv")
    by_source = {source_key(unit): unit for unit in units}
    result = {}
    for row in rows:
        unit = by_source.get(source_key(row))
        if unit is None or sha256_text(unit["formosan_unit_clean"]) != row["form_sha256"]:
            raise ValueError("source changed since audio page review")
        if unit["unit_id"] in result:
            raise ValueError(f"duplicate audio page review: {unit['unit_id']}")
        result[unit["unit_id"]] = [int(page) for page in row["audio_pages"].split("|") if page]
    mirrors = json.loads((metadata / "source_search_mirrors.json").read_text())
    spreads = {(group["issue"], page) for group in mirrors if len(group["pages"]) == 2 for page in group["pages"]}
    for unit in units:
        if (unit["issue_id"], int(unit["page_number_start"])) in spreads and unit["unit_id"] not in result:
            raise ValueError(f"combined source spread has no audio page review: {unit['unit_id']}")
    return result


def audio_duration(path: Path) -> float:
    from mutagen import File

    media = File(path)
    if media is not None and media.info is not None and media.info.length > 0:
        return float(media.info.length)
    # One publisher .mp3 is a fragmented AAC/MP4 with no header duration.
    result = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
                            check=True, capture_output=True, text=True)
    duration = float(json.loads(result.stdout)["format"]["duration"])
    if duration <= 0:
        raise ValueError(f"audio has no positive duration: {path.name}")
    return duration


def verify_files(rows: list[dict[str, str]]) -> None:
    checked = set()
    for row in rows:
        path = ROOT / row["local_path"]
        if path in checked:
            continue
        if not path.is_file() or sha256_file(path) != row["sha256"] or path.stat().st_size != int(row["byte_size"]):
            raise ValueError(f"audio asset differs from manifest: {row['audio_id']}")
        if abs(audio_duration(path) - float(row["duration_seconds_if_measured"])) > 0.001:
            raise ValueError(f"audio duration differs from manifest: {row['audio_id']}")
        checked.add(path)
    controls = json.loads((ROOT / "CodeAndDocs/Source/audio_controls.json").read_text())
    for repair in controls.get("container_repairs", []):
        for kind in ("original", "playback"):
            path = ROOT / repair[f"{kind}_local_path"]
            if sha256_file(path) != repair[f"{kind}_sha256"] or path.stat().st_size != repair[f"{kind}_bytes"]:
                raise ValueError(f"audio container repair evidence changed: {repair['audio_id']}")
            result = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-c:a", "pcm_s16le", "-f", "hash", "-hash", "sha256", "-"],
                                    check=True, capture_output=True, text=True)
            if result.stdout.strip() != "SHA256=" + repair["decoded_pcm_sha256"]:
                raise ValueError(f"audio container repair changed the decoded signal: {repair['audio_id']}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-files", action="store_true", help="also check original local media bytes and measured durations")
    args = parser.parse_args()
    rows = load_reviewed_audio()
    if args.verify_files:
        verify_files(rows)
    print(f"audio manifest: {len(rows)} reviewed controls, {len({row['source_url'] for row in rows})} original assets")


if __name__ == "__main__":
    main()
