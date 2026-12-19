from pathlib import Path
import json
import re
import subprocess
import wave

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
UNIT = ROOT / "reel_assets" / "ct_longform_youtube_samples"
MANIFEST = UNIT / "production_manifest.md"
TELOP_PLAN = UNIT / "ct_longform_telop_plan_approved.md"
TELOP_DIR = UNIT / "scene06_telop_y900_previews_20261114"
MEASUREMENT = UNIT / "audio_measure_20261110_v4" / "measurement.json"
VOICE_ALL = UNIT / "audio_measure_20261110_v4" / "voice_all.wav"
OUTPUT_DIR = UNIT / "scene06_video_preview_20261114"
OUTPUT = OUTPUT_DIR / "scene06_6screens_telop_60fps_preview.mp4"
FFMPEG = ROOT / "tools" / "ffmpeg" / "bin" / "ffmpeg.exe"
FPS = 60
EXPECTED_SIZE = (1920, 1080)


def time_to_frame(seconds: str) -> int:
    return round(float(seconds) * FPS)


def get_sources() -> list[Path]:
    text = MANIFEST.read_text(encoding="utf-8-sig")
    rows = re.findall(r"^\| S6 C(\d+) \| `([^`]+)` \| ([^|]+) \|", text, re.MULTILINE)
    if [int(row[0]) for row in rows] != list(range(1, 7)):
        raise ValueError("SCENE 6 manifest image count or order is not six")
    sources = [Path(row[1]) for row in rows]
    for path in sources:
        if not path.is_file():
            raise FileNotFoundError(path)
        with Image.open(path) as image:
            if image.size != EXPECTED_SIZE:
                raise ValueError(f"Wrong source image size: {path}: {image.size}")
    return sources, rows


def get_telops() -> list[tuple[int, int]]:
    text = TELOP_PLAN.read_text(encoding="utf-8-sig")
    rows = re.findall(
        r"^\| (\d+) \| manifest S6 C(\d+) \| ([^|]+) \| ([^|]+) \| (\d+\.\d+)–(\d+\.\d+)秒 \|",
        text,
        re.MULTILINE,
    )
    if [(int(a), int(b)) for a, b, *_ in rows] != [(n, n) for n in range(1, 7)]:
        raise ValueError("SCENE 6 telop count or order is not six")
    return [(time_to_frame(start), time_to_frame(end)) for _, _, _, _, start, end in rows]


def get_audio_samples() -> tuple[int, int, int]:
    data = json.loads(MEASUREMENT.read_text(encoding="utf-8-sig"))
    sample_rate = data["sample_rate"]
    segments = data["segments"]
    start = sum(s["frames"] + s["inserted_before_frames"] for s in segments if s["scene"] < 6)
    length = sum(s["frames"] + s["inserted_before_frames"] for s in segments if s["scene"] == 6)
    if abs(length / sample_rate - 31.972) > 0.001:
        raise ValueError("SCENE 6 audio length differs from measured v4")
    with wave.open(str(VOICE_ALL), "rb") as audio:
        if audio.getframerate() != sample_rate or audio.getnchannels() != 1:
            raise ValueError("Unexpected approved voice format")
        if start + length > audio.getnframes():
            raise ValueError("SCENE 6 audio exceeds approved WAV")
    return start, start + length, sample_rate


def main() -> None:
    sources, rows = get_sources()
    telops = get_telops()
    audio_start, audio_end, _ = get_audio_samples()

    image_edges = [0]
    for _, _, purpose in rows:
        match = re.search(r"(\d+\.\d+)–(\d+\.\d+)秒", purpose)
        if not match or time_to_frame(match.group(1)) != image_edges[-1]:
            raise ValueError("SCENE 6 image boundaries are not contiguous")
        image_edges.append(time_to_frame(match.group(2)))
    if image_edges[-1] != time_to_frame("31.972"):
        raise ValueError("SCENE 6 image duration differs from measured v4")

    pieces: list[tuple[Path, int]] = []
    for index, source in enumerate(sources, start=1):
        start, end = image_edges[index - 1 : index + 1]
        telop_start, telop_end = telops[index - 1]
        if not start <= telop_start < telop_end <= end:
            raise ValueError(f"Telop {index} falls outside its manifest image")
        composite = TELOP_DIR / f"scene06_screen{index:02d}_telop_y900_preview.png"
        if not composite.is_file():
            raise FileNotFoundError(composite)
        with Image.open(composite) as image:
            if image.size != EXPECTED_SIZE:
                raise ValueError(f"Wrong telop frame size: {composite}: {image.size}")
        for path, count in (
            (source, telop_start - start),
            (composite, telop_end - telop_start),
            (source, end - telop_end),
        ):
            if count:
                pieces.append((path, count))

    if sum(count for _, count in pieces) != image_edges[-1]:
        raise ValueError("Frame count mismatch")
    if not FFMPEG.is_file() or OUTPUT.exists():
        raise ValueError("ffmpeg is missing or preview output already exists")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=False)
    command = [str(FFMPEG), "-hide_banner", "-loglevel", "error", "-n"]
    for path, _ in pieces:
        command += ["-loop", "1", "-framerate", str(FPS), "-i", str(path)]
    command += ["-i", str(VOICE_ALL)]

    filters = []
    for index, (_, count) in enumerate(pieces):
        filters.append(f"[{index}:v]trim=end_frame={count},setpts=PTS-STARTPTS,format=yuv420p[v{index}]")
    joined = "".join(f"[v{index}]" for index in range(len(pieces)))
    filters.append(f"{joined}concat=n={len(pieces)}:v=1:a=0[v]")
    filters.append(
        f"[{len(pieces)}:a]atrim=start_sample={audio_start}:end_sample={audio_end},"
        "asetpts=PTS-STARTPTS[a]"
    )
    command += [
        "-filter_complex", ";".join(filters),
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-r", str(FPS), "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", str(OUTPUT),
    ]
    subprocess.run(command, check=True)
    print(f"output={OUTPUT}")
    print(f"video_frames={image_edges[-1]} fps={FPS} audio_samples={audio_end - audio_start}")


if __name__ == "__main__":
    main()
