"""Generate approved MRI buzzer narration and synchronized review video."""

import importlib.util
import json
import math
import re
import sys
import subprocess
import urllib.request
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path('F:/ANRYCAMPANY')
UNIT = ROOT / 'reel_assets/mri_series/mri_buzzer_remake_20261130_samples'
AUDIO = UNIT / 'audio_v3'
VIDEO = UNIT / 'video_v3'
WORK = UNIT / '_video_work_v3'
TELOP_DIR = UNIT / 'telop_frames_v3'
FF = ROOT / 'tools/ffmpeg/bin/ffmpeg.exe'
BGM = ROOT / '01_ショート動画_リール_YouTubeShorts/インスタリール用/BGM フリー素材/Kind_Heart.mp3'
LINES = [
    'MRIのブザーは、スタッフを呼ぶ合図です。',
    '初めてだと、いつ使っていいのか、迷うことがあります。',
    '検査中は、装置の中で、大きな音がするなかで、動かずに過ごします。',
    '気分が悪くなったときや、',
    '続けるのがつらくなったときに使えます。',
    'マイクを通して、スタッフと話せる施設もあります。',
    'ブザーの形や使い方は、検査の前に、スタッフから説明があります。',
    '迷ったら、早めにブザーで合図してください。',
    '検査前に見返せるよう、保存しておいてください。',
]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


common = load_module('audio_common', ROOT / 'tools/build_mri_sound_audio_video.py')
renderer = load_module('telop_renderer', ROOT / 'tools/name_recheck_room_20261109/build_telop_frames.py')
telops = load_module('buzzer_telops', ROOT / 'tools/mri_buzzer_remake/build_telop_frames.py')


def locked_inputs():
    entries = re.findall(r'^\|\s*(\d{2})\s*\|\s*`([^`]+)`\s*\|',
                         (UNIT / 'production_manifest.md').read_text(encoding='utf-8'), re.M)
    sources = telops.SOURCES[:8] + telops.SOURCES[9:]
    expected = [(f'{i:02d}', UNIT / name) for i, name in enumerate(sources, 1)]
    if [(cut, Path(path)) for cut, path in entries] != expected:
        raise ValueError('Source lock mismatch')
    qa = json.loads((TELOP_DIR / 'qa_report.json').read_text(encoding='utf-8'))
    if len(qa) != len(expected) or len(LINES) != len(expected):
        raise ValueError('Narration/telop count mismatch')
    inputs = []
    for (cut, source), record in zip(expected, qa):
        frame = TELOP_DIR / f'telop_{cut}.png'
        if Path(record['source']) != source or renderer.sha256(source) != record['source_sha256']:
            raise ValueError(f'Telop source differs in cut {cut}')
        inputs.append({'cut': int(cut), 'source': str(source),
                       'source_sha256': renderer.sha256(source), 'telop': str(frame),
                       'telop_sha256': renderer.sha256(frame)})
    return inputs


def prepare():
    inputs = locked_inputs()
    with urllib.request.urlopen('http://127.0.0.1:50021/speakers', timeout=15) as response:
        speakers = json.load(response)
    speaker = next(s for s in speakers if s['name'] == 'もち子さん')
    if not any(s['id'] == 20 and s['name'] == 'ノーマル' for s in speaker['styles']):
        raise ValueError('Mochiko normal speaker unavailable')
    AUDIO.mkdir(exist_ok=True)
    queries = []
    for i, line in enumerate(LINES, 1):
        spoken = line.replace('MRI', 'エムアールアイ')
        query = json.loads(common.post('/audio_query', {'text': spoken, 'speaker': 20}))
        query.update(speedScale=1.15, pitchScale=0.0, intonationScale=1.06,
                     volumeScale=1.0, prePhonemeLength=0.08, postPhonemeLength=0.24)
        for phrase in query['accent_phrases']:
            pause = phrase.get('pause_mora')
            if pause and pause['vowel_length'] > 0.65:
                pause['vowel_length'] = 0.45
        queries.append(query)
        print(f"{i:02d} {query.get('kana')}", flush=True)
    (AUDIO / 'voicevox_queries.json').write_text(
        json.dumps(queries, ensure_ascii=False, indent=2), encoding='utf-8')
    (AUDIO / 'approved_inputs.json').write_text(
        json.dumps(inputs, ensure_ascii=False, indent=2), encoding='utf-8')
    (AUDIO / 'narration.md').write_text('# ナレーション\n\n' +
        '\n\n'.join(f'{i:02d}　{line}' for i, line in enumerate(LINES, 1)) + '\n', encoding='utf-8')


