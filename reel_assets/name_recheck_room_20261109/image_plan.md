# 撮影室でも名前を聞かれる理由｜画像計画・画像レビュー

- 状態: 秋服A案を採用し、11枚の画像は2026-11-09に承認済み。`production_manifest.md` で入力元を固定。`telop_plan.md` と文字入り画像11枚は2026-11-10に承認済み。音声・動画を制作中。
- タイトル: 受付で名乗ったのに、撮影室でも名前を聞かれるのはなぜ？
- 基準: A案の11枚構成。撮影部位を限定せず、一般撮影室での再確認を描く。
- 画面: 縦9:16、実写に近い落ち着いた病院場面。画像内に文字を描かず、後工程のテロップ用余白を確保する。
- 個人情報: 氏名、生年月日、ID、病院名、受付票の内容は読めない状態にする。

## 人物と服装の固定

| Character ID | 役割 | 顔の基準 | 服装の基準 |
|---|---|---|---|
| PATIENT_F30_001 | 患者さん | `F:\ANRYCAMPANY\ANRYCAMPANY\Characters\PATIENT_F30_001\reference_sheet.png` | `F:\ANRYCAMPANY\reel_assets\character_references\patients\PATIENT_F30_001\PATIENT_F30_001_autumn_forest_caramel_ref.png`（2026-11-09承認） |
| RT_TECH_001 | 診療放射線技師 | `F:\ANRYCAMPANY\ANRYCAMPANY\Characters\RT_TECH_001\reference_sheet.png` | 同じ基準画像にあるネイビースクラブ・白い靴・読めないIDバッジ |

患者さんの服装は、受付から撮影室まで全カット同一とする。検査着への切り替えは描かない。背景に未登録の人物を入れない。

### 秋服の確認候補

| 案 | 服装 | 候補画像 |
|---|---|---|
| A・今回採用 | 深緑ニット、キャメルのプリーツスカート、茶のショートブーツ | `F:\ANRYCAMPANY\reel_assets\character_references\patients\PATIENT_F30_001\PATIENT_F30_001_autumn_forest_caramel_ref.png` |
| B・次回用 | チョコレート色のニットワンピース、アイボリーの短丈カーディガン、茶のローファー | `F:\ANRYCAMPANY\reel_assets\character_references\patients\PATIENT_F30_001\PATIENT_F30_001_autumn_chocolate_ivory_future.png` |
| C・次回用 | 淡いブルーのシャツ、ブラウンの短丈ニットベスト、濃紺のワイドパンツ、茶のローファー | `F:\ANRYCAMPANY\reel_assets\character_references\patients\PATIENT_F30_001\PATIENT_F30_001_autumn_blue_brown_future.png` |

## カット計画

| 枚 | 内容に対応する場面 | 人物 | 画面の要点 |
|---:|---|---|---|
| 1 | 受付で名乗った後、撮影室前で再び名前を聞かれる | 患者さん | 撮影室の入口で、少し不思議そうな自然な表情。冒頭の状況が一目で分かる。確認用フレーム。 |
| 2 | 「さっき受付で答えたのに」という気持ち | 患者さん | 同じ場所で小さく首をかしげる。強い不安顔にしない。 |
| 3 | 撮影前に診療放射線技師が確認 | 患者さん、診療放射線技師 | 撮影室の入口で穏やかに声をかける。 |
| 4 | 同姓同名・似た名前がある | 診療放射線技師 | 個人情報の読めない受付票と画面を確認する。別の患者は出さない。 |
| 5 | 呼ばれた名前に「はい」と答えるだけでは十分でないことがある | 患者さん | 呼びかけを聞いて顔を上げる。取り違えの事故や恐怖演出は描かない。 |
| 6 | 自分でフルネームを伝え、手元の情報と照合 | 患者さん、診療放射線技師 | 患者さんが自分の言葉で答え、診療放射線技師が手元の情報を見る。確認用フレーム。 |
| 7 | 生年月日などの追加確認 | 患者さん、診療放射線技師 | 会話の続き。情報の文字は画面に出さない。 |
| 8 | 施設の案内に沿って答える | 患者さん、診療放射線技師 | 落ち着いたやりとり。頷きで理解を表す。 |
| 9 | 何度聞かれてもおかしくない | 患者さん | 理由が分かって安心した自然な表情。 |
| 10 | 撮影室で聞かれたら自分の言葉で名乗る | 患者さん、診療放射線技師 | 実際に伝える場面を再提示。保存して見返す行動の核。 |
| 11 | 保存CTA | 人物なし、または同じ患者さん | 撮影室前の静かな場面。短いテロップを置ける余白を確保。 |

## 画像レビュー用の順番

| カット | 画像ファイル |
|---:|---|
| 01 | `sample_01_room_entrance_v3_A.png` |
| 02 | `cut_02_patient_puzzled.png` |
| 03 | `cut_03_technologist_asks.png` |
| 04 | `cut_04_technologist_checks.png` |
| 05 | `cut_05_patient_looks_up.png` |
| 06 | `sample_06_self_identification_v3_A.png` |
| 07 | `cut_07_additional_check.png` |
| 08 | `cut_08_follow_guidance.png` |
| 09 | `cut_09_patient_reassured.png` |
| 10 | `cut_10_self_identification_reprise.png` |
| 11 | `cut_11_save_cta_background.png` |

全11枚の存在とサイズ（941×1672ピクセル）を確認。元画像にはテロップを入れていない。初回のグレージュ服サンプルとv2のモノトーン服サンプルは不採用として比較用に残す。画像承認後の入力元は `production_manifest.md` に固定した。
