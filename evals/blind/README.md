# 五个故事，两次写作，一次独立试听

[同一份素材卡及来源](brief.zh-CN.json) · [两版原稿和盲审记录](trial.json) · [技术验证](../../tests/RC3-VERIFICATION.md)

这次最有用的结果是两个分歧。一句“电报在路上丢了两秒”，有人听出机灵，有人先以为传递晚了两秒。一个蓝晒镜头能让人记住枝杈的形状，也可能让人忘掉是谁出了这本书。这两处都促成了发布前的改稿。

## 自己盲读

在仓库根目录执行 `python evals/blind/make_reader.py 五题盲读.html`，用浏览器打开新文件。可以先念两条导语，再展开声画和收尾。无声题直接展示镜头。甲乙顺序在每轮重排。每题可选甲、乙、平手、都退或难判断。五题都选完才能锁定并揭晓。点开当时的评语，甲乙代号会按对应的原始密钥转成版本号。保存 JSON 时会包含你的理由，分享前检查一次。

换成另外两位写作者时，只发同一份[素材卡](brief.zh-CN.json)和各自的技能包，按素材卡的五个字段分别收回数组。执行 `python evals/blind/make_reader.py 新一轮.html --first a.json --second b.json`。揭晓后，“输入一”对应 a.json，“输入二”对应 b.json。新答卷不会套用过往评语。不要把姓名、路径、版本或明显身份线索放进文字。

盲读页无需联网，刷新会清空选择。它把两份原稿和对应关系一起放进本地文件，仅在界面上隐藏版本。若评审是会读文件或检查源码的 Agent，改用末节的 `prepare.py`，只发匿名题纸。两份答案的文字、资料和实际呈现都应在授权范围内。

## 怎样比较

两位独立写作者分别只读指定版本的入口、有关参考和同一份素材卡。模型均为 GPT-6.3 Astra，使用相同推理设置。每人一次写五个委托。创作阶段不联网、不提供往届答案，交同样的五个字段。只用文字的阶段没有合成录音。

按题打乱两版顺序，去掉文件名和版本号。另两位同模型评审看到匿名稿与原委托，第二位的每题顺序与第一位相反。可判平或双退。评审知道任务内容，看不到答案键。两人比较事实、能否复述、人味、节奏、声画与收尾。下面用已揭晓的版本号表示选择。完整理由保留原来的甲乙标记，查 `order` 即可复原。

| 任务 | 评审一 | 评审二 | 修改依据 |
|---|---|---|---|
| A 先听月球再听地球 | RC.2 | RC.3 | 翻译也要让观众听出改口。速记卡只有大意，核过原件才能落逐句字幕。 |
| B 死亡谷石头 | RC.2 | RC.3 | 让人看见冰还不够。起点线要贴在可比较的同一侧。加速观察要明示。 |
| C 阿特金斯的蓝晒 | RC.3 | RC.2 | 分岔能让手上动作被看懂。出版的成果也应有足够的注意力。 |
| D 莱特兄弟家书 | RC.2 | RC.3 | 在听众还没看到画面时，要分得清是数值传错还是电报迟到。 |
| E 无声地球照片 | RC.3 | RC.3 | 两位都重视留给辨认地球的两秒和末尾的位置限定。长行仍需拆开。 |

**这是开发中的一次小样本比较。** 两名写作者、同一模型、每题一对，写作者差异和版本效果无法分离。评审是 Agent。五题中只有一题双方选了同一版本。试写后修订了入口与导演指南，表内结果属于当时的候选稿。没有把修订后的作品倒填回去。没有真人留存、复述、转发或完成率数据。

## 试听和成片

生成阶段使用本地 sherpa-onnx 和 Kokoro 中文多语种导出。固定同一音色编号 47、速度 1.0。比较了两条原稿及一次导演改写。三个版本文字不同，只能评价各自的整体效果。匿名试听文件的次序为 1 号 RC.3 原稿、2 号 RC.2 原稿、3 号改写。第五位独立 Agent 先听这三条干声，再听档案。该评审未看文稿，选了 3 号。

- **1 号**　约 2 秒，“着陆”没有听清应有的 zhuó。约 4.5–5.1 秒，“这头”像已经说完。
- **2 号**　约 1.2–1.6 秒，“报告”中间有断点。“留神听”末尾拖得有些长。
- **3 号**　约 2.2 秒和 4.9 秒在意群边界换气。5.8–6.1 秒“地球”后略有停顿。末句把问题交给原声。见[实际改写](../../examples/radio/intro.txt)。
- **电报题**　两版在这次本地试音里都把“最长”的“长”读成了 zhǎng。另试“飞得最久的一次”，复听后可辨清五十九秒和五十七秒。引擎或说话人换了要重新听。

主编另将 3 号和真实档案做成[《地球这头》](../../examples/radio/README.md)。这是独立试片。没有为两版各做一部全片。不要把它当作只变一个因素的视频对照。

## Repeat without revealing the key

Give [the task cards](brief.zh-CN.json) and one extracted release to each of two fresh agents. Keep outputs separate. Require JSON with the same five fields. Run `python evals/blind/prepare.py older.json newer.json NEW_FOLDER`. Give each reviewer only the brief and one numbered sheet. Keep the key with the organizer. Run the comparison again with fresh subjects, different client families and real viewers before claiming generalization. Capture first retellings before asking which version people prefer.
