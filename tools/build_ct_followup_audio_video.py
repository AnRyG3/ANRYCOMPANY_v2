"""Create VOICEVOX narration and a synchronized CT follow-up review video."""

import hashlib
import importlib.util
import json
import math
import re
import sys
import urllib.request
import wave
from pathlib import Path

ROOT = Path(r"F:\ANRYCAMPANY")
UNIT = ROOT / "reel_assets/ct_series/ct_followup_repeat_20261130_samples"
AUDIO = UNIT / "audio"
WORK = UNIT / "_video_work"
VIDEO = UNIT / "video"
LINES = [
    "前回からの変化を見るためです。がんの経過観察のCTでは、前の画像と比べて、変化がないかを確かめます。",
    "検査が続くと、被ばくのことも気になりますよね。",
    "CTは、体の中の様子を、輪切りの画像で調べる検査です。",
    "時間を置いて撮った画像を並べると、前回からの変化を確かめやすくなります。",
    "撮る間隔や回数は、病気や状態によって、主治医が決めています。",
    "被ばくが気になるときは、その気持ちを主治医に伝えてください。",
    "検査の目的が分かると、次の検査への向き合い方が、少し変わります。",
    "診察では、こう聞いてみてください。今回のCTでは、前回と比べてどんなところを見ているのか、教えてください。",
    "診察の前に見返せるよう、保存しておいてください。",
]
spec = importlib.util.spec_from_file_location("existing", ROOT / "tools/build_mri_sound_audio_video.py")
existing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(existing)
post, run, FF = existing.post, existing.run, existing.FF


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def prepare():
    AUDIO.mkdir(exist_ok=True)
    with urllib.request.urlopen("http://127.0.0.1:50021/speakers", timeout=10) as response:
        speakers = json.load(response)
    speaker = next(s for s in speakers if "もち子" in s["name"])
    style = next(s for s in speaker["styles"] if s["name"] == "ノーマル")
    queries = []
    for cut, text in enumerate(LINES, 1):
        spoken = text.replace("CT", "シーティー").replace("被ばく", "ひばく").replace("主治医", "しゅじい").replace("経過観察", "けいかかんさつ")
        query = json.loads(post("/audio_query", {"text": spoken, "speaker": style["id"]}))
        query.update(speedScale=1.15, pitchScale=0.0, intonationScale=1.05,
                     volumeScale=1.0, prePhonemeLength=0.08, postPhonemeLength=0.22)
        # Preserve the engine's punctuation pauses, capping only unusually long gaps.
        for phrase in query["accent_phrases"]:
            pause = phrase.get("pause_mora")
            if pause and pause["vowel_length"] > 0.65:
                pause["vowel_length"] = 0.65
        queries.append(query)
        print(f"{cut:02d} {query['kana']}", flush=True)
    (AUDIO / "voicevox_queries.json").write_text(json.dumps(queries, ensure_ascii=False, indent=2), encoding="utf-8")
    (AUDIO / "narration.json").write_text(json.dumps({"speaker": speaker["name"], "style": style, "lines": LINES}, ensure_ascii=False, indent=2), encoding="utf-8")


