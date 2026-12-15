"""Join each article's page recordings into one WAV, in reading order.

Maintainer, 2026-12-12 (page audio card): "Combine the MP3s for a single
article into a single, XML-level audio file. Write in notes & caveats that the
audio files cover the entire articles and have not been segmented."

Reads CodeAndDocs/Metadata/article_audio_tracks.csv (written by
build_formosanbank_xml.py: one row per page recording, in order), checks every
downloaded MP3 against its recorded SHA-256, decodes and joins them with ffmpeg
(44.1 kHz, 16-bit, stereo), and checks each output's length against the sum of
the inputs' fully decoded lengths; an output that fails is deleted. The MP3s are not re-encoded a second time.

    python CodeAndDocs/scripts/combine_article_audio.py \
        --audio-root /path/to/checkout/with/data/raw/assets/audio \
        --out-dir /path/to/Audio [--force]

ffmpeg comes from the imageio-ffmpeg package when installed, else from PATH.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
import subprocess
import sys
import wave
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRACKS = ROOT / "CodeAndDocs/Metadata/article_audio_tracks.csv"
TOLERANCE_PER_TRACK = 0.05  # seconds per track: the WAV must match the fully decoded inputs


def ffmpeg_binary() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        found = shutil.which("ffmpeg")
        if not found:
            sys.exit("ffmpeg not found: pip install imageio-ffmpeg, or put ffmpeg on PATH")
        return found


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_tracks(path: Path = TRACKS) -> dict[str, list[dict]]:
    by_file: dict[str, list[dict]] = defaultdict(list)
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            by_file[row["audio_file"]].append(row)
    for name, rows in by_file.items():
        rows.sort(key=lambda r: int(r["order"]))
        if [int(r["order"]) for r in rows] != list(range(1, len(rows) + 1)):
            raise ValueError(f"track order has gaps: {name}")
    return dict(by_file)


def join_command(ffmpeg: str, inputs: list[Path], output: Path) -> list[str]:
    command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
    for path in inputs:
        command += ["-i", str(path)]
    chains = "".join(f"[{i}:a]aresample=44100,aformat=sample_fmts=s16:channel_layouts=stereo[a{i}];" for i in range(len(inputs)))
    joined = "".join(f"[a{i}]" for i in range(len(inputs)))
    command += ["-filter_complex", f"{chains}{joined}concat=n={len(inputs)}:v=0:a=1[out]", "-map", "[out]",
                "-c:a", "pcm_s16le", str(output)]
    return command


def decoded_seconds(ffmpeg: str, path: Path) -> float:
    """Length of an input after decoding every frame. The header length is not
    used: for MP3s without a length header it is an estimate from bitrate and
    file size (toxsvxsvxtx04_e8c006…: 233.54 s estimated, 233.79 s decoded)."""
    run = subprocess.run([ffmpeg, "-hide_banner", "-nostats", "-i", str(path), "-map", "0:a",
                          "-f", "s16le", "-ac", "2", "-ar", "44100", "-"], capture_output=True, check=True)
    return len(run.stdout) / (2 * 2 * 44100)  # 16-bit stereo at 44.1 kHz, as in the joined WAV


def wav_seconds(path: Path) -> float:
    with wave.open(str(path)) as handle:
        return handle.getnframes() / handle.getframerate()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--audio-root", type=Path, required=True, help="directory that contains data/raw/assets/audio/")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--tracks", type=Path, default=TRACKS)
    parser.add_argument("--force", action="store_true", help="rebuild outputs that already exist")
    args = parser.parse_args()
    ffmpeg = ffmpeg_binary()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    problems = []
    for name, rows in sorted(load_tracks(args.tracks).items()):
        inputs = [args.audio_root / row["local_path"] for row in rows]
        missing = [str(p) for p in inputs if not p.is_file()]
        if missing:
            problems.append(f"{name}: missing {len(missing)} input(s), e.g. {missing[0]}")
            continue
        wrong = [row["audio_id"] for row, p in zip(rows, inputs) if sha256_file(p) != row["sha256"]]
        if wrong:
            problems.append(f"{name}: checksum differs from review for {', '.join(wrong)}")
            continue
        output = args.out_dir / name
        if output.exists() and not args.force:
            print(f"kept   {name} (exists)")
            continue
        subprocess.run(join_command(ffmpeg, inputs, output), check=True)
        expected = sum(decoded_seconds(ffmpeg, p) for p in inputs)
        actual = wav_seconds(output)
        if abs(actual - expected) > TOLERANCE_PER_TRACK * len(rows):
            output.unlink()  # never leave a rejected file for a later run to keep
            problems.append(f"{name}: {actual:.2f} s joined vs {expected:.2f} s decoded across {len(rows)} tracks; output deleted")
            continue
        recorded = sum(float(row["duration_seconds"]) for row in rows)
        note = f" (recorded track lengths sum to {recorded:.2f} s)" if abs(recorded - expected) > 0.25 else ""
        print(f"wrote  {name}: {len(rows)} track(s), {actual:.2f} s = decoded {expected:.2f} s{note}")
    if problems:
        print("\nNOT DONE:", *problems, sep="\n  ")
        sys.exit(1)


if __name__ == "__main__":
    main()
