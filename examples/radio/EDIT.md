# 地球这头 · 剪辑说明

- 第一遍请看放映版，自带中文字幕。需要改字幕时用选择字幕版或本包，画内地名、人物标识、波形和标题已合进底片。
- `picture/clean.mp4` 是 1080 × 1920、24 fps、552 帧、无声、无对白字幕的底片。`captions/zh.srt` 是 12 条中文译文与旁白字幕。第 0 帧为起点，出点不含。镜头与证据索引见 `shots.csv` 和 `evidence.json`。
- `audio/intro.wav` 和 `audio/mission.wav` 从第 0 帧对齐，两轨相加得 `audio/mix.wav`。声音为 48 kHz 单声道 24 位。只用合轨或只用两条分轨。保留改口、原话后的提示音和尾部空间。`voice/intro.wav` 是独立导语原件。发射倒数不属于这段录音。
- OTIO 是带硬切的参考时间线，音轨为两条分轨。软件支持情况另测。最简再剪是使用底片、合轨和 SRT。可以用 Skill 的 `scripts/rebuild_cut.py` 直接从 ZIP 更换字幕。若想用别的声音，保留档案轨，另录一段放在档案之前。
- 画面设计与相机参数见 `direction/cut.json`。要重绘，请结合源码目录 `examples/radio` 下的说明与本片单独的素材来源。重建普通剪辑版无需 OpenGL、模型、字体和外部素材。
