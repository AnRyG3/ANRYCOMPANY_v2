from __future__ import annotations

import math
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


ROOT = Path(r"F:\ANRYCAMPANY")
UNIT = ROOT / "reel_assets/mammography_series/mammo_compression_pain_reason_v1"
FONT = ROOT / "reel_assets/fonts/M_PLUS_Rounded_1c/MPLUSRounded1c-Bold.ttf"
OUT = UNIT / "telop_frames"
SIZE = (1080, 1920)
CENTER = (540, 960)
TEXTS = [
    "圧迫は見やすさのため",
    "痛そうで不安ですよね",
    "乳腺の重なりを減らす",
    "動きによるぶれを減らす",
    "放射線の量も抑えられます",
    "痛みの感じ方は人それぞれ",
    "様子を見ながら進めます",
    "痛みや不安も相談できます",
    "つらいときはその場で伝えて",
    "圧迫は見やすい画像のため",
    "マンモの前に保存して確認",
]


def locked_sources() -> list[Path]:
    content = (UNIT / "production_manifest.md").read_text(encoding="utf-8-sig")
    sources = []
    for line in content.splitlines():
        match = re.match(r"^\|\s*(\d{2})\s*\|\s*`([A-Z]:\\[^`]+\.png)`\s*\|", line)
        if match:
            sources.append((int(match.group(1)), Path(match.group(2))))
    expected = [UNIT / "sample_01_exam_room_full_v2.png"] + [UNIT / f"image_{n:02}.png" for n in range(2, 12)]
    expected[1] = UNIT / "image_02_close_candidate.png"
    expected[4] = UNIT / "image_05_from_04.png"
    expected[10] = UNIT / "image_11_from_10.png"
    if [n for n, _ in sources] != list(range(1, 12)) or [p for _, p in sources] != expected:
        raise RuntimeError("production_manifest.md の枚数・順序・絶対パスが一致しません")
    for path in expected:
        if not path.is_file():
            raise FileNotFoundError(path)
    return expected


def cover(image: Image.Image) -> Image.Image:
    scale = max(SIZE[0] / image.width, SIZE[1] / image.height)
    resized = image.convert("RGB").resize((round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS)
    x = (resized.width - SIZE[0]) // 2
    y = (resized.height - SIZE[1]) // 2
    return resized.crop((x, y, x + SIZE[0], y + SIZE[1])).convert("RGBA")


def main() -> None:
    sources = locked_sources()
    candidate = "--candidate" in sys.argv
    output_dir = UNIT / "telop_candidate_frames" if candidate else OUT
    if candidate:
        sources[1] = UNIT / "image_02_close_candidate.png"
        sources[4] = sources[3]
        sources[10] = sources[9]
        if not sources[1].is_file():
            raise FileNotFoundError(sources[1])
    font = ImageFont.truetype(str(FONT), 64)
    output_dir.mkdir(exist_ok=True)
    outputs = []
    for index, (source, text) in enumerate(zip(sources, TEXTS, strict=True), 1):
        if "\n" in text or len(text) > 20:
            raise RuntimeError(f"{index:02}: 文字数または行数が条件外")
        image = cover(Image.open(source))
        draw = ImageDraw.Draw(image)
        bbox = draw.textbbox((0, 0), text, font=font)
        width, height = bbox[2] - bbox[0], bbox[3] - bbox[1]
        if width > 900:
            raise RuntimeError(f"{index:02}: 64pxで中央の安全幅に収まりません ({width}px)")
        panel_w, panel_h = width + 88, 150
        x0, y0 = CENTER[0] - panel_w // 2, CENTER[1] - panel_h // 2
        x1, y1 = x0 + panel_w, y0 + panel_h
        shadow = Image.new("RGBA", SIZE, (0, 0, 0, 0))
        ImageDraw.Draw(shadow).rounded_rectangle((x0 + 6, y0 + 9, x1 + 6, y1 + 9), radius=28, fill=(8, 18, 32, 55))
        image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(8)))
        overlay = Image.new("RGBA", SIZE, (0, 0, 0, 0))
        ImageDraw.Draw(overlay).rounded_rectangle((x0, y0, x1, y1), radius=28, fill=(255, 255, 255, 191))
        image.alpha_composite(overlay)
        draw = ImageDraw.Draw(image)
        draw.text((CENTER[0] - width // 2 - bbox[0], CENTER[1] - height // 2 - bbox[1]), text, font=font, fill=(12, 34, 64, 255))
        output = output_dir / f"frame_{index:02}.png"
        image.convert("RGB").save(output)
        outputs.append(output)
        print(f"{index:02} {len(text):2}字 1行 center=({CENTER[0]},{CENTER[1]}) 64px width={width}px {output.name}")

    thumb_size = (270, 480)
    cols = 3
    rows = math.ceil(len(outputs) / cols)
    sheet = Image.new("RGB", (cols * thumb_size[0], rows * (thumb_size[1] + 34)), "#eef1f4")
    labels = ImageDraw.Draw(sheet)
    label_font = ImageFont.truetype(str(FONT), 20)
    for i, output in enumerate(outputs):
        x = i % cols * thumb_size[0]
        y = i // cols * (thumb_size[1] + 34)
        with Image.open(output) as frame:
            sheet.paste(frame.resize(thumb_size, Image.Resampling.LANCZOS), (x, y))
        labels.text((x + 10, y + thumb_size[1] + 4), f"{i + 1:02}", font=label_font, fill="#0c2240")
    sheet.save(UNIT / ("telop_candidate_contact_sheet.png" if candidate else "telop_contact_sheet.png"))


if __name__ == "__main__":
    main()
