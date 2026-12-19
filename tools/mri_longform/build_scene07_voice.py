"""承認済みSCENE 7を既存SCENE 6と同じ文別合成・無音連結で制作する。"""
import hashlib
import io
import json
import re
import sys
import wave
from pathlib import Path

from build_scene05_voice import SCRIPT, UNIT, MANIFEST, SPEAKER, RATE, GAP_SAMPLES, get, post, query_for

OUT = UNIT / 'scene07_voice_preview_v1'
sys.stdout.reconfigure(encoding='utf-8')


def main():
    raw = MANIFEST.read_text(encoding='utf-8-sig')
    sources = re.findall(r'^\| SCENE 7 / (\d{2}) \| ([^|]+) \|', raw.split('## SCENE 7 Approved Telop Frames')[0], re.M)[:5]
    displays = re.findall(r'^\| SCENE 7 / (\d{2}) \| ([^|]+) \| ([^|]+) \|', raw.split('## SCENE 7 Approved Telop Frames')[1], re.M)
    expected = [f'{i:02d}' for i in range(1, 6)]
    assert [n for n, _ in sources] == [n for n, _, _ in displays] == expected
    for (n, source), (_, display, mapped) in zip(sources, displays):
        assert source.strip() == mapped.strip() and Path(source.strip()).is_file() and Path(display.strip()).is_file(), n
    speakers = [(s['name'], st['name']) for s in get('/speakers') for st in s['styles'] if st['id'] == SPEAKER]
    assert speakers == [('もち子さん', 'ノーマル')]
    block = SCRIPT.read_text(encoding='utf-8-sig').split('## SCENE 7｜まとめ・エンディング')[1]
    sentences = [line.strip() for line in block.splitlines() if line.strip().endswith('。')]
    assert len(sentences) == 5
    queries = [query_for(text.replace('受ける方', '受けるかた')) for text in sentences]
    if sys.argv[1] == 'inspect':
        for text, query in zip(sentences, queries):
            print(text, query['kana'], sep='\n')
        return
    OUT.mkdir(exist_ok=False)
    chunks, timings = [], []
    cursor = 0
    for number, (text, query) in enumerate(zip(sentences, queries), 1):
        data = post('/synthesis', {'speaker': SPEAKER}, query)
        with wave.open(io.BytesIO(data)) as reader:
            assert (reader.getnchannels(), reader.getsampwidth(), reader.getframerate()) == (1, 2, RATE)
            count = reader.getnframes()
            chunks.append(reader.readframes(count))
        timings.append({'sentence': number, 'text': text, 'start_samples': cursor, 'end_samples': cursor + count, 'duration_sec': count / RATE})
        cursor += count
        if number < len(sentences):
            chunks.append(b'\0\0' * GAP_SAMPLES)
            cursor += GAP_SAMPLES
        print(number, count / RATE, flush=True)
    target = OUT / 'scene07_mochiko_speed1p10_preview_v1.wav'
    with wave.open(str(target), 'wb') as writer:
        writer.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
        writer.writeframes(b''.join(chunks))
    with wave.open(str(target)) as reader:
        assert reader.getnframes() == cursor
    record = {'sample_rate': RATE, 'total_samples': cursor, 'duration_sec': cursor / RATE, 'gap_samples': GAP_SAMPLES,
              'sentences': timings, 'queries': queries, 'wav_sha256': hashlib.sha256(target.read_bytes()).hexdigest()}
    (OUT / 'timing.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    (OUT / '試聴用音声と実測時刻.md').write_text(
        '# SCENE 7 試聴用音声と実測尺\n\n'
        '音声は承認待ち。台本v3の原文5文を使用。VOICEVOX「もち子さん」ノーマル、話速1.10、音高0、抑揚1、音量1。'
        '各文の前後余白各0.10秒、各文WAVの間に0.45秒の無音を挿入。24kHz・16bit PCM・mono。\n\n'
        f'実測音声尺 {cursor / RATE:.6f}秒（{cursor:,}サンプル）。\n\n'
        + '\n\n'.join(sentences) + '\n', encoding='utf-8')
    print(target, cursor / RATE)


if __name__ == '__main__':
    main()
