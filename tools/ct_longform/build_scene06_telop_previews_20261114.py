from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
UNIT = ROOT / "reel_assets" / "ct_longform_youtube_samples"
MANIFEST = UNIT / "production_manifest.md"
FONT = ROOT / "reel_assets" / "fonts" / "M_PLUS_Rounded_1c" / "MPLUSRounded1c-Bold.ttf"
OUTPUT = UNIT / "scene06_telop_y900_previews_20261114"

SIZE = (1920, 1080)
FONT_SIZE = 60
CENTER_X = 960
BACKING_CENTER_Y = 900
NAVY = (24, 50, 74, 255)
BLUE = (11, 95, 168, 255)
BACKING = (255, 255, 255, 179)

TELOPS = [
    ("案内があってから起き上がる", "案内"),
    ("必要なら着替えて移動", "必要"),
    ("CT画像は医師が確認", "医師"),
    ("結果説明は当日も", "当日"),
    ("後日の診察になる場合も", "後日"),
    ("聞ける時期は診療科で確認", "診療科"),
]


def manifest_scene6_images() -> list[Path]:
    text = MANIFEST.read_text(encoding="utf-8-sig")
    rows = re.findall(r"^\| S6 C(\d+) \| `([^`]+)` \|", text, re.MULTILINE)
    if [int(number) for number, _ in rows] != list(range(1, 7)):
        raise ValueError("SCENE 6 must have six manifest images in screen order")
    paths = [Path(path) for _, path in rows]
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)
    return paths


def render(source: Path, target: Path, message: str, accent: str, font: ImageFont.FreeTypeFont) -> None:
    if len(message) > 15 or message.count(accent) != 1:
        raise ValueError(f"Invalid telop: {message}")
    with Image.open(source) as image:
        if image.size != SIZE:
            raise ValueError(f"Unexpected image size: {source}: {image.size}")
        base = image.convert("RGBA")

    layer = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    width = draw.textlength(message, font=font)
    x0 = CENTER_X - width / 2
    draw.rounded_rectangle(
        (x0 - 44, BACKING_CENTER_Y - 50, CENTER_X + width / 2 + 44, BACKING_CENTER_Y + 50),
        radius=30,
        fill=BACKING,
    )

    before, after = message.split(accent)
    x = x0
    for segment, color in ((before, NAVY), (accent, BLUE), (after, NAVY)):
        if segment:
            draw.text((x, BACKING_CENTER_Y), segment, font=font, fill=color, anchor="lm")
            x += draw.textlength(segment, font=font)

    base.alpha_composite(layer)
    base.convert("RGB").save(target, "PNG")


def main() -> None:
    sources = manifest_scene6_images()
    if not FONT.is_file():
        raise FileNotFoundError(FONT)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype(FONT, FONT_SIZE)
    for number, (source, (message, accent)) in enumerate(zip(sources, TELOPS), start=1):
        target = OUTPUT / f"scene06_screen{number:02d}_telop_y900_preview.png"
        render(source, target, message, accent, font)
        print(target)


if __name__ == "__main__":
    main()
