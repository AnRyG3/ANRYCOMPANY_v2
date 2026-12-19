# SCENE 6 承認済みテロップ計画と確認用画像v1

## 単体MP4 v1の正式採用・制作完了

2026年12月12日、[SCENE 6単体MP4](scene06_telop_review_v1.mp4)を制作。同日、ユーザーが現状のまま正式承認し、正式採用・SCENE 6の制作完了を確定した。1920×1080、固定60fps、全2707フレーム、45.116667秒。承認済み表示時刻設計v1に従い、画面2のテロップは611フレーム、画面6は2345フレームから表示。全2707フレームのデコード結果を対応する表示画像と照合し、フレーム時刻が1/60秒間隔であることを検証。音声の元WAVとの相関は0.999956、末尾1秒は0.999952。[検証記録](scene06_review_validation_v1.json)を参照。

## 音声制作管理

2026年12月12日、台本v3のSCENE 6原文8文から[試聴用WAV v1](scene06_voice_preview_v1/scene06_mochiko_speed1p10_preview_v1.wav)を制作。2026年12月12日、ユーザーが音声v1を正式承認し、確定音声として採用。実測45.102秒（1,082,448サンプル、24kHz・16bit PCM・mono）。VOICEVOX「もち子さん」ノーマル、話速1.10、音高0、抑揚1、音量1、各文前後余白各0.10秒、文別WAV間の挿入無音0.45秒。原文と読みを照合済み。設定と文別実測値は[音声記録](scene06_voice_preview_v1/timing.json)に保存。

2026年12月12日、ユーザーが6画面のテロップ計画と以下のPNG6枚を正式承認。production_manifest.mdのSCENE 6 Approved Telop Framesに採用登録済み。

M PLUS Rounded 1c Bold、60px。主文色 #18324A、青強調 #0B5FA8。
白角丸背景は不透明度75%（8bit alpha 191）、角丸半径30px。中心X=960、Y=900。背景の上下端Y=850〜950。
出力1920×1080。原画像が異なるサイズの場合は全体をリサイズして配置。
背景入力はproduction_manifest.mdのSCENE 6採用原画像6枚を表示順に使用。生成前後の原画像SHA-256一致を確認。

| 画面 | 承認済み文言 | 青強調 | 採用原画像 | 正式採用PNG | 原寸 | 原画像SHA-256 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | スタッフが検査終了をお知らせ | 検査終了 | scene04_cut11_candidate_v1.png | [scene06_cut01_telop_preview_v1.png](scene06_cut01_telop_preview_v1.png) | (1920, 1080) | a1e1498035057845942d1abc80504dd11ac56360468adf839e3892bb2e882e7e |
| 2 | 案内があるまでそのままで | 案内があるまで | scene06_cut02_candidate_v3.png | [scene06_cut02_telop_preview_v1.png](scene06_cut02_telop_preview_v1.png) | (1672, 941) | cd8b014d93d3cf9b56990096e3540958561d9ba0002890a1aedca0b8feb9b3f0 |
| 3 | 必要に応じて着替えます | 必要に応じて | scene02_cut12_candidate_v1.png | [scene06_cut03_telop_preview_v1.png](scene06_cut03_telop_preview_v1.png) | (1920, 1080) | d5edb7db9baa0fce84aefb0301b1e2242257aac44e380e66541bdfee02b4aa66 |
| 4 | 特別な指示がなければ普段どおり | 普段どおり | scene06_cut04_candidate_v1.png | [scene06_cut04_telop_preview_v1.png](scene06_cut04_telop_preview_v1.png) | (1672, 941) | b6c1525f7e25dfa33d5b57657664e2aea2b96cf1b7a158cc5e863eb98eba6a31 |
| 5 | 撮影した画像は医師が確認 | 医師が確認 | scene06_cut05_candidate_v2.png | [scene06_cut05_telop_preview_v1.png](scene06_cut05_telop_preview_v1.png) | (1672, 941) | ae65a6672507d219ad5986c84891fa6ae95d48ae3407adf3bcb09a9b0cd847c4 |
| 6 | 結果を聞く日時と場所を確認 | 日時と場所 | scene04_cut10a_candidate_v1.png | [scene06_cut06_telop_preview_v1.png](scene06_cut06_telop_preview_v1.png) | (1920, 1080) | 91c499fe47930cd540e87226c5e1e9d367ed00e59b1058fc79611bbdf469eef8 |

画面5の実MRIデータは[出典と加工記録](scene06_cut05_source/出典と加工記録.md)と[加工記録JSON](scene06_cut05_source/加工記録.json)を参照。

2026年12月12日、ユーザーが[表示時刻設計v1](scene06_timing_plan_v1_pending.md)を正式承認。固定60fps、全2707フレーム、45.116667秒。
