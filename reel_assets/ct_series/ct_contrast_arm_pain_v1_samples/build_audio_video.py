from __future__ import annotations

import json
import math
import re
import subprocess
import urllib.parse
import urllib.request
import wave
from pathlib import Path


ROOT = Path(r"F:\ANRYCAMPANY")
UNIT = ROOT / "reel_assets/ct_series/ct_contrast_arm_pain_v1_samples"
ENGINE = "http://127.0.0.1:50021"
FFMPEG = ROOT / "tools/ffmpeg/bin/ffmpeg.exe"
BGM = ROOT / "01_ショート動画_リール_YouTubeShorts/インスタリール用/BGM フリー素材/Kind_Heart.mp3"
SPEAKER = 20  # もち子さん・ノーマル
SPEED = 1.15
FPS = 30
FINAL_TAIL = 1.0

# Approved eleven-cut narration. Kana is used only in VOICEVOX input for clear reading.
NARRATION = [
    "造影CTで造影剤が入っている途中、注射した腕が痛くなってきたら、すぐに伝えてください。",
    "検査の途中で腕が痛くなると、驚きますし、声も出しにくいですよね。",
    "造影剤を使う検査では、注射した針から、造影剤が体に入っていきます。",
    "注入が始まるときは、スタッフも腕の様子を確認しています。",
    "それでも、腕の痛みはご本人にしか分かりません。",
    "注射のときの針の痛みとは別に、入っている途中で痛みが強くなってきたら、すぐ伝えるよう案内している病院があります。",
    "早めに伝えてもらえると、その場で確認できるので大丈夫です。",
    "痛みの原因は、ご自身で考えなくて大丈夫です。",
    "痛みが強くなってきたら、近くのスタッフにそのまま伝えてください。",
    "造影剤が入っている途中で腕が痛くなったときは、こう伝えてみてください。「注射した腕が、痛くなってきました」",
    "検査前に見返せるよう、保存しておいてください。",
]
VOICE_TEXT = [text.replace("造影CT", "ぞうえいシーティー").replace("造影剤", "ぞうえいざい") for text in NARRATION]


def run(*args: object) -> None:
    subprocess.run([str(arg) for arg in args], check=True)


def post(path: str, params: dict, payload: dict | None = None) -> bytes:
    url = ENGINE + path + "?" + urllib.parse.urlencode(params)
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, body, method="POST")
    if body:
        request.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def duration(path: Path) -> float:
    with wave.open(str(path), "rb") as stream:
        return stream.getnframes() / stream.getframerate()


def validate_sources() -> tuple[list[Path], list[Path]]:
    content = (UNIT / "production_manifest.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\|\s*(\d{2})\s*\|\s*`([^`]+\.png)`\s*\|", content, re.M)
    expected = [f"{i:02d}" for i in range(1, 12)]
    if [num for num, _ in rows] != expected:
        raise ValueError("Manifest cut order/count differs from the approved eleven cuts")
    images = [Path(path) for _, path in rows]
    frames = [UNIT / "telop_frames" / f"{num}_telop.png" for num in expected]
    audit = json.loads((UNIT / "telop_frames/telop_audit.json").read_text(encoding="utf-8"))
    if len(audit) != 11:
        raise ValueError("Telop audit count differs from manifest")
    for num, image, frame, record in zip(expected, images, frames, audit):
        if image.name != f"{num}.png" or not image.is_file() or not frame.is_file():
            raise ValueError(f"Missing or misordered source at cut {num}")
        if Path(record["source"]) != image or Path(record["output"]) != frame:
            raise ValueError(f"Telop frame source differs from manifest at cut {num}")
        if record["size"] != [1080, 1920] or record["font_px"] != 64:
            raise ValueError(f"Unexpected telop specifications at cut {num}")
    return images, frames


