"""Synthesize calm VOICEVOX narration and assemble ten approved abdominal CT cuts."""
import hashlib
import importlib.util
import json
import math
import re
import subprocess
import sys
import urllib.request
import wave
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path('F:/ANRYCAMPANY')
UNIT = ROOT / 'reel_assets/ct_series/ct_underwear_clasp_20261213_samples'
AUDIO = UNIT / 'audio'
WORK = UNIT / '_video_work'
VIDEO = UNIT / 'video'
TEL = UNIT / 'telop_frames_review_v1'
spec = importlib.util.spec_from_file_location('existing_audio_tools', ROOT / 'tools/build_mri_sound_audio_video.py')
existing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(existing)
post, run, FF = existing.post, existing.run, existing.FF


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def locked_frames():
    entries = re.findall(r'^\|\s*(\d{2})\s*\|\s*`([^`]+)`', (UNIT / 'production_manifest.md').read_text(encoding='utf-8'), re.M)
    frames = json.loads((TEL / 'qa_report.json').read_text(encoding='utf-8'))
    if len(entries) != 10 or len(frames) != 10:
        raise ValueError('Image/telop count mismatch')
    for index, ((cut, source), frame) in enumerate(zip(entries, frames), 1):
        if cut != f'{index:02d}' or str(frame['cut']).zfill(2) != cut:
            raise ValueError('Cut order mismatch')
        if Path(source) != Path(frame['source']) or digest(source) != frame['source_sha256']:
            raise ValueError('Approved source changed')
        if Path(frame['output']).resolve() != (TEL / f'telop_{cut}.png').resolve():
            raise ValueError('Unexpected telop path')
        with Image.open(frame['output']) as image:
            if image.size != (1080, 1920):
                raise ValueError('Telop resolution mismatch')
    return frames


def prepare():
    locked_frames()
    AUDIO.mkdir(exist_ok=True)
    with urllib.request.urlopen('http://127.0.0.1:50021/speakers', timeout=20) as response:
        speakers = json.load(response)
    speaker = next(item for item in speakers if 'もち子' in item['name'])
    style = next(item for item in speaker['styles'] if item['name'] == 'ノーマル')
    lines = json.loads((UNIT / 'narration_final.json').read_text(encoding='utf-8'))
    if len(lines) != 10:
        raise ValueError('Narration count mismatch')
    queries = []
    for index, line in enumerate(lines, 1):
        spoken = line.replace('CT', 'シーティー').replace('方は', 'かたは').replace('二つ', 'ふたつ')
        query = json.loads(post('/audio_query', {'text': spoken, 'speaker': style['id']}))
        query.update(speedScale=1.15, pitchScale=0.0, intonationScale=1.05,
                     volumeScale=1.0, prePhonemeLength=0.12, postPhonemeLength=0.28,
                     outputSamplingRate=24000, outputStereo=False)
        for phrase in query['accent_phrases']:
            if phrase.get('pause_mora') and phrase['pause_mora']['vowel_length'] > 0.9:
                phrase['pause_mora']['vowel_length'] = 0.8
        queries.append(query)
        print(f'{index:02d} {query["kana"]}', flush=True)
    (AUDIO / 'voicevox_queries.json').write_text(json.dumps(queries, ensure_ascii=False, indent=2), encoding='utf-8')
    (AUDIO / 'narration.json').write_text(json.dumps({'speaker': speaker['name'], 'style': style, 'speedScale': 1.15, 'lines': lines}, ensure_ascii=False, indent=2), encoding='utf-8')


def synthesize():
    meta = json.loads((AUDIO / 'narration.json').read_text(encoding='utf-8'))
    queries = json.loads((AUDIO / 'voicevox_queries.json').read_text(encoding='utf-8'))
    for index, query in enumerate(queries, 1):
        if query['speedScale'] != 1.15:
            raise ValueError('Unexpected speedScale')
        voice = AUDIO / f'voice_{index:02d}.wav'
        voice.write_bytes(post('/synthesis', {'speaker': meta['style']['id'], 'enable_interrogative_upspeak': False}, query))
        with wave.open(str(voice), 'rb') as wav:
            print(f'{index:02d} {wav.getnframes()/wav.getframerate():.3f}s', flush=True)
    listing = AUDIO / 'audition_list.txt'
    listing.write_text(''.join(f"file '{(AUDIO / f'voice_{i:02d}.wav').as_posix()}'\n" for i in range(1, 11)), encoding='utf-8')
    run(FF, '-y', '-f', 'concat', '-safe', '0', '-i', listing, '-c', 'copy', AUDIO / 'narration_audition.wav')


