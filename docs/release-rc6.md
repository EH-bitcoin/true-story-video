# True Story Video Open · 2.0.0-rc.6.1

[Release / 更新日志](https://github.com/EH-bitcoin/true-story-video/releases/tag/v2.0.0-rc.6.1) · [标准包 / Standard](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0-rc.6.1/true-story-video-open-2.0.0-rc.6.1.zip) · [并行包 / Parallel](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0-rc.6.1/true-story-video-open-rc6-2.0.0-rc.6.1.zip) · [SHA-256](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0-rc.6.1/SHA256SUMS.txt) · [执行流程图](https://eh-bitcoin.github.io/true-story-video/docs/media/agent-flow-rc61.html)

第一次使用选标准包。解压后打开目录内的 `SKILL.md`，确认 `metadata.version` 为 `2.0.0-rc.6.1`。已安装稳定版 v1.2.1 的用户可以直接保留原版，它的调用名是 `$true-story-video`。

- 标准包用 `$true-story-video-open`。已有旧版 Open 标准包时，改用新目录或选并行包。
- 并行包用 `$true-story-video-open-rc6`，Codex 需要明确点名。两个包的脚本和素材相同。
- 如果客户端只支持文件读取，直接提供解压后的入口路径。GitHub 自动生成的 Source code 压缩包包含多版技能、测试和示例，安装时请选上面的一个 Skill 包。

**试一句**　请用这个 Skill 自己选一件真事，写一篇适合讲给朋友听的中文口播稿，先给我看正文。

## Installation

Choose one ZIP. Check it against SHA256SUMS.txt. Extract into a new directory, preserving its root folder.

| Use | Archive | Root |
|---|---|---|
| Canonical | true-story-video-open-2.0.0-rc.6.1.zip | true-story-video-open |
| Side by side | true-story-video-open-rc6-2.0.0-rc.6.1.zip | true-story-video-open-rc6 |

The preview can live alongside RC.5.2. RC.6 and RC.6.1 use the same preview name. Keep those two in separate locations or profiles. To roll back, point to a fresh extraction of the original RC.6 ZIP. Select `$true-story-video-open-rc6` explicitly in a new Codex session. In other clients give the absolute path to its SKILL.md. Confirm the version in the header. No changes to credentials, project formats, global settings, private taste or topic databases. To return to an earlier release select its original entry, for example `$true-story-video-open-rc5-2`. Keep both copies separate.

From a source checkout build with [the documented commands](../CONTRIBUTING.md). The opt-in installer takes the canonical ZIP from the same checkout. Its local comparison checks for a match, not the identity of a publisher.

RC.6.1 与 RC.6 的并行包同名，仍可与 RC.5.2 并存。比较或回退时，把原版包解压到另一目录，新开会话指定对应的 SKILL.md。不要把两个版本混在同一文件夹里。项目和选题库无需迁移。

[Try a cut](../skills/true-story-video-open/references/shot-tests.md#first-impressions) · [中文复验](../evals/direction.zh-CN.md) · [Measured limits](../tests/RC6-VERIFICATION.md) · [RC.5.2](release-rc5-2.md)
