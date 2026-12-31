# 旁白剪辑与时间复核

## 先找出是哪种停顿

听同一段的原始录音、剪后人声和成片混音。三遍都留着前后句。记录最早出现问题的版本，先修那里。只剩混音时标出能听到的现象，避免猜测是哪个环节剪坏的。

| 听到或看到什么 | 怎么处理 | 什么算解决 |
|---|---|---|
| 话还没讲完就换了语气 | 看送读标点和生成边界。按整段语义试读或[带语境补录](voice-direction.md)。 | 遮住画面，一口气能跟上同一条思路。 |
| 句首冒出两次气声，尾音被削掉 | 找出吸气属于哪句，移到气口之前或之后的安静处再接。试几毫秒到十几毫秒的短淡化。 | 连听三句，只听见一次完整换气，轻辅音仍在。 |
| 提问后太快给了答案 | 先查画面何时清楚、字幕是否抢答，再决定延后哪一层。 | 观众有时间自己找，解释仍承接上句。 |
| 动作期间空等 | 写出这段时间里具体发生的事。删掉重复的数数或无事发生的静音。 | 不靠解说也能看出动作的因果。 |
| 关音乐后正常 | 先挪开瞬态撞击和重音，再局部压低伴奏或留空。 | 手机小音量下仍能听清数字、否定词和句尾。 |

自然气口优先保留。思考和动作需要补时，先扣掉原声已经留出的时间。对照试两版剪点，选择足够辨认且仍连贯的一版。每个新增停顿记上用途。全片超时先减重复信息，画面锁定时遵守原窗。不按标点批量插入静音，不自动删除长间隔。

## 三种时钟

使用零起帧，出点不含。先确认时间基，60 fps 的第 180 帧到第 300 帧共 120 帧，即 2 秒。音频剪点留在采样精度，显示和画面才换算为帧。每个边界从绝对时间换算，避免逐段四舍五入后累加。

- **原声**按未剪文件的秒数定位。字符时间戳可指路，遇到气口、尾音、连读和引擎标点时要复听波形附近。
- **人声轨**按实际发声的帧窗计算。下句起声减上句结束是成片标注间隔。它可以包含气声，不等于纯静音。后加帧数只按编辑记录汇总。
- **画面与字幕**独立排。比较决定性动作、下一条字幕及下一句起声。若字幕先给了答案，先挪答案字幕。音画同时到达有时更有力，依故事和阅读实测决定。只改已授权的层。

## 离线工具

在 Skill 目录运行示例，素材路径换成本片的绝对路径。Python 3.8+。处理音频需要本机 FFmpeg，可从 PATH、`imageio-ffmpeg` 或 `--ffmpeg` 指定。检查器输出 JSON，0 代表技术项通过，1 为数据或解码问题，2 为缺文件、依赖或参数用法问题。`warnings` 是复听位置，`listening: required` 保留人工判断。只检查时间表不需要音频或 FFmpeg。均不调用配音服务。

### [人声检查](../scripts/review_voice.py)

```sh
python scripts/review_voice.py "voice/delivery.mp3" --alignment "voice/delivery.json" --text "voice/send.txt" --fps 24
python scripts/review_voice.py "audio/voice.wav" --expected-seconds 75.5 --fps 24
```

原始干声可不带附件单独检查。`--alignment` 读字符数组 `characters`、`character_start_times_seconds`、`character_end_times_seconds`，也支持外层 `alignment`。`--text` 传含控制标签的实际送读稿。也可导入逐词或逐短语的秒级时间表，详见[格式与命令](formats.md)。仅已知控制词或空白变化会提醒复核，正文内容不同会报错。此步骤不做语音识别。默认给一个视频帧的时长容差。末尾标点起于音频内、结束超出一帧但不超过 0.1 秒时单列提醒，复听最后一字。

成片人声轨按成片时长查，不拿它跟原录字符表硬比。脚本按约 10 毫秒窗口统计各声道最高采样峰值，`--quiet-db -42 --min-ms 200 --long-ms 900` 是可调的复听筛选值。底噪重、气声音量低时对照波形调整。片头片尾单列。加 `--loudness` 可用 FFmpeg 的 EBU R128 滤镜另测 LUFS 和真峰值。低电平处先听再剪，混音中的音乐可能掩盖人声停顿。

### [间隔与揭晓检查](../scripts/analyze_pauses.py)

```sh
python scripts/analyze_pauses.py assets/gallop-natural/timeline.json --focus C12 --focus C38
python scripts/analyze_pauses.py "edit/timeline.json" --source "voice/delivery.mp3"
```

最小示例是一条单人、恒定帧率的时间线。语音重叠时按人声轨分开复核。缺原始时间时只填成片的 `onset` 和 `offset`，不要拿 SRT 的出入点代填。

```json
{
  "fps": 30, "frames": 155,
  "subs": [
    {"id":"A", "onset":30, "offset":60, "source_in":1, "source_out":2},
    {"id":"B", "onset":100, "offset":130, "source_in":2.6, "source_out":3.6, "a":75, "b":137}
  ],
  "extra_silence": [[2.2,22]],
  "beats": [{"after":"A", "event_frame":83, "purpose":"observe", "note":"先让人发现变化。"}]
}
```

- `fps` 可写 `"30000/1001"`。`frames` 是成片总帧数。每项 `id` 唯一，`onset/offset` 是实际发声帧，`a/b` 可选，为关联字幕帧。字幕与发声分段不同就分开维护，不强行配对。
- `source_in/source_out` 为同一原声中的秒数。`extra_silence` 只适用于从零起、仅增加留白的单一来源，每项为原始秒点和新增帧数。剪短、变速、换条或多源时按段复核，或省去原声和留白字段，只检查成片。未知用省略，`[]` 表示确认没有增加。
- `beats` 按上一条的 `id` 标记间隔。`event_frame` 是要核对的动作帧，可省略。例中声音比动作晚 17 帧，字幕早 8 帧。先查这条字幕是否泄底。`--focus` 只缩小明细，合计和提醒仍覆盖全片。
- `--source` 取未剪录音检查插入点前后各 5 毫秒，默认峰值高于 `--cut-db -36` 的位置需复听。标注内插入另列 `inside`，即使很轻也复听。合计包含片头、标注内和句间插入，片尾停留另算。[完整的实录例子](../assets/gallop-natural/case.md)

### 把剪点落实到音频

- 只插留白的时间线可以用 `python scripts/assemble_voice.py timeline.json new.wav --source original.wav`。按原录的采样点切分，默认切边淡化 5 毫秒。输出比目标长时会拒绝截断原录。累计插入量按总帧数换算，不在每个气口重复取整。
- 用 `python scripts/analyze_pauses.py timeline.json --source original.wav --stem new.wav` 核对实际成片人声。只对明确标注的新增静音检查内部峰值。自然呼吸、房间底噪和音乐不是应被自动消除的问题。
- 裁短、换条或拼接不同录音时改用[剪辑记录样例](../assets/apollo/voice-edit.json)。每段写出来源、入点、出点、目标位置，单位均为每声道采样帧。源文件须统一采样率和声道。先播前后句，再判断修复效果。

只有几处帧点时，无需补造整张时间表。下例中 162 是上一句的独占出点，202 是下句起声。字幕早于动作 8 帧，实录间隔为 0.6 秒，实际插入量仍然未知。先看 `warning_count` 和 `review_required`。

```sh
python scripts/analyze_pauses.py --gap 162 202 --fps 30 --event-frame 185 --caption-frame 177 --source-gap 0.6
```
