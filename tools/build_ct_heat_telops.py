"""Render manifest-locked CT heat-sensation telops for review."""
import importlib.util
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path('F:/ANRYCAMPANY')
UNIT = ROOT / 'reel_assets/ct_series/ct_contrast_heat_20261218_samples'
OUT = UNIT / 'telop_frames_review_v1'
spec = importlib.util.spec_from_file_location('telop_renderer', ROOT / 'tools/name_recheck_room_20261109/build_telop_frames.py')
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)


def contain_canvas(raw):
    image = ImageOps.contain(raw.convert('RGB'), (1080, 1920), Image.Resampling.LANCZOS)
    canvas = Image.new('RGB', (1080, 1920), (237, 235, 232))
    canvas.paste(image, ((1080-image.width)//2, (1920-image.height)//2))
    return canvas.convert('RGBA')


def intersects(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def main():
    rows = json.loads((UNIT / 'telop_rows.json').read_text(encoding='utf-8'))
    entries = re.findall(r'^\|\s*(\d{2})\s*\|\s*`([^`]+)`', (UNIT / 'production_manifest.md').read_text(encoding='utf-8'), re.M)
    expected = [UNIT / 'sample_01_hook_v2_no_armboard.png'] + [UNIT / f'image_{n:02d}.png' for n in range(2, 12)]
    if [(n, Path(p)) for n, p in entries] != [(f'{i:02d}', p) for i, p in enumerate(expected, 1)] or len(rows) != 11:
        raise ValueError('Manifest or row order mismatch')
    before = [renderer.sha256(p) for p in expected]
    renderer.cover = contain_canvas
    renderer.WHITE_70 = (255, 255, 255, 191)
    font = ImageFont.truetype(str(renderer.FONT_PATH), 64)
    records = []
    for cut, (source, row) in enumerate(zip(expected, rows), 1):
        _, _, width = renderer.check_telop({**row, 'position': '中央'}, font)
        height = 116 if len(row['lines']) == 1 else 200
        center_box = (540-(width+88)/2, 960-height/2, 540+(width+88)/2, 960+height/2)
        # Conservative source-relative bounds include the patients' and physicians' hair.
        hair_bottom = 0.72 if cut in (2, 7) else 0.70
        bounds = [] if cut in (3, 11) else [(0.60, 0.40, 1.0, hair_bottom), (0.0, 0.0, 0.36, 0.32)]
        with Image.open(source) as raw:
            fitted = ImageOps.contain(raw, (1080, 1920))
        dx, dy = (1080-fitted.width)//2, (1920-fitted.height)//2
        faces = [(dx+a*fitted.width, dy+b*fitted.height, dx+c*fitted.width, dy+d*fitted.height) for a,b,c,d in bounds]
        position = '下中央' if any(intersects(center_box, face) for face in faces) else '中央'
        record = renderer.render(source, {**row, 'position': position}, OUT / f'telop_{cut:02d}.png', font)
        if any(intersects(record['box'], face) for face in faces):
            raise ValueError(f'Face/hair overlap at cut {cut}')
        record.update(cut=cut, display_lines=row['lines'], face_hair_bounds=faces, source_size=Image.open(source).size)
        records.append(record)
    if before != [renderer.sha256(p) for p in expected]:
        raise ValueError('Approved source changed')
    for record in records:
        with Image.open(record['output']) as image:
            if image.size != (1080, 1920):
                raise ValueError('Incorrect output dimensions')
            phone = image.resize((360, 640), Image.Resampling.LANCZOS)
            phone.save(OUT / f'phone_{record["cut"]:02d}.png')
    (OUT / 'qa_report.json').write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
    sheet = Image.new('RGB', (1080, 1500), '#e5eaf0')
    draw = ImageDraw.Draw(sheet)
    for i, record in enumerate(records):
        x, y = (i % 4)*270, (i // 4)*500
        draw.text((x+8,y+3), f'{i+1:02d}', fill='black')
        with Image.open(record['output']) as image:
            sheet.paste(image.resize((270,480), Image.Resampling.LANCZOS), (x,y+20))
    sheet.save(OUT / 'contact_sheet.jpg', quality=95)
    plan = ['# テロップ確認案', '', '1080×1920、M PLUS Rounded 1c Bold 64px固定。X=540、中央Y=960、上中央Y=460、下中央Y=1400。白75%角丸背景、濃紺文字、影付き。', '', '元画像の全体を収め、上下に薄いグレーの余白を付けています。原画像のSHA256一致を確認済み。', '', '| 枚 | 表示文 | 文字数 | 行数 | 位置 | 青強調 |', '|---|---|---|---|---|---|']
    for r in records:
        plan.append(f'| {r["cut"]:02d} | {"<br>".join(r["display_lines"])} | {r["characters"]} | {r["lines"]} | {r["position"]} X=540 Y={r["y_center"]} | {r["highlight"] or "なし"} |')
    plan += ['', '全11枚は画像確認済み。テロップはユーザー確認待ち。']
    (OUT / 'telop_plan.md').write_text('\n'.join(plan)+'\n', encoding='utf-8')
    print(json.dumps([{k:r[k] for k in ('cut','text','characters','lines','position','font_px')} for r in records], ensure_ascii=False))


if __name__ == '__main__':
    main()
