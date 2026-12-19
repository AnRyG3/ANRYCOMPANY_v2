# SCENE 5 テロップ計画（正式承認）

2026年12月11日、ユーザーが全12画面の表示文言と画面8のAutoVoice文言を正式承認。2026年12月12日、画面8のAutoVoice吹き出し2枚を含む全12画面のテロップ付き画像をユーザーが最終承認。正式承認済みナレーション台本v3の原文と[production_manifest.md](production_manifest.md)の正式採用原画像は変更しない。

## 表示仕様

- 1920×1080。SCENE 3・4の承認済み仕様に合わせ、M PLUS Rounded 1c Bold、通常文言60px、濃紺 `#18324A`、青強調 `#0B5FA8`、白い角丸背景75%を使用する。
- 通常テロップは原則として下部、文字中心X=960・背景中心Y=900。画面1の比較見出しと画面2の分類名は48px。画面10は人物と脊椎図を避け、左側の余白に2行で配置する。
- 画面5は通常テロップと背景帯を追加せず、研究画像の出典・ライセンス・加工内容の画像内表記を保持する。
- 画面8は通常テロップを置かず、左側の余白にAutoVoiceの吹き出しを配置する。①「息を吸って止めてください」と②「楽にしてください」を別々のPNGで表示する。吹き出しの文字は実際の音声文言と同一。表示時刻は音声生成後に決定する。

| 画面 | 正式採用原画像 | 承認文言 | 青強調 | 確認用画像 |
| --- | --- | --- | --- | --- |
| 1 | [v2](scene05_cut01_candidate_v2.png) | 上段「頭部MRI」／下段「腹部MRI」 | なし | [PNG](scene05_cut01_telop_preview_v1.png) |
| 2 | [v4](scene05_cut02_candidate_v4.png) | 左「頭部」／中央「腹部・骨盤」／右「脊椎」 | 分類名全体 | [PNG](scene05_cut02_telop_preview_v1.png) |
| 3 | [SCENE 1・画面6](scene01_cut06_candidate_v1.png) | 頭部MRI | 頭部MRI | [PNG](scene05_cut03_telop_preview_v1.png) |
| 4 | [SCENE 3・画面5](scene03_cut05_candidate_v2.png) | 頭部専用コイル | 専用コイル | [PNG](scene05_cut04_telop_preview_v1.png) |
| 5 | [SCENE 4・画面4](scene04_cut04_candidate_v1.png) | 通常テロップなし | なし | 原画像を直接使用 |
| 6 | [SCENE 3・画面4](scene03_cut04_candidate_v7.png) | 腹部・骨盤MRI | 腹部・骨盤MRI | [PNG](scene05_cut06_telop_preview_v1.png) |
| 7 | [SCENE 3・画面6](scene03_cut06_candidate_v1.png) | 撮影部位に合わせたコイル | コイル | [PNG](scene05_cut07_telop_preview_v1.png) |
| 8 | [v4](scene05_cut08_candidate_v4.png) | ①息を吸って止めてください／②楽にしてください | ①止めてください／②楽に | [①PNG](scene05_cut08_autovoice_01_telop_preview_v1.png)・[②PNG](scene05_cut08_autovoice_02_telop_preview_v1.png) |
| 9 | [SCENE 3・画面9](scene03_cut09_candidate_v4.png) | 息止めは事前に説明します | 事前に説明 | [PNG](scene05_cut09_telop_preview_v1.png) |
| 10 | [v2](scene05_cut10_candidate_v2.png) | 脊椎は<br>首から腰へ続く背骨 | 脊椎 | [PNG](scene05_cut10_telop_preview_v1.png) |
| 11 | [v5](scene05_cut11_candidate_v5.png) | 部位に合わせて撮影位置を調整 | 撮影位置 | [PNG](scene05_cut11_telop_preview_v1.png) |
| 12 | [SCENE 1・画面4](scene01_cut04_candidate_v1.png) | 担当スタッフの説明に従ってください | 担当スタッフ | [PNG](scene05_cut12_telop_preview_v1.png) |

[全画面一覧](scene05_telop_overview_v1.png)。画面5は原画像、画面8は2種類なので一覧は13枠。制作時にmanifestの12画面の順序・パス・画像サイズを確認し、原画像のSHA-256が制作前後で一致することを確認した。テロップ付き画像は2026年12月12日に最終承認済み。画面8の2種類の表示時刻は音声承認後に設計する。
