from __future__ import annotations

import json
import re
import subprocess
import urllib.parse
import urllib.request
import wave
from pathlib import Path

from build_mammo_compression_pain_telops import UNIT, locked_sources


ROOT = Path(r"F:\ANRYCAMPANY")
FFMPEG = ROOT / "tools/ffmpeg/bin/ffmpeg.exe"
BGM = ROOT / "01_ショート動画_リール_YouTubeShorts/インスタリール用/BGM フリー素材/Kind_Heart.mp3"
VOICEVOX = "http://127.0.0.1:50021"
SPEAKER = 20  # もち子さん（ノーマル）
SPEED = 1.15
NARRATION = [
    "マンモの圧迫は、見やすくするためです。",
    "あの圧迫は、痛そうで不安になりますよね。",
    "胸を挟んで薄く広げると、乳腺の重なりが減って、中が見やすくなります。",
    "動きによるぶれが減って、画像がはっきりしやすくなります。",
    "乳房を薄くすることで、撮影に必要な放射線の量を少なくできます。",
    "痛みの感じ方には、個人差があります。",
    "撮影中も、診療放射線技師は様子を見ながら進めています。",
    "痛みや不安があるときは、担当の診療放射線技師に相談してください。",
    "不安を抱えたまま我慢せず、つらいときは、その場で伝えてください。",
    "圧迫は、見やすい画像を撮るための大切な工程です。",
    "マンモの前に見返せるよう、保存しておいてください。",
]
VOICE_TEXT = NARRATION.copy()
VOICE_TEXT[2] = "胸を挟んで薄く広げると、乳腺のかさなりが減って、中が見やすくなります。"
VOICE_TEXT[4] = "にゅうぼうを薄くすることで、撮影に必要な放射線の量を少なくできます。"


def run(*args: str | Path) -> None:
    result = subprocess.run([str(a) for a in args], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf-8", "replace")[-3000:])


def post(path: str, params: dict, payload: dict | None = None) -> bytes:
    url = VOICEVOX + path + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, data=None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8"), method="POST")
    if payload is not None:
        request.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def duration(path: Path) -> float:
    with wave.open(str(path), "rb") as wav:
        return wav.getnframes() / wav.getframerate()


def concat_file(paths: list[Path], output: Path) -> None:
    output.write_text("".join(f"file '{p.as_posix()}'\n" for p in paths), encoding="utf-8")


def main() -> None:
    sources = locked_sources()
    frames = [UNIT / "telop_frames" / f"frame_{i:02}.png" for i in range(1, 12)]
    if len(sources) != len(frames) or not all(p.is_file() for p in frames):
        raise RuntimeError("画像とテロップの枚数または順序が一致しません")
    if not FFMPEG.is_file() or not BGM.is_file():
        raise FileNotFoundError("ffmpegまたはBGMがありません")
    audio_dir = UNIT / "audio"
    work = UNIT / "_video_work"
    video_dir = UNIT / "video"
    for directory in (audio_dir, work, video_dir):
        directory.mkdir(exist_ok=True)

    # Character, cut order, approved image and telop mapping are saved before synthesis.
    mapping = [{"cut": i, "approved_image": str(source), "telop_frame": str(frame), "narration": line}
               for i, (source, frame, line) in enumerate(zip(sources, frames, NARRATION, strict=True), 1)]
    (UNIT / "source_audio_mapping.json").write_text(json.dumps(mapping, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    wavs, padded, segments, durations, cut_durations, queries = [], [], [], [], [], []
    for i, text in enumerate(VOICE_TEXT, 1):
        query = json.loads(post("/audio_query", {"text": text, "speaker": SPEAKER}))
        query.update(speedScale=SPEED, pitchScale=0.0, intonationScale=1.03,
                     volumeScale=1.0, prePhonemeLength=0.0, postPhonemeLength=0.10)
        queries.append(query)
        wav = audio_dir / f"voice_{i:02}.wav"
        wav.write_bytes(post("/synthesis", {"speaker": SPEAKER}, query))
        seconds = duration(wav)
        # Keep the voice engine's punctuation pauses. Only a short cut boundary is added.
        cut_seconds = seconds + (1.0 if i == 11 else 0.08)
        padded_wav = work / f"voice_{i:02}_padded.wav"
        run(FFMPEG, "-y", "-i", wav, "-af", f"apad=pad_dur={cut_seconds:.3f},atrim=duration={cut_seconds:.3f}", "-ar", "44100", "-ac", "2", padded_wav)
        segment = work / f"segment_{i:02}.mp4"
        run(FFMPEG, "-y", "-loop", "1", "-t", f"{cut_seconds:.3f}", "-i", frames[i - 1],
            "-vf", "scale=1080:1920,format=yuv420p", "-r", "30", "-c:v", "libx264", "-preset", "veryfast",
            "-tune", "stillimage", "-pix_fmt", "yuv420p", segment)
        wavs.append(wav)
        padded.append(padded_wav)
        segments.append(segment)
        durations.append(seconds)
        cut_durations.append(cut_seconds)
        print(f"{i:02} voice={seconds:.2f}s cut={cut_seconds:.2f}s kana={query.get('kana', '')}", flush=True)

    (audio_dir / "voicevox_queries.json").write_text(json.dumps(queries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    audio_list = work / "audio_list.txt"
    video_list = work / "video_list.txt"
    concat_file(padded, audio_list)
    concat_file(segments, video_list)
    all_voice = audio_dir / "voice_all.wav"
    silent_video = work / "silent_video.mp4"
    run(FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", audio_list, "-c", "copy", all_voice)
    run(FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", video_list, "-c", "copy", silent_video)
    video = video_dir / "マンモの圧迫_痛いのに必要なのはなぜ.mp4"
    run(FFMPEG, "-y", "-i", silent_video, "-i", all_voice, "-stream_loop", "-1", "-i", BGM,
        "-filter_complex", "[1:a]volume=1.3[voice];[2:a]volume=-33dB[bgm];"
                           "[voice][bgm]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[a]",
        "-map", "0:v", "-map", "[a]", "-shortest", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", video)
    manifest = {"speaker": "VOICEVOX もち子さん normal id 20", "speedScale": SPEED,
                "video_speed_edit": False, "narration": NARRATION, "voice_text": VOICE_TEXT,
                "voice_durations_seconds": durations, "cut_durations_seconds": cut_durations,
                "video": str(video)}
    (video_dir / "video_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(video, flush=True)


if __name__ == "__main__":
    main()