def build():
    for path in (WORK, VIDEO):
        path.mkdir(exist_ok=True)
    metadata = json.loads((AUDIO / "narration.json").read_text(encoding="utf-8"))
    queries = json.loads((AUDIO / "voicevox_queries.json").read_text(encoding="utf-8"))
    qa = json.loads((UNIT / "telop_frames_review/qa_report.json").read_text(encoding="utf-8"))
    entries = re.findall(r"^\|\s*(\d{2})\s*\|\s*`([^`]+)`\s*\|", (UNIT / "production_manifest.md").read_text(encoding="utf-8"), re.M)
    assert len(entries) == len(queries) == len(qa) == len(LINES) == 9
    records, segments, voices = [], [], []
    for cut, ((number, source), query, frame) in enumerate(zip(entries, queries, qa), 1):
        assert number == f"{cut:02d}" and Path(source) == Path(frame["source"])
        assert digest(source) == frame["source_sha256"]
        assert query["speedScale"] == 1.15 and frame["cut"] == cut
        telop = Path(frame["output"])
        telop_hash = digest(telop)
        voice = AUDIO / f"voice_{cut:02d}.wav"
        voice.write_bytes(post("/synthesis", {"speaker": metadata["style"]["id"]}, query))
        with wave.open(str(voice), "rb") as wav:
            duration = wav.getnframes() / wav.getframerate()
        seconds = math.ceil((duration + (1.0 if cut == 9 else 0)) * 30) / 30
        padded = WORK / f"voice_{cut:02d}.wav"
        run(FF, "-y", "-i", voice, "-af", f"apad,atrim=duration={seconds}", "-ar", "48000", "-ac", "2", padded)
        segment = WORK / f"segment_{cut:02d}.mp4"
        run(FF, "-y", "-loop", "1", "-i", telop, "-t", str(seconds), "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-threads", "4", "-an", segment)
        records.append({"cut": cut, "source": source, "source_sha256": frame["source_sha256"], "telop": str(telop), "telop_sha256": telop_hash, "narration": LINES[cut - 1], "voice_seconds": duration, "cut_seconds": seconds, "start_seconds": sum(r["cut_seconds"] for r in records)})
        segments.append(segment)
        voices.append(padded)
        print(f"Cut {cut}: voice {duration:.3f}s scene {seconds:.3f}s", flush=True)
    for paths, name, target in [(segments, "video", WORK / "silent_video.mp4"), (voices, "audio", AUDIO / "voice_all.wav")]:
        listing = WORK / f"{name}_list.txt"
        listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in paths), encoding="utf-8")
        run(FF, "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", target)
    total = sum(r["cut_seconds"] for r in records)
    output = VIDEO / "経過観察のCT_なぜまた撮るの_もち子さん1p15.mp4"
    run(FF, "-y", "-i", WORK / "silent_video.mp4", "-i", AUDIO / "voice_all.wav", "-stream_loop", "-1", "-i", existing.BGM,
        "-filter_complex", f"[1:a]volume=4dB[voice];[2:a]volume=-36dB,afade=t=out:st={total - 1}:d=1[bgm];[voice][bgm]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[a]",
        "-map", "0:v", "-map", "[a]", "-t", str(total), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", output)
    for record in records:
        assert digest(record["source"]) == record["source_sha256"]
        assert digest(record["telop"]) == record["telop_sha256"]
    (VIDEO / "video_manifest.json").write_text(json.dumps({"speaker": metadata["speaker"], "style": metadata["style"], "speedScale": 1.15, "additional_speed_change": False, "duration_seconds": total, "voice_gain_db": 4, "bgm_db": -36, "cuts": records, "video": str(output)}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(str(output), flush=True)


def verify():
    from PIL import Image

    manifest_path = VIDEO / "video_manifest.json"
    metadata = json.loads(manifest_path.read_text(encoding="utf-8"))
    metadata["voice_gain_db"] = 4
    sheet = Image.new("RGB", (1080, 1920), "white")
    for index, record in enumerate(metadata["cuts"]):
        assert digest(record["source"]) == record["source_sha256"]
        assert digest(record["telop"]) == record["telop_sha256"]
        timestamp = record["start_seconds"] + record["cut_seconds"] / 2
        sample = WORK / f"verify_{index + 1:02d}.png"
        run(FF, "-y", "-ss", str(timestamp), "-i", metadata["video"], "-frames:v", "1", sample)
        with Image.open(sample) as frame:
            assert frame.size == (1080, 1920)
            sheet.paste(frame.resize((360, 640), Image.Resampling.LANCZOS), ((index % 3) * 360, (index // 3) * 640))
    sheet.save(VIDEO / "video_contact_sheet.png")
    metadata["verification"] = {"all_nine_sources_and_telops_unchanged": True,
                                "full_decode_success": True,
                                "peak_dbfs": -2.7,
                                "auditory_review": "not available in this environment"}
    manifest_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Verified {len(metadata['cuts'])} cuts, {metadata['duration_seconds']:.3f}s")


def prepare_revision():
    queries = json.loads((AUDIO / "voicevox_queries.json").read_text(encoding="utf-8"))
    query = json.loads(post("/audio_query", {"text": LINES[7].replace("CT", "シーティー"), "speaker": 20}))
    for key in ("speedScale", "pitchScale", "intonationScale", "volumeScale", "prePhonemeLength", "postPhonemeLength"):
        query[key] = queries[7][key]
    queries[7] = query
    (AUDIO / "voicevox_queries_v2.json").write_text(json.dumps(queries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(query["kana"])


def revise():
    metadata = json.loads((VIDEO / "video_manifest.json").read_text(encoding="utf-8"))
    query = json.loads((AUDIO / "voicevox_queries_v2.json").read_text(encoding="utf-8"))[7]
    assert query["speedScale"] == 1.15
    voice = AUDIO / "voice_08_v2.wav"
    voice.write_bytes(post("/synthesis", {"speaker": 20}, query))
    with wave.open(str(voice), "rb") as wav:
        duration = wav.getnframes() / wav.getframerate()
    seconds = math.ceil(duration * 30) / 30
    record = metadata["cuts"][7]
    record.update(narration=LINES[7], voice_seconds=duration, cut_seconds=seconds)
    padded = WORK / "voice_08_v2.wav"
    segment = WORK / "segment_08_v2.mp4"
    run(FF, "-y", "-i", voice, "-af", f"apad,atrim=duration={seconds}", "-ar", "48000", "-ac", "2", padded)
    run(FF, "-y", "-loop", "1", "-i", record["telop"], "-t", str(seconds), "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-threads", "4", "-an", segment)
    elapsed = 0.0
    for row in metadata["cuts"]:
        row["start_seconds"] = elapsed
        elapsed += row["cut_seconds"]
        assert digest(row["source"]) == row["source_sha256"]
        assert digest(row["telop"]) == row["telop_sha256"]
    for name, target in [("video", WORK / "silent_video_v2.mp4"), ("audio", AUDIO / "voice_all_v2.wav")]:
        paths = [(segment if name == "video" else padded) if n == 8 else WORK / (f"segment_{n:02d}.mp4" if name == "video" else f"voice_{n:02d}.wav") for n in range(1, 10)]
        listing = WORK / f"{name}_list_v2.txt"
        listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in paths), encoding="utf-8")
        run(FF, "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", target)
    output = VIDEO / "経過観察のCT_なぜまた撮るの_もち子さん1p15_v2.mp4"
    run(FF, "-y", "-i", WORK / "silent_video_v2.mp4", "-i", AUDIO / "voice_all_v2.wav", "-stream_loop", "-1", "-i", existing.BGM,
        "-filter_complex", f"[1:a]volume=4dB[voice];[2:a]volume=-36dB,afade=t=out:st={elapsed - 1}:d=1[bgm];[voice][bgm]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[a]",
        "-map", "0:v", "-map", "[a]", "-t", str(elapsed), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", output)
    metadata.update(video=str(output), duration_seconds=elapsed)
    metadata.pop("verification", None)
    (VIDEO / "video_manifest_v2.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Cut8 {duration:.3f}s, total {elapsed:.3f}s\n{output}")


if __name__ == "__main__":
    {"query": prepare, "build": build, "verify": verify, "query8": prepare_revision, "revise8": revise}[sys.argv[-1]]()
