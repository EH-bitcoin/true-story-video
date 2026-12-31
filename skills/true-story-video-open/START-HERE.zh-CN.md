# 真事短视频 Open · 给其他 Agent 的试用卡

**2.0.0-rc.6.1**　只解压这一份 ZIP，保留 `true-story-video-open` 整个目录。文件夹内的 [SKILL.md](SKILL.md) 是入口。支持本地技能的客户端可以把它装入自己的技能目录。Codex 可点名 `$true-story-video-open`。其他客户端按各自方式调用，或直接读入口。若已安装 RC.2 至 RC.6 中的任何一版，各版使用同一个正式目录名。请直接指定这次解压的完整路径，先读入口里的版本号，不覆盖旧目录。

## 第一次只要说一句话

> 给我找个值得拍的真事，先讲一小段，再指给我看关键细节在哪里。先不做视频。

想换题就说“再来一批”。无需建库。需要跨窗口认出做过的题时，可单独启用[本地选题记录](references/topics.md)。历史作品和个人偏好另行授权。


> 给我做一部看完想讲给朋友听的真事短片，题材你选，做好后我还想自己剪。

也可以只说“请先让我听两种读法”，或补一句“另交帧驭 Pro 工程”。[制作与权限](references/production.md)供执行者按需参考。

## 复制给第一次试用的 Agent

> 请解压我附的技能包，从 true-story-video-open/SKILL.md 读起。只使用本机和随包素材，在全新目录完成阿波罗 11 号有声样片，选中文字幕。交付 MP4、剪辑 ZIP，并只用这份剪辑 ZIP 再做一次看得出来的字幕修改。请说明第 324 帧的结论依据什么、能否从播音员的停顿推出来。列出实际运行的检查和未能验证的部分。不联网，不调用收费服务，不覆盖任何旧文件。

只支持读写文字的环境可换成这条。

> 阅读随包的阿波罗资料，把“口令之间的间隔能证明火箭何时离地吗”写成一段普通话口播。只交可直接读的正文和一句出处说明。不要合成语音。区分从材料里得知的内容和你亲自听到的内容。

## 在本地运行

在解压后的 `true-story-video-open` 目录打开终端。使用 Python 3.8 或更新版，按系统替换成 `python3` 或 `py -3`。视频示例需要本地 FFmpeg，支持 `--ffmpeg` 指向可执行文件。只有时间表或史料时可以不装 FFmpeg。

```sh
python scripts/doctor.py
python scripts/check_evidence.py assets/apollo/evidence.json --frame 324
python scripts/analyze_pauses.py assets/gallop-natural/timeline.json --focus C12 --focus C38
python scripts/doctor.py --require demo
python scripts/render_demo.py ../demo-01 --language zh
python scripts/check_edit_pack.py ../demo-01/liftoff.mp4 ../demo-01/edit.zip
python scripts/rebuild_cut.py ../demo-01/edit.zip ../demo-01/english.mp4 --caption-index 1
```

每次换新目录名。成片应为 15 秒、720 × 1280、24 fps。录音为 NASA 英文发射实录，片内英文字卡已烘焙，中文是可开关的软字幕，必要时在播放器中开启。`source` 可直接检查剪辑记录、OTIO、两套字幕、原声、画面和逐镜出处。独立 ZIP 可以在没有 `source` 目录的地方重建。改写一条字幕后用 `--srt 替换.srt --subtitle-language zho` 重新封装，或用 `--silent --no-captions` 得到纯画面。

## 再试一条静音片

```sh
python scripts/doctor.py --require logbook
python scripts/render_logbook.py ../page-01 --language zh
python scripts/check_edit_pack.py ../page-01/logbook.mp4 ../page-01/edit.zip
python scripts/check_evidence.py ../page-01/source/evidence.json --frame 401
```

片长 19 秒。先静静看完，再打开 `source/picture/camera.mp4`，找出日志里的玩笑。复制 `source/assets/logbook`，在副本的 `scene.json` 中把第一镜的 `frames` 从 72 改到 84。用 `--assets 副本目录` 渲染到另一个新目录，检查后面的切点、字幕和证据表是否跟着晚了半秒。画内版式用 `--titles zh` 或 `--titles en`，补充软字幕用 `--language`，可用 `--no-captions` 关掉。详见[原件、授权与改镜头方法](assets/logbook/CREDITS.md)。

改完后，末镜起点从第 330 帧移到第 342 帧。用 `check_evidence.py` 分别查两份 `source/evidence.json` 的第 335 帧，原版落在末镜，改版还在前一镜。打开 `source/timeline.otio`，最后一个视频片段的 `source_range.start_time.value` 应为 342。第 2 到 5 条字幕整体后移 0.5 秒，第一条出字时间随镜头长度重算。别只抽镜头中点，末句出字前后也看一眼。修改画内字样需另换 `marks.png`。

配对报告分开记录 `integrity`、`rebuild` 和 `content`，对应素材检查、独立重建和具体内容比对。技术通过后仍要实看、实听并试改。`review_required` 是复核提醒，`status` 和退出码说明本次命令有没有通过。

## 换成自己的题目

先看[中文导演手记](references/direction.zh-CN.md)。试两种不同的开场，选一条最值得拍的，在最难接的几句和镜头上先排练一次。旧片修补可直达问题段。配音由使用者选择。幽默留给事情本身，片尾不强行讲人生道理。

- **只写稿**　“把这两张照片能证明的事讲给一位朋友听。只交普通话正文，保留不确定性。”见[中文口播](references/chinese-spoken.md)。
- **换录音**　“用我的录音，先独听，再按实际时间排镜头。只调整第 3 句，保持已确认的画面。”见[试听与补录](references/voice-direction.md)、[剪点](references/narration.md)和[本机盲听](assets/listen.html)。指定 Yui 时再读[音色参考](references/yui-profile.md)。
- **无旁白**　“静音片不要生成声音。证据第一次出现时让我有时间看清它，保留图号和来源。”
- **可编辑交接**　“另交独立剪辑包，包括底片、实际分轨、字幕、证据和组装方法。需要时提供 OTIO。”如指定帧驭，再按 [Pro 工程指南](references/motionharness.md) 单独打包、重新打开、试改并复渲染。仅通过文件哈希不能证明可导入。

[示例出处与使用说明](assets/apollo/CREDITS.md) · [命令和格式](references/formats.md) · [English](START-HERE.md)

## 现场试一镜

[按实际声音拍一镜并匿名看两个剪法](references/shot-tests.md) · [听两个读法](references/quick-listen.md)。在临时副本根目录可直接试用以下两条。个人偏好默认关闭，只有明确要求记住才在包外保存。可查看、纠正、停用或清除。

```sh
python scripts/stage_scene.py assets/logbook/shot.json first.mp4
python scripts/review_moment.py first.mp4 --window 0 84 --out first.html
```

## 画面对得上，故事却没拍出来

> 请保留我的配音和事实，重做这段最没意思的分镜。拍法你定。

有自己喜欢的风格就说一句，留空也能开拍。想判断画面有没有提前交代结果，试试[先看一半](references/shot-tests.md#first-impressions)。[换个视角](references/visual-routes.md#another-way-in)只给创作者一道可丢弃的题，无需提供故事或个人资料。
