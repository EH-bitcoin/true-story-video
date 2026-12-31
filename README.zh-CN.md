# True Story Video

把一份原始记录交给 Agent，或让它自己找一件值得讲的真事。先写口播、试读难句，再按录好的声音剪画面。拿到成片后，还可以自己接着改。

[下载 v2.0.0 正式版](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0/true-story-video.zip) · [更新日志](CHANGELOG.md) · [成品展示](https://eh-bitcoin.github.io/true-story-video/?lang=zh#films) · [使用指南](OPEN.zh-CN.md) · [English](README.md)

## 开始使用 True Story Video 2.0

同一段旁白，先让观众看到整架飞机，还是让他们自己在夜空里找到一盏红灯？新版会挑出最值得试拍的片段，用同一段声音比较不同拍法。选题查重、中文改稿、难句试听和剪辑包复核也都有了独立工具或指南。

解压标准包，保留 `true-story-video` 文件夹，交给能读取文件的 Agent 打开其中的 `SKILL.md`。也可在项目目录运行下面的安装命令。

```sh
npx skills add EH-bitcoin/true-story-video --skill true-story-video
```

> 用 $true-story-video 找一件值得讲的真事，做成中文旁白短片。先写稿试音，再按录音做画面，另交一份能导入帧驭的 Pro 工程。

**从 1.x 升级**　调用名仍是 `$true-story-video`。请先备份已有目录，再安装新版并核对 `SKILL.md` 中的版本号 `2.0.0`。想同时保留两版，选[并行安装包](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0/true-story-video-open-v2.zip)，明确调用 `$true-story-video-open-v2`。[安装与回退](docs/release-v2.md) · [执行流程对照](https://eh-bitcoin.github.io/true-story-video/docs/media/agent-flow-rc61.html) · [帧驭 Pro 工程](skills/true-story-video/references/motionharness.md)

[![哈佛 Mark II 工作日志的三个镜头。沿着 15:45 的记录，可以找到贴在纸上的飞蛾。](docs/media/logbook.gif)](https://eh-bitcoin.github.io/true-story-video/?lang=zh)

**你能在日志里找到那只虫吗？** 1947 年，哈佛 Mark II 团队把一只飞蛾贴进了工作日志。短片先给整页，再带你读 15:45 那一行。当时工程师已经用 *bug* 称呼机器故障。[看 12 秒成片](examples/logbook/film.mp4?raw=true) · [下载这条片的剪辑包](https://github.com/EH-bitcoin/true-story-video/releases/download/v1.1.0/logbook-edit-pack.zip) · [藏品记录与图像出处](examples/logbook/SOURCE.md)

## 成品展示

点击片名可播放或下载成片。三部短片都由 Yui 配普通话旁白，播放器可开启英文字幕。

| 成片 | 时长 | 片中可以看什么 |
| --- | --- | --- |
| [太阳记下的1021年（电影级精修版）](https://eh-bitcoin.github.io/true-story-video/?lang=zh#viking-1021) | 72.8 秒 | 从公元 993 年留下碳-14 印记的年轮往树皮数，还有 28 圈。三块纽芬兰古木，指向同一个砍伐年份。 [来源与署名](examples/viking-1021/SOURCE.md) |
| [最后一张，没传完（从容重制版）](https://eh-bitcoin.github.io/true-story-video/?lang=zh#dart) | 63.6 秒 | 末两次曝光相隔 0.963 秒。最后一行只传回一部分，原始数据留下了边界。 [来源与署名](examples/dart/SOURCE.md) |
| [谁推了死亡谷的石头（Yui 普通话版）](https://eh-bitcoin.github.io/true-story-video/?lang=zh#death-valley) | 47.6 秒 | 把四张原照对齐，上面两块石头停在原处，下面那块向右挪了。 [来源与署名](examples/death-valley/SOURCE.md) |

## 想先试试，再做自己的片子

解压后，打开 [中文使用指南](skills/true-story-video/START-HERE.zh-CN.md)，可以用随包的阿波罗 11 号录音做一条 15 秒样片，或用日志原件做一条无声片。两条都能在本地重建。制作样片需要 Python 3.8+ 和 FFmpeg，写稿不需要安装它们。

成片通常交付 MP4 和独立的[剪辑 ZIP](skills/true-story-video/references/edit-pack.md)。还想在帧驭里继续剪，就在提示词里加一句“请另交能导入帧驭的 Pro 工程”。Agent 会另交一份 `.vmg`，说明哪些内容能改、实际试过哪些操作。

[历史版本 v1.2.1](https://github.com/EH-bitcoin/true-story-video/releases/tag/v1.2.1) · [预发布版 RC.6.1](https://github.com/EH-bitcoin/true-story-video/releases/tag/v2.0.0-rc.6.1) · [全部发行版](https://github.com/EH-bitcoin/true-story-video/releases)

如果你发现一份值得拍的档案，欢迎带上一手链接、观众能看见的细节和图像使用条件来提选题。原创指令、代码和编排采用 MIT 许可。各片的“来源与署名”列有第三方图片和数据的使用条件。演示页字体 Instrument Serif 采用 SIL 开放字体许可。[参与方式](CONTRIBUTING.md) · [MIT 许可](LICENSE) · [日志馆藏图像说明](examples/logbook/SOURCE.md) · [字体许可](docs/media/fonts/OFL.txt)
