"""Build the approved CT short with VOICEVOX Mochiko at speedScale 1.15."""
import hashlib
import importlib.util
import json
import math
import re
import sys
import urllib.request
import wave
from pathlib import Path
from PIL import Image

ROOT = Path("F:/ANRYCAMPANY")
UNIT = ROOT / "reel_assets/ct_series/ct_voice_reaches_20261214_samples/portrait_rebuild_v1"
AUDIO = UNIT / "audio"
WORK = UNIT / "_video_work"
VIDEO = UNIT / "video"
LINES = [
    "スタッフが部屋を出たあとも、声は操作室に届きます。",
    "検査台に一人で残ると、心細くなるのはおかしくありません。",
    "撮影のあいだ、スタッフは操作室にいます。",
    "CT装置のマイクが声を拾います。",
    "カメラで様子が見えるようにしている病院もあります。",
    "息を止める合図には、主にCT装置に録音された音声が使われます。",
    "じっとしている間も、気分が悪いときは声で伝えてください。",
    "気になるときは、検査台に横になる前に聞いてみてください。",
    "検査中、声は操作室に届きますか？",
    "検査の前に見返せるように、保存しておいてください。",
]
spec = importlib.util.spec_from_file_location("existing_audio", ROOT / "tools/build_mri_sound_audio_video.py")
existing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(existing)
post, run, FF = existing.post, existing.run, existing.FF
TEL = UNIT / "telop_frames_review_v1"

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def prepare():
    AUDIO.mkdir(exist_ok=True)
    with urllib.request.urlopen("http://127.0.0.1:50021/speakers",timeout=15) as response:
        speakers=json.load(response)
    speaker=next(s for s in speakers if "もち子" in s["name"])
    style=next(s for s in speaker["styles"] if s["name"]=="ノーマル")
    queries=[]
    for cut,line in enumerate(LINES,1):
        spoken=line
        for original,reading in [("CT","シーティー"),("一人","ひとり"),("撮影","さつえい"),("合図","あいず"),("録音","ろくおん"),("拾います","ひろいます")]:
            spoken=spoken.replace(original,reading)
        query=json.loads(post("/audio_query",{"text":spoken,"speaker":style["id"]}))
        query.update(speedScale=1.15,pitchScale=0.0,intonationScale=1.04,volumeScale=1.0,prePhonemeLength=0.10,postPhonemeLength=0.28,outputSamplingRate=24000,outputStereo=False)
        # Keep punctuation pauses intact. Only cap an exceptionally long pause.
        for phrase in query["accent_phrases"]:
            if phrase.get("pause_mora") and phrase["pause_mora"]["vowel_length"]>0.75:
                phrase["pause_mora"]["vowel_length"]=0.75
        queries.append(query)
        print(f"{cut:02d} {query['kana']}",flush=True)
    (AUDIO/"voicevox_queries.json").write_text(json.dumps(queries,ensure_ascii=False,indent=2),encoding="utf-8")
    (AUDIO/"narration.json").write_text(json.dumps({"speaker":speaker["name"],"style":style,"speedScale":1.15,"lines":LINES},ensure_ascii=False,indent=2),encoding="utf-8")

