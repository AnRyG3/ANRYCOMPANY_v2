# 腹部CTに金具付きの下着で来たら、どうする？

承認済み台本の画像計画。全10枚。2026-12-13、ユーザーが画像を承認。production_manifest.mdで入力画像を固定し、テロップ確認へ進行。


## 作成済み画像の確認

1・2枚目はユーザー指示により背中のホックを服の上から気にする構図へ修正。人物・服装の見える範囲を③の参照と照合済み。内蔵画像生成ツールで作成。

| 枚 | 画像 |
| --- | --- |
| 1 | [背中のホックを気にする冒頭・左手修正版](01_hook_back_clasp_v3.png) |
| 2 | [背中に添えた手元・左手修正版](02_back_clasp_detail_v3.png) |
| 3 | [CT室・窓なし修正版](03_ct_room_windowless_v2.png) |
| 4 | [CT室入口・CT装置の大きさ調整](04_ct_entrance_ctsize_v6.png) |
| 5 | [05_gown](05_gown.png) |
| 6 | [06_changing_room](06_changing_room.png) |
| 7 | [07_home_clothes](07_home_clothes.png) |
| 8 | [08_appointment](08_appointment.png) |
| 9 | [09_reassurance](09_reassurance.png) |
| 10 | [10_save](10_save.png) |

予約票は個人情報・実際の医療指示を含まないダミー。8枚目は手元に加えて顔も写る構図。7枚目と10枚目の衣類は準備場面の小道具。

## 生成プロンプト（初稿の記録）

### 4枚目・人物と敷居の比率修正で使用したプロンプト

```text
PATIENT_F30_001 same registered fictional woman, same light brown long hair, burgundy turtleneck, gray wide leg trousers and black ankle boots. No new person or substitute identity. Correct scale of the sliding doorway in supplied image. The current door is far too tall compared to woman. Rebuild camera composition as a realistic hospital doorway photo: woman stands DIRECTLY ON threshold plane, her shoes aligned to bottom of door jambs, body and doorway same depth. Human height assumed 1.65m, door opening height 1.95m as visual design, header underside only 30cm above top of her head. Door opening width 1.4m. Moderate normal head clearance, door opening only 1.18 times woman's full height. Show full woman and whole doorway in same picture plane, with straight upright jambs. Door header is NOT near frame top: leave a broad wall strip above it. Woman head should be just below header, not halfway down opening. Normal eye-level camera, 50mm lens, no wide angle stretch. The upper doorway should show only a modest strip of interior ceiling. Same windowless CT room with short ring gantry and couch beyond, solid pale walls and ceiling LEDs. No windows, sunlight or curtains. Photorealistic vertical 9:16. No texts, logos, measurement marks, graphics or other people.
```

```text
PATIENT_F30_001 same registered woman, preserve identical face, long hair, body, burgundy turtleneck and gray trousers. Precise architectural image edit of attached reference. Woman, feet and threshold are correctly aligned. Current doorway header underside is only just above her head. Raise header and top of opening by approximately ONE HEAD HEIGHT (about 160 pixels in this 941x1672 reference). Target underside of horizontal header around y=350 pixels, woman head stays y=525 pixels, threshold stays y=1480 pixels. Thus clear gap between top of her head and header roughly 175px, approximately 30cm. Preserve woman exactly, do not enlarge or shrink her, do not move threshold or jamb bases. Extend jambs upward and shorten blank wall above accordingly. Keep same windowless CT room and equipment, solid pale walls, neutral ceiling LED lighting. No windows or curtains, no graphics, no measurements or annotations. Photorealistic 9:16.
```

```text
PATIENT_F30_001 same registered fictional woman and identical clothes, hair, age and body. Architectural edit ONLY. In attached image lower the horizontal sliding door header by about 140 pixels, keeping woman and threshold completely unchanged. Header's underside should align near y=350 of 1672px high image. Woman top of head y=525, shoes y=1480. Clear height opening from y=350 to y=1480. Gap from head to header about one head height. Extend plain wall above header downward, shortening vertical jambs from top. Woman and floor and CT equipment unchanged. A normal modest-size hospital doorway, not oversized. Windowless room with artificial ceiling panels. Photorealistic 9:16, no text or graphic.
```


## CT室・入口の修正条件

- ユーザー指定によりCT室は窓のない室内。壁と天井照明で表現する。
- 入口は人物の足元と敷居を同じ奥行きにそろえ、上枠と頭上の余裕を目視確認する。上枠だけを極端に高くしない。
- 最新は3枚目がwindowless_v2、4枚目がctsize_v6。4枚目は赤線に合わせた上枠の位置を基準にCT装置と寝台を少し拡大。

