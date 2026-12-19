"""Render approved SCENE 5 still frames at exact 60 fps boundaries."""

from __future__ import annotations

import hashlib
import re
import subprocess
from pathlib import Path

from PIL import Image

ROOT = Path(r"F:\ANRYCAMPANY")
UNIT = ROOT / "reel_assets/mri_longform_youtube_samples"
MANIFEST = UNIT / "production_manifest.md"
TIMING = UNIT / "scene05_timing_plan_v1_approved.md"
FFMPEG = ROOT / "tools/ffmpeg/bin/ffmpeg.exe"
OUTPUT = UNIT / "scene05_telop_review_v1.mp4"
FPS = 60
TOTAL_FRAMES = 4773

# (approved cut, first frame, last frame, display variant)
SEGMENTS = [
    ("01", 0, 516, "telop"),
    ("02", 516, 684, "telop"),
    ("03", 684, 853, "telop"),
    ("04", 853, 1081, "telop"),
    ("05", 1081, 1450, "source"),
    ("06", 1450, 1656, "telop"),
    ("07", 1656, 1853, "telop"),
    ("08", 1853, 1950, "source"),
    ("08", 1950, 2160, "08-1"),
    ("08", 2160, 2365, "08-2"),
    ("09", 2365, 2752, "telop"),
    ("10", 2752, 2934, "source"),
    ("10", 2934, 3225, "telop"),
    ("11", 3225, 3953, "telop"),
    ("12", 3953, 4370, "source"),
    ("12", 4370, 4773, "telop"),
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_manifest() -> tuple[dict[str, Path], dict[str, Path], Path]:
    raw = MANIFEST.read_text(encoding="utf-8-sig")
    source_part, rest = raw.split("## SCENE 5 Approved Telop Frames", 1)
    telop_part, rest = rest.split("## SCENE 5 Approved Narration", 1)
    audio_part = rest.split("## SCENE 5 Approved Display Timing", 1)[0]
    source_rows = re.findall(r"^\| SCENE 5 / (\d{2}) \| ([^|]+) \|", source_part, re.M)
    telop_rows = re.findall(r"^\| SCENE 5 / (\d{2}(?:-[12])?) \| ([^|]+) \| ([^|]+) \|", telop_part, re.M)
    if [n for n, _ in source_rows] != [f"{i:02d}" for i in range(1, 13)]:
        raise RuntimeError("Approved source cut count/order mismatch")
    expected_telop = [f"{i:02d}" for i in range(1, 13)]
    expected_telop[7:8] = ["08-1", "08-2"]
    if [n for n, _, _ in telop_rows] != expected_telop:
        raise RuntimeError("Approved telop count/order mismatch")
    sources = {n: Path(p.strip()) for n, p in source_rows}
    displays = {n: Path(p.strip()) for n, p, _ in telop_rows}
    for n, _, src in telop_rows:
        if Path(src.strip()) != sources[n[:2]]:
            raise RuntimeError(f"Source mapping mismatch at {n}")
    match = re.search(r"絶対パスは `([^`]+\.wav)`", audio_part)
    if not match:
        raise RuntimeError("Approved WAV path missing from manifest")
    return sources, displays, Path(match.group(1))


def main() -> None:
    if OUTPUT.exists():
        raise RuntimeError(f"Review output already exists: {OUTPUT}")
    if not FFMPEG.is_file() or not TIMING.is_file():
        raise RuntimeError("FFmpeg or approved timing plan missing")
    plan = TIMING.read_text(encoding="utf-8-sig")
    rows = re.findall(r"^\| (\d{1,2}) \| [^|]+ \| (\d+)–(\d+) \|", plan, re.M)
    if [(int(n), int(a), int(b)) for n, a, b in rows[:12]] != [
        (i, a, b)
        for i, (a, b) in enumerate(
            [(0, 516), (516, 684), (684, 853), (853, 1081), (1081, 1450),
             (1450, 1656), (1656, 1853), (1853, 2365), (2365, 2752),
             (2752, 3225), (3225, 3953), (3953, 4773)], 1
        )
    ]:
        raise RuntimeError("Timing plan differs from render boundaries")
    if "1950–2160" not in plan or "2160–2365" not in plan or "2934フレーム" not in plan or "4370フレーム" not in plan:
        raise RuntimeError("Sub-cut boundaries differ from approved plan")
    if SEGMENTS[0][1] != 0 or SEGMENTS[-1][2] != TOTAL_FRAMES or any(a[2] != b[1] for a, b in zip(SEGMENTS, SEGMENTS[1:])):
        raise RuntimeError("Video segment boundaries are not contiguous")

    sources, displays, audio = read_manifest()
    if not audio.is_file():
        raise RuntimeError(f"Approved narration missing: {audio}")
    inputs: list[tuple[Path, int]] = []
    for cut, first, last, variant in SEGMENTS:
        key = cut if variant == "telop" else variant
        path = sources[cut] if variant == "source" else displays[key]
        inputs.append((path, last - first))
    assets = {p for p, _ in inputs} | {audio}
    for path in assets:
        if not path.is_file():
            raise RuntimeError(f"Approved asset missing: {path}")
    for path in {p for p, _ in inputs}:
        with Image.open(path) as image:
            if image.size != (1920, 1080):
                raise RuntimeError(f"Unexpected dimensions {image.size}: {path}")
    before = {str(p): sha256(p) for p in assets}

    args = [str(FFMPEG), "-hide_banner", "-loglevel", "warning", "-stats", "-n"]
    for path, frames in inputs:
        args += ["-loop", "1", "-framerate", str(FPS), "-t", f"{frames / FPS:.9f}", "-i", str(path)]
    args += ["-i", str(audio)]
    parts = [f"[{i}:v]setpts=PTS-STARTPTS,setsar=1[v{i}]" for i in range(len(inputs))]
    parts.append("".join(f"[v{i}]" for i in range(len(inputs))) + f"concat=n={len(inputs)}:v=1:a=0,format=yuv420p[v]")
    args += [
        "-filter_complex", ";".join(parts), "-map", "[v]", "-map", f"{len(inputs)}:a:0",
        "-r", str(FPS), "-fps_mode", "cfr", "-frames:v", str(TOTAL_FRAMES),
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "24000", "-ac", "1",
        "-movflags", "+faststart", str(OUTPUT),
    ]
    subprocess.run(args, check=True)
    after = {str(p): sha256(p) for p in assets}
    if before != after:
        raise RuntimeError("An approved source asset changed during render")
    print(f"OUTPUT {OUTPUT}\nSIZE {OUTPUT.stat().st_size}\nFRAMES {TOTAL_FRAMES}\nDURATION {TOTAL_FRAMES / FPS:.6f}")


if __name__ == "__main__":
    main()
