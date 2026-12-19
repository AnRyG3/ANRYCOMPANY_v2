from __future__ import annotations

import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


ROOT = Path(r"F:\ANRYCAMPANY\reel_assets\ct_series\ct_contrast_arm_pain_v1_samples")
MANIFEST = ROOT / "production_manifest.md"
OUT = ROOT / "telop_frames"
FONT = Path(r"F:\ANRYCAMPANY\reel_assets\fonts\M_PLUS_Rounded_1c\MPLUSRounded1c-Bold.ttf")
SIZE = (1080, 1920)
FONT_SIZE = 64
X_CENTER = 540
Y_CENTER = {"上中央": 430, "中央": 960, "下中央": 1490}
NAVY = (20, 42, 72, 255)
BLUE = (30, 104, 175, 255)

# (cut, lines of (text, blue) segments, position)
FRAMES = [
    (1, [[("造影CT中、腕が痛い？", False)], [("すぐ", True), ("伝えて", False)]], "上中央"),
    (2, [[("声が出しにくいですよね", False)]], "上中央"),
    (3, [[("造影剤は腕から入ります", False)]], "中央"),
    (4, [[("スタッフも腕を", False), ("確認", True)]], "上中央"),
    (5, [[("痛み", True), ("は本人にしか", False)], [("分かりません", False)]], "中央"),
    (6, [[("注入中の", False), ("痛み", True), ("も", False)], [("伝えてください", False)]], "上中央"),
    (7, [[("早めに伝えると", False)], [("確認", True), ("できます", False)]], "上中央"),
    (8, [[("原因は自分で", False)], [("考えなくて大丈夫", False)]], "上中央"),
    (9, [[("近くのスタッフへ", False)], [("そのまま", False), ("伝えて", True)]], "上中央"),
    (10, [[("「腕が痛くなって", False)], [("きました」", False)]], "上中央"),
    (11, [[("検査前に見返せるよう", False)], [("保存", True), ("してください", False)]], "上中央"),
]


def manifest_images() -> list[Path]:
    manifest_text = MANIFEST.read_text(encoding="utf-8")
    if "Status: invalidated" in manifest_text:
        raise ValueError("production_manifest.md was invalidated by user image review")
    rows = re.findall(r"^\|\s*(\d{2})\s*\|\s*`([^`]+\.png)`\s*\|", manifest_text, re.M)
    if len(rows) != 11 or [int(n) for n, _ in rows] != list(range(1, 12)):
        raise ValueError("production_manifest.md: approved image count or order mismatch")
    images = [Path(path) for _, path in rows]
    if len(set(images)) != 11 or any(not path.is_file() for path in images):
        raise ValueError("production_manifest.md: missing or duplicate source image")
    expected = [f"{i:02d}.png" for i in range(1, 12)]
    if [p.name for p in images] != expected:
        raise ValueError("production_manifest.md: source filename mismatch")
    return images


def make_canvas(source: Path) -> Image.Image:
    with Image.open(source) as image:
        image = image.convert("RGB")
        w, h = SIZE
        scale_bg = max(w / image.width, h / image.height)
        bg = image.resize((round(image.width * scale_bg), round(image.height * scale_bg)), Image.Resampling.LANCZOS)
        left = (bg.width - w) // 2
        top = (bg.height - h) // 2
        bg = bg.crop((left, top, left + w, top + h)).filter(ImageFilter.GaussianBlur(28))
        scale_fg = min(w / image.width, h / image.height)
        fg = image.resize((round(image.width * scale_fg), round(image.height * scale_fg)), Image.Resampling.LANCZOS)
        bg.paste(fg, ((w - fg.width) // 2, (h - fg.height) // 2))
        return bg.convert("RGBA")


def draw_frame(source: Path, lines: list[list[tuple[str, bool]]], position: str, dest: Path) -> dict:
    image = make_canvas(source)
    font = ImageFont.truetype(str(FONT), FONT_SIZE)
    test = ImageDraw.Draw(image)
    line_widths = [sum(test.textlength(word, font=font) for word, _ in line) for line in lines]
    if max(line_widths) > 820:
        raise ValueError(f"64px text exceeds safe width: {source.name}")
    text = "".join(word for line in lines for word, _ in line)
    if len(text) > 20 or len(lines) > 2:
        raise ValueError(f"telop length/lines exceeded: {source.name}: {text}")
    width = max(350, round(max(line_widths) + 84))
    height = 108 if len(lines) == 1 else 194
    x0, y0 = X_CENTER - width // 2, Y_CENTER[position] - height // 2
    if x0 < 95 or x0 + width > 985:
        raise ValueError(f"backing violates safe width: {source.name}")
    shadow = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((x0 + 4, y0 + 8, x0 + width + 4, y0 + height + 8), radius=28, fill=(15, 25, 45, 72))
    image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(10)))
    overlay = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rounded_rectangle((x0, y0, x0 + width, y0 + height), radius=28, fill=(255, 255, 255, 179))
    centers = [Y_CENTER[position]] if len(lines) == 1 else [Y_CENTER[position] - 43, Y_CENTER[position] + 43]
    for line, line_width, cy in zip(lines, line_widths, centers):
        x = X_CENTER - line_width / 2
        for word, blue in line:
            draw.text((x + 2, cy + 2), word, font=font, fill=(15, 27, 44, 55), anchor="lm")
            draw.text((x, cy), word, font=font, fill=BLUE if blue else NAVY, anchor="lm")
            x += draw.textlength(word, font=font)
    image.alpha_composite(overlay)
    image.convert("RGB").save(dest, quality=95)
    return {"source": str(source), "output": str(dest), "text": text, "characters": len(text), "lines": len(lines), "position": position, "x_center": X_CENTER, "y_center": Y_CENTER[position], "font_px": FONT_SIZE, "size": list(SIZE)}


def main() -> None:
    if not FONT.is_file():
        raise FileNotFoundError(FONT)
    sources = manifest_images()
    OUT.mkdir(exist_ok=True)
    audit = []
    thumbs = []
    for (cut, lines, position), source in zip(FRAMES, sources):
        if source.name != f"{cut:02d}.png":
            raise ValueError(f"cut order mismatch: {cut} {source}")
        dest = OUT / f"{cut:02d}_telop.png"
        audit.append(draw_frame(source, lines, position, dest))
        with Image.open(dest) as frame:
            thumb = frame.copy().resize((270, 480), Image.Resampling.LANCZOS)
            thumbs.append(thumb)
    sheet = Image.new("RGB", (270 * 4, 520 * 3), "#eef1f4")
    label_font = ImageFont.truetype(str(FONT), 24)
    for i, thumb in enumerate(thumbs):
        x, y = (i % 4) * 270, (i // 4) * 520
        sheet.paste(thumb, (x, y))
        ImageDraw.Draw(sheet).text((x + 10, y + 486), f"{i + 1:02d}", font=label_font, fill=NAVY[:3])
    sheet.save(OUT / "contact_sheet.png")
    (OUT / "telop_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"generated {len(audit)} frames at {SIZE[0]}x{SIZE[1]} with fixed {FONT_SIZE}px font")


if __name__ == "__main__":
    main()
