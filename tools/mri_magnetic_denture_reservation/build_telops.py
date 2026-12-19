"""承認済み画像に固定位置のテロップを合成する。"""
import importlib.util
import json
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path("F:/ANRYCAMPANY")
UNIT = Path("F:/ANRYCAMPANY/reel_assets/mri_series/mri_magnetic_denture_reservation_20261213_samples")
NAMES = ["sample_01_reservation.png","cut_02_case_question.png","cut_03_mri_v2.png","cut_04_case_questionnaire.png","cut_05_denture_case.png","sample_06_interview.png","cut_07_phone_question_v2.png","cut_08_phone_listening_v2.png","cut_09_10_phone_cta.png","cut_09_10_phone_cta.png"]
ROWS = [[["磁石式の入れ歯は","MRI予約時に伝える"],"上中央","磁石式"],[["入れ歯も伝えるの？"],"上中央",""],[["MRIは強い磁石を使う"],"中央","磁石"],[["磁石式かどうかを確認"],"中央","磁石式"],[["取り外せる入れ歯は","案内に沿って外す"],"中央",""],[["口に残る土台も","確認する場合があります"],"下中央","土台"],[["種類が不明でも予約先へ"],"中央",""],[["準備は予約先の案内で"],"中央",""],[["磁石式の入れ歯です","MRI前の準備は？"],"上中央","磁石式"],[["予約の電話で","見返せるよう保存"],"上中央","保存"]]
OUT = UNIT / "telop_review_v1"

def fit_canvas(raw):
    image = ImageOps.contain(raw.convert("RGB"), (1080, 1920), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (1080, 1920), "#f4f1ee")
    canvas.paste(image, ((1080-image.width)//2, (1920-image.height)//2))
    return canvas.convert("RGBA")

def main():
    spec = importlib.util.spec_from_file_location("renderer", ROOT / "tools/name_recheck_room_20261109/build_telop_frames.py")
    renderer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(renderer)
    renderer.cover = fit_canvas
    renderer.WHITE_70 = (255, 255, 255, 191)
    entries = re.findall(r"^\| (\d{2}) \| `([^`]+)`", (UNIT / "production_manifest.md").read_text(encoding="utf-8"), re.M)
    expected = [(f"{i:02d}", str(UNIT / name)) for i,name in enumerate(NAMES, 1)]
    if [(n, str(Path(p))) for n,p in entries] != expected:
        raise ValueError("Manifest order or path mismatch")
    sources = [Path(p) for _,p in entries]
    before = [renderer.sha256(p) for p in sources]
    font = ImageFont.truetype(str(renderer.FONT_PATH), 64)
    records = []
    for i,(source,(lines,position,highlight)) in enumerate(zip(sources,ROWS), 1):
        row = dict(lines=lines,position=position,highlight=highlight)
        record = renderer.render(source,row,OUT/f"telop_{i:02d}.png",font)
        with Image.open(source) as raw:
            record["source_size"] = list(raw.size)
            record["canvas_fit"] = "contain; aspect ratio preserved; centered plain margins"
        record["cut"] = i
        record["display_lines"] = lines
        records.append(record)
    if before != [renderer.sha256(p) for p in sources]:
        raise ValueError("Approved source changed")
    for record in records:
        with Image.open(record["output"]) as frame:
            if frame.size != (1080,1920):
                raise ValueError("Output resolution mismatch")
            frame.resize((360,640),Image.Resampling.LANCZOS).save(OUT/f'phone_{record["cut"]:02d}.png')
    (OUT/"qa_report.json").write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding="utf-8")
    sheet = Image.new("RGB",(1350,1000),"white")
    draw = ImageDraw.Draw(sheet)
    for i,r in enumerate(records):
        x,y=(i%5)*270,(i//5)*500
        draw.text((x+8,y+3),str(i+1),fill="black")
        with Image.open(r["output"]) as frame:
            sheet.paste(frame.resize((270,480),Image.Resampling.LANCZOS),(x,y+20))
    sheet.save(OUT/"contact_sheet.jpg",quality=95)
    plan = ["# テロップ確認案", "", "画像承認済み。テロップは確認待ち。全10カット、各1080×1920。", "", "M PLUS Rounded 1c Bold 64px固定。白75%角丸背景、濃紺文字、文字と台座に影。青強調は単語のみ。X=540固定、中央Y=960、上Y=460、下Y=1400。", "", "中央で頭・顔・髪に重なる01・02・09・10は上中央、06は下中央。残りは中央。", "", "画像は縦横比を維持して画面内に収め、寸法差は中央配置の無地余白で補う。07は元画像の比率が9対16と異なるため上下に余白が生じる。元画像ファイルはSHA256で変更がないことを確認。", "", "保存用例文は「磁石式の入れ歯です／MRI前の準備は？」へ短縮する提案。09に例文、10に「予約の電話で／見返せるよう保存」を表示する。背景画像は承認済みの共用画像を使用。", "", "|枚|表示文|文字数|行数|位置|青強調|確認画像|", "|---|---|---|---|---|---|---|"]
    for r in records:
        plan.append(f'|{r["cut"]:02d}|{"<br>".join(r["display_lines"])}|{r["characters"]}|{r["lines"]}|{r["position"]} X=540 Y={r["y_center"]}|{r["highlight"] or "なし"}|[画像](telop_review_v1/telop_{r["cut"]:02d}.png)|')
    (UNIT/"テロップ確認案.md").write_text("\n".join(plan)+"\n",encoding="utf-8")
    print(json.dumps([dict(cut=r["cut"],chars=r["characters"],lines=r["lines"],position=r["position"],width=r["max_line_width_px"]) for r in records],ensure_ascii=False))

if __name__ == "__main__":
    main()

