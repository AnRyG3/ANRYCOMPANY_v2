"""Synthesize approved MRI narration and assemble the eight locked cuts."""

import hashlib
import json
import math
import re
import subprocess
import sys
import urllib.parse
import urllib.request
import wave
from pathlib import Path

ROOT = Path(r"F:\ANRYCAMPANY")
UNIT = ROOT / "reel_assets/mri_series/mri_sound_types_20261122_samples"
WORK = UNIT / "_video_work"
AUDIO = UNIT / "audio"
VIDEO = UNIT / "video"
FF = ROOT / "tools/ffmpeg/bin/ffmpeg.exe"
BGM = ROOT / "01_ショート動画_リール_YouTubeShorts/インスタリール用/BGM フリー素材/Kind_Heart.mp3"
LINES = [
    "MRIの撮影中は、いろいろな音がします。",
    "急に大きな音が鳴ったら、驚いてもおかしくありません。",
    "MRIは、装置の中で電流を切り替えながら画像を撮っています。",
    "ガンガンと響くのは、装置の中のコイルが振動するためです。",
    "耳を守るため、耳栓やヘッドホンを使う施設があります。",
    "検査前に、どんな音がするか知っておけます。",
    "MRIの音は、撮影の種類によって変わります。",
    "検査の前に見返せるよう、保存しておいてください。",
]
SOURCES = ["01_opening_v3.png", "02_exam_table_v3.png", "03_mri_bore_v2.png", "04_coil_sound.png", "05_hearing_protection.png", "06_before_exam.png", "01_opening_v3.png", "08_save_background.png"]


