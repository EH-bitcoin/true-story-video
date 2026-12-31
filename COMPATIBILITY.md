# Compatibility and test boundaries / 兼容边界

True Story Video Open 2.0.0 uses the RC.6.1 production workflow. See [CI results](https://github.com/EH-bitcoin/true-story-video/actions/workflows/verify.yml) for the platforms actually tested. See [RC.6 local tests](tests/RC6-VERIFICATION.md), [the writing update](tests/RC5-2-VERIFICATION.md) and [RC.5 validation](tests/RC5-VERIFICATION.md) for measured results.

| Mode | Required locally | Optional |
|---|---|---|
| Plan, script, audit a supplied record | Agent that reads the brief | Primary sources as permitted |
| Draw from a supplied catalogue or keep an optional register | Python 3.8+ standard library, SQLite for the register, one shared writable local file for concurrent use | A session or supplied list works without Python. No automatic history discovery or cloud sync |
| Validate time data or evidence, convert alignment, write OTIO | Python 3.8+ standard library | jsonschema and OpenTimelineIO for independent checks |
| Review, assemble, rebuild | Python and local FFmpeg with the needed codecs and filters | Explicit executable via `--ffmpeg` or installed imageio-ffmpeg |
| Apollo render | Sample folder, FFmpeg with libx264, MP3, AAC, mov_text, PNG and inspection filters | `--language zh` for Chinese soft captions |
| Logbook render | Credited photo, plates, FFmpeg with JPEG, PNG, perspective, overlay, H.264 and subtitle support | Pillow and a font only when re-typesetting the raster artwork |
| Local shot / first look | FFmpeg with libx264, timing filters, supported local media and an H.264/AAC browser for playback | [Sample plan, limits and event markers](skills/true-story-video/references/shot-tests.md) |
| Private notes | Explicit JSON path and consent, Python 3.8+ | Never loaded by discovery. The caller decides whether to read a permitted file. |
| Blind playback | A browser with Web Audio and two permitted local files | Chromium and Playwright for tests |
| Hosted TTS or native editor | User-selected account, local tool and permission as applicable | The Open skill ships guidance and interchange tools. It neither clones voices nor creates a cloud account. |

Check `doctor.py --require demo --require logbook` for prerequisites. Each demo is independent. The extra [radio study](examples/radio/README.md) is outside the standalone ZIP. It requires its own permitted local inputs and OpenGL to redraw the camera moves.

## Interchange boundaries

- [Voice formats](skills/true-story-video/references/formats.md) accept original character arrays and timed words or phrases. No ASR, auto-translation or invented word timings. One speaker per analysis lane. Choose constant-rate picture for frame contracts. Source seconds and sample positions remain separate.
- Assembly preserves the native sample rate for mono or stereo, supports non-overlapping cuts, fades and inserted space and writes float32 WAV. It does not time-stretch dialogue, denoise or mix layers. Keep a separately processed stem outside the optional sample-recipe equivalence check.
- [Pair checks](skills/true-story-video/references/edit-pack.md) compare one primary video, the first audio stream and the first embedded text subtitle with a new viewing copy. Frame changes, sample aspect ratio and dialogue timing matter. The audio test tolerates small compression differences. Inspect intentional overlays, additional streams, alternate languages, color rendering and subtitle styling separately.
- [OTIO](skills/true-story-video/references/editors.md) carries plate cuts, aligned layers and claim IDs. Captions travel as SRTs. An OTIO reader test does not certify a specific editor. A matching `.vmg` hash does not prove a Pro project opens.
- [Evidence maps](skills/true-story-video/references/evidence.md) validate links, locators and time bounds. Source credibility, attribution, consent and editorial judgment require human review.
- Standard input examples are checked offline. Service model availability and reproduction of a specific performance are outside the package test. Japanese direction is a writing guide, without a native performance evaluation.

## Reviewing a short excerpt

The Windows build of FFmpeg 7.1 bundled with imageio-ffmpeg 0.6.0 failed the excerpt timing check in `review_moment.py` during release testing. The same tests passed locally with FFmpeg 9.0.2. For this tool, try the verified binary with `--ffmpeg` and recheck the result. The tool rejects an excerpt if the exported frame count, timing or audio presence changes. The executable on PATH takes precedence over the Python fallback.

The optional topic register and local catalogue expect a direct filesystem path. Use the real parent directory if the temporary folder is an alias. Keep private records outside the skill.

## 中文

**局部看片遇到时间轴报错时**，先核对实际调用的 FFmpeg。Windows 下用 imageio-ffmpeg 0.6.0 随附的 FFmpeg 7.1 复现了片段时序检查失败。可通过 `--ffmpeg` 指定已验证的 FFmpeg 9.0.2 再试。选题库与本地目录清单要求使用真实路径，避开临时目录别名和符号链接。

只写稿无需 Python 或账号。时间数据与证据检查无需 FFmpeg。涉及音视频时先运行 `python scripts/doctor.py`。提示缺工具时列出缺项，继续能完成的部分。`status=passed` 表示请求的技术项目通过，请同时看 `warning_count`、`review_required` 和听审状态。

有声示例使用公开历史录音。字幕可开关，英文图形标题在画面中。交付包能在新目录换字幕、单听分轨和重建观看版。更换画面上的动画文字需要对应制作源文件。跨客户端自动触发、第三方剪辑软件实际导入和声音自然程度需要分别验证。
