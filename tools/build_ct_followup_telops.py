"""Render review telops from the nine approved CT follow-up images."""

import importlib.util
import json
import re
from pathlib import Path

from PIL import Image, ImageFont

ROOT = Path(r"F:\ANRYCAMPANY")
UNIT = ROOT / "reel_assets/ct_series/ct_followup_repeat_20261130_samples"
OUT = UNIT / "telop_frames_review"
NAMES = [
    "cut_01.png", "cut_02.png", "cut_03.png", "cut_04.png",
    "cut_05_clinic_v3.png", "cut_06_clinic_v4.png",
    "cut_07_clinic_v4.png", "cut_08_clinic_v4.png", "cut_09_clinic_v4.png",
]
TELOPS = [
    (["がんの経過観察で", "またCT？"], "中央", ""),
    (["被ばくが気になるときも"], "下中央", ""),
    (["体の断面を画像にする検査"], "中央", "断面"),
    (["前回からの変化を確認"], "中央", "変化"),
    (["検査の間隔は人それぞれ"], "上中央", "間隔"),
    (["気がかりは主治医へ"], "上中央", "主治医"),
    (["目的は主治医に聞けます"], "上中央", "目的"),
    (["前回と比べて何を確認？"], "上中央", ""),
    (["診察前に見返すため保存"], "中央", "保存"),
]


def main():
    spec = importlib.util.spec_from_file_location(
        "renderer", ROOT / "tools/name_recheck_room_20261109/build_telop_frames.py"
    )
    renderer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(renderer)
    renderer.WHITE_70 = (255, 255, 255, 191)
    sources = [UNIT / "images" / name for name in NAMES]
    manifest = UNIT / "production_manifest.md"
    if not manifest.exists():
        rows = ["# Production Manifest", "", "## Approved Images", "",
                "| Cut | Approved input image (absolute path) | Purpose |",
                "|---|---|---|"]
        purposes = ["予約票", "気がかり", "CT装置", "画像比較", "検査間隔",
                    "主治医への相談", "目的を聞く", "質問", "保存"]
        for cut, (source, purpose) in enumerate(zip(sources, purposes), 1):
            rows.append(f"| {cut:02d} | `{source}` | {purpose} |")
        rows += ["", "## Character Clothing Lock", "",
                 "| Character ID | Approved clothing reference (absolute path) | Applies to cuts |",
                 "|---|---|---|",
                 f"| PATIENT_F40_001 | `{ROOT / 'reel_assets/character_references/patients/PATIENT_F40_001/PATIENT_F40_001_autumn_ref.png'}` | 01-02, 05-09 |",
                 f"| DOCTOR_001 | `{ROOT / 'ANRYCAMPANY/Characters/DOCTOR_001/front.png'}` | 05-08 |",
                 "", "2026-11-30に全画像の承認を受領。⑤はv3、⑥〜⑨はv4を採用。", ""]
        manifest.write_text("\n".join(rows), encoding="utf-8")
    entries = re.findall(r"^\|\s*(\d{2})\s*\|\s*`([^`]+)`\s*\|", manifest.read_text(encoding="utf-8"), re.M)
    if [(cut, Path(path)) for cut, path in entries] != [(f"{i:02d}", p) for i, p in enumerate(sources, 1)]:
        raise ValueError("Manifest differs from approved images")
    before = [renderer.sha256(p) for p in sources]
    font = ImageFont.truetype(str(renderer.FONT_PATH), 64)
    records = []
    for cut, (source, (lines, position, highlight)) in enumerate(zip(sources, TELOPS), 1):
        record = renderer.render(source, {"lines": lines, "position": position, "highlight": highlight}, OUT / f"telop_{cut:02d}.png", font)
        records.append({"cut": cut, **record})
    if before != [renderer.sha256(p) for p in sources]:
        raise ValueError("Approved image changed")
    sheet = Image.new("RGB", (1080, 1920), "#e5eaf0")
    for index, record in enumerate(records):
        with Image.open(record["output"]) as frame:
            if frame.size != (1080, 1920):
                raise ValueError("Wrong output resolution")
            sheet.paste(frame.resize((360, 640), Image.Resampling.LANCZOS), ((index % 3) * 360, (index // 3) * 640))
    sheet.save(OUT / "contact_sheet.png")
    (OUT / "qa_report.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps([{k: r[k] for k in ["cut", "text", "characters", "lines", "position", "x_center", "y_center", "font_px"]} for r in records], ensure_ascii=False))


if __name__ == "__main__":
    main()
