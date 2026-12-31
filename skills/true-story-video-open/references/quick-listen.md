# A short listening decision · 旁白快审

**听众只需打开生成的 HTML。** 点 A、B 播放，必要时切到“带前后文”再播放。选 A、选 B、两个都不喜欢或交给 AI 决定，点“锁定并揭晓”。把揭晓后的**输入序号**或决定告诉助手，或导出记录。每次打开都会重新打乱，单独回复 A 或 B 容易对错版本。页面不会替你联系 AI。关闭或重新打乱前保存要留的记录。

**Open the prepared HTML directly.** Play both readings. Switch to “With context” to check the breath or turn, then play again. Choose A, B, neither or “Let AI decide” and lock the choice. Reply with the revealed **input number** or decision, or save the record before closing. A and B are randomized on each opening. The page never sends the decision.

## Prepare it for the listener

When listening is unavailable, mark **听感待核 / listening pending**. Use two authorized readings of the same tricky passage. Find the actual line on each recording separately. If only one take exists, share one useful excerpt and its original time. Never manufacture a second opinion by duplicating the take. Keep picture timing reversible.

Run [quick_listen.py](../scripts/quick_listen.py) from the skill folder with a trusted local FFmpeg. Replace both example windows with the line's actual start and exclusive end in decoded seconds.

```sh
python scripts/quick_listen.py take1.wav take2.wav --first 2.4 5.2 --second 3.0 6.1 --context 2 --comparison same_copy --out review.html
```

- Use `same_copy` for identical words, `rewritten` for a changed script or `unknown` when uncertain. With different words, compare overall preference. To isolate delivery, keep voice and model fixed too.
- Context defaults to two seconds on each side and stops at recording edges. Omit both windows for two complete short samples. The range switch appears only when extra audio exists. Each requested window including padding fits in 20 seconds. Longer takes need narrower ranges. Inputs are capped at 512 MiB each. The new HTML is at most 10 MiB.
- Keep the JSON report with the private input order. Give the listener the HTML alone. It contains the actual voices and source digests, even though paths, filenames and media tags are absent. Blinding is for ordinary playback. Share only with authorized listeners.
- [The empty player](../assets/listen.html) still accepts two short local files. It reveals their basenames after locking. A/B restart the active range. Space pauses or resumes playback. Seek on each waveform and pin each line separately. Level matching is approximate and affects playback only.

## Check the decision

The saved record freezes `choice`, notes at reveal, gain settings, comparison, pins and coverage. Later notes are separate. For a prepared pair compare each `input_index` and `source_sha256` with the report and original file. Check `pcm_sha256` against the prepared excerpt, raw stereo 44.1 kHz signed 16-bit little-endian PCM. For source seconds, add `source_start_sample` to each local line boundary (`line_start_sample`, `line_end_sample`), then divide by `sample_rate`. Pins and merged playback ranges use seconds from the **excerpt** start.

- `A` or `B` maps to `chosen_input`. `neither` sends the producer back to casting, script or delivery. `ai` delegates the choice without selecting a take. Keep any recommendation and its basis separate. The manual player also offers `X` for undecided.
- `played_seconds_before_reveal` counts the union of playback intervals. `line_played_seconds_before_reveal` counts only the overlap with the target line. Replays, seeks and post-reveal checks cannot inflate either figure. A record can have zero playback.
- `listening: "unverified"` means playback cannot prove attention, comprehension or natural delivery. Record a listener's actual observations and scope separately. An excerpt leaves the remainder of the dry take and the final mix pending.

核验时，用输入序号和原文件 SHA-256 对照本机报告。原声秒点等于片段起始样本加句内边界样本，再除以采样率。重复播放只算一次。选择“交给 AI 决定”仅表示委托。收到“两个都不喜欢”就重审稿件、选角或读法。片段偏好不能代替整条干声和成片听审。