### 4枚目・CT装置の大きさ調整（最新v6）

ユーザー指定により人物・ドア枠・構図を基準にCT装置と寝台を少し拡大。約15%を目安として内蔵画像生成ツールで編集。

```text
PATIENT_F30_001 identity lock. Same registered fictional woman with identical face, age, long hair, body, burgundy turtleneck and gray trousers. Precise localized image edit of attached photo. Enlarge ONLY CT scanner gantry and its attached examination couch together by approximately 15 percent. Same equipment design, same orientation and perspective and same floor contact anchor, enlarge upward and sideways modestly so gantry top is higher and couch slightly broader. Machine remains in same right-side area behind woman. Preserve woman pixels, size, position, pose and silhouette. Preserve top door frame EXACTLY at current height, left jamb, handle, walls, cabinet, floor, composition, camera angle and crop. Do not zoom entire image, do not move door or woman, do not add windows, people, text or graphics. Natural equipment shadow at floor. One continuous photorealistic vertical 9:16 photo.
```


### 4枚目・ユーザー添付構図での上枠微調整（最新v4）

ユーザー指定の元構図へ戻し、上枠を少し上方へ調整。人物と装置の配置を維持。最新版は `04_ct_entrance_original_composition_v4.png`。

```text
PATIENT_F30_001 same registered fictional woman. Precise small architectural edit of the ATTACHED IMAGE. Keep exact original composition, crop, camera perspective, person's size and position, identical face, age, long hair, burgundy turtleneck, gray trousers, pose, CT scanner, couch, cabinet, floor and lighting. Change ONLY horizontal TOP DOOR FRAME: shift it UP by about 65 pixels in this 941x1672 reference (roughly 4% of image height). Current underside around y=480; target underside around y=415. Extend left vertical jamb upward to connect. Reconstruct the narrow exposed wall strip naturally. Keep large blank pale wall area above, do not put header at image top. All other objects must remain precisely where they were, no zoom out, no full-body reframing, no changes to woman or equipment. One continuous photorealistic 9:16 portrait. No added text, graphics, windows, curtains or people.
```


### 3枚目の修正プロンプト

```text
Edit supplied photorealistic CT room image. Replace the entire right-side exterior window and both curtains with a continuous solid pale gray hospital wall, with matching skirting. Room has solid walls on all sides. Lighting exclusively from flush ceiling LED panels, two rectangular panels visibly set into ceiling at plausible normal hospital ceiling height around 2.6m. Soft neutral artificial clinical illumination. Remove all traces of window, daylight, outdoors and curtains, including sunlight effects. Keep same CT scanner equipment, couch, proportions, camera position and clean flooring. Photorealistic vertical 9:16 image. No people, no text, no labels, no logos, no graphics. Realistic clinical interior.
```

### 4枚目の修正プロンプト

```text
PATIENT_F30_001 identity lock. Edit reference 1 while keeping same registered woman, no new person, no substitute face. Preserve age, long light brown hair, body shape, burgundy turtleneck, gray wide-leg trousers, standing position and rear three quarter camera. Correct architectural proportions: entrance is a large hospital sliding radiation shielding door with clear opening height approximately 2.3m versus woman's approximately 1.65m height. Raise horizontal doorway header to near top of portrait frame, leaving large visible vertical clearance above her head about 60cm in real scale. Entire door opening must extend from floor to that header, no second low header. Upright vertical jambs, realistic wide clear opening, no distorted geometry. Reference 2 is the correct windowless CT room: use same short-ring scanner and gray couch, gray floor, solid pale walls and flush ceiling LED lighting through doorway. This room uses solid walls and artificial ceiling lighting exclusively. No exterior windows, curtains, outdoors or daylight. Camera normal eye level, realistic perspective with woman and doorway same foreground depth. Keep woman naturally sized. One photorealistic vertical 9:16 image. No text, logos, extra people or graphics.
```


### 02_clothing_detail

```text
PATIENT_F30_001 identity lock. Same registered fictional woman as reference 1 approved frame and reference 2 face. No new person, no substitute face. Preserve age 32–38, long light brown hair, average build, burgundy fine knit turtleneck, light gray wide-leg trousers and black ankle boots. Extreme close-up photograph of the woman's shoulder and hand lightly touching her burgundy sweater shoulder seam. Camera crops naturally just below chin AT TOP EDGE OF IMAGE, no face visible. Torso fills the image top to bottom. One hand and five natural fingers visible, pale changing room curtain in background on right. Continuous full photograph to all four edges, no white blank panels, no overlays, no blur patches, no collage, no artificial masks. Single vertical 9:16 photorealistic frame, natural soft lighting, calm atmosphere, no text, logos, graphics, underwear or other people.
```

