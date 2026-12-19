"""Synthesize and verify the approved eleven-cut contrast CT short."""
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
UNIT = ROOT / 'reel_assets/ct_series/ct_contrast_heat_20261218_samples'
AUDIO = UNIT / 'audio'
WORK = UNIT / '_video_work'
VIDEO = UNIT / 'video'
TEL = UNIT / 'telop_frames_review_v1'
spec = importlib.util.spec_from_file_location('audio_tools', ROOT / 'tools/build_mri_sound_audio_video.py')
existing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(existing)
post, run, FF = existing.post, existing.run, existing.FF


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def prepare():
    AUDIO.mkdir(exist_ok=True)
    with urllib.request.urlopen('http://127.0.0.1:50021/speakers', timeout=15) as response:
        speakers = json.load(response)
    speaker = next(s for s in speakers if 'もち子' in s['name'])
    style = next(s for s in speaker['styles'] if s['name'] == 'ノーマル')
    lines = json.loads((UNIT / 'narration_approved.json').read_text(encoding='utf-8'))
    queries = []
    for cut, line in enumerate(lines, 1):
        spoken = line
        for word, reading in [('造影剤', 'ぞうえいざい'), ('注入', 'ちゅうにゅう'), ('股', 'また'), ('尿', 'にょう'), ('漏らした', 'もらした'), ('感じ方', '感じかた'), ('方も', 'かたも'), ('人によって', 'ひとによって')]:
            spoken = spoken.replace(word, reading)
        query = json.loads(post('/audio_query', {'text': spoken, 'speaker': style['id']}))
        if cut == 2:
            phrases = query['accent_phrases']
            for i in range(len(phrases)-1):
                if ''.join(m['text'] for m in phrases[i]['moras']) == 'チュウ' and ''.join(m['text'] for m in phrases[i+1]['moras']) == 'ニュウ':
                    merged = dict(phrases[i+1])
                    merged['moras'] = phrases[i]['moras'] + phrases[i+1]['moras']
                    merged['accent'] = 4
                    phrases[i:i+2] = [merged]
                    query['accent_phrases'] = json.loads(post('/mora_data', {'speaker': style['id']}, phrases))
                    query['kana'] = query['kana'].replace("チュ'ウ/ニュウ'", "チュウニュウ'")
                    break
        query.update(speedScale=1.15, pitchScale=0.0, intonationScale=1.04, volumeScale=1.0, prePhonemeLength=0.10, postPhonemeLength=0.26, outputSamplingRate=24000, outputStereo=False)
        # Preserve punctuation pauses, capping only unusually long engine pauses.
        for phrase in query['accent_phrases']:
            if phrase.get('pause_mora') and phrase['pause_mora']['vowel_length'] > 0.75:
                phrase['pause_mora']['vowel_length'] = 0.75
        queries.append(query)
        print(f'{cut:02d} {query["kana"]}', flush=True)
    (AUDIO / 'voicevox_queries.json').write_text(json.dumps(queries, ensure_ascii=False, indent=2), encoding='utf-8')
    (AUDIO / 'narration.json').write_text(json.dumps({'speaker': speaker['name'], 'style': style, 'speedScale': 1.15, 'lines': lines}, ensure_ascii=False, indent=2), encoding='utf-8')


