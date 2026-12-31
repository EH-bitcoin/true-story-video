# RC.3 release verification · 2.0.0-rc.3

[中文试用卡](../skills/true-story-video-open/START-HERE.zh-CN.md) · [五题盲读与局限](../evals/blind/README.md) · [Release notes](../CHANGELOG.md) · [RC.2 record](OPEN-VERIFICATION.md)

## 可以核对的交付物

`true-story-video-open-2.0.0-rc.3.zip` 应为 **1,268,494 字节**，SHA-256 为

`5a1528744480b985062585a0e60de7e1dde5e27811e91f57da141c71eb55f1be`

2026-12-19 本地核对。两套 Linux 和四套 Windows 运行环境均完成测试。Windows 3.10 的 79 项全过，另五套各通过 76 项、跳过同三项可选检查。表中的次数包含旧版回归。离线样片与剪辑包的技术验证独立于观众评价。试听、盲读与历史素材的使用边界见下文。

| 本地样片 | 时长与比较范围 | 从配对 ZIP 独立重建的结果 |
|---|---|---|
| 倒数到零的时候 | 15 秒，720 × 1280，24 fps | 360 帧一致。双声道各 720,000 个采样，误差为零。首轨 11 条软字幕通过。 |
| 还真找着一只 | 19 秒，720 × 1280，24 fps | 456 帧一致。无音轨，5 条软字幕通过。仅此片增加首镜时长的另一版也通过 468 帧核验。 |
| 地球这头 | 23 秒，1080 × 1920，24 fps | 552 帧一致。单声道 1,104,000 个采样，误差为零。首轨 12 条软字幕通过。此片为包外试作。 |

- **真改一句。** 把发射片剪辑 ZIP 单独复制到空目录，解出中文字幕，把第 9 条的“所有发动机都在运转”改为“发动机全部在运转”，保留句末标点。用本机并行版和 `rebuild_cut.py --srt` 重建。FFmpeg 回读 SRT 只有这一行不同。另行输出视频 `framehash`，360 条时间及像素摘要一致。两条解码到 32 位浮点的音轨 SHA-256 都是 `3d3380b9ff29cf9dc8d04f218316d03e2211da2f75ca0a64e7d4e478df062bc8`。另用 `--caption-index 1` 换成英文，回读的 11 条字幕和时间与英文 SRT 一致。
- **真改一个镜头。** 从解压版执行日志样片。用素材副本把首镜从 72 帧延长到 84 帧。末镜从第 330 帧移到 342 帧，证据、OTIO 和第 2 至 5 条字幕一起后移半秒。两段中文分别从 365、380 帧移至 377、392 帧，均从零起算。另从剪辑包单改一行字幕并回读。检查两版末镜共 252 帧的三个纸面位置，三点均保持 RGB (237, 232, 214)。此检查针对开发中发现的灰色遮罩，不能代替逐镜审美判断。
- **实听有边界。** [导语与评审记录](../evals/blind/README.md)保留了早期读音和停顿的问题。试作[《地球这头》](../examples/radio/README.md)用本地合成普通话导语和档案原声，测得 −21.4 LUFS、−2.6 dBTP。数值只描述这份混音。对照稿的措辞也变了，不能单独推断语气或引擎优劣。未使用付费 TTS。跑马案例的 1,812 帧时间表仍如实提示 C19、C26 两处句中加空，分别为 5 和 6 帧。该案例未随包提供原始语音，不能据时间表宣称已听过。
- **看片与再剪。** 《地球这头》的中文入画版本用于试映，`radio.mp4` 与剪辑包绑定。两者分别检查。前两条样片可从安装包离线生成，第三条的相机、着色器和制作说明在源码仓库，需额外素材与图形环境。三条试片和两张网页可独立交给本机使用者。盲评时只发一份技能 ZIP 和一道题，保留答案与试片。

## Repeatable checks