### 03_ct_room

```text
Empty Japanese hospital CT scanner room, realistic short ring-shaped CT gantry and long narrow horizontal examination couch, three quarter angle. Couch extends into foreground, low flat headrest, clean pale neutral walls and warm-gray floor, diffused daylight. No people. No MRI long tunnel, no text or brands. One single 9:16 portrait photorealistic frame, natural soft light, calm candid atmosphere. Upper quarter uncluttered for future text. No text, lettering, numbers, captions, logos, names, graphics, watermarks or extra people. No visible underwear. Realistic anatomy and hands.
```

### 04_ct_entrance

```text
PATIENT_F30_001 identity lock. Same registered fictional woman as reference 1 approved frame and reference 2 face. No new person, no substitute face. Preserve age 32–38, long light brown hair, average build, burgundy fine knit turtleneck, light gray wide-leg trousers and black ankle boots. Rear three-quarter view of the same woman standing at a hospital CT room doorway, looking toward the empty CT couch and short ring gantry. Waist-up rear view, light brown hair falls naturally over burgundy turtleneck, gray trousers partially visible. She is standing upright, not lying down. Calm tentative posture. Realistic CT equipment and uncluttered clinical environment. One single 9:16 portrait photorealistic frame, natural soft light, calm candid atmosphere. Upper quarter uncluttered for future text. No text, lettering, numbers, captions, logos, names, graphics, watermarks or extra people. No visible underwear. Realistic anatomy and hands.
```

### 05_gown

```text
PATIENT_F30_001 identity lock. Same registered fictional woman as reference 1 approved frame and reference 2 face. No new person, no substitute face. Preserve age 32–38, long light brown hair, average build, burgundy fine knit turtleneck, light gray wide-leg trousers and black ankle boots. Close-up of the patient's own two hands with burgundy knitted sleeves lifting a folded pale warm-gray short-sleeve patient gown from a basket on the changing cubicle bench. Only hands and sleeves of the patient, no staff hands, no other people. Modest simple loose gown with no visible lettering or medical insignia. Pale curtain background. One single 9:16 portrait photorealistic frame, natural soft light, calm candid atmosphere. Upper quarter uncluttered for future text. No text, lettering, numbers, captions, logos, names, graphics, watermarks or extra people. No visible underwear. Realistic anatomy and hands.
```

### 06_changing_room

```text
PATIENT_F30_001 identity lock. Same registered fictional woman as reference 1 approved frame and reference 2 face. No new person, no substitute face. Preserve age 32–38, long light brown hair, average build, burgundy fine knit turtleneck, light gray wide-leg trousers and black ankle boots. Over the same woman's shoulder from behind, she looks into an open private changing cubicle, apparently listening to instructions from outside the picture. Her long light brown hair, burgundy turtleneck and part of gray trousers visible. Off-white curtain, bench, same pale basket as approved frame. Natural standing posture. One single 9:16 portrait photorealistic frame, natural soft light, calm candid atmosphere. Upper quarter uncluttered for future text. No text, lettering, numbers, captions, logos, names, graphics, watermarks or extra people. No visible underwear. Realistic anatomy and hands.
```

### 07_home_clothes

```text
PATIENT_F30_001 identity lock. Same registered fictional woman as reference 1 approved frame and reference 2 face. No new person, no substitute face. Preserve age 32–38, long light brown hair, average build, burgundy fine knit turtleneck, light gray wide-leg trousers and black ankle boots. Top-down close-up at home, the same woman's hands with burgundy turtleneck sleeves gently unfold a plain cream long-sleeve cotton top on a light wood table. One folded pair of dark trousers beside it, soft daylight. Only hands and sleeves in view. Simple clothes, no visible hardware, no jewelry, no text or extra objects. One single 9:16 portrait photorealistic frame, natural soft light, calm candid atmosphere. Upper quarter uncluttered for future text. No text, lettering, numbers, captions, logos, names, graphics, watermarks or extra people. No visible underwear. Realistic anatomy and hands.
```

### 08_appointment

