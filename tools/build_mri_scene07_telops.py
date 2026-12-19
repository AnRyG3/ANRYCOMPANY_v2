"""SCENE 7の承認済みテロップ5枚を既存の共通描画処理で制作。"""
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from build_mri_scene05_telops import UNIT, MANIFEST, FONT_PATH, SIZE, sha256, normal_telop

MESSAGES = [
    ('はじめての単純MRI検査', '単純MRI検査'),
    ('事前の安全確認が大切', '安全確認'),
    ('できるだけ体を動かさない', '体を動かさない'),
    ('心配なことはスタッフに相談', 'スタッフに相談'),
    ('正しく知ることが安心への第一歩', '安心への第一歩'),
]
EXPECTED = ['scene01_cut07_candidate_v1.png', 'scene02_cut03_candidate_v1.png',
            'scene04_cut03_candidate_v1.png', 'scene02_cut15_candidate_v1.png',
            'scene01_cut04_candidate_v1.png']

def main():
    rows = re.findall(r'^\| SCENE 7 / (\d{2}) \| ([^|]+) \|', MANIFEST.read_text(encoding='utf-8-sig'), re.M)
    assert [cut for cut, _ in rows] == [f'{i:02d}' for i in range(1, 8)]
    sources = [Path(value.strip()) for _, value in rows[:5]]
    assert sources == [UNIT / name for name in EXPECTED]
    hashes = [sha256(p) for p in sources]
    targets = [UNIT / f'scene07_cut{i:02d}_telop_preview_v1.png' for i in range(1, 6)]
    overview_path = UNIT / 'scene07_telop_overview_v1.png'
    record_path = UNIT / 'scene07_telop_plan_approved.md'
    for p in targets + [overview_path, record_path]:
        if p.exists():
            raise FileExistsError(p)
    font = ImageFont.truetype(FONT_PATH, 60)
    overview = Image.new('RGB', (1920, 1800), (231, 236, 241))
    draw = ImageDraw.Draw(overview)
    label_font = ImageFont.truetype(FONT_PATH, 30)
    records = []
    for i, (source, target, (message, accent)) in enumerate(zip(sources, targets, MESSAGES)):
        with Image.open(source) as original:
            assert original.size == SIZE
        assert len(message) <= 15
        result = normal_telop(source, message, accent, font)
        result.save(target)
        with Image.open(target) as check:
            check.load()
            assert check.size == SIZE
            assert check.crop((0, 0, 1920, 850)).tobytes() == Image.open(source).convert('RGB').crop((0, 0, 1920, 850)).tobytes()
        x, y = (i % 2) * 960, (i // 2) * 600
        draw.text((x + 24, y + 8), f'画面7-{i + 1}・承認待ち', font=label_font, fill=(24, 50, 74))
        overview.paste(result.resize((960, 540), Image.Resampling.LANCZOS), (x, y + 55))
        records.append(f'| 7-{i+1} | {message} | {accent} | {source.name} | [{target.name}]({target.name}) | {hashes[i]} |')
        print(target)
    assert hashes == [sha256(p) for p in sources]
    overview.save(overview_path)
    record_path.write_text('\n'.join([
        '# SCENE 7 承認済みテロップ計画v1・確認用画像', '',
        '2026年12月12日、ユーザーがテロップ計画案v1を正式承認。以下のテロップ付きPNG5枚を制作。画像は承認待ち。', '',
        'M PLUS Rounded 1c Bold、60px、主文色 #18324A、青強調 #0B5FA8。白角丸背景75%（alpha 191）、角丸半径30px、中心X=960・Y=900、背景上下端Y=850〜950。出力1920×1080。',
        'manifestの画面1〜5の元画像を直接参照。原画像は変更せず、制作前後のSHA-256一致を確認。', '',
        '| 画面 | 承認済み文言 | 青強調 | 元画像 | 確認用PNG（承認待ち） | 原画像SHA-256 |',
        '| --- | --- | --- | --- | --- | --- |', *records, '',
        '画面6は採用済みエンドカード内の既存文字を使用。画面7は全面黒6.0秒（360フレーム）・テロップなし。両画面は変更していない。',
        '音声生成・表示時刻設計・動画制作は未着手。SCENE 1〜6は変更・再検証していない。',
    ]) + '\n', encoding='utf-8')

if __name__ == '__main__':
    main()
