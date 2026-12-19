"""Render the approved independent sound labels and a gentle motion preview."""

import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(r"F:\ANRYCAMPANY")
UNIT = ROOT / "reel_assets/mri_series/mri_sound_types_20261122_samples"
OUT = UNIT / "telop_frames_review"
SOURCE = UNIT / "01_opening_v3.png"
LABELS = ["ガンガンガン", "ゴンゴンゴン", "ビービービー"]
CENTERS = [372, 460, 548]
FONT = ImageFont.truetype(str(ROOT / "reel_assets/fonts/M_PLUS_Rounded_1c/MPLUSRounded1c-Bold.ttf"), 64)


def render(base, offsets):
    layer = Image.new("RGBA", base.size)
    draw = ImageDraw.Draw(layer)
    for text, y, offset in zip(LABELS, CENTERS, offsets):
        width = math.ceil(FONT.getlength(text)) + 72
        left, right = 540 - width // 2, 540 + width // 2
        draw.rounded_rectangle((left + 2, y - 38, right + 2, y + 42), radius=20, fill=(0, 0, 0, 35))
        draw.rounded_rectangle((left, y - 40, right, y + 40), radius=20, fill=(255, 255, 255, 191))
        draw.text((540, y + offset + 2), text, font=FONT, anchor="mm", fill=(0, 0, 0, 45))
        draw.text((540, y + offset), text, font=FONT, anchor="mm", fill=(16, 36, 55, 255))
    return Image.alpha_composite(base, layer).convert("RGB")


def main():
    before = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    with Image.open(SOURCE) as image:
        base = ImageOps.fit(image.convert("RGB"), (1080, 1920), method=Image.Resampling.LANCZOS).convert("RGBA")
    OUT.mkdir(exist_ok=True)
    still = render(base, [0, 0, 0])
    still.save(OUT / "telop_07_v2.png")
    # All three examples remain visible. Brief irregular vertical motion only.
    frames = []
    offsets_log = []
    for frame in range(40):
        offsets = [round(3 * math.sin(frame * 2.4 + phase)) if frame < 10 else 0 for phase in (0, 1.7, 3.2)]
        frames.append(render(base, offsets))
        offsets_log.append(offsets)
    palette = still.quantize(colors=256)
    frames = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    frames[0].save(OUT / "telop_07_motion_review.gif", save_all=True, append_images=frames[1:], duration=50, loop=0, optimize=True)
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == before
    for name in ["telop_07_v2.png", "telop_07_motion_review.gif"]:
        with Image.open(OUT / name) as image:
            assert image.size == (1080, 1920)
    (OUT / "cut07_qa.json").write_text(json.dumps({"source_sha256": before, "labels": LABELS, "characters_each": [len(text) for text in LABELS], "font_px": 64, "x_center": 540, "group_y_center": 460, "label_y_centers": CENTERS, "motion_y_offsets": offsets_log, "duration_ms": 2000, "approved_exception": "3つの独立枠を縦並びで同時表示"}, ensure_ascii=False, indent=2), encoding="utf-8")
    plan_path = UNIT / "telop_plan.md"
    plan = plan_path.read_text(encoding="utf-8")
    plan = plan.replace("| 7 | ガンガンガンゴンゴンゴン<br>ビービービー | 18 | 2 | 上中央 Y=460 | なし |", "| 7 | ガンガンガン／ゴンゴンゴン／ビービービー（独立3枠） | 各6、合計18 | 各1行 | 上中央・全体中心Y=460 | なし |")
    plan = plan.replace("7枚目は音の聞こえ方3例を示す1メッセージ。18文字・2行。1行目12文字、2行目6文字。", "7枚目は承認済みの例外配置で3つの独立枠を縦並びに同時表示。文字だけ上下最大3px、最初の0.5秒に小刻みに動かし、残り1.5秒は静止。2秒ループのGIFで確認。")
    plan_path.write_text(plan, encoding="utf-8")
    sheet = Image.new("RGB", (1080, 960), "white")
    for index in range(8):
        suffix = "_v2" if index in (4, 6) else ""
        with Image.open(OUT / f"telop_{index + 1:02d}{suffix}.png") as image:
            sheet.paste(image.resize((270, 480), Image.Resampling.LANCZOS), ((index % 4) * 270, (index // 4) * 480))
    sheet.save(OUT / "contact_sheet_v2.png")
    print("Created telop_07_v2.png, telop_07_motion_review.gif, contact_sheet_v2.png")


if __name__ == "__main__":
    main()
