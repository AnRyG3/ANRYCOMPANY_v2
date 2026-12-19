"""Render short telops onto copies of the 11 manifest-locked images."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


ROOT = Path(r"F:\ANRYCAMPANY")
UNIT = ROOT / "reel_assets" / "name_recheck_room_20261109"
MANIFEST = UNIT / "production_manifest.md"
FONT_PATH = ROOT / "reel_assets" / "fonts" / "M_PLUS_Rounded_1c" / "MPLUSRounded1c-Bold.ttf"
OUT = UNIT / "telop_frames_review"
SIZE = (1080, 1920)
FONT_SIZE = 64
Y_POSITIONS = {"上中央": 460, "中央": 960, "下中央": 1400}
NAVY = (16, 36, 55, 255)
BLUE = (0, 104, 150, 255)
WHITE_70 = (255, 255, 255, 179)

EXPECTED = [
    "sample_01_room_entrance_v3_A.png",
    "cut_02_patient_puzzled.png",
    "cut_03_technologist_asks.png",
    "cut_04_technologist_checks.png",
    "cut_05_patient_looks_up.png",
    "sample_06_self_identification_v3_A.png",
    "cut_07_additional_check.png",
    "cut_08_follow_guidance.png",
    "cut_09_patient_reassured.png",
    "cut_10_self_identification_reprise.png",
    "cut_11_save_cta_background.png",
]

# One short message per frame. Highlights are single important words or phrases.
TELOPS = [
    {"lines": ["撮影室でまた名前？"], "position": "下中央", "highlight": ""},
    {"lines": ["取り違えを防ぐため"], "position": "下中央", "highlight": "取り違え"},
    {"lines": ["撮影前にも本人確認"], "position": "下中央", "highlight": ""},
    {"lines": ["似た名前の方もいます"], "position": "下中央", "highlight": ""},
    {"lines": ["「はい」だけでは", "確かめにくい"], "position": "下中央", "highlight": ""},
    {"lines": ["フルネームで名乗る"], "position": "下中央", "highlight": "フルネーム"},
    {"lines": ["生年月日なども確認"], "position": "下中央", "highlight": "生年月日"},
    {"lines": ["案内に沿って答える"], "position": "下中央", "highlight": ""},
    {"lines": ["確認には理由があります"], "position": "中央", "highlight": ""},
    {"lines": ["自分の言葉で名乗る"], "position": "中央", "highlight": "名乗る"},
    {"lines": ["次に聞かれたら", "見返せるよう保存"], "position": "中央", "highlight": "保存"},
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def locked_sources() -> list[Path]:
    entries = re.findall(
        r"^\|\s*(\d{2})\s*\|\s*`([^`]+)`\s*\|",
        MANIFEST.read_text(encoding="utf-8"),
        re.M,
    )
    expected = [(f"{i:02d}", UNIT / name) for i, name in enumerate(EXPECTED, 1)]
    found = [(number, Path(path)) for number, path in entries]
    if found != expected:
        raise RuntimeError(f"Manifest order/path differs from approved images: {found!r}")
    if len(set(path for _, path in found)) != 11:
        raise RuntimeError("Duplicate input image in manifest")
    paths = [path for _, path in found]
    for path in paths:
        if not path.is_file() or path.parent.resolve() != UNIT.resolve():
            raise RuntimeError(f"Missing or out-of-unit image: {path}")
        with Image.open(path) as image:
            if image.size != (941, 1672):
                raise RuntimeError(f"Unexpected approved image size: {path}: {image.size}")
    return paths


def cover(raw: Image.Image) -> Image.Image:
    image = raw.convert("RGB")
    scale = max(SIZE[0] / image.width, SIZE[1] / image.height)
    width, height = round(image.width * scale), round(image.height * scale)
    image = image.resize((width, height), Image.Resampling.LANCZOS)
    left = (width - SIZE[0]) // 2
    top = (height - SIZE[1]) // 2
    return image.crop((left, top, left + SIZE[0], top + SIZE[1])).convert("RGBA")


def check_telop(row: dict, font: ImageFont.FreeTypeFont) -> tuple[str, int, int]:
    lines = row["lines"]
    if not 1 <= len(lines) <= 2 or any(not line for line in lines):
        raise ValueError(f"Invalid line count: {lines}")
    message = "".join(lines)
    if len(message) > 20:
        raise ValueError(f"Over 20 characters: {message}")
    if row["position"] not in Y_POSITIONS:
        raise ValueError(f"Unexpected position: {row['position']}")
    if row["highlight"] and message.count(row["highlight"]) != 1:
        raise ValueError(f"Highlight not unique: {message}")
    max_width = max(round(font.getlength(line)) for line in lines)
    if max_width > 770:
        raise ValueError(f"Text too wide at 64px: {message}: {max_width}px")
    return message, len(message), max_width


def render(source: Path, row: dict, target: Path, font: ImageFont.FreeTypeFont) -> dict:
    message, count, max_width = check_telop(row, font)
    with Image.open(source) as raw:
        base = cover(raw)

    center_x = SIZE[0] // 2
    center_y = Y_POSITIONS[row["position"]]
    lines = row["lines"]
    box_width = max_width + 88
    box_height = 116 if len(lines) == 1 else 200
    left, top = center_x - box_width // 2, center_y - box_height // 2
    right, bottom = left + box_width, top + box_height
    if left < 100 or right > 980 or top < 280 or bottom > 1610:
        raise ValueError(f"Telop outside safe area: {message}: {(left, top, right, bottom)}")

    layer = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    shadow = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        (left + 3, top + 6, right + 3, bottom + 6),
        radius=24,
        fill=(0, 0, 0, 42),
    )
    layer.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(8)))
    draw = ImageDraw.Draw(layer)
    draw.rounded_rectangle((left, top, right, bottom), radius=24, fill=WHITE_70)
    centers = [center_y] if len(lines) == 1 else [center_y - 40, center_y + 40]
    for line, line_center_y in zip(lines, centers):
        x = center_x - font.getlength(line) / 2
        highlight = row["highlight"]
        if highlight and highlight in line:
            before, after = line.split(highlight, 1)
            segments = [(before, NAVY), (highlight, BLUE), (after, NAVY)]
        else:
            segments = [(line, NAVY)]
        for segment, color in segments:
            if segment:
                draw.text((x + 1, line_center_y + 2), segment, font=font, fill=(0, 0, 0, 45), anchor="lm")
                draw.text((x, line_center_y), segment, font=font, fill=color, anchor="lm")
                x += font.getlength(segment)

    base.alpha_composite(layer)
    target.parent.mkdir(parents=True, exist_ok=True)
    base.convert("RGB").save(target, "PNG", optimize=True)
    return {
        "source": str(source),
        "source_sha256": sha256(source),
        "output": str(target),
        "size": SIZE,
        "text": message,
        "characters": count,
        "lines": len(lines),
        "position": row["position"],
        "x_center": center_x,
        "y_center": center_y,
        "font_px": FONT_SIZE,
        "highlight": row["highlight"],
        "max_line_width_px": max_width,
        "box": [left, top, right, bottom],
    }


def write_plan(records: list[dict]) -> None:
    rows = [
        "# テロップ案（2026-11-10承認済み）",
        "",
        "元画像11枚に1対1で対応。1080×1920、M PLUS Rounded 1c Bold 64px、X=540固定。白70%の角丸背景、濃紺文字。青は重要語のみ。",
        "",
        "| カット | 表示文 | 文字数 | 行数 | Y位置 | 青強調 |",
        "|---:|---|---:|---:|---|---|",
    ]
    for cut, (row, record) in enumerate(zip(TELOPS, records), 1):
        rows.append(
            f"| {cut:02d} | {'<br>'.join(row['lines'])} | {record['characters']} | "
            f"{record['lines']} | {row['position']} ({record['y_center']}) | {row['highlight'] or 'なし'} |"
        )
    rows.extend([
        "",
        "カット01は問い、カット02は理由を示す。冒頭3秒以内にカット02が始まる想定。カット01〜08は下中央の共通Y座標=1400に固定。カット01〜07はユーザー指定による変更。",
        "",
        "原画像は変更せず、文字入り画像を別フォルダに出力。2026-11-10に画像とテロップの承認を受け、音声・動画の制作へ進む。",
    ])
    (UNIT / "telop_plan.md").write_text("\n".join(rows) + "\n", encoding="utf-8")


def main() -> None:
    sources = locked_sources()
    if len(TELOPS) != len(sources) or not FONT_PATH.is_file():
        raise RuntimeError("Telop/source count or font mismatch")
    font = ImageFont.truetype(str(FONT_PATH), FONT_SIZE)
    before = [sha256(path) for path in sources]
    records = []
    outputs = []
    for cut, (source, row) in enumerate(zip(sources, TELOPS), 1):
        target = OUT / f"telop_{cut:02d}.png"
        record = render(source, row, target, font)
        records.append({"cut": cut, **record})
        outputs.append(target)
        print(f"{target.name}: {record['characters']} chars, {record['lines']} line(s), {record['position']}")
    if before != [sha256(path) for path in sources]:
        raise RuntimeError("An approved source image changed during rendering")
    for path in outputs:
        with Image.open(path) as image:
            if image.size != SIZE:
                raise RuntimeError(f"Wrong output size: {path}")
    (OUT / "qa_report.json").write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_plan(records)
    sheet = Image.new("RGB", (270 * 4, 480 * 3), "#e5eaf0")
    for index, path in enumerate(outputs):
        with Image.open(path) as image:
            thumb = image.resize((270, 480), Image.Resampling.LANCZOS)
        sheet.paste(thumb, ((index % 4) * 270, (index // 4) * 480))
    sheet.save(OUT / "contact_sheet.png", optimize=True)


if __name__ == "__main__":
    main()
