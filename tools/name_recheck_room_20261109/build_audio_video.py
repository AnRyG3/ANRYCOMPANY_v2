"""Synthesize the approved 11-cut reel with VOICEVOX, then render its review video."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import subprocess
import urllib.parse
import urllib.request
import wave
from pathlib import Path

from PIL import Image


ROOT = Path(r"F:\ANRYCAMPANY")
UNIT = ROOT / "reel_assets" / "name_recheck_room_20261109"
MANIFEST = UNIT / "production_manifest.md"
TELOP_QA = UNIT / "telop_frames_review" / "qa_report.json"
FRAMES = UNIT / "telop_frames_review"
AUDIO = UNIT / "audio"
WORK = UNIT / "_video_work"
VIDEO = UNIT / "video" / "撮影室でも名前を聞かれるのはなぜ_確認用.mp4"
FFMPEG = ROOT / "tools" / "ffmpeg" / "bin" / "ffmpeg.exe"
BGM = ROOT / "01_ショート動画_リール_YouTubeShorts" / "インスタリール用" / "BGM フリー素材" / "Kind_Heart.mp3"
VOICEVOX = "http://127.0.0.1:50021"
SPEAKER_ID = 20  # もち子さん・ノーマル
SPEED_SCALE = 1.15
INTONATION_SCALE = 1.05
FPS = 30
BETWEEN_CUT_SECONDS = 0.06
FINAL_BGM_TAIL_SECONDS = 1.0

# The spoken text is aligned one-to-one with the approved 11 image/telop cuts.
# Cut 03 uses kana only as a voice-engine reading hint. The display text uses
# the official job title.
NARRATION = [
    {"display": "受付で名乗ったのに、また名前？", "voice": "受付で名乗ったのに、また名前？"},
    {"display": "これは、患者さんの取り違えを防ぐための確認です。", "voice": "これは、患者さんの取り違えを防ぐための確認です。"},
    {"display": "撮影前には、診療放射線技師が名前を確認します。", "voice": "撮影前には、しんりょうほうしゃせんぎしが、名前を確認します。"},
    {"display": "病院には、同じ名前や似た名前の人もいます。", "voice": "病院には、同じ名前や似た名前の人もいます。"},
    {"display": "名前を呼ばれると、別の人の名前でも、つい「はい」と答えることがあります。", "voice": "名前を呼ばれると、別の人の名前でも、つい、はい、と答えることがあります。"},
    {"display": "そこで、自分でフルネームを名乗ってもらい、手元の情報と照らし合わせます。", "voice": "そこで、自分でフルネームを名乗ってもらい、手元の情報と照らし合わせます。"},
    {"display": "名前に加えて、生年月日なども確認する病院があります。", "voice": "名前に加えて、生年月日なども確認する病院があります。"},
    {"display": "聞き方は施設によって違うので、その場の案内に沿って答えてください。", "voice": "聞き方は施設によって違うので、その場の案内に沿って答えてください。"},
    {"display": "何度も聞くのには、理由があります。", "voice": "何度も聞くのには、理由があります。"},
    {"display": "撮影室で聞かれたら、自分の言葉でフルネームを伝えてください。", "voice": "撮影室で聞かれたら、自分の言葉でフルネームを伝えてください。"},
    {"display": "次に聞かれたときに見返せるよう、保存しておいてください。", "voice": "次に聞かれたときに見返せるよう、保存しておいてください。"},
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_source_lock() -> list[Path]:
    rows = re.findall(
        r"^\|\s*(\d{2})\s*\|\s*`([^`]+)`\s*\|",
        MANIFEST.read_text(encoding="utf-8"),
        re.M,
    )
    qa = json.loads(TELOP_QA.read_text(encoding="utf-8"))
    if len(rows) != 11 or len(qa) != 11 or len(NARRATION) != 11:
        raise RuntimeError("Manifest, telop, or narration count differs from 11")
    if len({path for _, path in rows}) != 11:
        raise RuntimeError("Duplicate approved source image")
    frames = []
    for cut, ((number, source_text), record) in enumerate(zip(rows, qa), 1):
        source = Path(source_text)
        frame = FRAMES / f"telop_{cut:02d}.png"
        if (
            int(number) != cut
            or source != Path(record["source"])
            or frame != Path(record["output"])
            or record["cut"] != cut
        ):
            raise RuntimeError(f"Manifest/telop order mismatch at cut {cut}")
        if not source.is_file() or sha256(source) != record["source_sha256"]:
            raise RuntimeError(f"Approved source changed at cut {cut}")
        if not frame.is_file() or record["font_px"] != 64:
            raise RuntimeError(f"Approved telop missing/changed at cut {cut}")
        with Image.open(frame) as image:
            if image.size != (1080, 1920):
                raise RuntimeError(f"Wrong frame size: {frame}")
        frames.append(frame)
    return frames


def request_bytes(path: str, params: dict | None = None, payload: dict | None = None) -> bytes:
    query = urllib.parse.urlencode(params or {})
    url = f"{VOICEVOX}{path}" + (f"?{query}" if query else "")
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, data=body, method="POST")
    if body is not None:
        request.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def check_speaker() -> None:
    with urllib.request.urlopen(f"{VOICEVOX}/speakers", timeout=10) as response:
        speakers = json.load(response)
    matches = [speaker for speaker in speakers if speaker.get("name") == "もち子さん"]
    if len(matches) != 1 or not any(
        style.get("id") == SPEAKER_ID and style.get("name") == "ノーマル"
        for style in matches[0].get("styles", [])
    ):
        raise RuntimeError("VOICEVOX speaker 20 is not もち子さん・ノーマル")


def wav_info(path: Path) -> dict:
    with wave.open(str(path), "rb") as audio:
        return {
            "channels": audio.getnchannels(),
            "sample_width": audio.getsampwidth(),
            "sample_rate": audio.getframerate(),
            "samples": audio.getnframes(),
            "seconds": audio.getnframes() / audio.getframerate(),
        }


def write_narration_plan(records: list[dict]) -> None:
    rows = [
        "# ナレーション（VOICEVOX・もち子さん）",
        "",
        "音声生成時の話速 speedScale=1.15。動画編集で追加の倍速処理なし。診療放射線技師は音声入力のみ、読みを確実にするためひらがなにする。",
        "",
        "| カット | 読み上げる内容 | 音声の長さ | 画面の長さ |",
        "|---:|---|---:|---:|",
    ]
    for record in records:
        rows.append(
            f"| {record['cut']:02d} | {record['display']} | "
            f"{record['voice_seconds']:.2f}秒 | {record['cut_seconds']:.2f}秒 |"
        )
    rows.extend([
        "",
        "各カットは音声の長さに合わせて表示。文末の余韻を残し、カット間の追加余白は約0.06秒。最後の音声の後は約1秒、BGMだけで画像を表示する。",
    ])
    (UNIT / "narration.md").write_text("\n".join(rows) + "\n", encoding="utf-8")


def synthesize_audio() -> None:
    check_source_lock()
    check_speaker()
    AUDIO.mkdir(parents=True, exist_ok=True)
    records = []
    for cut, item in enumerate(NARRATION, 1):
        query = json.loads(request_bytes("/audio_query", {"text": item["voice"], "speaker": SPEAKER_ID}))
        query.update({
            "speedScale": SPEED_SCALE,
            "pitchScale": 0.0,
            "intonationScale": INTONATION_SCALE,
            "volumeScale": 1.0,
            "prePhonemeLength": 0.07,
            "postPhonemeLength": 0.18,
            "pauseLengthScale": 1.0,
        })
        target = AUDIO / f"voice_{cut:02d}.wav"
        target.write_bytes(request_bytes("/synthesis", {"speaker": SPEAKER_ID}, query))
        info = wav_info(target)
        if info["seconds"] <= 0.4:
            raise RuntimeError(f"Voice clip too short: {target}")
        added_tail = FINAL_BGM_TAIL_SECONDS if cut == 11 else BETWEEN_CUT_SECONDS
        video_frames = math.ceil((info["seconds"] + added_tail) * FPS)
        record = {
            "cut": cut,
            "display": item["display"],
            "voice_input": item["voice"],
            "voice_file": str(target),
            "voice_seconds": round(info["seconds"], 4),
            "video_frames": video_frames,
            "cut_seconds": round(video_frames / FPS, 4),
            "speaker": "もち子さん・ノーマル",
            "speaker_id": SPEAKER_ID,
            "speedScale": SPEED_SCALE,
            "intonationScale": INTONATION_SCALE,
        }
        records.append(record)
        (AUDIO / f"query_{cut:02d}.json").write_text(
            json.dumps(query, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(f"voice_{cut:02d}: {info['seconds']:.2f}s, scene {record['cut_seconds']:.2f}s", flush=True)
    (AUDIO / "voice_plan.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    write_narration_plan(records)
    print(f"TOTAL_VOICE {sum(item['voice_seconds'] for item in records):.2f}s", flush=True)


def run(parts: list[str | Path], capture: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(part) for part in parts],
        check=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
    )


def concat_file(paths: list[Path], target: Path) -> None:
    target.write_text(
        "".join(f"file '{path.as_posix()}'\n" for path in paths), encoding="utf-8"
    )


def joined_voice(records: list[dict]) -> Path:
    target = AUDIO / "voice_all.wav"
    formats = [wav_info(Path(record["voice_file"])) for record in records]
    first = formats[0]
    if any(
        (info["channels"], info["sample_width"], info["sample_rate"])
        != (first["channels"], first["sample_width"], first["sample_rate"])
        for info in formats
    ):
        raise RuntimeError("VOICEVOX audio formats differ")
    with wave.open(str(target), "wb") as output:
        output.setnchannels(first["channels"])
        output.setsampwidth(first["sample_width"])
        output.setframerate(first["sample_rate"])
        for record, info in zip(records, formats):
            with wave.open(record["voice_file"], "rb") as source:
                output.writeframes(source.readframes(source.getnframes()))
            target_samples = round(record["cut_seconds"] * first["sample_rate"])
            pad = target_samples - info["samples"]
            if pad < 0:
                raise RuntimeError("Scene shorter than its narration")
            output.writeframes(b"\x00" * pad * first["channels"] * first["sample_width"])
    return target


def make_video() -> None:
    frames = check_source_lock()
    records = json.loads((AUDIO / "voice_plan.json").read_text(encoding="utf-8"))
    if len(records) != 11 or any(
        record["display"] != NARRATION[index]["display"]
        or record["voice_input"] != NARRATION[index]["voice"]
        or record["speedScale"] != SPEED_SCALE
        for index, record in enumerate(records)
    ):
        raise RuntimeError("Audio plan differs from the approved narration")
    if not FFMPEG.is_file() or not BGM.is_file():
        raise FileNotFoundError("ffmpeg or BGM missing")
    for record in records:
        if not Path(record["voice_file"]).is_file():
            raise FileNotFoundError(record["voice_file"])
    WORK.mkdir(parents=True, exist_ok=True)
    VIDEO.parent.mkdir(parents=True, exist_ok=True)
    voice = joined_voice(records)
    total_seconds = sum(record["video_frames"] for record in records) / FPS
    if abs(wav_info(voice)["seconds"] - total_seconds) > 0.002:
        raise RuntimeError("Joined voice duration differs from scene duration")

    segments = []
    for cut, (frame, record) in enumerate(zip(frames, records), 1):
        target = WORK / f"scene_{cut:02d}.mp4"
        run([
            FFMPEG, "-y", "-loglevel", "error", "-framerate", str(FPS),
            "-loop", "1", "-i", frame, "-frames:v", str(record["video_frames"]),
            "-c:v", "libx264", "-preset", "fast", "-crf", "19",
            "-tune", "stillimage", "-pix_fmt", "yuv420p", "-r", str(FPS), target,
        ])
        segments.append(target)
        print(f"scene_{cut:02d}: {record['cut_seconds']:.2f}s", flush=True)
    playlist = WORK / "scenes.txt"
    silent_video = WORK / "silent_video.mp4"
    concat_file(segments, playlist)
    run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", playlist,
         "-c", "copy", silent_video])

    fade_start = max(0.0, total_seconds - 0.9)
    graph = (
        "[1:a]volume=1.0[voice];"
        f"[2:a]volume=-32dB,afade=t=out:st={fade_start:.3f}:d=0.9[bgm];"
        "[voice][bgm]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
        "alimiter=limit=0.95[a]"
    )
    run([
        FFMPEG, "-y", "-loglevel", "error", "-i", silent_video,
        "-i", voice, "-stream_loop", "-1", "-i", BGM,
        "-filter_complex", graph, "-map", "0:v", "-map", "[a]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", "-t", f"{total_seconds:.3f}", VIDEO,
    ])
    run([FFMPEG, "-v", "error", "-i", VIDEO, "-f", "null", "-"], capture=True)
    report = {
        "video": str(VIDEO),
        "resolution": "1080x1920",
        "fps": FPS,
        "duration_seconds": round(total_seconds, 3),
        "speaker": "もち子さん・ノーマル",
        "speaker_id": SPEAKER_ID,
        "speedScale": SPEED_SCALE,
        "additional_speed_processing": False,
        "bgm": str(BGM),
        "bgm_gain": "-32dB",
        "final_bgm_only_tail_seconds": FINAL_BGM_TAIL_SECONDS,
        "cuts": records,
        "telop_frames": [str(frame) for frame in frames],
        "telop_sha256": [sha256(frame) for frame in frames],
        "voice_all": str(voice),
    }
    (UNIT / "audio_video_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"VIDEO {VIDEO} {total_seconds:.2f}s", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=("audio", "video"), required=True)
    args = parser.parse_args()
    if args.stage == "audio":
        synthesize_audio()
    else:
        make_video()


if __name__ == "__main__":
    main()