def build():
    for folder in (WORK,VIDEO):
        folder.mkdir(exist_ok=True)
    queries=json.loads((AUDIO/"voicevox_queries.json").read_text(encoding="utf-8"))
    meta=json.loads((AUDIO/"narration.json").read_text(encoding="utf-8"))
    qa=json.loads((TEL/"qa_report.json").read_text(encoding="utf-8"))
    entries=re.findall(r"^[|] *([0-9]{2}) *[|] *`([^`]+)`",(UNIT/"production_manifest.md").read_text(encoding="utf-8"),re.M)
    if len(entries)!=10 or len(queries)!=10 or len(qa)!=10:
        raise ValueError("Expected ten approved images, telops and narration segments")
    records=[]
    for cut,((number,source),query,frame) in enumerate(zip(entries,queries,qa),1):
        assert number==f"{cut:02d}" and Path(source)==Path(frame["source"])
        assert digest(source)==frame["source_sha256"]
        assert query["speedScale"]==1.15 and frame["cut"]==cut and frame["font_px"]==64
        telop=Path(frame["output"])
        assert Image.open(telop).size==(1080,1920)
        voice=AUDIO/f"voice_{cut:02d}.wav"
        if not voice.exists():
            voice.write_bytes(post("/synthesis",{"speaker":meta["style"]["id"],"enable_interrogative_upspeak":False},query))
        with wave.open(str(voice),"rb") as wav:
            duration=wav.getnframes()/wav.getframerate()
        seconds=math.ceil((duration+(1.0 if cut==10 else 0))*30)/30
        padded=WORK/f"voice_{cut:02d}.wav"
        run(FF,"-y","-i",voice,"-af",f"apad,atrim=duration={seconds}","-ar","48000","-ac","2",padded)
        segment=WORK/f"segment_{cut:02d}.mp4"
        run(FF,"-y","-loop","1","-i",telop,"-t",str(seconds),"-vf","fps=30,format=yuv420p","-c:v","libx264","-preset","veryfast","-crf","18","-threads","4","-an",segment)
        records.append({"cut":cut,"source":source,"source_sha256":digest(source),"telop":str(telop),"telop_sha256":digest(telop),"voice":str(voice),"voice_sha256":digest(voice),"narration":LINES[cut-1],"voice_seconds":duration,"cut_seconds":seconds,"start_seconds":sum(r["cut_seconds"] for r in records)})
        print(f"Cut {cut:02d}: voice {duration:.3f}s / image {seconds:.3f}s",flush=True)
    for kind,target,paths in [
        ("video",WORK/"silent_video.mp4",[WORK/f"segment_{i:02d}.mp4" for i in range(1,11)]),
        ("audio",AUDIO/"voice_all.wav",[WORK/f"voice_{i:02d}.wav" for i in range(1,11)]),
    ]:
        listing=WORK/f"{kind}_list.txt"
        listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in paths),encoding="utf-8")
        run(FF,"-y","-f","concat","-safe","0","-i",listing,"-c","copy",target)
    total=sum(r["cut_seconds"] for r in records)
    output=VIDEO/"CT中の声は届く_もち子さん1p15_1080x1920.mp4"
    run(FF,"-y","-i",WORK/"silent_video.mp4","-i",AUDIO/"voice_all.wav","-stream_loop","-1","-i",existing.BGM,
        "-filter_complex",f"[1:a]volume=3dB[voice];[2:a]volume=-38dB,afade=t=in:d=0.4,afade=t=out:st={total-1}:d=1[bgm];[voice][bgm]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95:level=0[a]",
        "-map","0:v","-map","[a]","-t",str(total),"-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",output)
    for r in records:
        assert digest(r["source"])==r["source_sha256"] and digest(r["telop"])==r["telop_sha256"]
    metadata={"speaker":meta["speaker"],"style":meta["style"],"speedScale":1.15,"additional_speed_change":False,"duration_seconds":total,"voice_gain_db":3,"bgm_db":-38,"final_bgm_tail_seconds":1.0,"cuts":records,"video":str(output)}
    (VIDEO/"video_manifest.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"OUTPUT {output}\nDURATION {total:.3f}s",flush=True)

def verify():
    metadata=json.loads((VIDEO/"video_manifest.json").read_text(encoding="utf-8"))
    path=Path(metadata["video"])
    probe=ROOT/"tools/ffmpeg/bin/ffprobe.exe"
    if probe.exists():
        info=json.loads(run(probe,"-v","error","-show_streams","-show_format","-of","json",path))
        (VIDEO/"ffprobe.json").write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding="utf-8")
        stream=next(s for s in info["streams"] if s["codec_type"]=="video")
        assert (stream["width"],stream["height"])==(1080,1920)
        assert any(s["codec_type"]=="audio" for s in info["streams"])
        assert abs(float(info["format"]["duration"])-metadata["duration_seconds"])<0.1
    import subprocess
    decoded=subprocess.run([str(FF),"-hide_banner","-i",str(path),"-f","null","-"],capture_output=True)
    decode_log=decoded.stderr.decode("utf-8","replace")
    assert decoded.returncode==0 and "1080x1920" in decode_log and "Audio: aac" in decode_log
    (VIDEO/"full_decode_log.txt").write_text(decode_log,encoding="utf-8")
    sheet=Image.new("RGB",(1350,1000),"white")
    for i,r in enumerate(metadata["cuts"]):
        assert digest(r["source"])==r["source_sha256"] and digest(r["telop"])==r["telop_sha256"]
        sample=WORK/f"verify_{i+1:02d}.png"
        run(FF,"-y","-ss",str(r["start_seconds"]+r["cut_seconds"]/2),"-i",path,"-frames:v","1",sample)
        with Image.open(sample) as image:
            assert image.size==(1080,1920)
            sheet.paste(image.resize((270,480),Image.Resampling.LANCZOS),((i%5)*270,(i//5)*500+20))
    sheet.save(VIDEO/"video_contact_sheet.jpg",quality=95)
    # Collect measured silence runs and levels without changing the audio.
    import subprocess
    result=subprocess.run([str(FF),"-hide_banner","-i",str(AUDIO/"voice_all.wav"),"-af","silencedetect=noise=-40dB:d=0.30,volumedetect","-f","null","-"],capture_output=True)
    (VIDEO/"audio_measurements.txt").write_text(result.stderr.decode("utf-8","replace"),encoding="utf-8")
    metadata["verification"]={"full_decode":True,"ten_frames_extracted":True,"source_and_telop_hashes_unchanged":True,"auditory_review":"pending"}
    (VIDEO/"video_manifest.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding="utf-8")
    print("PASS full decode, 1080x1920, audio present, 10 cuts, source hashes")

if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"query":prepare,"build":build,"verify":verify}[sys.argv[-1]]()

