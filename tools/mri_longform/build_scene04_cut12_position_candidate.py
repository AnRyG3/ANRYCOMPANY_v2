"""Composite the existing buzzer callout onto the approved SCENE 5 side view."""

from __future__ import annotations

import hashlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

UNIT = Path(r"F:\ANRYCAMPANY\reel_assets\mri_longform_youtube_samples")
BACKGROUND = UNIT / "scene05_cut11_candidate_v5.png"
CALLOUT_SOURCE = UNIT / "scene04_cut12_candidate_v2.png"
OUTPUT = UNIT / "scene04_cut12_candidate_v3.png"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    if OUTPUT.exists():
        raise RuntimeError(f"Candidate already exists: {OUTPUT}")
    before = {path: digest(path) for path in (BACKGROUND, CALLOUT_SOURCE)}
    with Image.open(BACKGROUND) as background_file, Image.open(CALLOUT_SOURCE) as callout_file:
        if background_file.size != (1920, 1080) or callout_file.size != (1920, 1080):
            raise RuntimeError("Approved source dimensions must both be 1920x1080")
        background = background_file.convert("RGBA")
        old = callout_file.convert("RGBA")

        # Keep the previously approved magnified buzzer photo, oval border, and tail.
        # Translate the tail endpoint from (1372, 704) to the patient's right hand
        # in SCENE 5 cut 11, at about (1392, 620).
        mask = Image.new("L", old.size)
        draw = ImageDraw.Draw(mask)
        draw.ellipse((976, 100, 1805, 574), fill=255)
        draw.polygon([(1296, 550), (1448, 550), (1372, 705)], fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(1.0))
        crop_box = (972, 96, 1810, 710)
        crop = old.crop(crop_box)
        crop.putalpha(mask.crop(crop_box))
        background.alpha_composite(crop, dest=(crop_box[0] + 20, crop_box[1] - 85))
        background.convert("RGB").save(OUTPUT, format="PNG", optimize=True)

    after = {path: digest(path) for path in (BACKGROUND, CALLOUT_SOURCE)}
    if before != after:
        raise RuntimeError("An approved source image changed")
    with Image.open(OUTPUT) as result:
        if result.size != (1920, 1080):
            raise RuntimeError("Unexpected output dimensions")
    print(OUTPUT)


if __name__ == "__main__":
    main()
