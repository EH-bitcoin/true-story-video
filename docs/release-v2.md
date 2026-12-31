# True Story Video Open v2.0.0 · 安装与回退

[GitHub 正式版](https://github.com/EH-bitcoin/true-story-video/releases/tag/v2.0.0) · [标准包](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0/true-story-video.zip) · [并行包](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0/true-story-video-open-v2.zip) · [SHA-256](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0/SHA256SUMS.txt) · [更新日志](../CHANGELOG.md)

## 选一个包就够了

| 你现在的情况 | 文件 | 解压后的目录及 Codex 调用名 |
| --- | --- | --- |
| 首次安装，或从 v1.2.1 升级 | [true-story-video.zip](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0/true-story-video.zip) | `true-story-video` · `$true-story-video` |
| 保留 v1.2.1 与 2.0.0 两套 | [true-story-video-open-v2.zip](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0/true-story-video-open-v2.zip) | `true-story-video-open-v2` · `$true-story-video-open-v2` |

两个包使用相同的制作脚本、参考资料和示例。并行包有独立名称，在 Codex 里需要点名使用。GitHub 自动生成的 Source code 包含源码、测试和展示片，安装时选上表中的一份即可。

1. 解压到空目录，保留内部的整个技能文件夹。打开其中的 `SKILL.md`，核对 `metadata.version` 为 `2.0.0`。
2. 把整个文件夹放到客户端的技能目录，或在新会话里让 Agent 读取这份 `SKILL.md` 的完整路径。已有同名目录时先备份，避免把两版文件合在一起。
3. 试一句“帮我找个值得讲的真事，先写成一篇中文口播稿给我看，暂时不配音、不制作视频。”

也可以直接从项目目录安装标准版。

```sh
npx skills add EH-bitcoin/true-story-video --skill true-story-video
```

## 已经装过旧版

- **v1.2.1** 与 2.0.0 都用 `$true-story-video`。已有安装不会自动升级。先把旧版备份到客户端技能目录以外，再安装标准包。重新开启会话，让 Agent 读出实际加载的路径和版本号。若要两版共存，请保留旧版，另装并行包。
- **RC.6.1** 的标准入口是 `$true-story-video-open`，并行入口是 `$true-story-video-open-rc6`。升级后明确点名 `$true-story-video` 使用正式版。
- 回退时，在新会话中指定原来的入口，或从 [v1.2.1](https://github.com/EH-bitcoin/true-story-video/releases/tag/v1.2.1) 和 [RC.6.1](https://github.com/EH-bitcoin/true-story-video/releases/tag/v2.0.0-rc.6.1) 重新解压到独立目录。项目和本地选题记录无需转换。

[中文使用指南](../OPEN.zh-CN.md) · [兼容说明](../COMPATIBILITY.md) · [离线样片](../skills/true-story-video/START-HERE.zh-CN.md)

## Installation and rollback

Choose the [standard package](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0/true-story-video.zip) for a first install, or the [side-by-side build](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0/true-story-video-open-v2.zip) to keep an existing 1.x installation. Check the digest against [SHA256SUMS.txt](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0/SHA256SUMS.txt) and extract to a fresh directory. Keep the root folder intact. Install it in your agent’s skills directory or point the agent to its `SKILL.md`. Confirm version `2.0.0`.

Select `$true-story-video` for the standard build. Explicitly select `$true-story-video-open-v2` in Codex for the parallel build. Both ship the same scripts and assets. The parallel folder is distinct from the RC.6.1 alias. Back up the old directory outside the skill search path before upgrading. To roll back, restore the old directory and start a fresh session. The [1.x release](https://github.com/EH-bitcoin/true-story-video/releases/tag/v1.2.1) uses `$true-story-video`. Projects need no conversion.

[English guide](../OPEN.md) · [Build from source](../CONTRIBUTING.md) · [Compatibility](../COMPATIBILITY.md)
