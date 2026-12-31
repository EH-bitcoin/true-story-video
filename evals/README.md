# Compare agents and releases / 跨客户端对照

Use a fresh conversation and a new working folder per case. Give the agent only the selected release, raw materials and the `prompt` from [cases.json](cases.json). Keep the checks and previous answers with the evaluator. For a no-skill baseline, give the same task and the same raw records without the workflow. For a tool-dependent demonstration, compare two installations with the same tools and inputs.

每个任务单开新会话。只发压缩包、原始材料和题目，不发判定条件。旧版、候选版和无 Skill 对照使用相同语言、预算和可用工具。单独记录哪些判断来自实听、哪些来自技术测量。不要在测试时调用收费合成或上传私人语音。

1. Test discovery with [ten positive and near-miss prompts](discovery.json) before naming the skill. Use one edition per session. Observe selection through client evidence if available. Otherwise record unknown. Explicit selection and accidental matching are separate measurements.
2. For the execution cases, explicitly select the intended edition and note the version, client, model, OS, tools, language, retry count and requested scope. Repeat uncertain cases in fresh contexts. Score each observable check as pass, fail or unknown and point to the output or command. Missing playback cannot count as a listening pass.
3. Report selection among expected uses and false activations among near misses separately, with numerators and known denominators. State the number of unknowns. Do not pool different cases into a viewer-quality or virality score.
4. Store redacted results outside the runtime skill. Exclude secrets, private media, identity-bearing paths and unlicensed recordings. Use the [result template](result.json). For blind performance comparisons, obtain permission to use each take and keep the script, speaker and model constant for single-factor tests.

For paired writing tests see the [five briefs, raw responses and ordering tool](blind/README.md). The [ten Chinese test prompts](TEST.zh-CN.md) are a separate set. Give one prompt to a fresh client, then collect the actual output. Never forward the answer key as part of the prompt.

## 直接发给同事的短任务

版本和校验码见[中文盲测卡](TEST.zh-CN.md)。十个任务可分别转发，听音题另附本地文件。

> 在一个空目录里试用这份 ZIP，打开其中的 SKILL.md。用本机素材做一部配中文字幕的阿波罗样片。只用交付 ZIP 重建，改一句字幕，再回读确认。告诉我第 324 帧的依据和你没法验证的内容。不要联网、付费、发布或覆盖旧文件。

Compare notes against [the source record](../skills/true-story-video-open/assets/apollo/CREDITS.md) and the [test boundaries](../COMPATIBILITY.md) only after the task.

## Check a moving render against a reference

A project can contain the right number of frames and still repeat the previous frame on a quick move. The source checkout includes [a local diagnostic](native_compare.py) for two aligned, equal-length exports. The skill ZIP can be used without this research tool.

```sh
python -B evals/test_native_compare.py
python -B evals/native_compare.py clean.mp4 native.mp4 --skip-band 0 360 154 192
```

This example excludes the bottom of the 108 × 192 luma grid for frames 0–359. Adjust it to your video. Compare the unmasked versions first if their graphics are identical. Supply repeated `--skip-band FIRST END TOP BOTTOM` only for known overlay differences. All ranges are zero based and end exclusive. Maximum 7,200 frames. Run on short local clips if memory is limited.

The report verifies dimensions and matching frame times, then checks whether a nearby image in the reference fits the export much better. A negative offset means the export resembles an earlier reference frame. The heuristic flags mean absolute errors above 1.8 grey levels when a neighbor within two frames cuts that error to less than 55%. Very low range frames are listed separately. These are review points. Validate the actual cut in context. Intentional holds, dissolves and alternate framing can confound it. No sound or subtitle judgment is made.

If a pattern recurs, inspect input rate, time base and source in-point. Try a short controlled offset inside one frame on a disposable project copy. Compare the first frame, fast move, adjacent cuts and the very end before keeping the change. Never apply a fixed offset to every job. A region skipped for comparison needs a separate check.

**中文**　先以同帧率的底片为参照，核对导出是否总跟前一帧更像。重点看运动段的周期性重复、首帧、剪点和末帧。第一次试改只导几秒，找到原因再导全片。比较时排除了字区，就要另看字幕。保留时间戳、人工标记和检查范围，不能用分数替代观看。
