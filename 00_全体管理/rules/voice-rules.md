# ANRYCAMPANY Voice Rules

Use this file before audio generation or narration reading edits.

## Speed

- Voice speed is fixed at 1.2x unless the user explicitly requests another speed.
- Do not change to 1.1x, normal speed, or any other speed without approval.

## Reading Substitutions

Use these substitutions in voice-only narration text. Image text may keep normal kanji or English.

- Before finalizing generated narration, check the VOICEVOX reading, accent, and intonation, then audition the WAV. Specify kana or adjust the VOICEVOX query when needed while keeping approved script text unchanged.
- Before synthesis, inspect the VOICEVOX kana reading for every narration segment against the intended meaning. If a reading is unfamiliar or uncertain, verify it before generating audio; ask the user when the intended reading cannot be determined reliably. Do not treat the engine's proposed reading as proof that it is correct.

- 骨密度: こつみつど
- 骨密度検査: こつみつど検査
- DXA: できさ
- 乳房: にゅうぼう
- 重なり: かさなり
- 値: あたい
- 方: かた
- 他にも: ほかにも
- 微調整: びちょうせい
- 増毛: ぞうもう
- 増毛パウダー: ぞうもうパウダー

For ambiguous or repeatedly misread words, use kana in the actual text passed to the voice engine from the first generation. If a word is still misread after one correction, avoid the problematic kanji/word in voice-only text and rewrite the spoken phrase while keeping the display text unchanged when appropriate.

## Pacing

- Use `。` for clear pauses.
- Avoid `？` when the engine stretches the ending too much; rewrite naturally.
- For contrast phrases, split with punctuation when needed.
- After narration ends, keep the final visual for 1.0 second with BGM only. Do not add a silent gap; let the BGM fade or end naturally after this tail.