def synthesize():
    if locked_inputs() != json.loads((AUDIO / 'approved_inputs.json').read_text(encoding='utf-8')):
        raise ValueError('Approved assets changed after query preparation')
    queries = json.loads((AUDIO / 'voicevox_queries.json').read_text(encoding='utf-8'))
    metrics = []
    for i, query in enumerate(queries, 1):
        if query['speedScale'] != 1.15:
            raise ValueError('Voice speed differs')
        path = AUDIO / f'voice_{i:02d}.wav'
        path.write_bytes(common.post('/synthesis', {'speaker': 20}, query))
        with wave.open(str(path), 'rb') as wav:
            rate = wav.getframerate()
            if wav.getsampwidth() != 2 or wav.getnchannels() != 1:
                raise ValueError('Unexpected voice PCM format')
            values = np.frombuffer(wav.readframes(wav.getnframes()), dtype=np.int16)
        # A 20-ms RMS window detects prolonged gaps without trimming natural pauses.
        step = round(rate * 0.02)
        rms = [float(np.sqrt(np.mean(values[n:n + step].astype(float) ** 2)))
               for n in range(0, len(values), step)]
        silent = np.array(rms) < 100
        runs = []
        start = None
        for n, quiet in enumerate([*silent, False]):
            if quiet and start is None:
                start = n
            if not quiet and start is not None:
                runs.append((round(start * 0.02, 3), round(n * 0.02, 3)))
                start = None
        metric = {'cut': i, 'voice_seconds': len(values) / rate,
                  'peak': int(np.max(np.abs(values.astype(np.int32)))),
                  'clipped_samples': int(np.sum(np.abs(values.astype(np.int32)) >= 32767)),
                  'silences_over_0p65': [r for r in runs if r[1] - r[0] > 0.65],
                  'leading_silence': runs[0][1] if runs and runs[0][0] == 0 else 0,
                  'trailing_silence': len(values) / rate - runs[-1][0]
                  if runs and abs(runs[-1][1] - len(values) / rate) < 0.03 else 0}
        metrics.append(metric)
        print(json.dumps(metric, ensure_ascii=False), flush=True)
    (AUDIO / 'audio_qa.json').write_text(json.dumps(metrics, indent=2), encoding='utf-8')


