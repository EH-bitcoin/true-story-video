# 更新日志 · Changelog

## 2026-12-31 · True Story Video v2.0.0 正式版

[下载正式版](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0/true-story-video.zip) · [GitHub Release](https://github.com/EH-bitcoin/true-story-video/releases/tag/v2.0.0) · [安装与回退](docs/release-v2.md) · [中文指南](OPEN.zh-CN.md) · [English guide](OPEN.md) · [与 v1.2.1 的代码差异](https://github.com/EH-bitcoin/true-story-video/compare/v1.2.1...v2.0.0)

**一句话就能开始。** 可以把选题交给 Agent，也可以直接给它一份资料或一篇写好的口播稿。想先听效果，说一句“只给我试读最难念的那段”。需要继续剪辑，说明要交付的工程格式。

> 用 $true-story-video 选一个真实故事，做一部中文旁白短片。先写稿试音，再按录音做画面，另交一份能导入帧驭的 Pro 工程。

### 安装与升级

| 需要 | 下载 | Codex 调用名 |
| --- | --- | --- |
| 首次安装，或从 1.x 升级 | [v2.0.0 标准包](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0/true-story-video.zip) | `$true-story-video` |
| 保留 1.x，同时使用 2.0 | [v2.0.0 并行包](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0/true-story-video-open-v2.zip) | `$true-story-video-open-v2` |
| 回退到历史版本 | [v1.2.1](https://github.com/EH-bitcoin/true-story-video/releases/download/v1.2.1/true-story-video.zip) | `$true-story-video` |

**从 1.x 升级**　调用名仍是 `$true-story-video`。本机旧版不会因 GitHub 发布自动升级。请先备份同名目录，再安装新版，在新会话确认 `SKILL.md` 的版本号为 `2.0.0`。

**从 RC.6.1 升级**　正式版沿用它的创作、渲染和检查逻辑。标准包从 `$true-story-video-open` 改回 `$true-story-video`。并行包使用独立的 `$true-story-video-open-v2`。项目和选题记录无需迁移。[校验值](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0/SHA256SUMS.txt) · [RC.6.1 存档](https://github.com/EH-bitcoin/true-story-video/releases/tag/v2.0.0-rc.6.1)

### 从 v1.2.1 升级，有哪些变化

原版已经支持先录旁白再定镜头时长、解包重建、实际试改和按需另交帧驭 Pro 工程。Open 把下面这些决定提到具体的创作步骤里。

| 碰到的情况 | Open 会怎么做 |
| --- | --- |
| 总选到同一个故事 | 先从原始材料找线索，定题前再比对事件和发现。换标题仍是同一件事就换题，确有独立发现可以保留。默认只用本次能看到的记录，跨会话查重需要你提供或授权题目记录。[查重范围](skills/true-story-video/references/topics.md) |
| 中文稿听起来像在卖关子 | 去掉断行，把别扭的句子连着上下文读。缺了前因就改上句，停顿有笑点就保留。只委托润色时，尊重原句、引语和指定范围。[口播改稿](skills/true-story-video/references/chinese-spoken.md) |
| 旁白念得僵，反复重录也不对 | 用难句试音，必要时盲听两种读法。文字别扭就回到文稿，干声正常就先查剪点和混音。没法实际回听时提供可播放片段，标明听感待核。支持已有录音，不锁定 Yui 或云服务。[试听](skills/true-story-video/references/quick-listen.md) |
| 画面只是在复述旁白 | 在最容易拍平的一幕换视角。比如夜间搜救，可以直接切到飞机，也能先让观众在黑暗里找红灯。可以固定同一句录音，只换画面比较效果。[试拍与对照](skills/true-story-video/references/shot-tests.md) |
| 想知道这一帧的说法从哪来 | 用证据表把帧号、具体论断和原始记录连起来，区分观察、转述、推断和假设。脚本能查对应关系，史料是否支持结论仍需核实。[证据索引](skills/true-story-video/references/evidence.md) |
| 剪辑包能打开，但内容对不上 | 脚本从 ZIP 单独重建，逐帧比画面、分段比混音、逐条比对第一轨软字幕。另做一次改字或静音测试。帧驭工程仍需在目标工具中重开、试改、复渲。[剪辑包验收](skills/true-story-video/references/edit-pack.md) · [帧驭 Pro](skills/true-story-video/references/motionharness.md) |

[查看两版的执行路径](https://eh-bitcoin.github.io/true-story-video/docs/media/agent-flow-rc61.html) · [高清 PNG](docs/media/agent-flow-rc61.png) · [矢量图](docs/media/agent-flow-rc61.svg) · [可编辑流程图](docs/media/agent-flow-rc61.drawio)

流程图记录了 v1.2.1 和 RC.6.1 的创作流程，v2.0.0 沿用后者。图中以“自选一个真实故事，制作一部中文旁白短片”为例。原版画出 4 个判断点和 3 条回退路径，Open 画出 11 个判断点和 12 条回退路径。数字只描述这个例子。用户只要文稿时，交稿就结束。

### 实测能发现哪些交付错误

同一条 15 秒、360 帧的样片，主片不变，每次只换剪辑包里的一项并更新校验值。这组实测来自 v1.2.1 与 RC.6.1，正式版沿用同一检查逻辑。下表比较两个版本的 `check_edit_pack.py`，人工复核另算。

| 改动 | v1.2.1 脚本 | Open RC.6.1 脚本 |
| --- | --- | --- |
| 保持原样 | 通过 | 通过 |
| 底片反色 | 通过 | 失败，提示复查差异最大的第 65 帧 |
| 混音倒放 | 通过 | 失败，提示复查第 10 秒附近 |
| 第 2 条软字幕从“六。”改为“九。” | 通过 | 待复核，定位到 2.690 秒，未放行 |

检查器不会判断角标是否多余，也不能证明旁白自然。时长检查失败时，新版仍能导出有效的抽帧点，并列出跳过的越界点。[配对检查原始结果](tests/rc61-pair-results.json) · [抽帧结果](tests/rc61-extract-results.json) · [复验方法](CONTRIBUTING.md)

### 画面上该留什么

例如，旁白已经交代了年份，插画也一眼能看出是手绘，画面顶部就不必再常驻一条横线、一串编号和“艺术示意”。

- 做决定时先关掉标记和底板，连看前后两个镜头。去掉以后丢了线索、节奏、笑点或作者指定的视觉设计，就保留。必要的字幕、来源、版权说明照常保留。
- 复原镜头如果可能被误认成现场实录，要在观众可能误解的地方说明。复用素材时检查片头、中段、结尾和接缝，避免旧标记随素材回到成片里。
- 随包的阿波罗 11 号示例只在开头介绍任务和日期。实测 360 帧中，从第 65 帧起顶部腾空，倒计时、实测间隔和来源还在各自需要的位置。这个帧号只适用于示例。

详见[画面标注的试验记录](tests/RC6-VERIFICATION.md)。

### 已知兼容问题

在 Windows 上测试的一份 FFmpeg 7.1 构建中，局部看片工具会拒绝时序不匹配的片段。相同测试在 FFmpeg 9.0.2 通过。[兼容说明](COMPATIBILITY.md)

### English summary

True Story Video Open v2.0.0 is the stable release. It retains the production workflow of RC.6.1 and updates the version, install names and documentation. [Install the standard ZIP](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0/true-story-video.zip) as `$true-story-video` or [use the side-by-side build](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0/true-story-video-open-v2.zip) as `$true-story-video-open-v2`. The standard skill shares its name with 1.x. Back up the existing folder before upgrading. Existing projects need no conversion.

Since v1.2.1, Open has added opt-in topic history, Mandarin editing in context, blind voice comparisons, shot tests using the same performance, frame-to-source evidence links and automated comparison of a ZIP rebuild against the master. In the 15-second fixture, both checkers passed the original pair. Open rejected the inverted picture and reversed mix, and flagged the edited second subtitle for review. See the [test data](tests/rc61-pair-results.json) and [compatibility notes](COMPATIBILITY.md).

---

## Development history

Earlier RC entries describe the development stages leading to v2.0.0.

## 2.0.0-rc.6.1 · Graphics in the frame

[预发布记录 / Archived prerelease](https://github.com/EH-bitcoin/true-story-video/releases/tag/v2.0.0-rc.6.1) · [当时的安装说明](docs/release-rc6.md)

- Skip automatic numbering, decorative headers and generic badges. Review inherited footage and any embedded previews. Keep purposeful typography, accessibility, required notices and room for visual invention.
- Distinguish a visibly drawn scene from a reconstruction that could be mistaken for evidence. The evidence map keeps its existing schema.
- The offline launch study introduces the mission and date once. The recorded countdown, animated graphics, measured interval and credits stay in view at the relevant beats.
- Both ZIPs keep the RC.6 entry names. [Compare versions or roll back](docs/release-rc6.md).

## 2.0.0-rc.6 · Visual direction

- Choose the moment a film can least afford to flatten. Try a different audience position before committing to software or a library of assets. Keep the stronger reading. Private taste stays optional.
- Draw one disposable question with `scripts/try_angle.py`. The script reads no film, account or preference data.
- Compare cuts offline with optional first-view notes before the reveal, a shared first soundtrack or silent copies. Existing review calls still use the source sound. No aesthetic score or automatic cuts.
- See the [release guide](docs/release-rc6.md) and [limits](tests/RC6-VERIFICATION.md).

## 2.0.0-rc.5.2 · Chinese narrative editing preview

- Give an author room to finish the thought. Revisit an awkward passage with its neighbors. Try a different lead-in or leave the words alone. Preserve the timing of a joke, a revealing aside, an abrupt change that pays off and the limits of the record.
- Separate text-only requests from recording and production. Move writing drills out of the author’s path. Discovery, opt-in history, media and archive formats stay compatible with RC.5.1.
- Compare first drafts in two anonymous reading orders with a local [evaluation helper](evals/narrative.zh-CN.md), distributed only with source. Check [what was tested](tests/RC5-2-VERIFICATION.md) before adopting this preview. See [installation and rollback](docs/release-rc5-2.md).

## 2.0.0-rc.5.1 · Chinese script editing

- Bring Chinese editing into initial writing, script-only revisions, pitch copy and silent titles. Check whether an apparent repetition adds meaning before changing it. Preserve the speaker's voice, quoted words and limits on factual claims.
- Revisit the transition in plain text before requesting another performance. Keep translation, catalogue and reservation behavior unchanged.
- Editorial influence from [Humanizer-zh](https://github.com/op7418/Humanizer-zh/blob/main/SKILL.md). New wording and practice passages for documentary narration. No separate installation, term blacklist or automated author score.
- [Test scope and trial briefs](tests/RC5-1-VERIFICATION.md) · [Side-by-side installation](docs/release-rc5-1.md)

## 2.0.0-rc.5 · Finding the next story

- Open a catalogue without a predetermined answer, keep examples optional and check earlier deliveries after discovery. One unusually good find can carry the decision.
- Optional local draws from a supplied index. No network calls. No automatic ranking or feedback inference.
- An opt-in, account-scoped event register for comparison, reservation, adaptation, stage history, corrections, transfer and withdrawal. Conservative textual matching with review of ambiguous records and explicit limits across languages and storage locations.
- Independent preview installation and tests of interrupted handoff, simultaneous reservations, revoked consent, false positives and translated aliases. See [tested scope](tests/RC5-VERIFICATION.md).

## 2.0.0-rc.4 · Hear the sentence, try the shot

- A one-sentence brief, scope-aware handoff, real capability checks and four optional production depths. Casting follows the story. Personal taste is opt-in, local and outside the package.
- Two selected passages can travel in one offline audition with original-sample offsets, matching context, anonymized choices and an exportable decision. Playback alone proves no human verdict.
- New local shot planner for photographs, layered art and video plates with optional guide audio. One or two timed moments can be compared in a private first-view page. Compare speech against a clean alternative before cutting it.
- Preserve the six existing exchange schemas. The canonical and explicit preview archives share scripts and media. [Installation and recovery](docs/release-rc4.md) · [Local checks and field results](tests/RC4-VERIFICATION.md).

## 2.0.0-rc.3 · Story direction and proof of reconstruction

- New story, visual and sound direction. Choose the narrator by brief, audition hard lines, let the record carry the wit, keep a film silent when it benefits and close on something the viewer can verify.
- Two standalone, offline studies. The logbook film adds editable framing and timing, bilingual artwork, switchable captions and a separate plate without type. See [the first run](skills/true-story-video/START-HERE.md).
- The local listening page adds independent line markers, same/different copy notes and unique playback duration. The player snapshots decisions at reveal. The broken headphone path is fixed. Browser checks include the console.
- Explicit provider labels and optional custom controls travel to pack verification. More informative loudness errors preserve extracted frames and other measurements. Corrected language-list handling, consistent rational frame rates, English navigation and selective ZIP compression.
- A valid digest can accompany a wrong asset. The checker now separates integrity, actual reconstruction and comparison. Test primary picture content, display aspect, the first mix and first embedded text subtitle independently. Review-only builds keep a nonzero exit code.
- Existing data format identifiers are retained. Use a canonical fraction such as `24/1` instead of `24/01`. Some previously accepted pairs can require review or fail now. Preserve earlier releases and outputs. RC.2 is still available at its own tag. The new [explicit preview](tools/install_preview.py) can coexist with it.

See [the comparison](evals/blind/README.md), [technical checks](tests/RC3-VERIFICATION.md) and [remaining limits](COMPATIBILITY.md).

## 2.0.0-rc.2 · True Story Video Open

Install `true-story-video-open` alongside `true-story-video` and `true-story-video-v2`. This preview has a separate folder, ZIP, invocation and build tool. Existing installations and projects need no conversion. To roll back, select the previous name. To remove only the preview, remove only the new installation folder after saving work elsewhere.

- The shared workflow now routes by scope, language and available tools. An existing human take and a silent film are first-class paths. Yui and MotionHarness stay optional. English and Japanese guidance accompany the Mandarin material.
- New tools cover local capability discovery, alignment conversion, sample edits, loudness, evidence links, OTIO, archive assembly, rebuild and an offline Apollo lesson. The lesson uses an attributed NASA recording. It does not include personal narration or make service calls.
- Technical reports use UTF-8 JSON with a warning count. FPS supports positive fractional strings. Valid marker images remain available after other checks fail. Partial timing briefs can compare known frame edges without inventing missing bounds.
- ZIP review checks the master audio timestamps, exposes overlapping subtitles, reports malformed input as JSON and can compare explicitly declared silence and sample edits to the isolated output. The new pack builder hashes indexed assets. Old unversioned manifests remain readable. A previously unnoticed gap or wrong asset may now fail verification.
- The blind player works in Chinese and English. A reveal records the chosen file, timestamp and level-match state. Browser playback denial is recoverable.
- Six versioned interchange schemas, focused local tests and evaluation briefs accompany the release. See [compatibility](COMPATIBILITY.md) for limits.

## Historical comparison

See the [archived Mandarin RC.1 instructions](tests/fixtures/rc1/SKILL.md.in) and [v1.2.1 release](https://github.com/EH-bitcoin/true-story-video/releases/tag/v1.2.1) for historical versions. The main branch now installs v2.0.0 under the original skill name.
