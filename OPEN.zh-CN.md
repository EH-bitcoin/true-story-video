# 真事短视频 Open

[仓库首页](README.zh-CN.md) · [2.0.0-rc.6.1](https://github.com/EH-bitcoin/true-story-video/releases/tag/v2.0.0-rc.6.1) · [English](OPEN.md) · [中文试用卡](skills/true-story-video-open/START-HERE.zh-CN.md) · [Agent 入口](skills/true-story-video-open/SKILL.md) · [版本记录](CHANGELOG.md)

**RC.6.1 的画面取舍**　不再为填空随手配上角标和横线。关掉一层连看两镜，若笑点、节奏或美感也跟着消失，就让它回来。[看看导演怎么选](skills/true-story-video-open/references/direction.zh-CN.md)。

**RC.6 的导演试验**　用同一句录音试不同画面，在答案前停住，听听观众以为发生了什么。遇到惯用镜头，可借一个问题改变视角。风格、镜头数量和媒介留给创作者。[看片方法](skills/true-story-video-open/references/shot-tests.md#first-impressions) · [独立复验](evals/direction.zh-CN.md)

从一张照片、一段采访、一次观测或一部已有的短片出发，做出能查到出处、能换配音、能继续剪辑的真实故事。

还没想好题目也能直接开口。让作者[去找一件值得讲的事](skills/true-story-video-open/references/discovery.md)，找到后再按[事件和发现核对旧题](skills/true-story-video-open/references/topics.md)。不设候选数量、题材配额或统一评分。默认不保存选题史。需要跨窗口核对时，可给一份简表，也可以自愿启用本地记录。

[![倒数到零时，火箭已经升空了吗？](docs/media/open-preview.png)](skills/true-story-video-open/assets/apollo/CREDITS.md)

随包的 15 秒样例用 NASA 发射录音和任务记录，演示怎样把听到的口令与实测数据分开。第二条是用一页原始日志做的 [19 秒无声片](skills/true-story-video-open/assets/logbook/CREDITS.md)。原件上的机智留给观众自己发现。两条都能离线重建。

## 试一段中文

> 帮我把这篇旁白改得像我自己说的。人名、年份、引文和没查清的地方都照原意留着。只给我正文。

这一版让作者先按自己的口吻把事讲完。遇到别扭的地方，连着前后几句[试着换个讲法](skills/true-story-video-open/references/chinese-spoken.md)，有时只需动上句。好稿可以原样交回。文字委托无需读录音说明。

想比较两个版本，可以试用[匿名对读](evals/narrative.zh-CN.md)。测试工具只在源码中提供。

## 先用一句话

> 给我做一部看完想讲给朋友听的真事短片，题材你选，做好以后我还想自己剪。

想先听旁白，就补一句“到试听为止”。需要帧驭，就说“另交帧驭 Pro 工程”。不指定声音时按这篇稿子选。未经许可，不上传私人素材、不付费、不安装新工具、不公开发布。

## 这次可以自己试什么

- **听两种读法。** [本地试听页](skills/true-story-video-open/references/quick-listen.md)能只听一句，也能带上前后文。先选再揭晓。没有听觉的客户端不能用波形替你判断自然度。
- **看同一刻的两种剪法。** [试拍和盲看](skills/true-story-video-open/references/shot-tests.md)可以从手边的照片、透明画层和短片开始，用真实录音对齐动作。先看整段，再对照字幕、动作、旁白各自在哪一帧出现。
- **决定哪里值得花力气。** [镜头怎么做](skills/true-story-video-open/references/visual-routes.md)列出不同方法的准备成本、容易失手的地方和可改范围。[制作选择](skills/true-story-video-open/references/production.md)按需要调整试写和试拍深度。个人偏好默认关闭，可单独保存、改正、停用或清除。

[预览版安装与回退方法](docs/release-rc6.md) · [实战与技术验证](tests/RC6-VERIFICATION.md) · [检查导出中的重复帧](evals/README.md)

## 先前的练习

先看[中文导演手记](skills/true-story-video-open/references/direction.zh-CN.md)，再看[画面和声音的选择](skills/true-story-video-open/references/craft.md)与[本地盲听](skills/true-story-video-open/assets/listen.html)。[五组同题对照](evals/blind/README.md)记录了新旧版各自失手的地方。仓库另有[《地球这头》制作源](examples/radio/README.md)，只有重绘这条额外试片需要图形环境和单独的素材。

要先自己盲读，在仓库根目录运行 `python evals/blind/make_reader.py 五题盲读.html`。打开生成的网页，先看匿名稿，选完五题再揭晓。也能[换成两份新答卷](evals/blind/README.md)。手机试映和盲读工具独立于安装包。

## 让另一个 Agent 测试

可直接转发[跨 Agent 试题](evals/TEST.zh-CN.md)中的一项。测试结束后对照[验证记录](tests/RC6-VERIFICATION.md)，区分本机技术通过、客户端自动触发和听感判断。

把 `true-story-video-open-2.0.0-rc.6.1.zip` 单独发给对方，或从这份源码中只复制 `skills/true-story-video-open` 整个目录。解压到新位置，RC.2 至 RC.6 与本版的标准目录名相同。请指定新解压的文件路径或另用客户端配置，在入口确认版本。也可以只读文件，不安装。请勿把带三版技能的完整仓库当作单个安装包。

> 请打开 true-story-video-open/SKILL.md 和 START-HERE.zh-CN.md。只用随包素材离线做一版阿波罗短片，给我带中文字幕的 MP4 和独立剪辑 ZIP。另起目录，用 ZIP 改一句字幕并验证生效。第 324 帧能追溯到哪份原始记录？请把实际验证的事项和还不确定的部分分开。不要联网、付费或覆盖原件。

Codex 中可以用 `$true-story-video-open` 点名。其他客户端按自己的方式选择技能，或直接提供文件路径。旧版 `true-story-video` 和上一候选版 `true-story-video-v2` 均保留。不同版本用独立会话测试。

希望在 Codex 并存时，直接解压并行包 `true-story-video-open-rc6-2.0.0-rc.6.1.zip` 到尚无该目录的技能位置。也可用标准包在源码仓库运行 `python tools/install_preview.py 压缩包路径 --parent 已有的技能父目录`。脚本先对照本仓库逐项检查压缩包，再新建 `true-story-video-open-rc6`，不会覆盖已有目录。新会话中用 `$true-story-video-open-rc6` 点名。仅调整预览入口、调用信息和两张试用卡。脚本与素材和标准包一致。

## 先跑一条

解压后在 `true-story-video-open` 内打开终端。只需 Python 3.8+ 和支持样例编解码器的 FFmpeg。每轮使用新输出目录。

```sh
python scripts/doctor.py --require demo
python scripts/render_demo.py ../demo-01 --language zh
python scripts/check_edit_pack.py ../demo-01/liftoff.mp4 ../demo-01/edit.zip
python scripts/rebuild_cut.py ../demo-01/edit.zip ../demo-01/alternate.mp4 --caption-index 1
python scripts/check_evidence.py ../demo-01/source/evidence.json --frame 324
python scripts/doctor.py --require logbook
python scripts/render_logbook.py ../page-01 --language zh
```

第一部主片是英文档案原声，画面内标题为英文，中文字幕可在播放器里开启。ZIP 包含中英字幕、底片、人声、原始录音、剪辑记录、证据表、署名和 OTIO。没有配音账号或帧驭也能完成样例。渲染命令专用于示范题材，真实委托由 Agent 根据材料另行设计和制作。

第二部用 `scene.json` 管取景、镜头帧数和补充字幕。把 `source/assets/logbook` 复制出来，改第一镜时长后用 `--assets 副本路径` 重渲。检查字幕和证据表是否一起移动。验收剪辑包时分开看素材完整性、独立重建、内容比对。字体、烧录文字、额外轨道和原生工程仍需实查。

## 用于自己的项目

| 现有材料 | 建议路线 |
|---|---|
| 档案、口述或选题 | [核对证据](skills/true-story-video-open/references/evidence.md)，保留观察、解释和争议的边界。只写稿时不生成声音。 |
| 普通话配音 | [口播改稿](skills/true-story-video-open/references/chinese-spoken.md) → [试音与补录](skills/true-story-video-open/references/voice-direction.md) → [按实录定剪点](skills/true-story-video-open/references/narration.md)。Yui 为按需参考。 |
| 自带录音或其他语音引擎 | [可接入的格式](skills/true-story-video-open/references/formats.md)包含逐字、逐词和短语时间。无时间戳可单查声音，缺失数据保留未知。 |
| 通用剪辑 | [剪辑 ZIP](skills/true-story-video-open/references/edit-pack.md) 可换字幕和分轨。[OTIO](skills/true-story-video-open/references/editors.md) 传递底片切点与音轨。 |
| 指定帧驭 | [Pro 工程](skills/true-story-video-open/references/motionharness.md) 作为独立文件另交，需实际解包、试改和复渲染。 |

[兼容性与实测边界](COMPATIBILITY.md) · [贡献指南](CONTRIBUTING.md) · [跨 Agent 测试题](evals/README.md) · [隐私与反馈](SECURITY.md) · [原版 Pro 指南](skills/true-story-video/references/motionharness.md) · [RC.1 对照卡](V2-TEST.zh-CN.md)

自有代码和说明采用 [MIT](LICENSE)。NASA 录音、排版和案例素材另见[来源与使用说明](skills/true-story-video-open/assets/apollo/CREDITS.md)。测试通过不代表史料、授权、表演或剪辑软件兼容性已由人工确认。
