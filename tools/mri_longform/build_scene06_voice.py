"""承認済みSCENE 6を既存SCENE 5と同じ文別合成・無音連結で制作する。"""
import hashlib
import io
import json
import re
import sys
import wave
from pathlib import Path

from build_scene05_voice import SCRIPT, UNIT, MANIFEST, SPEAKER, RATE, GAP_SAMPLES, get, post, query_for

OUT = UNIT / 'scene06_voice_preview_v1'


def main():
    raw = MANIFEST.read_text(encoding='utf-8-sig')
    sources = re.findall(r'^\| SCENE 6 / (\d{2}) \| ([^|]+) \|', raw.split('## SCENE 6 Approved Telop Frames')[0], re.M)
    displays = re.findall(r'^\| SCENE 6 / (\d{2}) \| ([^|]+) \| ([^|]+) \|', raw.split('## SCENE 6 Approved Telop Frames')[1], re.M)
    expected = [f'{i:02d}' for i in range(1, 7)]
    assert [n for n, _ in sources] == [n for n, _, _ in displays] == expected
    for (n, source), (_, display, mapped) in zip(sources, displays):
        assert source.strip() == mapped.strip() and Path(source.strip()).is_file() and Path(display.strip()).is_file(), n
    speakers = [(s['name'], st['name']) for s in get('/speakers') for st in s['styles'] if st['id'] == SPEAKER]
    assert speakers == [('もち子さん', 'ノーマル')]
    block = SCRIPT.read_text(encoding='utf-8-sig').split('## SCENE 6｜検査が終わったら')[1].split('## SCENE 7')[0]
    sentences = [line.strip() for line in block.splitlines() if line.strip().endswith('。')]
    assert len(sentences) == 8
    queries = [query_for(text) for text in sentences]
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
    target = OUT / 'scene06_mochiko_speed1p10_preview_v1.wav'
    with wave.open(str(target), 'wb') as writer:
        writer.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
        writer.writeframes(b''.join(chunks))
    with wave.open(str(target)) as reader:
        assert reader.getnframes() == cursor
    record = {'sample_rate': RATE, 'total_samples': cursor, 'duration_sec': cursor / RATE, 'gap_samples': GAP_SAMPLES,
              'sentences': timings, 'queries': queries, 'wav_sha256': hashlib.sha256(target.read_bytes()).hexdigest()}
    (OUT / 'timing.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    (OUT / '試聴用音声と実測時刻.md').write_text(
        '# SCENE 6 試聴用音声と実測尺\n\n'
        '音声は承認待ち。台本v3の原文8文を使用。VOICEVOX「もち子さん」ノーマル、話速1.10、音高0、抑揚1、音量1。'
        '各文の前後余白各0.10秒、各文WAVの間に0.45秒の無音を挿入。24kHz・16bit PCM・mono。\n\n'
        f'実測音声尺 {cursor / RATE:.6f}秒（{cursor:,}サンプル）。\n\n'
        + '\n\n'.join(sentences) + '\n', encoding='utf-8')
    print(target, cursor / RATE)


if __name__ == '__main__':
    main()