Run from this checkout in a new working directory for outputs. Use a fresh file name for each archive. The canonical package has a single `true-story-video-open/` root. It contains 73 allowlisted files, 70 deflated entries and three source assets stored directly. All 127 local Markdown references resolved within that root. The Windows source, standalone archive and independently extracted copy matched byte for byte. Both network-disabled Linux builds produced the same ZIP digest shown above.

```sh
python -B tools/package_open.py candidate.zip
python -B -m unittest discover -s tests -v
python -B tools/test_extended.py
python -B evals/blind/check_reader.py
```

The first two commands exercise packaging and the main regression suite. The third requires the optional browser, schema and OTIO dependencies. The fourth is a separate browser check for the source-tree reader. Set `TEST_CHROME` to a suitable browser executable when using an existing Chrome installation. For hands-on tests after extraction, run the [English guide](../skills/true-story-video-open/START-HERE.md) or the [eight agent tasks](../evals/TEST.zh-CN.md).

### Local matrix

| Host or container | CPython | FFmpeg | Passed | Skipped |
|---|---|---|---:|---:|
| Windows x64 | 3.8.20 | 4.2.2 | 76 | 3 |
| Windows x64 | 3.10.11 | 9.0.2 | 79 | 0 |
| Windows x64 | 3.12.16 | 9.0.2 | 76 | 3 |
| Windows x64 | 3.14.11 | 9.0.2 | 76 | 3 |
| Linux x64, glibc | 3.8.20 | 4.2.2 | 76 | 3 |
| Linux x64, musl | 3.12.16 | 7.0.2 | 76 | 3 |

The three optional cases are Playwright playback, draft 2020-12 validation and independent OpenTimelineIO reading. All ran on Windows 3.10 with Playwright 1.59.0, jsonschema 4.26.0 and OpenTimelineIO 0.18.1. The extended suite repeated seven existing tests without skips. These are local runs on one workstation, including containers with `--network none`. They do not represent six independent machines or a hosted CI result.

### What the checks cover

- **Registration.** Agent Skills reference validation, metadata reading and prompt generation succeeded on the canonical tree, a path containing Chinese and a space, and the opt-in alias. The skill-creator validator passed on the standard and preview copies. The preview changes only `SKILL.md`, `agents/openai.yaml` and the two first-run guides. Its implicit invocation is disabled. The preview's doctor passed both demo requirements. An explicit call and successful parsing give no client-wide discovery rate.
- **Data and media.** Exercised explicit control labels, forbidden omissions, sample and frame clocks, rational rates, damaged input, unavailable measurements, failed contracts that still yield frames, stale audio, wrong media with updated digests, display geometry, compressed copies, plural subtitle tracks and intentionally different copies. A note on a review copy cannot override a hard failure. See [content tests](test_content.py), [partial reports](test_partial.py) and [the actual comparison](../skills/true-story-video-open/scripts/verify_content.py).
- **Offline work.** Ran the extracted tools under isolated Python with `-I -S` and a specified FFmpeg. Traced frame 324 to the record shot and its two timing claims. Checked the demo, real edit ZIP, rebuilt alternate, narration timeline and separate radio master. The reference documents distinguish range zero from a spoken cue.
- **Listening and reading.** Chrome tests covered the headphone SVG and console, local-only playback, separate phrase positions, locking and export. The [reader smoke test](../evals/blind/check_reader.py) also checks five decisions, alternate submissions, malformed or partial data, preserving an existing file and output JSON. It runs independently of the 79 cases. A local screening page was checked at widths 320, 390 and 1260 with the browser offline. All three edit downloads and the skill download matched the local files. Media links opened the intended files. The launcher uses the actual 11 translated cues in the edit ZIP. These are viewport tests in desktop Chrome.

### What remains open

The checks do not certify macOS, real phone playback, automatic skill selection in a given client, native editor import, a MotionHarness Pro render, real-world conversion rates or a preferred narrator. OTIO was read with its library. No Premiere, Resolve or Jianying import was inferred. No upload, account creation or public release was part of this check. Verify third-party media terms and actual performance before publishing. See [scope and compatibility](../COMPATIBILITY.md).