```text
PATIENT_F30_001 identity lock. Same registered fictional woman as reference 1 approved frame and reference 2 face. No new person, no substitute face. Preserve age 32–38, long light brown hair, average build, burgundy fine knit turtleneck, light gray wide-leg trousers and black ankle boots. At home, close-up of the same woman's hands and burgundy turtleneck sleeves pointing with one index finger to a lightly shaded section on an appointment information sheet on a light wood table. Sheet has only faint gray non-readable line placeholders and a pale shaded empty box, no letters, numbers, names or readable content. Camera angled over hands, quiet daylight. This sheet indicates checking preparation instructions. One single 9:16 portrait photorealistic frame, natural soft light, calm candid atmosphere. Upper quarter uncluttered for future text. No text, lettering, numbers, captions, logos, names, graphics, watermarks or extra people. No visible underwear. Realistic anatomy and hands.
```

### 09_reassurance

```text
PATIENT_F30_001 identity lock. Same registered fictional woman as reference 1 approved frame and reference 2 face. No new person, no substitute face. Preserve age 32–38, long light brown hair, average build, burgundy fine knit turtleneck, light gray wide-leg trousers and black ankle boots. Same woman in the approved changing cubicle area, waist-up three-quarter view. Hands relaxed together at waist, head slightly inclined in acknowledgment of an off-camera staff member, gentle relieved small smile, natural reassuring expression. Clearly recognizable identical face and long light brown hair, same burgundy turtleneck and light gray trousers. Same pale curtain, bench and basket. One single 9:16 portrait photorealistic frame, natural soft light, calm candid atmosphere. Upper quarter uncluttered for future text. No text, lettering, numbers, captions, logos, names, graphics, watermarks or extra people. No visible underwear. Realistic anatomy and hands.
```

### 10_save

```text
Still-life on a light wood table at home, a folded cream cotton top and neatly folded dark trousers beside an appointment information sheet. Sheet has faint gray unreadable line placeholders only, no actual letters or numbers or names. Calm morning daylight, photorealistic overhead oblique angle. Objects in lower two thirds, upper third natural uncluttered tabletop for later text. No people or hands, no icons, no phone, no text. One single 9:16 portrait photorealistic frame, natural soft light, calm candid atmosphere. Upper quarter uncluttered for future text. No text, lettering, numbers, captions, logos, names, graphics, watermarks or extra people. No visible underwear. Realistic anatomy and hands.
```



| 枚 | 場面 | 構図・演出 |
| --- | --- | --- |
| 1 | 更衣室前で金具に気づく | 患者が足を止め、服の上から背中のホックの位置へ軽く手を添える。斜め後ろから少し振り返る姿を捉える。背景のカーテンと脱衣かごで場所を示す。 |
| 2 | 来てから気づいた戸惑い | 背中のホックの位置に添えた手元に寄る。服越しの仕草を短く見せる。 |
| 3 | 金具が画像に影響する理由 | 空のCT室。短いリング状のCT装置と寝台を斜め正面から見せる。 |
| 4 | 撮影する範囲を意識する | 患者が検査室入口から寝台の方を向く。腰から上の後ろ姿と寝台を収める。 |
| 5 | 必要に応じて着替える | かごに用意された畳んだ検査着を、ボルドーのニットの袖の患者が受け取る手元。 |
| 6 | 更衣場所の案内を受ける | 患者の肩越しに開いた更衣室を捉える。画面外からの案内を聞き、入口へ視線を向ける。 |
| 7 | 前日の自宅で服を選ぶ | 自宅の机に並べた服を上から捉える。患者の手が一枚の服を広げる。 |
| 8 | 予約票の服装案内を確認する | 予約票の案内欄を指でたどる手元。個人情報は写さない。 |
| 9 | 当日、スタッフに相談できる | 更衣室前に戻り、患者が画面外の相手の案内に小さくうなずく。落ち着いた表情を見せる。 |
| 10 | 前日に見返すための保存 | 予約票と畳んだ服を自宅の机に置く。前日と当日の確認事項を後で載せる余白を取る。 |

## 患者と服装

全人物カットは PATIENT_F30_001。2026-12-13にユーザーが選んだ③の服装、ボルドーの薄手タートル、ライトグレーのワイドパンツ、黒のショートブーツで統一。5枚目の検査着は手に取る小道具。

- 顔の参照：`F:\ANRYCAMPANY\ANRYCAMPANY\Characters\PATIENT_F30_001\front.png`
- 全人物カットの服装参照：`F:\ANRYCAMPANY\reel_assets\ct_series\ct_underwear_clasp_20261213_samples\outfit_comparison_3patterns.png` の右端③。
- 最新の確認用フレーム：`01_hook_back_clasp_v3.png`、`02_back_clasp_detail_v3.png`（文字なし）。左腕に左手がつながり、手の甲がカメラを向き、親指が下側にある構図へ修正。顔・髪型・写っている服装を照合済み。足元は画角外。

