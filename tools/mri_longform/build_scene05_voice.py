"""Build the SCENE 5 narration preview from approved v3 script and VOICEVOX."""

from __future__ import annotations

import argparse
import io
import json
import re
import urllib.parse
import urllib.request
import wave
from pathlib import Path

ROOT = Path(r"F:\ANRYCAMPANY")
UNIT = ROOT / "reel_assets/mri_longform_youtube_samples"
SCRIPT = ROOT / "ANRYCAMPANY/YouTube通常動画/はじめてのMRI検査_ナレーション台本_v3_正式承認版.md"
MANIFEST = UNIT / "production_manifest.md"
OUT = UNIT / "scene05_voice_preview_v1"
SERVER = "http://127.0.0.1:50021"
SPEAKER = 20
RATE = 24000
GAP_SAMPLES = 10800


def post(endpoint: str, params: dict[str, object], payload: dict | None = None) -> bytes:
    query = urllib.parse.urlencode(params)
    data = b"" if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        f"{SERVER}{endpoint}?{query}",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as res:
        return res.read()


def get(endpoint: str) -> object:
    with urllib.request.urlopen(f"{SERVER}{endpoint}", timeout=30) as res:
        return json.load(res)


def source_sentences() -> list[str]:
    raw = SCRIPT.read_text(encoding="utf-8-sig")
    block = raw.split("## SCENE 5｜撮影する部位による違い", 1)[1].split("## SCENE 6", 1)[0]
    lines = [x.strip() for x in block.splitlines() if x.strip()]
    sentences = [x for x in lines if x.endswith("。")]
    if len(sentences) != 15:
        raise RuntimeError(f"Expected 15 approved sentences; got {len(sentences)}")
    return sentences


def check_manifest() -> None:
    raw = MANIFEST.read_text(encoding="utf-8-sig")
    source = raw.split("## SCENE 5 Approved Telop Frames", 1)[0]
    source_rows = re.findall(r"^\| SCENE 5 / (\d{2}) \| ([^|]+) \|", source, re.M)
    display = raw.split("## SCENE 5 Approved Telop Frames", 1)[1].split("## Character Clothing Lock", 1)[0]
    display_rows = re.findall(r"^\| SCENE 5 / (\d{2}(?:-[12])?) \| ([^|]+) \| ([^|]+) \|", display, re.M)
    if [n for n, _ in source_rows] != [f"{i:02d}" for i in range(1, 13)]:
        raise RuntimeError("Approved source cut order mismatch")
    expected = [f"{i:02d}" for i in range(1, 13)]
    expected[7:8] = ["08-1", "08-2"]
    if [n for n, _, _ in display_rows] != expected:
        raise RuntimeError("Approved telop cut order mismatch")
    sources = {n: Path(path.strip()) for n, path in source_rows}
    for n, path in source_rows:
        if not Path(path.strip()).is_file():
            raise RuntimeError(f"Missing approved source: {n} {path}")
    for n, display_path, source_path in display_rows:
        dpath = Path(display_path.strip())
        spath = Path(source_path.strip())
        if not dpath.is_file() or spath != sources[n[:2]]:
            raise RuntimeError(f"Telop/source mismatch: {n}")


def query_for(sentence: str) -> dict:
    q = json.loads(post("/audio_query", {"text": sentence, "speaker": SPEAKER}))
    q.update(
        speedScale=1.10,
        pitchScale=0.0,
        intonationScale=1.0,
        volumeScale=1.0,
        prePhonemeLength=0.10,
        postPhonemeLength=0.10,
        outputSamplingRate=RATE,
        outputStereo=False,
    )
    return q


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["inspect", "build"])
    args = parser.parse_args()
    check_manifest()
    speakers = get("/speakers")
    matched = [(s["name"], st["name"]) for s in speakers for st in s["styles"] if st["id"] == SPEAKER]
    if matched != [("もち子さん", "ノーマル")]:
        raise RuntimeError(f"Speaker ID 20 mismatch: {matched}")
    sentences = source_sentences()
    queries = [query_for(s) for s in sentences]
    if args.mode == "inspect":
        for i, (s, q) in enumerate(zip(sentences, queries), 1):
            print(f"{i:02d} {s}\n    {q.get('kana')}", flush=True)
        return

    pcm_chunks: list[bytes] = []
    timing: list[dict] = []
    cursor = 0
    for i, (sentence, q) in enumerate(zip(sentences, queries), 1):
        wav_data = post("/synthesis", {"speaker": SPEAKER}, q)
        with wave.open(io.BytesIO(wav_data), "rb") as reader:
            if (reader.getnchannels(), reader.getsampwidth(), reader.getframerate()) != (1, 2, RATE):
                raise RuntimeError(f"Unexpected audio format at sentence {i}")
            count = reader.getnframes()
            pcm_chunks.append(reader.readframes(count))
        start = cursor
        cursor += count
        timing.append({"sentence": i, "text": sentence, "start_samples": start, "end_samples": cursor, "start_sec": start / RATE, "end_sec": cursor / RATE, "duration_sec": count / RATE})
        print(f"{i:02d}/{len(sentences)} {count / RATE:.3f}s", flush=True)
        if i < len(sentences):
            pcm_chunks.append(b"\0\0" * GAP_SAMPLES)
            cursor += GAP_SAMPLES

    OUT.mkdir(exist_ok=True)
    wav_path = OUT / "scene05_mochiko_speed1p10_preview_v1.wav"
    with wave.open(str(wav_path), "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(RATE)
        writer.writeframes(b"".join(pcm_chunks))
    with wave.open(str(wav_path), "rb") as reader:
        if reader.getnframes() != cursor:
            raise RuntimeError("Final sample count mismatch")
    (OUT / "timing.json").write_text(json.dumps({"sample_rate": RATE, "total_samples": cursor, "gap_samples": GAP_SAMPLES, "sentences": timing}, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        "# SCENE 5 試聴用ナレーションと実測尺",
        "",
        "正式承認済み台本v3の本文15文。VOICEVOX「もち子さん」ノーマル（ID 20）、話速1.10、音高0、抑揚1、音量1。24 kHz・16 bit PCM・モノラル。各文の前後余白設定は各0.10秒、文間の挿入無音は0.45秒。台本原文は変更していない。",
        "",
        "| 文 | 開始（秒） | 終了（秒） | 音声尺（秒） | 台本原文 |",
        "|---:|---:|---:|---:|---|",
    ]
    for item in timing:
        lines.append(f"| {item['sentence']} | {item['start_sec']:.6f} | {item['end_sec']:.6f} | {item['duration_sec']:.6f} | {item['text']} |")
    lines += ["", f"全体の実測尺は{cursor / RATE:.6f}秒（{cursor:,}サンプル）。", "", "音声は試聴用であり、ユーザー承認待ち。表示時刻設計と動画制作は行っていない。", ""]
    (OUT / "試聴用音声と実測時刻.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"OUTPUT {wav_path}\nDURATION {cursor / RATE:.6f}s", flush=True)


if __name__ == "__main__":
    main()
