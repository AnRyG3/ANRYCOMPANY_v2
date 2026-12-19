# ANRYCAMPANY Posting Info Rules

Use this file when creating or updating posting notes.

- Use Japanese text.
- Match nearby posting notes when readable.
- Keep descriptions calm and practical.
- In titles and descriptions, naturally include the examination, item, situation, or action using words a patient or family member is likely to search. Do not stuff keywords or make the wording unnatural.
- End with a save/check CTA when suitable.
- Do not include `#ANRYCAMPANY` in hashtags.
- Keep hashtags to only the necessary tags. Default to 6-8 tags, and do not exceed 10 unless the user explicitly asks.
- Choose hashtags from: main exam/topic, patient concern, clinical category, audience intent, and `#診療放射線技師`. Avoid broad filler or duplicate-meaning tags.
- When a final video is approved with phrases such as "動画OK", "これでOK", or "採用", present posting title, description, and hashtags in chat unless it is unclear whether the approval is for the official final file.
- After final-video approval, place a copy of the approved MP4 in `01_ショート動画_リール_YouTubeShorts/インスタ完成形/`. Check that the destination does not already exist, then verify the copy matches the source. Keep the working file in `reel_assets/`.
- Save the posting note in `ANRYCAMPANY/投稿情報/` and record the `インスタ完成形` path as `完成動画`. Do not mark a post as scheduled or published without a confirmed schedule or URL.

## Required Fields

```markdown
# {video_title}

## 公開情報

- 公開予約: YYYY-MM-DD HH:MM
- YouTube Shorts: {url}
- 状態: 公開予約済み

## 投稿タイトル

{posting_title}

## 動画タイトル

{video_title}

## 説明文

{description}

## ハッシュタグ

#{tag1} #{tag2} ...

## 素材

- 完成動画: `{absolute_final_video_path}`
- 素材フォルダ: `{absolute_asset_folder}`

## メモ

- シリーズ名または本数
- 最終構成: {image_count}枚、{duration}秒
- 音声読み: {important_readings}
- 修正履歴で重要なもの
```
