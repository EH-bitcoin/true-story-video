# True Story Video

给 Agent 一份一手资料，让它把真事剪成一条可以核实的短纪录片。观众先看到疑问，再亲自找到答案所在的那一帧。

[成品展示](https://eh-bitcoin.github.io/true-story-video/?lang=zh#films) · [看日志短片](https://eh-bitcoin.github.io/true-story-video/?lang=zh) · [下载稳定版 v1.2.1](https://github.com/EH-bitcoin/true-story-video/releases/download/v1.2.1/true-story-video.zip) · [所有版本](https://github.com/EH-bitcoin/true-story-video/releases) · [English](README.md)

## 试用新版 Open RC.6.1

同一段旁白，先让观众看到整架飞机，还是让他们自己在夜空里找到一盏红灯？新版会挑出最值得试拍的片段，用同一段声音比较不同拍法。选题查重、中文改稿、难句试听和剪辑包复核也都有了独立工具或指南。

[下载 Open 标准包](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0-rc.6.1/true-story-video-open-2.0.0-rc.6.1.zip) · [并行测试包](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0-rc.6.1/true-story-video-open-rc6-2.0.0-rc.6.1.zip) · [中文更新日志](CHANGELOG.md) · [交互流程图](https://eh-bitcoin.github.io/true-story-video/docs/media/agent-flow-rc61.html) · [试用指南](OPEN.zh-CN.md)

```sh
npx skills add EH-bitcoin/true-story-video --skill true-story-video-open
```

> 用 $true-story-video-open 找一件值得讲的真事，做成中文旁白短片。先写稿试音，再按录音做画面，另交一份能导入帧驭的 Pro 工程。

这是 **2.0.0-rc.6.1 预览版**。第一次试用选标准包。已经装了其他 Open 版本、希望并排比较时，阅读[安装和回退说明](docs/release-rc6.md)。下方影片和稳定版用法继续保留。

[![哈佛 Mark II 工作日志的三个镜头。沿着 15:45 的记录，可以找到贴在纸上的飞蛾。](docs/media/logbook.gif)](https://eh-bitcoin.github.io/true-story-video/?lang=zh)

**你能在日志里找到那只虫吗？** 1947 年，哈佛 Mark II 团队把一只飞蛾贴进了工作日志。短片先给整页，再带你读 15:45 那一行。当时工程师已经用 *bug* 称呼机器故障。[看 12 秒成片](examples/logbook/film.mp4?raw=true) · [下载这条片的剪辑包](https://github.com/EH-bitcoin/true-story-video/releases/download/v1.1.0/logbook-edit-pack.zip) · [藏品记录与图像出处](examples/logbook/SOURCE.md)

## 成品展示

点击片名可播放或下载成片。三部短片都由 Yui 配普通话旁白，播放器可开启英文字幕。

| 成片 | 时长 | 片中可以看什么 |
| --- | --- | --- |
| [太阳记下的1021年（电影级精修版）](https://eh-bitcoin.github.io/true-story-video/?lang=zh#viking-1021) | 72.8 秒 | 从公元 993 年留下碳-14 印记的年轮往树皮数，还有 28 圈。三块纽芬兰古木，指向同一个砍伐年份。 [来源与署名](examples/viking-1021/SOURCE.md) |
| [最后一张，没传完（从容重制版）](https://eh-bitcoin.github.io/true-story-video/?lang=zh#dart) | 63.6 秒 | 末两次曝光相隔 0.963 秒。最后一行只传回一部分，原始数据留下了边界。 [来源与署名](examples/dart/SOURCE.md) |
| [谁推了死亡谷的石头（Yui 普通话版）](https://eh-bitcoin.github.io/true-story-video/?lang=zh#death-valley) | 47.6 秒 | 把四张原照对齐，上面两块石头停在原处，下面那块向右挪了。 [来源与署名](examples/death-valley/SOURCE.md) |

## 用稳定版 v1.2.1 做第一条片

在想使用这个 Skill 的项目目录中运行以下命令。

```sh
npx skills add EH-bitcoin/true-story-video --skill true-story-video
```

手动安装时，把发行包里的 `true-story-video` 整个目录解压到你的 Agent 所读取的技能目录。只支持附件的 Agent 也可以读取这个文件夹，从 `SKILL.md` 开始。只能输入文字时，直接复制中文指令即可。[下载 ZIP](https://github.com/EH-bitcoin/true-story-video/releases/latest/download/true-story-video.zip) · [中文指令](skills/true-story-video/START-HERE.zh-CN.md)

```text
用 $true-story-video，把哈佛 Mark II 的工作日志做成一条中文短片。
先让观众自己找飞蛾，再给他们看手写记录如何确认它的身份。
在同一个目录交付能播放的 MP4 和可重新剪辑的 ZIP，我先在本地审片。
```

通常会拿到两个文件。MP4 用来审片，剪辑 ZIP 用来换字幕、静音旁白或替换证据画面。包内有干净画面底片、本片实际使用的声音分轨、可编辑字幕、分镜、封面、证据素材和组装说明。明确只要脚本或只要 MP4 时，按所选范围交付。文字 Agent 可以交付逐镜台词和素材清单，并注明待完成的渲染步骤。检查工具需要 Python 3.8+ 和 FFmpeg。[剪辑包内容与验收方法](skills/true-story-video/references/edit-pack.md)

想接着用帧驭 Studio 剪，可以补一句「请另外交付帧驭（MotionHarness）Pro 可编辑工程」。这样会在 MP4 和剪辑 ZIP 旁多一份独立的 `.vmg`。你可以改字幕文字和入出点、调整证据镜头或单独静音一轨。Agent 交片时会写明重新打开工程后试改过什么。[帧驭工程交付与验收](skills/true-story-video/references/motionharness.md)

## 用仓库里的成片试跑

在仓库根目录运行以下命令。

```sh
python skills/true-story-video/scripts/review_cut.py examples/logbook/film.mp4 --contract examples/logbook/cut.json --srt examples/logbook/zh.srt
```

这条无声示例的结果是 **12 秒、288 帧、4 条中文字幕**。加 `--frames review-stills` 可以把标记时刻提取到新目录，亲自查看手写字和飞蛾的位置。画幅、帧率、时长、声音要求和复核时刻按每条片单独设置。不传配置文件也可以直接检查成片。[示例配置](examples/logbook/cut.json) · [验收容差](skills/true-story-video/references/edit-room.md#portability-and-tolerances)

| 你已经有的东西 | Agent 可以接着做什么 |
| --- | --- |
| 一件让人好奇的真事 | 找到一手记录，写出开头和揭晓镜头 |
| 已选定的开场 | 保留已选内容，补齐逐镜口播和画面 |
| 一条成片 | 解码检查，提取证据出现的真实帧 |
| 上线后的留存或分享数据 | 对准一个秒点提出改法，保留可比较的版本 |

包内分镜记录保留了帕克斯 85.12 秒原剪版的时间点。拍到的星系照片、望远镜的实测曲线和根据强度制成的声音各有出处。案例自带的时长和秒点只属于这条片。[查看分镜与证据](skills/true-story-video/assets/parkes.cut.json)

如果你发现一份值得拍的档案，欢迎带上一手链接、观众能看见的细节和图像使用条件来提选题。原创指令、代码和编排采用 MIT 许可。各片的“来源与署名”列有第三方图片和数据的使用条件。演示页字体 Instrument Serif 采用 SIL 开放字体许可。[参与方式](CONTRIBUTING.md) · [MIT 许可](LICENSE) · [日志馆藏图像说明](examples/logbook/SOURCE.md) · [字体许可](docs/media/fonts/OFL.txt)
