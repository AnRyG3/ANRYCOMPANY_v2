"""SCENE 6の承認素材からMP4を制作し全フレームを読み戻す。"""
import hashlib
import json
import re
import subprocess
import sys
import wave

import numpy as np
from PIL import Image
from build_scene05_review_video import UNIT, MANIFEST, FFMPEG, sha256

OUTPUT = UNIT / 'scene06_telop_review_v1.mp4'
AUDIO = UNIT / 'scene06_voice_preview_v1/scene06_mochiko_speed1p10_preview_v1.wav'
SEGMENTS = [('01', 0, 318, True), ('02', 318, 611, False),
            ('02', 611, 928, True), ('03', 928, 1202, True),
            ('04', 1202, 1700, True), ('05', 1700, 1900, True),
            ('06', 1900, 2345, False), ('06', 2345, 2707, True)]


def main():
    from pathlib import Path
    raw = MANIFEST.read_text(encoding='utf-8-sig')
    before, after = raw.split('## SCENE 6 Approved Telop Frames', 1)
    sources = dict(re.findall(r'^\| SCENE 6 / (\d{2}) \| ([^|]+) \|', before, re.M))
    displays = re.findall(r'^\| SCENE 6 / (\d{2}) \| ([^|]+) \| ([^|]+) \|', after, re.M)
    assert list(sources) == [f'{i:02d}' for i in range(1, 7)]
    assert [n for n, _, _ in displays] == list(sources)
    for cut, _, source in displays:
        assert source.strip() == sources[cut].strip()
    paths = {cut: Path(display.strip()) for cut, display, _ in displays}
    inputs = [(paths[n] if telop else Path(sources[n].strip()), end-start)
              for n, start, end, telop in SEGMENTS]
    plan = (UNIT / 'scene06_timing_plan_v1_pending.md').read_text(encoding='utf-8')
    for _, start, end, _ in SEGMENTS:
        assert str(start) in plan and str(end) in plan
    if '--validate' not in sys.argv:
        assert not OUTPUT.exists()
    assets = set(paths.values()) | {Path(p.strip()) for p in sources.values()} | {AUDIO}
    hashes = {str(p): sha256(p) for p in assets}
    args = [str(FFMPEG), '-hide_banner', '-loglevel', 'error', '-n']
    for path, count in inputs:
        args += ['-loop', '1', '-framerate', '60', '-t', f'{count/60:.9f}', '-i', str(path)]
    args += ['-i', str(AUDIO)]
    filters = [f'[{i}:v]scale=1920:1080:flags=lanczos,setsar=1,setpts=PTS-STARTPTS[v{i}]' for i in range(8)]
    filters += [''.join(f'[v{i}]' for i in range(8))+'concat=n=8:v=1:a=0,format=yuv420p[v]']
    args += ['-filter_complex', ';'.join(filters), '-map', '[v]', '-map', '8:a:0',
             '-r', '60', '-fps_mode', 'cfr', '-frames:v', '2707', '-c:v', 'libx264',
             '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
             '-c:a', 'aac', '-b:a', '192k', '-ar', '24000', '-ac', '1',
             '-movflags', '+faststart', str(OUTPUT)]
    if '--validate' not in sys.argv:
        subprocess.run(args, check=True)
    references = [np.asarray(Image.open(path).convert('RGB').resize((320, 180), Image.Resampling.LANCZOS), dtype='float32') for path, _ in inputs]
    log_path = UNIT / 'scene06_decode_validation_v1.log'
    log_file = log_path.open('wb')
    process = subprocess.Popen([str(FFMPEG), '-v', 'info', '-i', str(OUTPUT),
        '-an', '-vf', 'showinfo,scale=320:180:flags=lanczos', '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1'], stdout=subprocess.PIPE, stderr=log_file)
    maximum_error = 0.0
    for index in range(2707):
        data = process.stdout.read(320*180*3)
        assert len(data) == 320*180*3, index
        frame = np.frombuffer(data, dtype='uint8').reshape((180, 320, 3)).astype('float32')
        expected = next(i for i, (_, start, end, _) in enumerate(SEGMENTS) if start <= index < end)
        errors = [float(np.mean(np.abs(frame-ref))) for ref in references]
        assert int(np.argmin(errors)) == expected, (index, errors)
        maximum_error = max(maximum_error, errors[expected])
    assert not process.stdout.read(1)
    assert process.wait() == 0
    log_file.close()
    log = log_path.read_text(encoding='utf-8', errors='replace')
    times = [float(t) for t in re.findall(r'n:\s*\d+\s+pts:\s*\d+\s+pts_time:([0-9.]+)', log)]
    assert len(times) == 2707
    assert all(abs(t-i/60) < .0001 for i,t in enumerate(times))
    assert '1920x1080' in log and '60 fps' in log and '24000 Hz, mono' in log
    pcm = subprocess.check_output([str(FFMPEG), '-v', 'error', '-i', str(OUTPUT), '-vn', '-f', 's16le', '-ac', '1', '-ar', '24000', 'pipe:1'])
    decoded = np.frombuffer(pcm, dtype='<i2').astype('float64')
    with wave.open(str(AUDIO)) as w:
        original = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype('float64')
    assert len(decoded) >= len(original)
    correlation = float(np.corrcoef(original, decoded[:len(original)])[0, 1])
    tail = float(np.corrcoef(original[-24000:], decoded[len(original)-24000:len(original)])[0, 1])
    assert correlation > .99 and tail > .99
    assert hashes == {str(p): sha256(p) for p in assets}
    report = {'status': '承認待ち', 'frames': 2707, 'fps': 60, 'video_duration': 2707/60,
        'audio_source_duration': len(original)/24000, 'all_frames_matched': True,
        'max_frame_mean_absolute_error': maximum_error, 'audio_correlation': correlation,
        'audio_final_second_correlation': tail, 'source_hashes': hashes, 'decoded_timestamps_verified': True}
    (UNIT / 'scene06_review_validation_v1.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ['source_hashes','probe']}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
