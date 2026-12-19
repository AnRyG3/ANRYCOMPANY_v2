"""Render text-only telop frames from the approved parent-gown image lock."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


ROOT = Path(r"F:\ANRYCAMPANY")
UNIT = ROOT / "reel_assets" / "pre_exam_series" / "30_parent_gown_help_v1"
MANIFEST = UNIT / "production_manifest.md"
OUT = UNIT / "telop_frames_v1"
FONT = ROOT / "reel_assets" / "fonts" / "M_PLUS_Rounded_1c" / "MPLUSRounded1c-Bold.ttf"
SIZE = (1080, 1920)
FONT_SIZE = 64
CENTER = (540, 960)
UPPER_CENTER = (540, 430)
TEXT = (16, 36, 55, 255)

TELOPS = [
    ["手伝う前にスタッフへ確認"],
    ["どこまで手伝う？"],
    ["手伝い方は施設で違う"],
    ["本人の希望も伝える"],
    ["付き添いを頼む施設も"],
    ["更衣室への同行も確認"],
    ["着替える前に聞いておく"],
    ["自分でできることも伝える"],
    ["親の着替えを", "手伝ってもいいですか？"],
    ["付き添う前に保存"],
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sources() -> list[Path]:
    entries = []
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\|\s*(\d{2})\s*\|\s*`([^`]+)`\s*\|", line)
        if match:
            entries.append((int(match.group(1)), Path(match.group(2))))
    expected = [(i, UNIT / f"image_{i:02d}_wheelchair_no_text.png") for i in range(1, 11)]
    if entries != expected:
        raise RuntimeError("Manifest image count, order, or path differs from approved list")
    for _, path in entries:
        if not path.is_file():
            raise FileNotFoundError(path)
    return [path for _, path in entries]


def cover(raw: Image.Image) -> Image.Image:
    raw = raw.convert("RGB")
    scale = max(SIZE[0] / raw.width, SIZE[1] / raw.height)
    w, h = round(raw.width * scale), round(raw.height * scale)
    raw = raw.resize((w, h), Image.Resampling.LANCZOS)
    x, y = (w - SIZE[0]) // 2, (h - SIZE[1]) // 2
    return raw.crop((x, y, x + SIZE[0], y + SIZE[1])).convert("RGBA")


def render(source: Path, lines: list[str], output: Path, font: ImageFont.FreeTypeFont, center: tuple[int, int]) -> dict:
    message = "".join(lines)
    if not 1 <= len(lines) <= 2 or len(message) > 20:
        raise ValueError(f"Invalid telop length or lines: {lines}")
    with Image.open(source) as raw:
        base = cover(raw)
        source_size = raw.size
    layer = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    widths = [draw.textbbox((0, 0), line, font=font)[2] for line in lines]
    text_width = max(widths)
    if text_width > 840:
        raise ValueError(f"Text too wide at 64px: {message} ({text_width}px)")
    line_height = 82
    box_w = text_width + 100
    box_h = 42 + len(lines) * line_height
    left = center[0] - box_w // 2
    top = center[1] - box_h // 2
    shadow = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        (left + 4, top + 7, left + box_w + 4, top + box_h + 7),
        radius=25,
        fill=(0, 0, 0, 55),
    )
    layer.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(8)))
    draw.rounded_rectangle((left, top, left + box_w, top + box_h), radius=25, fill=(255, 255, 255, 179))
    for index, (line, width) in enumerate(zip(lines, widths)):
        x = center[0] - width // 2
        y = top + 21 + index * line_height
        draw.text((x + 1, y + 2), line, font=font, fill=(0, 0, 0, 55))
        draw.text((x, y), line, font=font, fill=TEXT)
    base.alpha_composite(layer)
    output.parent.mkdir(parents=True, exist_ok=True)
    base.convert("RGB").save(output)
    return {
        "source": str(source),
        "source_size": source_size,
        "source_sha256": sha256(source),
        "output": str(output),
        "output_size": SIZE,
        "text": message,
        "characters": len(message),
        "lines": len(lines),
        "position": "upper center" if center == UPPER_CENTER else "center",
        "center": center,
        "font_px": FONT_SIZE,
        "text_width_px": text_width,
    }


def main() -> None:
    locked = sources()
    if len(locked) != len(TELOPS):
        raise RuntimeError("Telop count differs from locked image count")
    before = [sha256(path) for path in locked]
    font = ImageFont.truetype(str(FONT), FONT_SIZE)
    records = [
        render(path, lines, OUT / f"telop_{i:02d}.png", font, UPPER_CENTER if i == 10 else CENTER)
        for i, (path, lines) in enumerate(zip(locked, TELOPS), 1)
    ]
    if before != [sha256(path) for path in locked]:
        raise RuntimeError("Approved input image changed during rendering")
    sheet = Image.new("RGB", (270 * 5, 480 * 2), "white")
    for i in range(1, 11):
        with Image.open(OUT / f"telop_{i:02d}.png") as frame:
            thumbnail = frame.resize((270, 480), Image.Resampling.LANCZOS)
        sheet.paste(thumbnail, (((i - 1) % 5) * 270, ((i - 1) // 5) * 480))
    sheet.save(OUT / "contact_sheet.png")
    (OUT / "validation.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"frames": len(records), "max_chars": max(r["characters"] for r in records), "font_px": FONT_SIZE, "positions": [r["center"] for r in records]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