def build():
    for folder in (WORK, VIDEO):
        folder.mkdir(exist_ok=True)
    queries = json.loads((AUDIO / 'voicevox_queries.json').read_text(encoding='utf-8'))
    meta = json.loads((AUDIO / 'narration.json').read_text(encoding='utf-8'))
    frames = json.loads((TEL / 'qa_report.json').read_text(encoding='utf-8'))
    entries = re.findall(r'^\|\s*(\d{2})\s*\|\s*`([^`]+)`', (UNIT / 'production_manifest.md').read_text(encoding='utf-8'), re.M)
    if len(entries) != 11 or len(queries) != 11 or len(frames) != 11:
        raise ValueError('Image/telop/narration count mismatch')
    records = []
    for cut, ((number, source), query, frame) in enumerate(zip(entries, queries, frames), 1):
        if number != f'{cut:02d}' or Path(source) != Path(frame['source']) or digest(source) != frame['source_sha256'] or frame['cut'] != cut or query['speedScale'] != 1.15:
            raise ValueError(f'Manifest/source/telop/query mismatch at {cut}')
        telop = Path(frame['output'])
        with Image.open(telop) as image:
            if image.size != (1080, 1920):
                raise ValueError('Incorrect telop size')
        voice = AUDIO / f'voice_{cut:02d}.wav'
        voice.write_bytes(post('/synthesis', {'speaker': meta['style']['id'], 'enable_interrogative_upspeak': False}, query))
        with wave.open(str(voice), 'rb') as wav:
            duration = wav.getnframes() / wav.getframerate()
        seconds = math.ceil((duration + (1.0 if cut == 11 else 0.0))*30)/30
        padded = WORK / f'voice_{cut:02d}.wav'
        run(FF, '-y', '-i', voice, '-af', f'apad,atrim=duration={seconds}', '-ar', '48000', '-ac', '2', padded)
        segment = WORK / f'segment_{cut:02d}.mp4'
        run(FF, '-y', '-loop', '1', '-i', telop, '-t', str(seconds), '-vf', 'fps=30,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-threads', '4', '-an', segment)
        records.append({'cut': cut, 'source': source, 'source_sha256': digest(source), 'telop': str(telop), 'telop_sha256': digest(telop), 'voice': str(voice), 'voice_sha256': digest(voice), 'narration': meta['lines'][cut-1], 'voice_seconds': duration, 'cut_seconds': seconds, 'start_seconds': sum(r['cut_seconds'] for r in records)})
        print(f'Cut {cut:02d}: voice {duration:.3f}s / scene {seconds:.3f}s', flush=True)
    for kind, target, paths in [('video', WORK / 'silent_video.mp4', [WORK / f'segment_{i:02d}.mp4' for i in range(1,12)]), ('audio', AUDIO / 'voice_all.wav', [WORK / f'voice_{i:02d}.wav' for i in range(1,12)])]:
        listing = WORK / f'{kind}_list.txt'
        listing.write_text(''.join(f"file '{p.as_posix()}'\n" for p in paths), encoding='utf-8')
        run(FF, '-y', '-f', 'concat', '-safe', '0', '-i', listing, '-c', 'copy', target)
    total = sum(r['cut_seconds'] for r in records)
    output = VIDEO / '造影CT_体が熱くなるのはなぜ_もち子さん1p15_1080x1920.mp4'
    run(FF, '-y', '-i', WORK / 'silent_video.mp4', '-i', AUDIO / 'voice_all.wav', '-stream_loop', '-1', '-i', existing.BGM,
        '-filter_complex', f'[1:a]volume=3dB[voice];[2:a]volume=-38dB,afade=t=in:d=0.4,afade=t=out:st={total-1}:d=1[bgm];[voice][bgm]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95:level=0[a]',
        '-map', '0:v', '-map', '[a]', '-t', str(total), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', output)
    metadata = {'speaker': meta['speaker'], 'style': meta['style'], 'speedScale': 1.15, 'additional_speed_change': False, 'duration_seconds': total, 'voice_gain_db': 3, 'bgm_db': -38, 'bgm': str(existing.BGM), 'final_bgm_tail_seconds': 1.0, 'cuts': records, 'video': str(output)}
    (VIDEO / 'video_manifest.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'OUTPUT {output}\nDURATION {total:.3f}s', flush=True)


def verify():
    metadata = json.loads((VIDEO / 'video_manifest.json').read_text(encoding='utf-8'))
    path = Path(metadata['video'])
    decoded = subprocess.run([str(FF), '-hide_banner', '-i', str(path), '-f', 'null', '-'], capture_output=True)
    log = decoded.stderr.decode('utf-8', 'replace')
    if decoded.returncode or '1080x1920' not in log or 'Audio: aac' not in log:
        raise ValueError('Full video decode failed')
    (VIDEO / 'full_decode_log.txt').write_text(log, encoding='utf-8')
    sheet = Image.new('RGB', (1080,1500), 'white')
    draw = ImageDraw.Draw(sheet)
    for i, record in enumerate(metadata['cuts']):
        for label in ('source', 'telop', 'voice'):
            if digest(record[label]) != record[label+'_sha256']:
                raise ValueError('Locked asset changed')
        sample = WORK / f'verify_{i+1:02d}.png'
        run(FF, '-y', '-ss', str(record['start_seconds']+record['cut_seconds']/2), '-i', path, '-frames:v', '1', sample)
        x,y = (i%4)*270, (i//4)*500
        draw.text((x+8,y+3),f'{i+1:02d}',fill='black')
        with Image.open(sample) as image:
            sheet.paste(image.resize((270,480),Image.Resampling.LANCZOS),(x,y+20))
    sheet.save(VIDEO / 'video_contact_sheet.jpg', quality=95)
    result = subprocess.run([str(FF), '-hide_banner', '-i', str(AUDIO / 'voice_all.wav'), '-af', 'silencedetect=noise=-40dB:d=0.30,volumedetect', '-f', 'null', '-'], capture_output=True)
    (VIDEO / 'audio_measurements.txt').write_text(result.stderr.decode('utf-8','replace'), encoding='utf-8')
    metadata['verification'] = {'full_decode': True, 'eleven_cuts_extracted': True, 'locked_hashes_unchanged': True, 'auditory_review': 'unverified'}
    (VIDEO / 'video_manifest.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
    print('PASS full decode, 1080x1920, audio stream, eleven cuts, locked hashes')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    {'query': prepare, 'build': build, 'verify': verify}[sys.argv[-1]]()
