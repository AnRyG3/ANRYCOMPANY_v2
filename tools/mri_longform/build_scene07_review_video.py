"""SCENE 7承認素材だけで確認用動画を制作・読み戻し検証する。"""
import json
import re
import subprocess
import sys
import wave
from pathlib import Path
import numpy as np
from PIL import Image
from build_scene05_review_video import UNIT, MANIFEST, FFMPEG, sha256

OUTPUT = UNIT / 'scene07_telop_review_v1.mp4'
AUDIO = UNIT / 'scene07_voice_preview_v1/scene07_mochiko_speed1p10_preview_v1.wav'
BOUNDS = [0, 280, 499, 723, 1206, 1526, 1839, 2199]

def main():
    sys.stdout.reconfigure(encoding='utf-8')
    raw = MANIFEST.read_text(encoding='utf-8-sig')
    source_block = raw.split('## SCENE 7 承認済み画面')[1].split('### SCENE 7の服装固定')[0]
    sources = re.findall(r'^\| SCENE 7 / (\d{2}) \| ([^|]+) \|', source_block, re.M)
    displays = re.findall(r'^\| SCENE 7 / (\d{2}) \| ([^|]+) \| ([^|]+) \|', raw.split('## SCENE 7 Approved Telop Frames')[1], re.M)
    assert [n for n, _ in sources] == [f'{i:02d}' for i in range(1,8)]
    assert [n for n, _, _ in displays] == [f'{i:02d}' for i in range(1,6)]
    for (_, source), (_, _, mapped) in zip(sources, displays):
        assert source.strip() == mapped.strip()
    paths = [Path(p.strip()) for _, p, _ in displays] + [Path(sources[5][1].strip())]
    assets = set(paths) | {Path(p.strip()) for _, p in sources[:6]} | {AUDIO}
    hashes = {str(p): sha256(p) for p in assets}
    plan = (UNIT/'scene07_timing_plan_v1_pending.md').read_text(encoding='utf-8')
    assert '正式承認' in plan
    for start,end in zip(BOUNDS,BOUNDS[1:]):
        assert f'{start}–{end}' in plan
    if '--validate' not in sys.argv:
        assert not OUTPUT.exists()
        args=[str(FFMPEG),'-hide_banner','-loglevel','error','-n']
        for i,path in enumerate(paths):
            args+=['-loop','1','-framerate','60','-t',f'{(BOUNDS[i+1]-BOUNDS[i])/60:.9f}','-i',str(path)]
        args+=['-f','lavfi','-i','color=c=black:s=1920x1080:r=60:d=6','-i',str(AUDIO)]
        filters=[f'[{i}:v]scale=1920:1080:force_original_aspect_ratio=decrease:flags=lanczos,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,trim=end_frame={BOUNDS[i+1]-BOUNDS[i]},setpts=PTS-STARTPTS[v{i}]' for i in range(7)]
        filters+=[''.join(f'[v{i}]' for i in range(7))+'concat=n=7:v=1:a=0,format=yuv420p[v]']
        args+=['-filter_complex',';'.join(filters),'-map','[v]','-map','7:a:0','-r','60','-fps_mode','cfr','-frames:v','2199','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','24000','-ac','1','-movflags','+faststart',str(OUTPUT)]
        subprocess.run(args,check=True)
    refs=[np.asarray(Image.open(p).convert('RGB').resize((320,180),Image.Resampling.LANCZOS),dtype='float32') for p in paths]+[np.zeros((180,320,3),dtype='float32')]
    log_path=UNIT/'scene07_decode_validation_v1.log'
    with log_path.open('wb') as log:
        process=subprocess.Popen([str(FFMPEG),'-v','info','-i',str(OUTPUT),'-an','-vf','showinfo,scale=320:180:flags=lanczos','-pix_fmt','rgb24','-f','rawvideo','pipe:1'],stdout=subprocess.PIPE,stderr=log)
        max_error=0.0
        for index in range(2199):
            data=process.stdout.read(320*180*3)
            assert len(data)==320*180*3,index
            frame=np.frombuffer(data,dtype='uint8').reshape(180,320,3).astype('float32')
            expected=next(i for i in range(7) if BOUNDS[i]<=index<BOUNDS[i+1])
            errors=[float(np.mean(np.abs(frame-ref))) for ref in refs]
            assert int(np.argmin(errors))==expected,(index,errors)
            if expected==6:
                assert np.max(frame)==0,index
            max_error=max(max_error,errors[expected])
        assert not process.stdout.read(1)
        assert process.wait()==0
    times=[float(t) for t in re.findall(r'n:\s*\d+\s+pts:\s*\d+\s+pts_time:([0-9.]+)',log_path.read_text(encoding='utf-8',errors='replace'))]
    assert len(times)==2199 and all(abs(t-i/60)<.0001 for i,t in enumerate(times))
    log_text=log_path.read_text(encoding='utf-8',errors='replace')
    assert '1920x1080' in log_text and '60 fps' in log_text and '24000 Hz, mono' in log_text
    assert 'Duration: 00:00:36.65' in log_text
    pcm=subprocess.check_output([str(FFMPEG),'-v','error','-i',str(OUTPUT),'-vn','-f','s16le','-ac','1','-ar','24000','pipe:1'])
    decoded=np.frombuffer(pcm,dtype='<i2').astype('float64')
    with wave.open(str(AUDIO)) as w:
        original=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype('float64')
    assert len(decoded)>=len(original)
    correlation=float(np.corrcoef(original,decoded[:len(original)])[0,1])
    tail=float(np.corrcoef(original[-24000:],decoded[len(original)-24000:len(original)])[0,1])
    assert correlation>.99 and tail>.99
    assert hashes=={str(p):sha256(p) for p in assets}
    report={'status':'承認待ち','frames':len(times),'fps':60,'video_duration':len(times)/60,'container_duration':36.65,'black_frames':360,'black_start_frame':1839,'all_frames_matched':True,'timestamps_verified':True,'max_frame_mean_absolute_error':max_error,'audio_duration':len(original)/24000,'audio_correlation':correlation,'audio_final_second_correlation':tail,'source_hashes':hashes}
    (UNIT/'scene07_review_validation_v1.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ['source_hashes','probe']},ensure_ascii=False),flush=True)

if __name__=='__main__':
    main()
