"""Replace only SCENE 4 cuts 9 and 12 in the approved review video."""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"F:\ANRYCAMPANY")
UNIT = ROOT / "reel_assets/mri_longform_youtube_samples"
MANIFEST = UNIT / "production_manifest.md"
SOURCE_VIDEO = UNIT / "scene04_telop_review_v1.mp4"
OUTPUT_VIDEO = UNIT / "scene04_telop_review_v2.mp4"
TELOP_09 = UNIT / "scene04_cut09_telop_preview_v2.png"
TELOP_12 = UNIT / "scene04_cut12_telop_preview_v2.png"
FONT = ROOT / "reel_assets/fonts/M_PLUS_Rounded_1c/MPLUSRounded1c-Bold.ttf"
FFMPEG = ROOT / "tools/ffmpeg/bin/ffmpeg.exe"
SIZE = (1920, 1080)
NAVY = (24, 50, 74, 255)
BLUE = (11, 95, 168, 255)
WHITE_75 = (255, 255, 255, 191)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for part in iter(lambda: stream.read(1 << 20), b""):
            h.update(part)
    return h.hexdigest()


def approved_sources() -> tuple[Path, Path]:
    raw = MANIFEST.read_text(encoding="utf-8-sig")
    rows = {key.strip(): value.strip() for key, value in re.findall(r"^\| SCENE 4 / ([^|]+) \| ([^|]+) \|", raw, re.M)}
    cut9, cut12 = Path(rows["09"]), Path(rows["12"])
    if cut9 != UNIT / "scene05_cut01_candidate_v2.png" or cut12 != UNIT / "scene04_cut12_candidate_v3.png":
        raise RuntimeError("SCENE 4 approved source lock differs from correction approval")
    for source in (cut9, cut12):
        if not source.is_file():
            raise FileNotFoundError(source)
        with Image.open(source) as image:
            if image.size != SIZE:
                raise RuntimeError(f"Unexpected image size: {source}")
    return cut9, cut12


def render_telops() -> None:
    if TELOP_09.exists() or TELOP_12.exists():
        raise RuntimeError("Corrected telop image already exists")
    cut9, cut12 = approved_sources()
    before = {p: sha256(p) for p in (cut9, cut12)}

    font48 = ImageFont.truetype(FONT, 48)
    with Image.open(cut9) as original:
        base = original.convert("RGBA")
    layer = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(layer)
    for message, y in (("頭部検査", 87), ("腹部検査", 627)):
        width = draw.textlength(message, font=font48)
        draw.rounded_rectangle((54, y - 43, 126 + width, y + 43), radius=24, fill=WHITE_75)
        draw.text((90, y), message, font=font48, fill=NAVY, anchor="lm")
    base.alpha_composite(layer)
    base.convert("RGB").save(TELOP_09, format="PNG")

    font60 = ImageFont.truetype(FONT, 60)
    message = "遠慮せずブザーを"
    with Image.open(cut12) as original:
        base = original.convert("RGBA")
    layer = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(layer)
    width = draw.textlength(message, font=font60)
    left = 960 - width / 2
    draw.rounded_rectangle((left - 44, 850, left + width + 44, 950), radius=30, fill=WHITE_75)
    x = left
    for part, color in (("遠慮せず", NAVY), ("ブザー", BLUE), ("を", NAVY)):
        draw.text((x, 900), part, font=font60, fill=color, anchor="lm")
        x += draw.textlength(part, font=font60)
    base.alpha_composite(layer)
    base.convert("RGB").save(TELOP_12, format="PNG")

    if before != {p: sha256(p) for p in (cut9, cut12)}:
        raise RuntimeError("An approved source image changed")
    print(f"TELOPS {TELOP_09} {TELOP_12}")


def render_video() -> None:
    if OUTPUT_VIDEO.exists():
        raise RuntimeError(f"Output video already exists: {OUTPUT_VIDEO}")
    cut9, cut12 = approved_sources()
    assets = (SOURCE_VIDEO, cut9, cut12, TELOP_09, TELOP_12)
    for asset in assets:
        if not asset.is_file():
            raise FileNotFoundError(asset)
    before = {p: sha256(p) for p in assets}
    # The approved v1 video supplies all unaffected frames, original narration,
    # cut timings, and the cut 2 on-screen sound-word animation. Only these
    # two frame intervals receive new approved-styling stills.
    filter_graph = (
        "[0:v][1:v]overlay=x=0:y=0:enable='between(n,3482,3843)':eval=frame[v9];"
        "[v9][2:v]overlay=x=0:y=0:enable='between(n,4583,4866)':eval=frame,format=yuv420p[v]"
    )
    command = [
        str(FFMPEG), "-hide_banner", "-loglevel", "warning", "-stats", "-n",
        "-i", str(SOURCE_VIDEO),
        "-loop", "1", "-framerate", "60", "-i", str(TELOP_09),
        "-loop", "1", "-framerate", "60", "-i", str(TELOP_12),
        "-filter_complex", filter_graph,
        "-map", "[v]", "-map", "0:a:0",
        "-r", "60", "-fps_mode", "cfr", "-frames:v", "4867",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart", str(OUTPUT_VIDEO),
    ]
    subprocess.run(command, check=True)
    if before != {p: sha256(p) for p in assets}:
        raise RuntimeError("An approved source asset changed")
    print(f"VIDEO {OUTPUT_VIDEO} ({OUTPUT_VIDEO.stat().st_size} bytes)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("telops", "video"))
    args = parser.parse_args()
    if args.mode == "telops":
        render_telops()
    else:
        render_video()
