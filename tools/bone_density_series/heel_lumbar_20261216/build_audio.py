from pathlib import Path
import json,re,urllib.request,urllib.parse,hashlib,wave
from PIL import Image
ROOT=Path(r"F:/ANRYCAMPANY")
UNIT=ROOT/"reel_assets/bone_density_series/20261216_heel_lumbar_results"
OUT=UNIT/"audio"
SPEED_SCALE=1.15
NARRATION=[
"数字はそのまま比べられません。",
"２枚の結果票を見て、数字を比べたくなる気持ちは分かります。",
"前回の健診では、かかとに超音波を当てて調べました。",
"この検査は、骨の状態を知る目安になります。",
"今回、病院で測ったのは腰の骨密度です。",
"測る場所や方法が違うと、数字の差だけでは、骨密度が増えたか減ったかは分かりません。",
"数字が違って見えても、一人で判断しなくて大丈夫です。",
"診察では、前回はかかとだったことを先生に伝えてください。",
"前回の結果票があれば、診察に持っていってください。",
"前回は健診でかかとを測りました。今回の結果はどう見ればいいですか。",
"診察の前に見返せるよう、保存しておいてください。"]
def checked_frames():
    sources=re.findall(r'^\| (\d{2}) \| `([^`]+)`',(UNIT/"production_manifest.md").read_text(encoding="utf-8"),re.M)
    assert len(sources)==len(NARRATION)==11
    frames=[]
    for i,(num,src) in enumerate(sources,1):
        assert int(num)==i and Path(src).is_file()
        frame=UNIT/"telop_frames"/f"frame_{i:02}.png"
        with Image.open(frame) as im: assert im.size==(1080,1920)
        frames.append(frame)
    return frames
def post(route,params,body=None):
    req=urllib.request.Request("http://127.0.0.1:50021/"+route+"?"+urllib.parse.urlencode(params),data=json.dumps(body,ensure_ascii=False).encode() if body is not None else b"",method="POST",headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=120) as r:return r.read()
def query():
    checked_frames()
    OUT.mkdir(exist_ok=True)
    with urllib.request.urlopen("http://127.0.0.1:50021/speakers",timeout=10) as r: speakers=json.load(r)
    print([(s["name"],t) for s in speakers for t in s["styles"] if t["id"]==20])
    for i,text in enumerate(NARRATION,1):
        q=json.loads(post("audio_query",{"text":text.replace("骨密度","こつみつど"),"speaker":20}))
        q.update(speedScale=1.15,intonationScale=1.06,prePhonemeLength=0.08,postPhonemeLength=0.18)
        (OUT/f"query_{i:02}.json").write_text(json.dumps(q,ensure_ascii=False,indent=2),encoding="utf-8")
        print(i,q["kana"],flush=True)
def synth():
    records=[]
    for i,text in enumerate(NARRATION,1):
        q=json.loads((OUT/f"query_{i:02}.json").read_text(encoding="utf-8"))
        assert q["speedScale"]==1.15
        voice=OUT/f"voice_{i:02}.wav"
        voice.write_bytes(post("synthesis",{"speaker":20},q))
        with wave.open(str(voice)) as w: sec=w.getnframes()/w.getframerate()
        records.append(dict(cut=i,narration=text,voice=str(voice),speedScale=1.15,seconds=sec))
        print(i,round(sec,2),flush=True)
    (OUT/"narration_manifest.json").write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding="utf-8")
if __name__=="__main__":
    import sys
    query() if sys.argv[1]=="query" else synth()