## 背中のホックへの修正プロンプト（v2の記録）

## 左手の左右修正プロンプト（最新v3）

### 1枚目

```text
PATIENT_F30_001, same registered fictional adult woman as reference, identical face, age 32–38, long light brown hair, body, burgundy turtleneck and gray trousers. Edit only her hand reaching behind back. Current hand is anatomically wrong: right hand attached to left arm. Replace with anatomically correct LEFT HAND attached to LEFT forearm, no substitute face or clothing. Her left elbow extends toward image LEFT, forearm runs left-to-right behind her body. Left palm lightly contacts sweater at mid back, BACK OF LEFT HAND with fingernails faces camera. Four fingers point image RIGHT, thumb is on LOWER edge of hand pointing diagonally down-right toward waist, little finger on UPPER edge. Clearly show short thumb BELOW the four fingers, not above. Five digits total. Natural forearm rotation and wrist continuity, do not mirror whole photo. Preserve entire composition, pose, location of hand at bra clasp height, face and light and environment. Single photorealistic 9:16 image, no text, graphic or extra limbs.
```

### 2枚目

```text
PATIENT_F30_001 same registered woman, no new person or substitute body or clothing. Use attached corrected frame. Produce cut 2 as a closeup photograph of SAME LEFT HAND on SAME mid back location through burgundy fine knit turtleneck. Preserve corrected left-hand anatomy EXACTLY: left forearm enters image from LEFT, dorsum of hand and fingernails face camera, four fingers point RIGHT, little finger UPPERMOST, thumb separated BELOW other fingers, pointing diagonally right-down toward waist. Five digits total. Frame from lower shoulder blades to upper hips, face outside frame. Keep continuous natural arm-wrist-hand anatomy, same slight spread of fingers, relaxed contact. Same gray trousers lower edge and light brown hair upper edge and pale curtain background. Sweater plain solid burgundy fine-knit, no ornamental patterns. Photorealistic continuous vertical 9:16, soft daylight. No graphics, no text, no logos, no blank bands or overlays, no other hands, no exposed underwear.
```


旧02_clothing_detailのプロンプトは修正前の記録。最新の1・2枚目には以下を使用。

### 1枚目

```text
PATIENT_F30_001 identity lock. Same registered fictional adult Japanese woman as attached approved reference, no new person or substitute face. Preserve age 32–38, long light brown hair, healthy average body, burgundy fine-knit turtleneck, light gray wide-leg trousers and black ankle boots. Change pose and camera: three-quarter REAR view head to thighs. Woman has paused outside same pale-curtained hospital changing cubicle. She reaches her LEFT hand gently around to the middle of her back, at the height of a bra back fastening, approximately below shoulder blades, clearly well below the shoulder. Her fingertips touch burgundy fabric over the back fastening location, through the sweater. Natural comfortable arm reach, elbow bent, hand anatomically correct, no exaggerated twist. Turn head slightly back toward off-camera staff so familiar face is partially visible with mild thoughtful expression. She recalls the metal hook of her bra underneath before abdominal CT. All skin and underwear remain covered by intact opaque sweater. No unclasping or undressing. Pale bench and basket same as reference, soft daylight, continuous photorealistic vertical 9:16 frame, head visible, upper quarter neutral wall. No text, graphic symbols, logos, extra people, exposed underwear, pain pose or hand on shoulder.
```

### 2枚目

```text
PATIENT_F30_001 identity lock. Same registered fictional adult woman, no new person, no substitute face, no change to age, long light brown hair, body or approved burgundy turtleneck and gray trousers. Attached reference is the revised cut 1. Generate matching cut 2 as a photographic CLOSEUP from behind of her LEFT HAND lightly touching the mid-back bra fastening location through the same intact burgundy sweater. Match hand location, anatomy, left forearm reach, fabric color and knit from reference exactly. Frame vertically from just below shoulder blades to upper hips, sweater and hand fill most of picture. Face and shoulder tops outside frame. Gray waistband at lower edge, pale changing curtain softly blurred behind. All skin and underwear fully covered except visible hand. Comfortable natural pose. No shoulder touch, no visible bra, no undressing, no pain gesture. Single continuous 9:16 portrait photograph edge to edge, no blank artificial bands, no panels, no overlays, no text, logos, graphics or other people.
```

