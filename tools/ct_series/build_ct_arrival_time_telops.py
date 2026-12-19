"""Render review telops from the approved CT arrival-time manifest."""

import importlib.util
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path('F:/ANRYCAMPANY')
UNIT = ROOT / 'reel_assets/ct_series/ct_arrival_time_20261213_samples'
OUT = UNIT / 'telop_frames_review_v1'
EXPECTED = [
    'sample_01_hook_v2.png', 'cut_02_appointment.png',
    'cut_03_guidance.png', 'cut_04_general_reception.png',
    'cut_05_department_arrival.png', 'cut_06_direct_arrival.png',
    'cut_07_check_details.png', 'sample_08_reception_v3.png',
    'cut_09_save.png',
]
# Conservative normalized head/face/hair bounds, visually checked per source.
HEAD_BOUNDS = [
    [(0.19, 0.24, 0.51, 0.42)],
    [(0, 0, 0.41, 0.62)],
    [(0, 0.06, 0.31, 0.53)],
    [(0, 0.15, 0.31, 0.43), (0.66, 0.14, 1, 0.38)],
    [(0.08, 0.12, 0.42, 0.34)],
    [(0.21, 0.13, 0.53, 0.44)],
    [(0.02, 0.12, 0.67, 0.61)],
    [(0.03, 0.10, 0.35, 0.35), (0.68, 0.11, 0.96, 0.30)],
    [(0.47, 0.16, 0.90, 0.48)],
]

spec = importlib.util.spec_from_file_location(
    'existing_telop_renderer', ROOT / 'tools/name_recheck_room_20261109/build_telop_frames.py'
)
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)


def fit_source(raw):
    fitted = ImageOps.contain(raw.convert('RGB'), (1080, 1920), Image.Resampling.LANCZOS)
    canvas = Image.new('RGB', (1080, 1920), '#eeece9')
    canvas.paste(fitted, ((1080 - fitted.width) // 2, (1920 - fitted.height) // 2))
    return canvas.convert('RGBA')


def intersects(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def main():
    rows = json.loads((UNIT / 'telop_rows.json').read_text(encoding='utf-8'))
    entries = re.findall(
        r'^\|\s*(\d{2})\s*\|\s*`([^`]+)`',
        (UNIT / 'production_manifest.md').read_text(encoding='utf-8'), re.M,
    )
    expected = [(f'{n:02d}', UNIT / name) for n, name in enumerate(EXPECTED, 1)]
    if [(cut, Path(path)) for cut, path in entries] != expected or len(rows) != 9:
        raise ValueError('Manifest count, order or source paths differ')
    before = {str(path): renderer.sha256(path) for _, path in expected}
    renderer.cover = fit_source
    renderer.WHITE_70 = (255, 255, 255, 191)
    font = ImageFont.truetype(str(renderer.FONT_PATH), 64)
    records = []
    OUT.mkdir(exist_ok=True)
    for index, ((cut, source), row) in enumerate(zip(expected, rows)):
        _, _, width = renderer.check_telop({**row, 'position': '中央'}, font)
        height = 116 if len(row['lines']) == 1 else 200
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
        position = '下中央' if any(intersects(center_box, head) for head in heads) else '中央'
        record = renderer.render(source, {**row, 'position': position}, OUT / f'telop_{cut}.png', font)
        if any(intersects(record['box'], head) for head in heads):
            raise ValueError(f'Head/face/hair overlap in cut {cut}')
        record.update(cut=cut, display_lines=row['lines'], head_bounds=heads, source_size=source_size)
        records.append(record)
        with Image.open(record['output']) as image:
            if image.size != (1080, 1920):
                raise ValueError('Incorrect output resolution')
            image.resize((360, 640), Image.Resampling.LANCZOS).save(OUT / f'phone_{cut}.png')
    if before != {str(path): renderer.sha256(path) for _, path in expected}:
        raise ValueError('Approved source image changed')
    (OUT / 'qa_report.json').write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
    sheet = Image.new('RGB', (1080, 1980), '#e5eaf0')
    draw = ImageDraw.Draw(sheet)
    for index, record in enumerate(records):
        x, y = (index % 3) * 360, (index // 3) * 660
        draw.text((x + 8, y + 2), record['cut'], fill='black')
        with Image.open(OUT / f'phone_{record["cut"]}.png') as phone:
            sheet.paste(phone, (x, y + 20))
    sheet.save(OUT / 'contact_sheet.jpg', quality=95)
    plan = [
        '# CT予約時刻回・テロップ確認案', '',
        '全9枚。1080×1920、M PLUS Rounded 1c Bold 64px固定。X=540。中央Y=960、上中央Y=460、下中央Y=1400。頭・顔・髪に重なる場合のみ下中央を使用。', '',
        '白75%角丸背景、濃紺文字、影付き。青は単語のみ。元画像の全体を収めて別ファイルに出力し、元画像のSHA256一致を確認。', '',
        '| カット | 表示文 | 文字数 | 行数 | 配置 | 青強調 |',
        '|---|---|---|---|---|---|',
    ]
    for record in records:
        plan.append(f'| {record["cut"]} | {"<br>".join(record["display_lines"])} | {record["characters"]} | {record["lines"]} | {record["position"]} X=540 Y={record["y_center"]} | {record["highlight"] or "なし"} |')
    plan += ['', 'カット04〜06は当院の具体例。予約時刻と来院時刻の違いは断定せず、予約票や施設の案内の確認へつなげる。', '',
             '最後は保存後に使える質問を残す。保存を促す承認済みCTAはナレーションで伝える案。表示文はユーザー承認待ち。', '',
             '![全9枚](contact_sheet.jpg)', '']
    for record in records:
        plan += [f'## カット{record["cut"]}', '', f'![カット{record["cut"]}](telop_{record["cut"]}.png)', '']
    (OUT / 'telop_plan.md').write_text('\n'.join(plan), encoding='utf-8')
    print(json.dumps([{key: record[key] for key in ('cut', 'text', 'characters', 'lines', 'position', 'font_px')} for record in records], ensure_ascii=False))


if __name__ == '__main__':
    main()
