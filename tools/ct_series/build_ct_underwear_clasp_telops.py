"""腹部CT・承認画像10枚から確認用テロップを作成する。"""
import importlib.util
import json
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path("F:/ANRYCAMPANY")
UNIT = ROOT / "reel_assets/ct_series/ct_underwear_clasp_20261213_samples"
OUT = UNIT / "telop_frames_review_v1"
EXPECTED = ["01_hook_back_clasp_v3.png","02_back_clasp_detail_v3.png","03_ct_room_windowless_v2.png","04_ct_entrance_ctsize_v6.png","05_gown.png","06_changing_room.png","07_home_clothes.png","08_appointment.png","09_reassurance.png","10_save.png"]
HEAD_BOUNDS = [
    [(0.20, 0.17, 0.71, 0.52)],
    [(0.00, 0.00, 0.68, 0.28)],
    [],
    [(0.07, 0.32, 0.46, 0.62)],
    [],
    [(0.20, 0.24, 0.56, 0.56)],
    [],
    [(0.03, 0.22, 0.96, 0.64)],
    [(0.20, 0.20, 0.69, 0.54)],
    [],
]

spec = importlib.util.spec_from_file_location(
    "arrival_telops", ROOT / "tools/ct_series/build_ct_arrival_time_telops.py"
)
arrival = importlib.util.module_from_spec(spec)
spec.loader.exec_module(arrival)
renderer = arrival.renderer


def main():
    entries = re.findall(
        r"^\|\s*(\d{2})\s*\|\s*`([^`]+)`",
        (UNIT / "production_manifest.md").read_text(encoding="utf-8"), re.M
    )
    expected = [(f"{i:02d}", UNIT / name) for i, name in enumerate(EXPECTED, 1)]
    if [(cut, Path(path)) for cut, path in entries] != expected:
        raise ValueError("承認画像の順番またはパスが不一致")
    rows = json.loads((UNIT / "telop_rows.json").read_text(encoding="utf-8"))
    if len(rows) != len(expected):
        raise ValueError("テロップと画像の枚数が不一致")
    before = {str(source): renderer.sha256(source) for _, source in expected}
    renderer.cover = arrival.fit_source
    renderer.WHITE_70 = (255, 255, 255, 191)
    font = ImageFont.truetype(str(renderer.FONT_PATH), 64)
    OUT.mkdir(exist_ok=True)
    records = []
    for index, ((cut, source), row) in enumerate(zip(expected, rows)):
        _, _, width = renderer.check_telop({**row, "position": "中央"}, font)
        height = 116 if len(row["lines"]) == 1 else 200
        with Image.open(source) as raw:
            fitted = ImageOps.contain(raw, (1080, 1920))
            source_size = raw.size
        dx, dy = (1080 - fitted.width) // 2, (1920 - fitted.height) // 2
        heads = [
            (dx + a * fitted.width, dy + b * fitted.height,
             dx + c * fitted.width, dy + d * fitted.height)
            for a, b, c, d in HEAD_BOUNDS[index]
        ]
        center_box = (540 - (width + 88) / 2, 960 - height / 2,
                      540 + (width + 88) / 2, 960 + height / 2)
        position = "下中央" if any(arrival.intersects(center_box, head) for head in heads) else "中央"
        record = renderer.render(source, {**row, "position": position}, OUT / f"telop_{cut}.png", font)
        if any(arrival.intersects(record["box"], head) for head in heads):
            raise ValueError(f"カット{cut}で頭・顔・髪に重なり")
        record.update(cut=cut, display_lines=row["lines"], head_bounds=heads, source_size=source_size)
        records.append(record)
        with Image.open(record["output"]) as image:
            if image.size != (1080, 1920):
                raise ValueError("出力解像度不一致")
            image.resize((360, 640), Image.Resampling.LANCZOS).save(OUT / f"phone_{cut}.png")
    if before != {str(source): renderer.sha256(source) for _, source in expected}:
        raise ValueError("承認画像のハッシュが変化")
    (OUT / "qa_report.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    sheet = Image.new("RGB", (1800, 1320), "#e5eaf0")
    draw = ImageDraw.Draw(sheet)
    for i, record in enumerate(records):
        x, y = (i % 5) * 360, (i // 5) * 660
        draw.text((x + 8, y + 2), record["cut"], fill="black")
        with Image.open(OUT / f'phone_{record["cut"]}.png') as phone:
            sheet.paste(phone, (x, y + 20))
    sheet.save(OUT / "contact_sheet.jpg", quality=95)
    plan = [
        "# 腹部CT・テロップ確認案", "",
        "全10枚。1080×1920、M PLUS Rounded 1c Bold 64px固定。X=540。固定Yは上中央460、中央960、下中央1400。中央で頭・顔・髪に重なるカットのみ下中央。",
        "", "白75%の角丸背景、濃紺文字、影付き。青は重要語のみ。承認画像の全体を収め、元ファイルのSHA256一致を確認。",
        "", "| 枚 | 表示文 | 文字数 | 行数 | 配置 | 青強調 |",
        "|---|---|---|---|---|---|",
    ]
    for r in records:
        plan.append(f'| {r["cut"]} | {"<br>".join(r["display_lines"])} | {r["characters"]} | {r["lines"]} | {r["position"]} X=540 Y={r["y_center"]} | {r["highlight"] or "なし"} |')
    plan += ["", "1枚目は問い、2枚目は共感。冒頭の音声は承認済みの「迷ったら、検査スタッフへ。」を想定。最終枚は保存CTAを表示。",
             "", "3枚目の「撮影範囲」「ことも」、4枚目の「外せる」、5枚目の「必要に応じて」、7枚目の「施設も」を残して条件を保持。",
             "", "テロップの承認待ち。", "", "![全10枚](contact_sheet.jpg)", ""]
    for r in records:
        plan += [f'## {r["cut"]}', "", f'![{r["cut"]}](telop_{r["cut"]}.png)', ""]
    (OUT / "telop_plan.md").write_text("\n".join(plan), encoding="utf-8")
    print(json.dumps([{k: r[k] for k in ("cut", "text", "characters", "lines", "position", "font_px")} for r in records], ensure_ascii=False))


if __name__ == "__main__":
    main()

