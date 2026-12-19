"""Render approved SCENE 5 MRI telop previews from the locked manifest."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
UNIT = ROOT / "reel_assets" / "mri_longform_youtube_samples"
MANIFEST = UNIT / "production_manifest.md"
FONT_PATH = ROOT / "reel_assets/fonts/M_PLUS_Rounded_1c/MPLUSRounded1c-Bold.ttf"
SIZE = (1920, 1080)
NAVY = (24, 50, 74, 255)
BLUE = (11, 95, 168, 255)
WHITE_75 = (255, 255, 255, 191)

NORMAL = {
    3: ("頭部MRI", "頭部MRI"),
    4: ("頭部専用コイル", "専用コイル"),
    6: ("腹部・骨盤MRI", "腹部・骨盤MRI"),
    7: ("撮影部位に合わせたコイル", "コイル"),
    9: ("息止めは事前に説明します", "事前に説明"),
    11: ("部位に合わせて撮影位置を調整", "撮影位置"),
    12: ("担当スタッフの説明に従ってください", "担当スタッフ"),
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def approved_sources() -> list[Path]:
    rows = re.findall(
        r"^\| SCENE 5 / (\d{2}) \| ([^|]+) \|",
        MANIFEST.read_text(encoding="utf-8-sig"),
        re.MULTILINE,
    )
    if [cut for cut, _ in rows] != [f"{number:02d}" for number in range(1, 13)]:
        raise ValueError("SCENE 5 manifest must list 12 cuts in order")
    sources = [Path(value.strip()) for _, value in rows]
    for path in sources:
        if not path.is_file():
            raise FileNotFoundError(path)
        with Image.open(path) as image:
            if image.size != SIZE:
                raise ValueError(f"Unexpected image size: {path}: {image.size}")
    return sources


def canvas(source: Path) -> Image.Image:
    with Image.open(source) as image:
        return image.convert("RGBA")


def write_segments(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    message: str,
    accent: str,
    font: ImageFont.FreeTypeFont,
) -> None:
    if accent and message.count(accent) != 1:
        raise ValueError(f"Accent must occur once: {message} / {accent}")
    before, after = message.split(accent) if accent else (message, "")
    for segment, color in ((before, NAVY), (accent, BLUE), (after, NAVY)):
        if segment:
            draw.text((x, y), segment, font=font, fill=color, anchor="lm")
            x += draw.textlength(segment, font=font)


def normal_telop(source: Path, message: str, accent: str, font: ImageFont.FreeTypeFont) -> Image.Image:
    base = canvas(source)
    layer = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(layer)
    width = draw.textlength(message, font=font)
    if width + 88 > SIZE[0] - 100:
        raise ValueError(f"Telop too wide: {message}")
    left = 960 - width / 2
    draw.rounded_rectangle((left - 44, 850, left + width + 44, 950), radius=30, fill=WHITE_75)
    write_segments(draw, left, 900, message, accent, font)
    base.alpha_composite(layer)
    return base.convert("RGB")


def comparison(source: Path, font: ImageFont.FreeTypeFont) -> Image.Image:
    base = canvas(source)
    layer = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(layer)
    for message, y in (("頭部MRI", 87), ("腹部MRI", 627)):
        width = draw.textlength(message, font=font)
        draw.rounded_rectangle((54, y - 43, 126 + width, y + 43), radius=24, fill=WHITE_75)
        draw.text((90, y), message, font=font, fill=NAVY, anchor="lm")
    base.alpha_composite(layer)
    return base.convert("RGB")


def category_labels(source: Path, font: ImageFont.FreeTypeFont) -> Image.Image:
    base = canvas(source)
    layer = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(layer)
    for x_center, message in ((320, "頭部"), (960, "腹部・骨盤"), (1600, "脊椎")):
        width = draw.textlength(message, font=font)
        draw.rounded_rectangle(
            (x_center - width / 2 - 36, 918, x_center + width / 2 + 36, 1002),
            radius=24,
            fill=WHITE_75,
        )
        draw.text((x_center - width / 2, 960), message, font=font, fill=BLUE, anchor="lm")
    base.alpha_composite(layer)
    return base.convert("RGB")


def spine_explanation(source: Path, font: ImageFont.FreeTypeFont) -> Image.Image:
    base = canvas(source)
    layer = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(layer)
    lines = (("脊椎は", "脊椎", 824), ("首から腰へ続く背骨", "", 906))
    width = max(draw.textlength(line, font=font) for line, _, _ in lines)
    draw.rounded_rectangle((74, 758, 162 + width, 960), radius=30, fill=WHITE_75)
    for line, accent, y in lines:
        write_segments(draw, 118, y, line, accent, font)
    base.alpha_composite(layer)
    return base.convert("RGB")


def autovoice(source: Path, number: int, font: ImageFont.FreeTypeFont) -> Image.Image:
    base = canvas(source)
    layer = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(layer)
    # White rounded backing and tail point toward the scanner, not a person.
    draw.rounded_rectangle((84, 288, 758, 530), radius=42, fill=WHITE_75)
    draw.polygon(((690, 505), (758, 472), (814, 558)), fill=WHITE_75)
    if number == 1:
        lines = (("息を吸って", "", 370), ("止めてください", "止めてください", 450))
    elif number == 2:
        lines = (("楽にしてください", "楽に", 410),)
    else:
        raise ValueError(number)
    for message, accent, y in lines:
        width = draw.textlength(message, font=font)
        write_segments(draw, 421 - width / 2, y, message, accent, font)
    base.alpha_composite(layer)
    return base.convert("RGB")


def overview(previews: list[tuple[str, Path]]) -> None:
    thumb_size = (460, 259)
    sheet = Image.new("RGB", (1920, 4 * 305), (231, 236, 241))
    label_font = ImageFont.truetype(FONT_PATH, 24)
    draw = ImageDraw.Draw(sheet)
    for index, (label, path) in enumerate(previews):
        x = 10 + (index % 4) * 480
        y = 6 + (index // 4) * 305
        draw.text((x + 8, y), label, font=label_font, fill=(24, 50, 74))
        with Image.open(path) as image:
            sheet.paste(image.resize(thumb_size, Image.Resampling.LANCZOS), (x, y + 36))
    sheet.save(UNIT / "scene05_telop_overview_v1.png")


def main() -> None:
    sources = approved_sources()
    original_hashes = [sha256(path) for path in sources]
    font60 = ImageFont.truetype(FONT_PATH, 60)
    font48 = ImageFont.truetype(FONT_PATH, 48)
    previews: list[tuple[str, Path]] = []
    for cut, source in enumerate(sources, 1):
        if cut == 1:
            outputs = [("01", UNIT / "scene05_cut01_telop_preview_v1.png", comparison(source, font48))]
        elif cut == 2:
            outputs = [("02", UNIT / "scene05_cut02_telop_preview_v1.png", category_labels(source, font48))]
        elif cut == 5:
            previews.append(("05 原画像", source))
            continue
        elif cut == 8:
            outputs = [
                ("08-1", UNIT / "scene05_cut08_autovoice_01_telop_preview_v1.png", autovoice(source, 1, font60)),
                ("08-2", UNIT / "scene05_cut08_autovoice_02_telop_preview_v1.png", autovoice(source, 2, font60)),
            ]
        elif cut == 10:
            outputs = [("10", UNIT / "scene05_cut10_telop_preview_v1.png", spine_explanation(source, font60))]
        else:
            message, accent = NORMAL[cut]
            outputs = [(f"{cut:02d}", UNIT / f"scene05_cut{cut:02d}_telop_preview_v1.png", normal_telop(source, message, accent, font60))]
        for label, target, image in outputs:
            image.save(target, "PNG")
            previews.append((label, target))
            print(target)
    if original_hashes != [sha256(path) for path in sources]:
        raise ValueError("An approved source image changed")
    if len(previews) != 13:
        raise ValueError("Expected 12 screen previews plus second AutoVoice state")
    overview(previews)
    print(UNIT / "scene05_telop_overview_v1.png")


if __name__ == "__main__":
    main()
