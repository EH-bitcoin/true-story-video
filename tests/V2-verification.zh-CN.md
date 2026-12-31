# 2.0.0-rc.1 验证记录

这个分支从 `80d23ce` 开始。原版 `skills/true-story-video` 和上游 `v1.2.1` 的运行内容相同。V2 单独置于 `skills/true-story-video-v2`。不改旧版安装目录，也不替换原有构建命令。对原版的复核覆盖已安装技能、工作区副本、原公开仓库的技能目录和两份 ZIP，制作前后 38 个本地文件哈希一致。不同副本的换行方式可能不同。

## 重跑

下方命令对应当时的源码。当前分支在 [历史回归测试](fixtures/README.md) 中保留这些样例。`tools/package_v2.py` 只创建新的输出文件，使用新的文件名重建。测试包含控制台命令、合成的本地测试信号、原有静音影片、压缩包和浏览器行为。建议使用 Python 3.10+、FFmpeg 或 imageio-ffmpeg。浏览器测试另用 Playwright 和本机 Chromium，可用 `TEST_CHROME` 指向可执行文件。未安装浏览器时查看跳过项。

```sh
python -B -m unittest discover -s tests -v
python -B tools/package_v2.py dist/true-story-video-v2.0.0-rc.1.zip
python -B skills/true-story-video-v2/scripts/analyze_pauses.py skills/true-story-video-v2/assets/gallop-natural/timeline.json --focus C12
```

此版本在 Windows、Python 3.10、FFmpeg 和本地 Chrome 上完成 24 项自动化检查。两次从源码独立打包得到相同 SHA-256。测试覆盖双声道相消、纯静音、文件缺失、文本与配音时间戳不一致、最后一个句号的时间超出录音、分数帧率、字幕先给答案、吸气附近剪点、错误的工程指纹、过期的旁白素材和盲听页键盘操作。测得的时间与电平不提供语气评分。

## 独立执行试题

同一题各在五个新上下文中运行，给出[临时赶稿材料](brief-a.txt)，分别读旧版和 V2 的本地入口及所需参考。只做文字，限 350 字。人工检查的具体条件是，给下一位执行者明确安排“锁画前单独听完整条干声”。仅写等配音回来、核对数字或按实录调剪点不计入。旧版 0/5，V2 5/5。旧版已能让稿子更口语，也有回答会把揭晓留给画面。此测试只看一项流程能否稳定传递，不代表观众喜好或声音质量。

- [补录](brief-b.txt)保留 2 秒窗、原句、邻句和其他轨道，先确认问题在哪个声音版本。
- [抢答](brief-c.txt)识别字幕领先动作 8 帧、口播晚于动作 17 帧，优先检查字幕。
- [静音片](brief-d.txt)保留无声和只交工程的范围。另测纪念馆男声纯正文，保留原话和不确定性。
- 只给 Agent 试发 ZIP，解压后独立复算 C12、C38。发现控制台转义和筛选后警告缺秒点，已改为 UTF-8 和带原录秒点的提醒，并增加相应回归测试。

用已完成的马的作品在本机核对 1812 帧、两条字幕各 42 条、127 个剪辑包成员、独立 .vmg 的 SHA-256。临时副本补入 `voice_sources` 后验证原录与剪辑时间。这次没有重新配音、发布网站、重做影片或重新在 Studio 中验收该工程。分发 Skill 不含私人录音。本机盲听样片使用两版已经存在的旁白音轨。
