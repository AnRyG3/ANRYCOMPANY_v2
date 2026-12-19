"""承認済みMRI入れ歯リールをもち子さん1.15で制作する。"""
import importlib.util
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path("F:/ANRYCAMPANY")
UNIT = ROOT / "reel_assets/mri_series/mri_magnetic_denture_reservation_20261213_samples"
LINES = [
    "磁石で留める入れ歯をお使いなら、MRIの予約のときにお伝えください。",
    "入れ歯のことまで伝えるのか、迷いますよね。",
    "MRIは、強い磁石を使う検査です。",
    "検査前に確認したいのは、磁石で留めるタイプかどうかです。",
    "検査のときは、スタッフの案内に沿って、取り外せる入れ歯を外します。",
    "口の中に残る土台についても、確認が必要な場合があります。",
    "種類が分からないときは、入れ歯を使っていますが、磁石式かは分かりません、と予約先に伝えてください。",
    "そのあとの準備は、予約先の案内に沿って進めれば大丈夫です。",
    "予約のときは、こう聞いてみてください。磁石で留める入れ歯なのですが、MRIの前にどうすればいいか教えてください。",
    "この一文を保存しておくと、予約の電話で見返せます。",
]
spec = importlib.util.spec_from_file_location("builder", ROOT / "tools/build_ct_voice_reaches_audio_video.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
builder.UNIT = UNIT
builder.AUDIO = UNIT / "audio"
builder.WORK = UNIT / "_video_work"
builder.VIDEO = UNIT / "video"
builder.TEL = UNIT / "telop_review_v1"
builder.LINES = LINES

def prepare():
    builder.AUDIO.mkdir(exist_ok=True)
    with urllib.request.urlopen("http://127.0.0.1:50021/speakers",timeout=15) as response:
        speakers = json.load(response)
    speaker = next(s for s in speakers if "もち子" in s["name"])
    style = next(s for s in speaker["styles"] if s["name"] == "ノーマル")
    queries = []
    for cut,line in enumerate(LINES,1):
        spoken = line
        for original,reading in [("MRI","エムアールアイ"),("留める","とめる"),("入れ歯","いれば"),("土台","どだい"),("一文","いちぶん"),("磁石式","じしゃくしき")]:
            spoken = spoken.replace(original,reading)
        query = json.loads(builder.post("/audio_query",{"text":spoken,"speaker":style["id"]}))
        query.update(speedScale=1.15,pitchScale=0.0,intonationScale=1.04,volumeScale=1.0,prePhonemeLength=0.10,postPhonemeLength=0.28,outputSamplingRate=24000,outputStereo=False)
        for phrase in query["accent_phrases"]:
            if phrase.get("pause_mora") and phrase["pause_mora"]["vowel_length"] > 0.75:
                phrase["pause_mora"]["vowel_length"] = 0.75
        queries.append(query)
        print(f"{cut:02d} {query['kana']}",flush=True)
    (builder.AUDIO/"voicevox_queries.json").write_text(json.dumps(queries,ensure_ascii=False,indent=2),encoding="utf-8")
    (builder.AUDIO/"narration.json").write_text(json.dumps({"speaker":speaker["name"],"style":style,"speedScale":1.15,"lines":LINES},ensure_ascii=False,indent=2),encoding="utf-8")

def build():
    builder.build()
    metadata_path = builder.VIDEO / "video_manifest.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    generated = Path(metadata["video"])
    target = builder.VIDEO / "磁石式の入れ歯_MRI予約時に伝える_もち子さん1p15_1080x1920.mp4"
    generated.rename(target)
    metadata["video"] = str(target)
    metadata["telop_approved"] = True
    metadata_path.write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding="utf-8")

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"query":prepare,"build":build,"verify":builder.verify}[sys.argv[-1]]()

