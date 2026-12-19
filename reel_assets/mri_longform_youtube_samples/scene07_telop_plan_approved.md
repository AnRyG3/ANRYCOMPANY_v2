# SCENE 7 承認済みテロップ計画v1・確認用画像

## 現行採用動画・黒画面3.000秒

2026年12月13日、ユーザーが[SCENE 7修正版v2](scene07_telop_review_v2.mp4)を正式承認。現行採用版は33.650秒・2,019フレーム、1920×1080・固定60fps。画面7は1839〜2018フレームの全面黒3.000秒・180フレーム。画面1〜6、テロップ、音声はv1のまま維持する。旧版v1は正式採用対象から外し、下記の記録は制作履歴とする。全編の現行採用版は[全編修正版v2](mri_longform_full_preview_20261213_v2.mp4)。最終仕様は[manifest](production_manifest.md)を参照する。

## 単体MP4 v1の正式採用記録（履歴）

2026年12月12日、ユーザーが[scene07_telop_review_v1.mp4](scene07_telop_review_v1.mp4)を現状のまま正式承認。SCENE 7を正式採用・制作完了とし、全7 SCENEの単体動画制作完了を確定した。確定尺36.650秒、1920×1080、固定60fps、全2199フレーム。最後の全面黒6.0秒（360フレーム）を含む。manifestにも反映済み。下記の承認待ち記載は制作時点の履歴とし、現在の状態は正式承認済み。SCENE 1〜6の変更・再制作・再検証は行っていない。全編結合は未着手であり、今回も行わない。

2026年12月12日、ユーザーが[表示時刻設計v1](scene07_timing_plan_v1_pending.md)を正式承認。同日、[単体確認用MP4 v1](scene07_telop_review_v1.mp4)を制作。実測36.650秒、1920×1080、固定60fps、2199フレーム。最後の黒画面は6.0秒・360フレーム。全フレームの読み戻しで切替・黒画面・フレーム時刻を確認し、音声末尾まで元WAVとの一致を確認。[検証記録](scene07_review_validation_v1.json)を参照。MP4は正式採用前の承認待ち。全編結合は行っていない。以降の未着手・承認待ち記載は各工程時点の履歴とする。

2026年12月12日、ユーザーがテロップ計画案v1と以下のテロップ付きPNG5枚を正式承認。現状のまま正式採用し、manifestに記録済み。

M PLUS Rounded 1c Bold、60px、主文色 #18324A、青強調 #0B5FA8。白角丸背景75%（alpha 191）、角丸半径30px、中心X=960・Y=900、背景上下端Y=850〜950。出力1920×1080。
manifestの画面1〜5の元画像を直接参照。原画像は変更せず、制作前後のSHA-256一致を確認。

| 画面 | 承認済み文言 | 青強調 | 元画像 | 正式採用PNG | 原画像SHA-256 |
| --- | --- | --- | --- | --- | --- |
| 7-1 | はじめての単純MRI検査 | 単純MRI検査 | scene01_cut07_candidate_v1.png | [scene07_cut01_telop_preview_v1.png](scene07_cut01_telop_preview_v1.png) | 98f934eb419c3aef21396cf5a834cebc417befcfe6752ecd4953d1647104e79e |
| 7-2 | 事前の安全確認が大切 | 安全確認 | scene02_cut03_candidate_v1.png | [scene07_cut02_telop_preview_v1.png](scene07_cut02_telop_preview_v1.png) | c223ba9ba00be6a6c8fbc9e1bbe8bcce95a0a704f4549227fad979fa6521b7e1 |
| 7-3 | できるだけ体を動かさない | 体を動かさない | scene04_cut03_candidate_v1.png | [scene07_cut03_telop_preview_v1.png](scene07_cut03_telop_preview_v1.png) | d9c062798ebec57a054397eff9aadb876e2cba545f24c982d2b73724d43d4141 |
| 7-4 | 心配なことはスタッフに相談 | スタッフに相談 | scene02_cut15_candidate_v1.png | [scene07_cut04_telop_preview_v1.png](scene07_cut04_telop_preview_v1.png) | 75f0a7fdb72832cab3e960ed045d54c900f2be1e125b0939271508af775dfa38 |
| 7-5 | 正しく知ることが安心への第一歩 | 安心への第一歩 | scene01_cut04_candidate_v1.png | [scene07_cut05_telop_preview_v1.png](scene07_cut05_telop_preview_v1.png) | f3d1d9f94d759eef2a304e55cc38f8cc22fa12815579d54666d9e1f35e2595f5 |

画面6は採用済みエンドカード内の既存文字を使用。画面7は全面黒6.0秒（360フレーム）・テロップなし。両画面は変更していない。
SCENE 1〜6は変更・再検証していない。

## 正式採用音声v1

2026年12月12日、ユーザーが音声v1を正式承認。下記の制作時の承認待ち状態を更新し、WAVを現状のまま正式採用する。[表示時刻設計案v1](scene07_timing_plan_v1_pending.md)は承認待ち。動画制作・全編結合は未着手。

2026年12月12日、承認済み台本v3のSCENE 7原文5文から[試聴用WAV v1](scene07_voice_preview_v1/scene07_mochiko_speed1p10_preview_v1.wav)を制作。実測30.642667秒（735,424サンプル、24kHz・16bit PCM・mono）。VOICEVOX「もち子さん」ノーマル、話速1.10、音高0、抑揚1、音量1、各文前後余白各0.10秒、文別WAV間に0.45秒の無音を挿入。原文は変更せず、音声用の読み指定のみ「受ける方」を「受けるかた」とした。全5文のエンジン読みを確認し、出力WAVを読み戻してサンプル数を確認。[生成設定・文別実測記録](scene07_voice_preview_v1/timing.json)を参照。音声はユーザー試聴・承認待ち。表示時刻設計・動画制作は未着手。
