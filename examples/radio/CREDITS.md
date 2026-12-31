# 《地球这头》 · 来源与复用说明

这是一部独立制作的中文教学试映片。插图用于区分说话地点，摄影机、时间、光照、相对大小和云层均为艺术处理。动画不复原着陆地点、当时月相、距离、天气或无线电传播延时。画面没有历史人物的模拟形象。原录音没有合成或克隆历史人物的声音。各机构均未背书本项目。

## 核对原件

- [NASA Historical Sounds](https://www.nasa.gov/historical-sounds/) 中的 [The Eagle Has Landed，延长版](https://www.nasa.gov/wp-content/uploads/2015/01/590333main_ringtone_eagleHasLanded_extended.mp3)。从 189 帧起使用这段公开档案。对整段只作解码、固定增益、采样率与声道统一。波形读取录音副本的能量。见 [NASA 媒体使用说明](https://www.nasa.gov/nasa-brand-center/images-and-media/)。
- [Apollo Lunar Surface Journal 登月记录](https://www.nasa.gov/wp-content/uploads/static/history/alsj/a11/a11.landing.html) 任务时间 102:45:58 与 102:46:06，核对发言者、着陆报告、呼号和改口。任务时间与音频文件秒点分开。中文字幕是口语意译，“静……”对应英语起音时的改口。憋青了脸是杜克的玩笑。
- [NASA 阿波罗 11 号任务](https://www.nasa.gov/mission/apollo-11/) 提供事件与日期。1969 年 7 月 20 日指登月舱着陆日。片头为当代合成普通话导语，依据授权范围选择或自备录音。随本次试映的导语用本地 [Kokoro v1.1 中文模型](https://huggingface.co/hexgrad/Kokoro-82M-v1.1-zh) 的多语种导出和 sherpa-onnx 生成，没有使用历史人物的合成音色。

## 画面

- 月面颜色与高程见 [NASA CGI Moon Kit](https://science.nasa.gov/svs/cgi-moon-kit/)，Ernie Wright、NASA Goddard、LRO、LROC、LOLA。高程取相对于参考球面的千米数据。用光照强调起伏。
- 地表取 [NASA Earth Observatory Blue Marble Next Generation](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/) 2004 年 8 月地形与水深合成图。云层取 [Blue Marble 云图](https://science.nasa.gov/earth/earth-observatory/the-blue-marble-true-color-global-imagery-at-1km-resolution/)，Reto Stöckli、Robert Simmon、NASA Earth Observatory。
- 中文采用 [Noto Serif SC](https://github.com/notofonts/noto-cjk/tree/main/Serif)，拉丁字母采用 [IBM Plex Mono](https://github.com/IBM/plex)。两者为 OFL 字体。包中不含字体文件。

素材遵循各自来源的条件。代码许可不覆盖档案、语音、字体和影像。重新发布前请独立确认用途与授权，尤其是涉及真实声音、商业推广或代言的情形。
