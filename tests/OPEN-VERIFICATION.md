# Open 2.0.0-rc.2 · release verification / 版本验证

**验证对象**　`true-story-video-open-2.0.0-rc.2.zip`，571,749 字节，62 个文件。Windows 两次打包、Linux 重新打包得到了同一 SHA-256。逐文件比对源码、解压内容及新安装目录也相符。

```text
e8e5328c5fa349ad9143e1c8264276e8e78850ab85e78d2439f0d88cd8d1f20a
```

## Local runs, 17 December 2026

The suite includes earlier editions' format regressions. The counts below are per environment. Do not sum them as independent features.

| Host | Python | FFmpeg | Passed | Skipped | Failed |
|---|---|---|---:|---:|---:|
| Windows x64, expanded | 3.10.11 | 9.0.2 | 49 | 0 | 0 |
| Windows x64 | 3.8.20 | 9.0.2 | 46 | 3 | 0 |
| Windows x64 | 3.12.16 | 9.0.2 | 46 | 3 | 0 |
| Windows x64 | 3.14.11 | 9.0.2 | 46 | 3 | 0 |
| Linux x86-64, isolated container | 3.8.20 | 4.2.2 | 46 | 3 | 0 |
| Linux x86-64, isolated container | 3.12.16 | 7.0.2 | 46 | 3 | 0 |

The three optional tests cover real browser interaction, Draft 2020-12 schemas and OpenTimelineIO deserialization. Windows 3.10 ran them with Chrome 159, Playwright 1.59.0, jsonschema 4.26.0 and OpenTimelineIO 0.18.1. The separate extended runner repeated seven of the tests with zero skips. Test environments used a local binary, an explicit executable or imageio-ffmpeg. No cloud speech account was used.

- **Discovery.** The installed folder passed the Codex skill-creator validator and the [Agent Skills reference implementation](https://github.com/agentskills/agentskills/tree/083021e2be457a9b6679148719c1f6074f0ad975e/skills-ref). The reference implementation read the name and emitted the discovery prompt. Automatic selection by different assistants remains an [evaluation task](../evals/README.md).
- **Installation.** The final ZIP was extracted into an empty directory. The new installation used its own name. The Windows media run used `python -I -S` and an explicit FFmpeg path from outside the skill directory. The Linux 3.12 run used the same ZIP in a path containing both spaces and Chinese characters with networking disabled.
- **Media.** The Windows Chinese-caption sample decoded to 360 frames at 24 fps, 720 × 1280, 15 s. Audio started at 0 and ended at 15 s with no detected timestamp jump. Review found 11 Chinese cues with no overlap, peak 7.2 characters/s, one line and 18 characters per line. FFmpeg measured −14.9 LUFS integrated and −5.1 dBTP on this export. These measurements describe one file. They are not distribution targets or proof of a natural performance.
- **Handoff.** The matching ZIP contained 22 entries. Pair validation and evidence lookup at frame 324 passed. Windows rebuilt the alternate language. In the Linux run the original output folder was moved out of the way. Only the edit ZIP and a revised SRT were supplied for the recut. Reading the resulting MP4 recovered the new ninth Chinese cue. Video and audio packet hashes matched before and after. The silent, caption-free rebuild also passed.
- **Regression coverage.** A master gap, malformed deflate data, stale sources, a missing promised pause, fabricated recipe data and an unlinked claim are among the negative cases. On FFmpeg 4.2 the legacy decimal timestamp loses precision. The V1 test permits 0.0002 s error while requiring exactly 288 frames. V1 and RC.1 skill files remain unchanged. Open uses integer timestamps and stream time bases when available.
- **Trial feedback.** Two independent Codex contexts tried a pre-release build. The trials informed the offline source excerpt, subtitle language metadata and guidance for limited tool access. They do not represent a multi-vendor comparison or a blind rating of the final release.

## Reproduce

Use [the contributor setup](../CONTRIBUTING.md) in a fresh checkout. The extended run requires its optional readers and browser. Use fresh output paths.

```sh
python -B -m unittest discover -s tests -v
python -B tools/test_extended.py
python -B tools/package_open.py dist/local-check.zip
```

Extract the ZIP and follow [the English test](../skills/true-story-video-open/START-HERE.md) or [中文试用卡](../skills/true-story-video-open/START-HERE.zh-CN.md). Read [the credits](../skills/true-story-video-open/assets/apollo/CREDITS.md) before reusing the sample. For blind agent tests, send the ZIP and one prompt without this report.

## 实测边界

本地实测覆盖 Windows 和 Linux。macOS 仅配置了 CI，未在本机运行。不同客户端的自动触发、手机实机播放、付费音色生成和第三方剪辑软件原生导入均未验收。OTIO 已用独立读取库打开。示例底片中的图形和英文标题已烘焙，字幕与录音可替换。示例剪辑包不包含帧驭 Pro 工程。使用特定制作工具时，请按[兼容说明](../COMPATIBILITY.md)单独确认。