def build():
    frames = locked_frames()
    for folder in (WORK, VIDEO):
        folder.mkdir(exist_ok=True)
    meta = json.loads((AUDIO / 'narration.json').read_text(encoding='utf-8'))
    queries = json.loads((AUDIO / 'voicevox_queries.json').read_text(encoding='utf-8'))
    if len(queries) != 10 or any(query['speedScale'] != 1.15 for query in queries):
        raise ValueError('Unexpected query count or speed')
    records = []
    for index, frame in enumerate(frames, 1):
        voice = AUDIO / f'voice_{index:02d}.wav'
        with wave.open(str(voice), 'rb') as wav:
            duration = wav.getnframes() / wav.getframerate()
        seconds = math.ceil((duration + (1.0 if index == 10 else 0)) * 30) / 30
        padded = WORK / f'voice_{index:02d}.wav'
        run(FF, '-y', '-i', voice, '-af', f'apad,atrim=duration={seconds}', '-ar', '48000', '-ac', '2', padded)
        segment = WORK / f'segment_{index:02d}.mp4'
        run(FF, '-y', '-loop', '1', '-i', frame['output'], '-t', str(seconds),
            '-vf', 'fps=30,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast',
            '-crf', '18', '-threads', '4', '-an', segment)
        records.append({'cut': index, 'source': frame['source'], 'source_sha256': frame['source_sha256'],
                        'telop': frame['output'], 'telop_sha256': digest(frame['output']),
                        'voice': str(voice), 'voice_sha256': digest(voice), 'narration': meta['lines'][index-1],
                        'voice_seconds': duration, 'cut_seconds': seconds,
                        'start_seconds': sum(record['cut_seconds'] for record in records)})
        print(f'Cut{index:02d} voice={duration:.3f}s scene={seconds:.3f}s', flush=True)
    for kind, target, paths in [
        ('video', WORK / 'silent_video.mp4', [WORK / f'segment_{i:02d}.mp4' for i in range(1, 11)]),
        ('audio', AUDIO / 'voice_all.wav', [WORK / f'voice_{i:02d}.wav' for i in range(1, 11)]),
    ]:
        listing = WORK / f'{kind}_list.txt'
        listing.write_text(''.join(f"file '{path.as_posix()}'\n" for path in paths), encoding='utf-8')
        run(FF, '-y', '-f', 'concat', '-safe', '0', '-i', listing, '-c', 'copy', target)
    total = sum(record['cut_seconds'] for record in records)
    output = VIDEO / '腹部CT_金具付きの下着_もち子さん1p15_1080x1920.mp4'
    run(FF, '-y', '-i', WORK / 'silent_video.mp4', '-i', AUDIO / 'voice_all.wav',
        '-stream_loop', '-1', '-i', existing.BGM, '-filter_complex',
        f'[1:a]volume=6.5dB[voice];[2:a]volume=-40dB,afade=t=in:d=0.4,afade=t=out:st={total-1}:d=1[bgm];[voice][bgm]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95:level=0[a]',
        '-map', '0:v', '-map', '[a]', '-t', str(total), '-c:v', 'copy',
        '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', output)
    metadata = {'speaker': meta['speaker'], 'style': meta['style'], 'speedScale': 1.15,
                'additional_speed_change': False, 'duration_seconds': total,
                'voice_gain_db': 6.5, 'bgm_db': -40, 'bgm': str(existing.BGM),
                'final_bgm_tail_seconds': 1, 'cuts': records, 'video': str(output)}
    (VIDEO / 'video_manifest.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'OUTPUT {output}\nDURATION {total:.3f}s', flush=True)


def verify():
    meta = json.loads((VIDEO / 'video_manifest.json').read_text(encoding='utf-8'))
    video = Path(meta['video'])
    result = subprocess.run([str(FF), '-hide_banner', '-i', str(video), '-f', 'null', '-'], capture_output=True)
    log = result.stderr.decode('utf-8', 'replace')
    if result.returncode or '1080x1920' not in log or 'Audio: aac' not in log:
        raise ValueError('Video full decode, resolution or audio verification failed')
    (VIDEO / 'full_decode_log.txt').write_text(log, encoding='utf-8')
    sheet = Image.new('RGB', (1800, 1320), '#e5eaf0')
    draw = ImageDraw.Draw(sheet)
    for index, record in enumerate(meta['cuts']):
        for kind in ('source', 'telop', 'voice'):
            if digest(record[kind]) != record[kind + '_sha256']:
                raise ValueError('Locked file changed')
        sample = WORK / f'verify_{index+1:02d}.png'
        run(FF, '-y', '-ss', str(record['start_seconds']+record['cut_seconds']/2), '-i', video, '-frames:v', '1', sample)
        x, y = index % 5 * 360, index // 5 * 660
        draw.text((x+8, y+2), f'{index+1:02d}', fill='black')
        with Image.open(sample) as image:
            sheet.paste(image.resize((360, 640), Image.Resampling.LANCZOS), (x, y+20))
    sheet.save(VIDEO / 'video_contact_sheet.jpg', quality=95)
    measurements = subprocess.run([str(FF), '-hide_banner', '-i', str(AUDIO / 'voice_all.wav'), '-af',
                                   'silencedetect=noise=-40dB:d=0.30,volumedetect', '-f', 'null', '-'], capture_output=True)
    (VIDEO / 'audio_measurements.txt').write_text(measurements.stderr.decode('utf-8', 'replace'), encoding='utf-8')
    loudness = subprocess.run([str(FF), '-hide_banner', '-i', str(video), '-af',
                               'loudnorm=I=-18:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True)
    loudness_log = loudness.stderr.decode('utf-8', 'replace')
    stats = json.loads(re.search(r'\{\s*"input_i".*?\}', loudness_log, re.S).group())
    (VIDEO / 'final_audio_loudness.json').write_text(json.dumps(stats, indent=2), encoding='utf-8')
    intervals = [(float(end), float(duration)) for end, duration in re.findall(
        r'silence_end: ([0-9.]+).*silence_duration: ([0-9.]+)', measurements.stderr.decode('utf-8', 'replace'))]
    meta['verification'] = {
        'full_decode': True, 'ten_cuts_extracted': True, 'locked_hashes_unchanged': True,
        'reading_and_accent_query_review': True,
        'auditory_review': 'unverified_audio_input_not_supported',
        'max_internal_silence_seconds': max(duration for end, duration in intervals if end < meta['duration_seconds']-0.1),
        'final_audio_loudness': stats,
    }
    (VIDEO / 'video_manifest.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
    print('PASS full decode, 1080x1920, audio, ten cuts, unchanged hashes')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    {'query': prepare, 'synth': synthesize, 'build': build, 'verify': verify}[sys.argv[-1]]()
