"""Render the eight approved MRI sound cuts using the existing telop renderer."""

import importlib.util
import json
import re
from pathlib import Path

from PIL import Image, ImageFont

ROOT = Path(r"F:\ANRYCAMPANY")
UNIT = ROOT / "reel_assets/mri_series/mri_sound_types_20261122_samples"
OUT = UNIT / "telop_frames_review"
SOURCES = [
    "01_opening_v3.png", "02_exam_table_v3.png", "03_mri_bore_v2.png",
    "04_coil_sound.png", "05_hearing_protection.png", "06_before_exam.png",
    "01_opening_v3.png", "08_save_background.png",
]
TELOPS = [
    (["MRIはいろいろな音"], "上中央", ""),
    (["驚いても自然なこと"], "上中央", ""),
    (["電流を切り替えて撮影"], "中央", "電流"),
    (["コイルの振動で鳴る"], "上中央", "振動"),
    (["耳栓・ヘッドホンで保護"], "下中央", ""),
    (["検査前に音を知ろう"], "上中央", ""),
    (["ガンガンガン　ゴンゴンゴン", "ビービービー"], "上中央", ""),
    (["検査前に見返すため保存"], "中央", "保存"),
]


def main():
    spec = importlib.util.spec_from_file_location(
        "renderer", ROOT / "tools/name_recheck_room_20261109/build_telop_frames.py"
    )
    renderer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(renderer)
    renderer.WHITE_70 = (255, 255, 255, 191)
    entries = re.findall(r"^\|\s*(\d{2})\s*\|\s*`([^`]+)`\s*\|", (UNIT / "production_manifest.md").read_text(encoding="utf-8"), re.M)
    sources = [UNIT / name for name in SOURCES]
    if [(cut, Path(path)) for cut, path in entries] != [(f"{i:02d}", path) for i, path in enumerate(sources, 1)]:
        raise ValueError("Manifest does not match approved cut order")
    before = [renderer.sha256(path) for path in sources]
    font = ImageFont.truetype(str(renderer.FONT_PATH), 64)
    records = []
    for cut, (source, (lines, position, highlight)) in enumerate(zip(sources, TELOPS), 1):
        row = {"lines": lines, "position": position, "highlight": highlight}
        # Inter-example spacing is layout, not message content.
        row["lines"] = [line.replace("　", "") for line in lines]
        record = renderer.render(source, row, OUT / f"telop_{cut:02d}.png", font)
        records.append({"cut": cut, **record})
    if before != [renderer.sha256(path) for path in sources]:
        raise ValueError("Source image changed")
    for record in records:
        with Image.open(record["output"]) as img:
            assert img.size == (1080, 1920)
    OUT.mkdir(exist_ok=True)
    (OUT / "qa_report.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    sheet = Image.new("RGB", (1080, 960), "white")
    for index, record in enumerate(records):
        with Image.open(record["output"]) as img:
            sheet.paste(img.resize((270, 480), Image.Resampling.LANCZOS), ((index % 4) * 270, (index // 4) * 480))
    sheet.save(OUT / "contact_sheet.png")
    plan = ["# テロップ確認案", "", "1080×1920、M PLUS Rounded 1c Bold 64px。X中心540固定。Yは上460・中央960・下1400。顔・頭・髪への重なり回避のみ上中央を使用。白75%角丸背景と影、濃紺文字。", "", "| 枚 | テロップ | 文字数 | 行数 | 位置 | 青強調 |", "| --- | --- | --- | --- | --- | --- |"]
    for record, (lines, position, highlight) in zip(records, TELOPS):
        plan.append(f"| {record['cut']} | {'<br>'.join(line.replace('　', '') for line in lines)} | {record['characters']} | {record['lines']} | {position} Y={record['y_center']} | {highlight or 'なし'} |")
    plan.extend(["", "7枚目は音の聞こえ方3例を示す1メッセージ。18文字・2行。1行目12文字、2行目6文字。4枚目のコイルの説明は『ガンガン』を対象とする台詞と組み合わせる。", "", "元画像のSHA256を生成前後で照合済み。テロップ案は承認待ち。"])
    (UNIT / "telop_plan.md").write_text("\n".join(plan) + "\n", encoding="utf-8")
    print(json.dumps([{k: r[k] for k in ['cut', 'text', 'characters', 'lines', 'position', 'font_px']} for r in records], ensure_ascii=False))


if __name__ == "__main__":
    main()