def main() -> None:
    images, frames = validate_sources()
    if not FFMPEG.is_file() or not BGM.is_file():
        raise FileNotFoundError("ffmpeg or BGM is missing")
    with urllib.request.urlopen(ENGINE + "/version", timeout=10):
        pass
    audio_dir = UNIT / "audio"
    work_dir = UNIT / "_video_work"
    video_dir = UNIT / "video"
    for directory in (audio_dir, work_dir, video_dir):
        directory.mkdir(exist_ok=True)
    output = video_dir / "ct_contrast_arm_pain_20261115_synced.mp4"
    if output.exists():
        raise FileExistsError(output)

    wavs: list[Path] = []
    durations: list[float] = []
    queries: list[dict] = []
    for index, text in enumerate(VOICE_TEXT, 1):
        query = json.loads(post("/audio_query", {"text": text, "speaker": SPEAKER}))
        query.update({
            "speedScale": SPEED,
            "pitchScale": 0.0,
            "intonationScale": 1.05,
            "volumeScale": 1.0,
            "pauseLengthScale": 1.0,
            "prePhonemeLength": 0.06,
            "postPhonemeLength": 0.08,
        })
        wav = audio_dir / f"voice_{index:02d}.wav"
        wav.write_bytes(post("/synthesis", {"speaker": SPEAKER}, query))
        wavs.append(wav)
        durations.append(duration(wav))
        queries.append(query)
        print(f"voice {index:02d}: {durations[-1]:.2f}s", flush=True)
    (audio_dir / "voice_queries.json").write_text(json.dumps(queries, ensure_ascii=False, indent=2), encoding="utf-8")

    voice_list = work_dir / "voice_segments.txt"
    voice_list.write_text("".join(f"file '{path.as_posix()}'\n" for path in wavs), encoding="utf-8")
    voice_all = audio_dir / "voice_all.wav"
    run(FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", voice_list, "-c", "copy", voice_all)

    segment_paths: list[Path] = []
    scene_durations: list[float] = []
    for index, (frame, voice_duration) in enumerate(zip(frames, durations), 1):
        seconds = math.ceil(voice_duration * FPS) / FPS
        if index == 11:
            seconds += FINAL_TAIL
        segment = work_dir / f"scene_{index:02d}.mp4"
        run(FFMPEG, "-y", "-loglevel", "error", "-loop", "1", "-framerate", str(FPS),
            "-t", f"{seconds:.6f}", "-i", frame, "-vf", "scale=1080:1920,format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-an", segment)
        segment_paths.append(segment)
        scene_durations.append(seconds)
    video_list = work_dir / "video_segments.txt"
    video_list.write_text("".join(f"file '{path.as_posix()}'\n" for path in segment_paths), encoding="utf-8")
    silent = work_dir / "silent.mp4"
    run(FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", video_list, "-c", "copy", silent)

    # Keep each voice segment on its matching image. Added gaps are under one video frame.
    aligned_wavs: list[Path] = []
    for index, (wav, scene_duration) in enumerate(zip(wavs, scene_durations), 1):
        target = scene_duration - (FINAL_TAIL if index == 11 else 0.0)
        aligned = work_dir / f"voice_aligned_{index:02d}.wav"
        run(FFMPEG, "-y", "-loglevel", "error", "-i", wav, "-af", "apad",
            "-t", f"{target:.6f}", "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", aligned)
        aligned_wavs.append(aligned)
    aligned_list = work_dir / "voice_aligned_segments.txt"
    aligned_list.write_text("".join(f"file '{path.as_posix()}'\n" for path in aligned_wavs), encoding="utf-8")
    aligned_voice = audio_dir / "voice_aligned.wav"
    run(FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", aligned_list,
        "-c", "copy", aligned_voice)

    # VOICEVOX speedScale is the only speed adjustment. BGM is kept far below speech.
    run(FFMPEG, "-y", "-loglevel", "error", "-i", silent, "-i", aligned_voice, "-stream_loop", "-1", "-i", BGM,
        "-filter_complex", f"[1:a]apad=pad_dur={FINAL_TAIL:.2f},volume=1.0[v];"
                           "[2:a]volume=-31dB[b];[v][b]amix=inputs=2:duration=first:normalize=0,"
                           "alimiter=limit=0.95[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart", output)
    manifest = {
        "speaker": "もち子さん・ノーマル", "speaker_id": SPEAKER, "speedScale": SPEED,
        "additional_video_speed_change": False, "approved_images": [str(path) for path in images],
        "telop_frames": [str(path) for path in frames], "narration": NARRATION,
        "voice_text": VOICE_TEXT, "voice_durations_seconds": durations,
        "scene_durations_seconds": scene_durations, "audio": str(aligned_voice),
        "video": str(output), "bgm": str(BGM), "bgm_volume": "-31dB",
    }
    (UNIT / "video_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"video: {output}", flush=True)


if __name__ == "__main__":
    main()
