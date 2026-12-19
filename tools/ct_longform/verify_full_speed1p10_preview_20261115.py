"""Check the newly assembled preview against its still-frame timing plan."""

import json
import subprocess
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reel_assets/ct_longform_youtube_samples/full_preview_speed1p10_pauses_20261115"
VIDEO = OUT / "ct_longform_all_speed1p10_pauses_60fps_preview.mp4"
PLAN = json.loads((OUT / "preview_timing_plan.json").read_text(encoding="utf-8"))
FFMPEG = ROOT / "tools/ffmpeg/bin/ffmpeg.exe"

samples = {}
for p in PLAN["pieces"]:
    a, b = p["start_frame"], p["end_frame"]
    if b - a >= 2:
        samples[(a + b) // 2] = p["path"]
for s in PLAN["scenes"][1:]:
    edge = s["start_frame"]
    for n in (edge - 2, edge - 1, edge, edge + 1, edge + 2):
        if n >= 0:
            for p in PLAN["pieces"]:
                if p["start_frame"] <= n < p["end_frame"]:
                    samples[n] = p["path"]
                    break

frames = sorted(samples)
cmd = [str(FFMPEG), "-v", "error", "-i", str(VIDEO), "-vf", "scale=48:27",
       "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"]
size = 48 * 27 * 3
expected = {}
fail = []
with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
    for n in range(PLAN["video_frames"]):
        actual = proc.stdout.read(size)
        if len(actual) != size:
            raise ValueError(f"Preview ended at frame {n}")
        if n not in samples:
            continue
        path = samples[n]
        if path not in expected:
            with Image.open(path) as im:
                expected[path] = im.convert("RGB").resize((48, 27), Image.Resampling.BICUBIC).tobytes()
        target = expected[path]
        mae = sum(abs(a - b) for a, b in zip(actual, target)) / size
        if mae > 12:
            fail.append((n, round(mae, 1), Path(path).name))
    if proc.wait() != 0:
        raise RuntimeError("FFmpeg decode failed")
print(json.dumps({"checked": len(frames), "fail_count": len(fail), "fails": fail[:30]}, ensure_ascii=False))
