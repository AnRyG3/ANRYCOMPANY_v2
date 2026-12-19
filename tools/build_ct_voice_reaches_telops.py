"""Render the approved CT image set as vertical review telops."""
import importlib.util
import json
import re
from pathlib import Path
from PIL import Image, ImageOps, ImageFont, ImageDraw

ROOT = Path("F:/ANRYCAMPANY")
UNIT = ROOT / "reel_assets/ct_series/ct_voice_reaches_20261214_samples/portrait_rebuild_v1"
SOURCES = UNIT
OUT = UNIT / "telop_frames_review_v1"
MANIFEST = UNIT / "production_manifest.md"
ROWS = [
    (["CT中も、声は届きます"], "声"),
    (["心細く感じることも"], ""),
    (["撮影中は操作室に"], "操作室"),
    (["マイクで声が届く"], "マイク"),
    (["カメラで見守る病院も"], "カメラ"),
    (["息止めの合図は装置から"], "装置"),
    (["気分が悪いときは声で"], "声"),
    (["横になる前に一言"], ""),
    (["声は操作室に届きますか？"], ""),
    (["検査前に見返すため保存"], "保存"),
]
# Conservative face/hair bounds in source-relative coordinates, visually checked.
FACES = [
    [(0.55,0.36,0.73,0.45), (0.15,0.19,0.29,0.31)],
    [(0.55,0.36,0.73,0.45)],
    [(0.44,0.31,0.67,0.50)],
    [],
    [(0.0,0.20,0.40,0.61), (0.71,0.44,0.80,0.50)],
    [(0.45,0.38,0.71,0.52)],
    [(0.45,0.38,0.71,0.52)],
    [(0.07,0.15,0.36,0.34), (0.65,0.14,0.99,0.35)],
    [(0.04,0.15,0.38,0.38), (0.64,0.14,0.99,0.40)],
    [(0.04,0.15,0.38,0.38), (0.64,0.14,0.99,0.40)],
]

def fit_canvas(raw):
    return ImageOps.fit(raw.convert("RGB"), (1080, 1920), Image.Resampling.LANCZOS).convert("RGBA")

def intersects(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

def main():
    spec = importlib.util.spec_from_file_location("renderer", ROOT / "tools/name_recheck_room_20261109/build_telop_frames.py")
    renderer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(renderer)
    renderer.cover = fit_canvas
    renderer.WHITE_70 = (255, 255, 255, 191)
    entries = re.findall(r"^[|] *([0-9]{2}) *[|] *`([^`]+)`", MANIFEST.read_text(encoding="utf-8"), re.M)
    paths = [Path(p) for _,p in entries]
    if len(paths) != 10 or [n for n,_ in entries] != [f"{i:02d}" for i in range(1,11)]:
        raise ValueError("Approved manifest order/path mismatch")
    if paths[2].name != "03_control_room_wide_window_v2.png":
        raise ValueError("The approved wide-window revision must be used")
    for path in paths:
        with Image.open(path) as image:
            if path.parent != SOURCES or abs(image.width/image.height-9/16)>0.003:
                raise ValueError("Unexpected source path or aspect ratio")
    before = [renderer.sha256(p) for p in paths]
    font = ImageFont.truetype(str(renderer.FONT_PATH), 64)
    records = []
    for i, (source, (lines, word), faces) in enumerate(zip(paths, ROWS, FACES), 1):
        message, count, width = renderer.check_telop({"lines":lines,"position":"中央","highlight":word}, font)
        height = 116 if len(lines)==1 else 200
        center_box = (540-(width+88)//2,960-height//2,540+(width+88)//2,960+height//2)
        face_boxes=[(a*1080,b*1920,c*1080,d*1920) for a,b,c,d in faces]
        position = "下中央" if any(intersects(center_box,b) for b in face_boxes) else "中央"
        record = renderer.render(source,{"lines":lines,"position":position,"highlight":word},OUT/f"telop_{i:02d}.png",font)
        if any(intersects(record["box"],b) for b in face_boxes):
            raise ValueError(f"Face overlap at {i}")
        record.update(cut=i, display_lines=lines, center_face_overlap=position!="中央", face_boxes=face_boxes)
        records.append(record)
    if before != [renderer.sha256(p) for p in paths]:
        raise ValueError("Source image changed")
    for record in records:
        with Image.open(record["output"]) as image:
            if image.size != (1080,1920):
                raise ValueError("Wrong size")
    OUT.mkdir(exist_ok=True)
    (OUT/"qa_report.json").write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding="utf-8")
    sheet=Image.new("RGB",(1350,1000),"white")
    draw=ImageDraw.Draw(sheet)
    for i,record in enumerate(records):
        x,y=(i%5)*270,(i//5)*500
        draw.text((x+10,y+3),f"{i+1:02d}",fill="black")
        with Image.open(record["output"]) as frame:
            sheet.paste(frame.resize((270,480),Image.Resampling.LANCZOS),(x,y+20))
    sheet.save(OUT/"contact_sheet.jpg",quality=95)
    for cut in (1,3,9,10):
        with Image.open(OUT/f"telop_{cut:02d}.png") as frame:
            frame.resize((360,640),Image.Resampling.LANCZOS).save(OUT/f"phone_preview_{cut:02d}.png")
    plan=["テロップ確認案","1080×1920 / M PLUS Rounded 1c Bold 64px","X=540固定。中央Y=960、上Y=460、下Y=1400。中央で顔・髪に重なる場合のみ下中央。","縦型原画像を1080×1920に解像度調整。背景補完なし。約9:16の寸法差による端の調整は原画像換算2px未満。元ファイルはSHA256照合済み。","","カット / テロップ / 文字数 / 行数 / 位置 / 強調"]
    for r in records:
        plan.append(f'{r["cut"]:02d} / {" ｜ ".join(r["display_lines"])} / {r["characters"]} / {r["lines"]} / {r["position"]} X={r["x_center"]},Y={r["y_center"]} / {r["highlight"] or "なし"}')
    (OUT/"telop_plan.txt").write_text("\n".join(plan)+"\n",encoding="utf-8")
    print(json.dumps([{"cut":r["cut"],"text":r["text"],"characters":r["characters"],"lines":r["lines"],"position":r["position"],"x":r["x_center"],"y":r["y_center"],"font":r["font_px"]} for r in records],ensure_ascii=False))

if __name__=="__main__":
    main()