def build():
    inputs = locked_inputs()
    if inputs != json.loads((AUDIO / 'approved_inputs.json').read_text(encoding='utf-8')):
        raise ValueError('Approved inputs changed')
    for directory in [WORK, VIDEO]:
        directory.mkdir(exist_ok=True)
    metrics = json.loads((AUDIO / 'audio_qa.json').read_text(encoding='utf-8'))
    records = []
    segments, padded_voices = [], []
    voice_start = 0.0
    for i, (record, metric, line) in enumerate(zip(inputs, metrics, LINES), 1):
        audio_duration = math.ceil((metric['voice_seconds'] + (1.0 if i == len(LINES) else 0)) * 30) / 30
        duration = audio_duration
        padded = WORK / f'voice_{i:02d}_padded.wav'
        common.run(FF, '-y', '-i', AUDIO / f'voice_{i:02d}.wav', '-af',
                   f'apad,atrim=duration={audio_duration}', '-ar', '48000', '-ac', '2', padded)
        segment = WORK / f'segment_{i:02d}.mp4'
        common.run(FF, '-y', '-loop', '1', '-i', record['telop'], '-t', str(duration),
                   '-vf', 'fps=30,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast',
                   '-crf', '18', '-threads', '4', '-an', segment)
        records.append({**record, 'narration': line, 'voice_seconds': metric['voice_seconds'],
                        'voice_start_seconds': voice_start,
                        'start_seconds': sum(r['cut_seconds'] for r in records),
                        'cut_seconds': duration})
        voice_start += audio_duration
        segments.append(segment)
        padded_voices.append(padded)
        print(f'カット{i:02d} {duration:.3f}秒', flush=True)
    listing = WORK / 'video_list.txt'
    listing.write_text(''.join(f"file '{p.as_posix()}'\n" for p in segments), encoding='utf-8')
    common.run(FF, '-y', '-f', 'concat', '-safe', '0', '-i', listing, '-c', 'copy', WORK / 'silent_video.mp4')
    # PCM concatenation preserves every complete utterance without codec-boundary gaps.
    with wave.open(str(AUDIO / 'voice_all.wav'), 'wb') as target:
        target.setparams((2, 2, 48000, 0, 'NONE', 'not compressed'))
        for path in padded_voices:
            with wave.open(str(path), 'rb') as source:
                target.writeframes(source.readframes(source.getnframes()))
    total = sum(r['cut_seconds'] for r in records)
    measurement = subprocess.run(
        [str(FF), '-hide_banner', '-i', str(AUDIO / 'voice_all.wav'), '-af',
         'loudnorm=I=-18:TP=-2:LRA=11:print_format=json', '-f', 'null', '-'],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    stats = json.loads(re.search(r'\{[^{}]+\}', measurement.stderr.decode('utf-8', 'replace'), re.S).group())
    normalization = ('loudnorm=I=-18:TP=-2:LRA=11:linear=true:'
                     f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
                     f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
                     f"offset={stats['target_offset']}")
    common.run(FF, '-y', '-i', AUDIO / 'voice_all.wav', '-af', normalization,
               '-ar', '48000', '-c:a', 'pcm_s16le', AUDIO / 'narration_review.wav')
    output = VIDEO / 'MRIのブザー_もち子さん1p15_確認用.mp4'
    common.run(FF, '-y', '-i', WORK / 'silent_video.mp4', '-i', AUDIO / 'narration_review.wav',
               '-stream_loop', '-1', '-i', BGM, '-filter_complex',
               f'[2:a]volume=-34dB,afade=t=in:d=0.4,afade=t=out:st={total - 1}:d=1[bgm];'
               '[1:a][bgm]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[a]',
               '-map', '0:v', '-map', '[a]', '-t', str(total), '-c:v', 'copy', '-c:a', 'aac',
               '-b:a', '192k', '-metadata', 'comment=VOICEVOX:もち子さん', '-movflags', '+faststart', output)
    if locked_inputs() != inputs:
        raise ValueError('Approved images/telops changed during rendering')
    manifest = {'speaker': 'もち子さん', 'speaker_id': 20, 'speedScale': 1.15,
                'additional_speed_change': False, 'duration_seconds': total, 'cuts': records,
                'bgm': str(BGM), 'bgm_gain_db': -34, 'tail_seconds': 1.0,
                'voice_loudness_target_lufs': -18, 'normalization': stats,
                'video': str(output), 'auditory_review': '未実施。読み・波形・無音区間を確認。'}
    (VIDEO / 'video_manifest.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(str(output), flush=True)


def verify():
    manifest = json.loads((VIDEO / 'video_manifest.json').read_text(encoding='utf-8'))
    output = Path(manifest['video'])
    decoded = subprocess.run([str(FF), '-hide_banner', '-i', str(output),
                              '-af', 'volumedetect', '-f', 'null', '-'],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    log = decoded.stderr.decode('utf-8', 'replace')
    if decoded.returncode or '1080x1920' not in log or 'Audio: aac' not in log:
        raise ValueError('Final video decode, format or audio check failed')
    checks = []
    sheet = Image.new('RGB', (1080, 832), '#e5eaf0')
    font = ImageFont.truetype(str(renderer.FONT_PATH), 22)
    for index, record in enumerate(manifest['cuts']):
        with Image.open(record['telop']) as frame:
            expected = np.asarray(frame.convert('RGB')).astype(np.int16)
        times = [record['start_seconds'] + 0.05,
                 record['start_seconds'] + record['cut_seconds'] / 2,
                 record['start_seconds'] + record['cut_seconds'] - 0.05]
        errors = []
        for time in times:
            raw = common.run(FF, '-v', 'error', '-ss', f'{time:.6f}', '-i', output,
                             '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1')
            pixels = np.frombuffer(raw, dtype=np.uint8).reshape((1920, 1080, 3))
            errors.append(float(np.mean(np.abs(pixels.astype(np.int16) - expected))))
        if max(errors) > 5:
            raise ValueError(f'Scene timing/image mismatch in cut {index + 1}: {errors}')
        x, y = (index % 5) * 216, (index // 5) * 416
        ImageDraw.Draw(sheet).text((x + 8, y + 2), f'{index + 1:02d}', font=font, fill='#102437')
        sheet.paste(Image.fromarray(pixels).resize((216, 384), Image.Resampling.LANCZOS), (x, y + 30))
        checks.append({'cut': index + 1, 'checked_times': times, 'mean_pixel_error': errors})
    sheet.save(VIDEO / 'video_contact_sheet.png')
    if locked_inputs() != json.loads((AUDIO / 'approved_inputs.json').read_text(encoding='utf-8')):
        raise ValueError('Approved assets changed')
    volumes = re.findall(r'(?:mean_volume|max_volume):[^\r\n]+', log)
    report = {'full_decode_passed': True, 'resolution': [1080, 1920],
              'duration_seconds': manifest['duration_seconds'], 'audio': 'AAC',
              'volume': volumes, 'scene_checks': checks,
              'speedScale': 1.15, 'additional_speed_change': False,
              'original_assets_unchanged': True, 'auditory_review': '未実施'}
    (VIDEO / 'verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    (VIDEO / 'verification_ffmpeg.log').write_text(log, encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k != 'scene_checks'}, ensure_ascii=False))


if __name__ == '__main__':
    {'query': prepare, 'synth': synthesize, 'build': build, 'verify': verify}[sys.argv[1]]()