def run(*args):
    result = subprocess.run([str(arg) for arg in args], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf-8", "replace")[-2500:])
    return result.stdout


def post(path, params, payload=None):
    request = urllib.request.Request("http://127.0.0.1:50021" + path + "?" + urllib.parse.urlencode(params), data=json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else b"", headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def prepare():
    AUDIO.mkdir(exist_ok=True)
    entries = re.findall(r"^\|\s*(\d{2})\s*\|\s*`([^`]+)`\s*\|", (UNIT / "production_manifest.md").read_text(encoding="utf-8-sig"), re.M)
    assert [(number, Path(path)) for number, path in entries] == [(f"{i:02d}", UNIT / name) for i, name in enumerate(SOURCES, 1)]
    queries = []
    for index, line in enumerate(LINES, 1):
        query = json.loads(post("/audio_query", {"text": line.replace("MRI", "エムアールアイ"), "speaker": 20}))
        query.update(speedScale=1.15, pitchScale=0.0, intonationScale=1.03, volumeScale=1.0, prePhonemeLength=0.06, postPhonemeLength=0.18)
        # Retain punctuation pauses and moderate excessive sentence-internal gaps.
        for phrase in query["accent_phrases"]:
            if phrase.get("pause_mora"):
                phrase["pause_mora"]["vowel_length"] = min(0.38, max(0.22, phrase["pause_mora"]["vowel_length"]))
        queries.append(query)
        print(f"{index:02d} {query.get('kana')}", flush=True)
    (AUDIO / "voicevox_queries.json").write_text(json.dumps(queries, ensure_ascii=False, indent=2), encoding="utf-8")


def build():
    for path in [WORK, VIDEO]:
        path.mkdir(exist_ok=True)
    queries = json.loads((AUDIO / "voicevox_queries.json").read_text(encoding="utf-8"))
    records = []
    segments, voices = [], []
    source_hashes = [hashlib.sha256((UNIT / name).read_bytes()).hexdigest() for name in SOURCES]
    qa = json.loads((UNIT / "telop_frames_review/qa_report.json").read_text(encoding="utf-8"))
    for i, query in enumerate(queries, 1):
        assert query["speedScale"] == 1.15
        if i != 7:
            assert qa[i - 1]["source_sha256"] == source_hashes[i - 1]
        else:
            assert json.loads((UNIT / "telop_frames_review/cut07_qa.json").read_text(encoding="utf-8"))["source_sha256"] == source_hashes[i - 1]
        suffix = "_v2" if i in (5, 7) else ""
        frame = UNIT / "telop_frames_review" / f"telop_{i:02d}{suffix}.png"
        assert frame.is_file()
        voice = AUDIO / f"voice_{i:02d}.wav"
        voice.write_bytes(post("/synthesis", {"speaker": 20}, query))
        with wave.open(str(voice), "rb") as wav:
            voice_seconds = wav.getnframes() / wav.getframerate()
        seconds = math.ceil((voice_seconds + (1.0 if i == 8 else 0.08)) * 30) / 30
        padded = WORK / f"voice_{i:02d}_padded.wav"
        run(FF, "-y", "-i", voice, "-af", f"apad,atrim=duration={seconds}", "-ar", "48000", "-ac", "2", padded)
        segment = WORK / f"segment_{i:02d}.mp4"
        if i == 7:
            import build_mri_sound_cut07_review as motion
            from PIL import Image, ImageOps
            sequence = WORK / "cut07_frames"
            sequence.mkdir(exist_ok=True)
            with Image.open(UNIT / SOURCES[i - 1]) as original:
                base = ImageOps.fit(original.convert("RGB"), (1080, 1920), method=Image.Resampling.LANCZOS).convert("RGBA")
            for number in range(40):
                offsets = [round(3 * math.sin(number * 2.4 + phase)) if number < 10 else 0 for phase in (0, 1.7, 3.2)]
                motion.render(base, offsets).convert("RGB").save(sequence / f"frame_{number:03d}.png")
            input_args = ["-stream_loop", "-1", "-framerate", "20", "-i", sequence / "frame_%03d.png"]
        else:
            input_args = ["-loop", "1", "-i", frame]
        run(FF, "-y", *input_args, "-t", f"{seconds:.6f}", "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-threads", "4", "-an", segment)
        segments.append(segment)
        voices.append(padded)
        records.append({"cut": i, "source": str(UNIT / SOURCES[i - 1]), "source_sha256": source_hashes[i - 1], "telop": str(frame), "narration": LINES[i - 1], "voice_seconds": voice_seconds, "cut_seconds": seconds, "start_seconds": sum(row["cut_seconds"] for row in records)})
        print(f"Cut {i}: voice {voice_seconds:.3f}s, scene {seconds:.3f}s", flush=True)
    for names, filename in [(segments, "video"), (voices, "audio")]:
        listing = WORK / f"{filename}_list.txt"
        listing.write_text("".join(f"file '{path.as_posix()}'\n" for path in names), encoding="utf-8")
        target = WORK / "silent_video.mp4" if filename == "video" else AUDIO / "voice_all.wav"
        run(FF, "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", target)
    total = sum(row["cut_seconds"] for row in records)
    output = VIDEO / "MRIの撮影中_どんな音がする_もち子さん1p15.mp4"
    run(FF, "-y", "-i", WORK / "silent_video.mp4", "-i", AUDIO / "voice_all.wav", "-stream_loop", "-1", "-i", BGM,
        "-filter_complex", f"[1:a]volume=1.0[voice];[2:a]volume=-34dB,afade=t=out:st={total - 1}:d=1[bgm];[voice][bgm]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[a]",
        "-map", "0:v", "-map", "[a]", "-t", str(total), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", output)
    assert source_hashes == [hashlib.sha256((UNIT / name).read_bytes()).hexdigest() for name in SOURCES]
    (VIDEO / "video_manifest.json").write_text(json.dumps({"speaker": "もち子さん", "speaker_id": 20, "speedScale": 1.15, "additional_speed_change": False, "duration_seconds": total, "cuts": records, "video": str(output)}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(str(output), flush=True)


if __name__ == "__main__":
    prepare() if sys.argv[-1] == "query" else build()
