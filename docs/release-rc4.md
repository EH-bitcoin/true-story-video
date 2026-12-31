# True Story Video Open · 2.0.0-rc.4

Local release candidate. Nothing in this checkout publishes an episode. [中文试用](../skills/true-story-video-open/START-HERE.zh-CN.md) · [English quick start](../skills/true-story-video-open/START-HERE.md) · [Tested scope](../tests/RC4-VERIFICATION.md)

## Which archive?

| Use | Archive | Top-level directory |
|---|---|---|
| Fresh client, file-reading agent, comparison on another computer | `true-story-video-open-2.0.0-rc.4.zip` | `true-story-video-open` |
| Keep an existing installation, invoke this preview by name | `true-story-video-open-rc4-2.0.0-rc.4.zip` | `true-story-video-open-rc4` |

Choose one. Verify the matching line in SHA256SUMS.txt. Extract into a fresh directory. Open SKILL.md and confirm metadata.version. A file-reading agent can use that path directly. For a client that supports local skills, place the whole single folder under its skills directory and restart discovery if needed. The preview is explicit in Codex. No automatic selection is assumed in other clients.

```text
$true-story-video-open-rc4 给我做一部看完会想讲给朋友听的真事短片，题材你选，另交能自己修改的帧驭 Pro 工程。
```

Without a voice service, the shipped Apollo and paper log examples still run with a supported FFmpeg. No account or remote processing is required for the two exercises. Text-only work needs neither codec nor Python. Having a codec does not establish access to actual hearing, motion or a native editor.

## Upgrade and rollback

Keep RC.3 and its projects together. Run each candidate in a new output directory. Use the alias or a direct path, never overlay one skill directory onto another. To switch back, deselect the preview and open the original skill or its saved alias in a new task. Restore the saved project copy if needed. No preference or credential migration is required.

No conversion of `alignment/1`, `timeline/1`, `voice-edit/1`, `evidence/1`, `cut/1` or `edit-pack/1`. The shot plan is an optional input to an experiment. It does not replace a timeline or a native project. Older tools need the exported plates, not these new authoring inputs.

## 本机发行说明

- 第一次用，选标准包。已有旧版，优先选并行包，在新会话点名 `$true-story-video-open-rc4`。其他客户端可以直接指定解压目录里的 SKILL.md，核对 2.0.0-rc.4。
- 只做配音或诊断可直接说范围。用本机已有资源先做，预算、对外传输、安装与发布分别处理。个人偏好默认关闭，长期备注只在用户明确要求时写到包外。
- 需要回退时选回旧入口和旧工程副本。旧格式继续支持，新镜头方案只用于试拍。已有工程不会迁移，也不拿带用户素材的压缩包覆盖原件。
- 仓库保留历史案例。安装文件不含盲测答案、实战录音、私人配置或这次的原生工程。公开前单独核对素材权利、署名、音色许可及可选推广披露。

## Local maintainer check

Build in an empty output location. The preview is derived from the canonical allowlist. Only its entry, client settings and two quick starts differ. Both builders refuse existing destinations.

```sh
python -B tools/package_open.py dist/true-story-video-open-2.0.0-rc.4.zip
python -B tools/package_preview.py dist/true-story-video-open-rc4-2.0.0-rc.4.zip
python -B -m unittest discover -s tests -v
python -B tools/test_extended.py
python -B evals/test_native_compare.py
```

[Check for repeated frames](../evals/README.md) · [Contributing](../CONTRIBUTING.md) · [Privacy](../SECURITY.md) · [Source notices for audio](../skills/true-story-video-open/assets/apollo/CREDITS.md) · [Photograph](../skills/true-story-video-open/assets/logbook/CREDITS.md) · [Test prompts](../evals/TEST.zh-CN.md)
