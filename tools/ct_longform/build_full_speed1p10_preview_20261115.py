"""Build a review-only 60 fps cut from approved stills and approved 1.10x WAVs."""

from __future__ import annotations

import json
import hashlib
import re
import subprocess
import wave
from collections import defaultdict
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
UNIT = ROOT / "reel_assets" / "ct_longform_youtube_samples"
OUT = UNIT / "full_preview_speed1p10_pauses_20261115"
MANIFEST = UNIT / "production_manifest.md"
MEASURE = UNIT / "audio_measure_20261110_v4" / "measurement.json"
NEW = OUT / "sentence_timing_speed1p10_preview.json"
AUDIO = OUT / "ct_longform_voice_all_speed1p10_pauses_preview.wav"
VIDEO = OUT / "ct_longform_all_speed1p10_pauses_60fps_preview.mp4"
RENDER = OUT / "ct_longform_all_speed1p10_pauses_60fps_render.mp4"
PLAN = OUT / "preview_timing_plan.json"
FFMPEG = ROOT / "tools" / "ffmpeg" / "bin" / "ffmpeg.exe"
FPS = 60

# Approved telop timing in the old 1.15x cut. Scene 1/3/6/7 are scene-relative;
# scene 2/4/5 values are full-program times and converted below.
TELOP_OLD = {
    1: {1: (.50, 4.73), 3: (9.75, 15.20), 6: (28.74, 32.84), 8: (44.72, 49.04)},
    2: {2: (56.23, 61.16), 3: (69.89, 74.19), 6: (92.87, 95.98), 7: (110.51, 115.38)},
    3: {4: (25.175, 28.445), 6: (40.795, 44.475), 7: (44.785, 48.895)},
    4: {1: (166.62, 170.29), 4: (195.20, 198.94), 5: (206.80, 209.32), 7: (220.33, 223.96)},
    5: {1: (234.05, 237.43), 2: (239.98, 243.09), 3: (255.54, 258.16),
        5: (264.93, 269.81), 6: (269.96, 273.97), 8: (287.52, 291.86)},
    6: {1: (3.80, 7.50), 2: (7.95, 12.25), 3: (12.75, 16.90),
        4: (17.45, 20.20), 5: (20.55, 26.65), 6: (27.15, 31.70)},
    7: {1: (4.65, 8.97)},
}
GLOBAL_OLD = {2, 4, 5}


def telop_path(scene: int, cut: int) -> Path:
    folders = {
        1: "scene01_telop_y900_previews_20261029",
        2: "scene02_telop_y900_previews_20261105",
        3: "scene03_telop_y900_previews_20261110",
        4: "scene04_telop_y900_previews_20261111",
        5: "scene05_telop_y900_previews_20261111",
        6: "scene06_telop_y900_previews_20261114",
        7: "scene07_telop_y900_preview_20261114",
    }
    if scene == 7:
        name = "scene07_cut01_telop_y900_preview.png"
    elif scene == 2:
        name = f"scene02_screen{cut:02d}_telop_y900" + ("_revised" if cut == 6 else "") + ".png"
    elif scene == 1:
        name = f"scene01_screen{cut:02d}_telop_y900.png"
    else:
        name = f"scene{scene:02d}_screen{cut:02d}_telop_y900_preview.png"
    return UNIT / folders[scene] / name


def old_lines() -> tuple[dict[int, list[dict]], dict[int, int], dict[int, int]]:
    data = json.loads(MEASURE.read_text(encoding="utf-8-sig"))
    cursor = 0
    by_scene: dict[int, list[dict]] = defaultdict(list)
    starts = {}
    ends = {}
    for seg in data["segments"]:
        s = seg["scene"]
        starts.setdefault(s, cursor)
        cursor += seg["inserted_before_frames"]
        by_scene[s].append({"line": seg["line"], "start": cursor, "end": cursor + seg["frames"]})
        cursor += seg["frames"]
        ends[s] = cursor
    for s, rows in by_scene.items():
        for row in rows:
            row["start"] -= starts[s]
            row["end"] -= starts[s]
    return by_scene, starts, ends


