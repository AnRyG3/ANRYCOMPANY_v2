"""SCENE 6の承認済み文言で確認用テロップPNGを制作する。"""

import re

from PIL import Image, ImageDraw, ImageFont

from build_mri_scene05_telops import (
    FONT_PATH, MANIFEST, SIZE, UNIT, WHITE_75, sha256, write_segments,
)

MESSAGES = [
    ('スタッフが検査終了をお知らせ', '検査終了'),
    ('案内があるまでそのままで', '案内があるまで'),
    ('必要に応じて着替えます', '必要に応じて'),
    ('特別な指示がなければ普段どおり', '普段どおり'),
    ('撮影した画像は医師が確認', '医師が確認'),
    ('結果を聞く日時と場所を確認', '日時と場所'),
]


def main():
    rows = re.findall(r'^\| SCENE 6 / (\d{2}) \| ([^|]+) \|',
                      MANIFEST.read_text(encoding='utf-8-sig'), re.MULTILINE)
    if [cut for cut, _ in rows] != [f'{i:02d}' for i in range(1, 7)]:
        raise ValueError('SCENE 6の採用画像は01〜06の順で6枚必要です')
    from pathlib import Path
    sources = [Path(path.strip()) for _, path in rows]
    hashes = [sha256(path) for path in sources]
    targets = [UNIT / f'scene06_cut{i:02d}_telop_preview_v1.png' for i in range(1, 7)]
    for target in targets:
        if target.exists():
            raise FileExistsError(target)
    font = ImageFont.truetype(FONT_PATH, 60)
    overview = Image.new('RGB', (1920, 1180), (231, 236, 241))
    label_font = ImageFont.truetype(FONT_PATH, 28)
    overview_draw = ImageDraw.Draw(overview)
    records = []
    for index, (source, target, (message, accent)) in enumerate(zip(sources, targets, MESSAGES)):
        with Image.open(source) as original:
            original_size = original.size
            base = original.convert('RGBA').resize(SIZE, Image.Resampling.LANCZOS)
        layer = Image.new('RGBA', SIZE)
        draw = ImageDraw.Draw(layer)
        width = draw.textlength(message, font=font)
        if width + 88 > SIZE[0] - 100:
            raise ValueError(message)
        left = 960 - width / 2
        draw.rounded_rectangle((left - 44, 850, left + width + 44, 950),
                               radius=30, fill=WHITE_75)
        write_segments(draw, left, 900, message, accent, font)
        base.alpha_composite(layer)
        result = base.convert('RGB')
        result.save(target)
        x, y = (index % 2) * 960, (index // 2) * 393
        overview_draw.text((x + 20, y + 4), f'画面{index + 1}・承認待ち',
                           font=label_font, fill=(24, 50, 74))
        overview.paste(result.resize((608, 342), Image.Resampling.LANCZOS), (x + 176, y + 44))
        records.append(f'| {index + 1} | {message} | {accent} | {source.name} | [{target.name}]({target.name}) | {original_size} | {hashes[index]} |')
        print(target)
    if hashes != [sha256(path) for path in sources]:
        raise ValueError('採用原画像のハッシュが変化しました')
    overview.save(UNIT / 'scene06_telop_overview_v1.png')
    plan = '\n'.join([
        '# SCENE 6 承認済みテロップ計画と確認用画像v1', '',
        '2026年12月12日、ユーザーが6画面のテロップ計画を正式承認。以下のPNG6枚は承認待ち。', '',
        'M PLUS Rounded 1c Bold、60px。主文色 #18324A、青強調 #0B5FA8。',
        '白角丸背景は不透明度75%（8bit alpha 191）、角丸半径30px。中心X=960、Y=900。背景の上下端Y=850〜950。',
        '出力1920×1080。原画像が異なるサイズの場合は全体をリサイズして配置。',
        '背景入力はproduction_manifest.mdのSCENE 6採用原画像6枚を表示順に使用。生成前後の原画像SHA-256一致を確認。', '',
        '| 画面 | 承認済み文言 | 青強調 | 採用原画像 | 確認用PNG（承認待ち） | 原寸 | 原画像SHA-256 |',
        '| --- | --- | --- | --- | --- | --- | --- |', *records, '',
        '画面5の実MRIデータは[出典と加工記録](scene06_cut05_source/出典と加工記録.md)と[加工記録JSON](scene06_cut05_source/加工記録.json)を参照。',
    ])
    (UNIT / 'scene06_telop_plan_approved.md').write_text(plan + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
