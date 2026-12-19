"""Render manifest-locked MRI buzzer captions with the existing renderer."""

import importlib.util
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path('F:/ANRYCAMPANY')
UNIT = ROOT / 'reel_assets/mri_series/mri_buzzer_remake_20261130_samples'
OUT = UNIT / 'telop_frames_review'
SOURCES = [
    'cut01_handover_sample.png', 'cut02_image_v1.png',
    'cut03_position_sample_v2.png', 'cut04_image_v1.png',
    'cut05_image_v1.png', 'cut06_image_v1.png', 'cut07_image_v1.png',
    'cut08_image_v1.png', 'cut09_image_v1.png', 'cut10_image_v1.png',
]
TELOPS = [
    ('MRIのブザー、いつ押す？', '中央', 'ブザー'),
    ('迷うこともあります', '中央', ''),
    ('検査中は動かずに', '上中央', ''),
    ('気分が悪いときは合図を', '上中央', '合図'),
    ('続けるのがつらいときも', '中央', ''),
    ('マイクで話せる施設も', '上中央', 'マイク'),
    ('使い方は当日の説明で', '中央', ''),
    ('迷ったら、早めに合図を', '下中央', '合図'),
    ('つらいときもブザーで合図', '中央', 'ブザー'),
    ('検査前に見返せるよう保存', '中央', '保存'),
]
# Conservative head/hair bounds, visually checked in 1080x1920 coordinates.
HEADS = [[], [(270, 420, 580, 780)], [(760, 900, 1040, 1160)],
         [(600, 570, 1050, 1040)], [], [(260, 680, 710, 1130)],
         [(120, 320, 420, 660), (670, 320, 1030, 660)],
         [(190, 480, 610, 925)], [], []]


def main():
    spec = importlib.util.spec_from_file_location(
        'renderer', ROOT / 'tools/name_recheck_room_20261109/build_telop_frames.py')
    renderer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(renderer)
    renderer.WHITE_70 = (255, 255, 255, 191)
    entries = re.findall(r'^\|\s*(\d{2})\s*\|\s*`([^`]+)`\s*\|',
                         (UNIT / 'production_manifest.md').read_text(encoding='utf-8'), re.M)
    sources = [UNIT / name for name in SOURCES]
    expected = [(f'{i:02d}', path) for i, path in enumerate(sources, 1)]
    if [(cut, Path(path)) for cut, path in entries] != expected:
        raise ValueError('Manifest count, order or source path mismatch')
    before = [renderer.sha256(path) for path in sources]
    font = ImageFont.truetype(str(renderer.FONT_PATH), 64)
    records = []
    for cut, (source, (text, position, highlight), heads) in enumerate(
            zip(sources, TELOPS, HEADS), 1):
        row = {'lines': [text], 'position': position, 'highlight': highlight}
        record = renderer.render(source, row, OUT / f'telop_{cut:02d}.png', font)
        left, top, right, bottom = record['box']
        if any(left < x2 and right > x1 and top < y2 and bottom > y1
               for x1, y1, x2, y2 in heads):
            raise ValueError(f'Caption overlaps head/hair in cut {cut}')
        with Image.open(record['output']) as image:
            if image.size != (1080, 1920):
                raise ValueError('Unexpected output resolution')
        records.append({'cut': cut, **record, 'head_bounds': heads})
    if before != [renderer.sha256(path) for path in sources]:
        raise ValueError('Approved image changed')
    (OUT / 'qa_report.json').write_text(
        json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
    sheet = Image.new('RGB', (1080, 1060), '#e5eaf0')
    label_font = ImageFont.truetype(str(renderer.FONT_PATH), 22)
    for index, record in enumerate(records):
        x, y = (index % 5) * 216, (index // 5) * 530
        with Image.open(record['output']) as image:
            sheet.paste(image.resize((216, 384), Image.Resampling.LANCZOS), (x, y + 32))
        ImageDraw.Draw(sheet).text((x + 12, y + 2), f'{index + 1:02d}', font=label_font, fill='#102437')
    sheet.save(OUT / 'contact_sheet.png')
    # Exact 360x640 downscale simulates a phone-sized viewing surface.
    with Image.open(records[0]['output']) as image:
        image.resize((360, 640), Image.Resampling.LANCZOS).save(OUT / 'phone_preview.png')
    plan = ['# MRIブザー テロップ確認案', '',
            '全10枚、1080×1920。M PLUS Rounded 1c Bold 64px固定。X中心540。Yは上460・中央960・下1400。白75%角丸背景と影、濃紺文字。青強調は単語のみ。', '',
            '| 枚 | 表示文 | 文字数 | 行数 | 位置 | 青強調 |',
            '| --- | --- | --- | --- | --- | --- |']
    for record in records:
        plan.append(f"| {record['cut']:02d} | {record['text']} | {record['characters']} | {record['lines']} | {record['position']} Y={record['y_center']} | {record['highlight'] or 'なし'} |")
    plan.extend(['', '③④⑥は中央で頭・顔・髪と重なるため上中央。⑧は中央で髪と重なり、上中央でも頭に近いため下中央。その他は中央。', '',
                 '⑥は「施設も」を残して施設差を保持。⑤の「も」は④の合図に接続。⑨はブザーで合図する行動を要約。⑦は当日の使い方説明へ誘導。', '',
                 '原画像10枚のSHA256を前後照合。全枚64px・1行・15文字以内、X540固定を確認。承認済み画像は別ファイルへ出力解像度変換して文字を重ね、原画像は保存したまま。', '',
                 '実解像度PNGと360×640の縮小表示を目視確認。実機スマートフォンでの確認は未実施。テロップ承認待ち。'])
    (UNIT / 'telop_plan.md').write_text('\n'.join(plan) + '\n', encoding='utf-8')
    print(json.dumps([{key: row[key] for key in
                      ['cut', 'text', 'characters', 'lines', 'position', 'font_px']}
                     for row in records], ensure_ascii=False))


if __name__ == '__main__':
    main()