def map_time(t: float, old: list[dict], new: list[dict]) -> float:
    """Map within the spoken sentence, preserving position within that sentence."""
    old_s = t * 24000
    if old_s <= old[0]["start"]:
        return (new[0]["scene_start_sample"] + old_s - old[0]["start"]) / 24000
    for i, row in enumerate(old):
        a, b = row["start"], row["end"]
        na, nb = new[i]["scene_start_sample"], new[i]["scene_end_sample"]
        if old_s <= b:
            return (na + (old_s - a) * (nb - na) / (b - a)) / 24000
        if i + 1 < len(old) and old_s < old[i + 1]["start"]:
            gap = old[i + 1]["start"] - b
            new_gap = new[i + 1]["scene_start_sample"] - nb
            return (nb + (old_s - b) * new_gap / gap) / 24000
    return (new[-1]["scene_end_sample"] + old_s - old[-1]["end"]) / 24000


def main() -> None:
    if VIDEO.exists() or RENDER.exists():
        raise FileExistsError(VIDEO if VIDEO.exists() else RENDER)
    new_data = json.loads(NEW.read_text(encoding="utf-8-sig"))
    new_lines = defaultdict(list)
    for line in new_data["lines"]:
        new_lines[line["scene"]].append(line)
    old, old_starts, old_ends = old_lines()
    scene_new_starts = {}
    with wave.open(str(AUDIO), "rb") as wf:
        assert wf.getframerate() == 24000 and wf.getnchannels() == 1 and wf.getsampwidth() == 2
        assert wf.getnframes() == new_data["total_samples"]
    for scene in range(1, 8):
        assert len(old[scene]) == len(new_lines[scene])
        scene_new_starts[scene] = new_lines[scene][0]["global_start_sample"] - new_lines[scene][0]["scene_start_sample"]

    manifest = MANIFEST.read_text(encoding="utf-8-sig")
    found = re.findall(r"^\| S([1-7]) C(\d+) \| `([^`]+)` \| ([^|]+) \|", manifest, re.M)
    sources: dict[int, list[dict]] = defaultdict(list)
    for sn, cn, path, purpose in found:
        s, c = int(sn), int(cn)
        if c != len(sources[s]) + 1:
            raise ValueError(f"Image order: S{s} C{c}")
        p = Path(path)
        if not p.is_file():
            raise FileNotFoundError(p)
        with Image.open(p) as im:
            if im.width == 0 or im.height == 0:
                raise ValueError(f"Invalid source image: {p}")
        span = re.search(r"(\d+\.\d+)–(\d+\.\d+)秒", purpose)
        if s == 7:
            old_cut = (0., (old_ends[s] - old_starts[s]) / 24000) if c == 1 else None
        elif not span:
            raise ValueError(f"Missing cut timing: S{s} C{c}")
        else:
            old_cut = (float(span.group(1)), float(span.group(2)))
        sources[s].append({"cut": c, "path": p, "old_cut": old_cut})
    assert [len(sources[s]) for s in range(1, 8)] == [8, 7, 7, 7, 8, 6, 2]
    # SCENE 7's original two-cut boundary was the end of sentence L02.
    sources[7][0]["old_cut"] = (0., 9.072)
    sources[7][1]["old_cut"] = (9.072, (old_ends[7] - old_starts[7]) / 24000)

    scene_timeline = []
    cut_timeline = []
    telop_timeline = []
    pieces = []
    scene_frames = {}
    cumulative_frames = 0
    for s in range(1, 8):
        duration = (new_lines[s][-1]["scene_end_sample"]) / 24000
        scene_frames[s] = round(duration * FPS)
        frame_edges = [0]
        for item in sources[s][:-1]:
            frame_edges.append(round(map_time(item["old_cut"][1], old[s], new_lines[s]) * FPS))
        frame_edges.append(scene_frames[s])
        if frame_edges != sorted(frame_edges):
            raise ValueError(f"Nonmonotonic image times: scene {s}")
        scene_timeline.append({"scene": s, "start_frame": cumulative_frames,
                               "end_frame": cumulative_frames + scene_frames[s],
                               "start_sample": scene_new_starts[s],
                               "end_sample": scene_new_starts[s] + new_lines[s][-1]["scene_end_sample"]})
        for i, item in enumerate(sources[s]):
            c = item["cut"]
            a, b = frame_edges[i:i + 2]
            telop = TELOP_OLD.get(s, {}).get(c)
            states = [(a, b, item["path"])]
            if telop:
                old_a, old_b = telop
                if s in GLOBAL_OLD:
                    old_a -= old_starts[s] / 24000
                    old_b -= old_starts[s] / 24000
                ta = round(map_time(old_a, old[s], new_lines[s]) * FPS)
                tb = round(map_time(old_b, old[s], new_lines[s]) * FPS)
                if not a <= ta < tb <= b:
                    raise ValueError(f"Telop outside cut S{s} C{c}: {a} {ta} {tb} {b}")
                overlay = telop_path(s, c)
                if not overlay.is_file():
                    raise FileNotFoundError(overlay)
                with Image.open(overlay) as im:
                    if im.size != (1920, 1080):
                        raise ValueError(f"Unexpected telop size: {overlay}: {im.size}")
                states = [(a, ta, item["path"]), (ta, tb, overlay), (tb, b, item["path"])]
                telop_timeline.append({"scene": s, "cut": c, "start_frame": cumulative_frames + ta,
                                       "end_frame": cumulative_frames + tb, "path": str(overlay)})
            for x, y, p in states:
                if x < y:
                    pieces.append({"scene": s, "cut": c, "start_frame": cumulative_frames + x,
                                   "end_frame": cumulative_frames + y, "path": str(p)})
            cut_timeline.append({"scene": s, "cut": c, "start_frame": cumulative_frames + a,
                                 "end_frame": cumulative_frames + b, "path": str(item["path"])})
        cumulative_frames += scene_frames[s]
    if cumulative_frames != round(new_data["total_samples"] / 24000 * FPS):
        raise ValueError("Total video and audio differ by > half a frame")
    if sum(p["end_frame"] - p["start_frame"] for p in pieces) != cumulative_frames:
        raise ValueError("Frame schedule gap")

    # The approved set includes JPEG-encoded files with a .png suffix. Normalize
    # decoded pixels to true PNG copies so FFmpeg's concat demuxer uses one codec.
    normalized = OUT / "preview_stills_normalized"
    normalized.mkdir(exist_ok=True)
    for original in sorted({p["path"] for p in pieces}):
        name = hashlib.sha256(original.encode("utf-8")).hexdigest()[:16] + ".png"
        dest = normalized / name
        if not dest.exists():
            with Image.open(original) as im:
                if im.size != (1920, 1080):
                    im = im.resize((1920, 1080), Image.Resampling.LANCZOS)
                im.convert("RGB").save(dest, format="PNG", optimize=False)
        for p in pieces:
            if p["path"] == original:
                p["render_path"] = str(dest)

    plan = {"fps": FPS, "audio_samples": new_data["total_samples"], "video_frames": cumulative_frames,
            "scenes": scene_timeline, "cuts": cut_timeline, "telops": telop_timeline, "pieces": pieces}
    PLAN.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")

    # FFmpeg concat demuxer holds each still until its explicitly timed next still.
    # Input timestamps are set to a 60 fps grid; all approved PNG pixels are passed unchanged.
    concat = OUT / "preview_stills_60fps.ffconcat"
    rows = ["ffconcat version 1.0"]
    for piece in pieces:
        rows.append("file '" + piece["render_path"].replace("\\", "/").replace("'", "'\\''") + "'")
        rows.append(f"duration {(piece['end_frame'] - piece['start_frame']) / FPS:.9f}")
    rows.append("file '" + pieces[-1]["render_path"].replace("\\", "/").replace("'", "'\\''") + "'")
    concat.write_text("\n".join(rows) + "\n", encoding="utf-8")
    cmd = [str(FFMPEG), "-hide_banner", "-loglevel", "error", "-n", "-safe", "0", "-f", "concat",
           "-i", str(concat), "-filter:v", "fps=60,format=yuv420p",
           "-frames:v", str(cumulative_frames), "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-r", "60", "-movflags", "+faststart", str(RENDER)]
    subprocess.run(cmd, check=True)
    # Remux separately; ending the first encode with -frames:v would otherwise
    # cut the final AAC packet before the approved WAV's last samples.
    remux = [str(FFMPEG), "-hide_banner", "-loglevel", "error", "-n",
             "-i", str(RENDER), "-i", str(AUDIO), "-map", "0:v:0", "-map", "1:a:0",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(VIDEO)]
    subprocess.run(remux, check=True)
    RENDER.unlink()
    print(json.dumps({"video": str(VIDEO), "audio": str(AUDIO), "frames": cumulative_frames,
                      "audio_seconds": new_data["total_samples"] / 24000,
                      "scene_frames": scene_frames, "pieces": len(pieces), "telops": len(telop_timeline)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
