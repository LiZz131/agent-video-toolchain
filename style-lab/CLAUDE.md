# Style Lab：3b1b × 毕导 风格沉淀

本目录是一个独立的风格分析工作区。目标是把两位 B 站科普创作者的视频风格，沉淀成 **OpenMontage 可以直接使用的风格资产**，供以后自动化制作知识科普视频时套用。

用户背景：中文母语，在搭建"基本全自动"的视频创作流程（`F:\AI_Tools\Agent-Video\OpenMontage`）。所有产出用**简体中文**撰写；YAML 的键名按 schema 用英文。

## 硬性规则
1. **C 盘已满。** 任何下载、缓存、临时文件都必须放在 F 盘。在 Bash 中先执行 `source /f/AI_Tools/Agent-Video/env.sh`。Python 统一用 `F:\AI_Tools\Agent-Video\OpenMontage\.venv\Scripts\python.exe`。系统是 Windows 中文环境，**必须开启 `PYTHONUTF8=1`**（env.sh 会设置），否则 OpenMontage 的代码会用 GBK 读取 UTF-8 文件并报错。
2. **`raw/` 和 `analysis/` 只读。** 不要修改或删除。如需补充分析，扩展 `scripts/analyze.py`，输出到 `analysis/<id>/` 下的**新文件**，并告知用户。
3. **证据优先。** 每条风格结论都必须标注出处：`[视频ID mm:ss]`。只在 1 个视频出现的现象标为"个例"；3 个样本里至少 2 个出现才能写成"规律"。
4. **样本量小。** 每位创作者只有 3 个视频，所有结论都是"有证据的假设"，不是定论。在产出中写明置信度。
5. **版权与人格边界。** 提炼的是**可迁移的手法**，不是复刻。不要大段照抄原文稿：引用单条不超过 2 句，其余用自己的话概括"模式"。不要设计模仿本人的东西：不用 3b1b 的 π 生物形象，不模仿毕导本人的人设、口头禅或声音。
6. **节省上下文。** 一次只深读一个视频，读完立即把笔记写进 `output/work/`，再读下一个。关键帧拼图共约 45 张，按需挑着看，不要一次全部读入。
7. **检查点。** 每个阶段结束都向用户简短汇报，并**等用户确认后再进入下一阶段**。写入 OpenMontage 目录（阶段 4）之前必须获得用户的明确同意。

## 先读：OpenMontage 中可复用的现成资产
产出必须对齐 OpenMontage 已有的格式和规则，不要另起一套。开始阶段 1 之前，先读下面这些文件（路径相对 `F:\AI_Tools\Agent-Video\OpenMontage\`）：

| 资产 | 路径 | 本项目中怎么用 |
|---|---|---|
| 参考视频分析简报的 schema | `schemas/artifacts/video_analysis_brief.schema.json` | 阶段 1：每个视频产出一份符合此 schema 的简报 JSON |
| 参考视频分析技能 | `skills/meta/video-reference-analyst.md` | 阶段 1：沿用其中的"5 维镜头拆解"（主体 / 主体运动 / 场景 / 构图 / 运镜）和 motion_type 分类口径 |
| 品味方向技能 | `skills/meta/taste-direction.md` | 阶段 3：风格包里的 `taste_profile`（品味旋钮）按它的定义填写 |
| 风格包生成器 | `lib/playbook_generator.py` | 阶段 3：用 `generate_playbook(name, context, base_playbook)` 生成风格包，不要手写 YAML |
| 风格包 schema 与范例 | `schemas/styles/playbook.schema.json`、`styles/*.yaml`、`styles/custom/sky-spectrum.yaml` | 阶段 3：校验和参照 |
| 技能创建规范 | `skills/meta/skill-creator.md` | 阶段 3：叙事指南按它的格式和流程写 |
| 现有叙事和动画规则 | `skills/creative/storytelling.md`（"Guided Discovery (3Blue1Brown Method)"等小节）、`skills/creative/manim-usage.md`（"Pacing Rule (3Blue1Brown Convention)"） | 阶段 2、3：这些是**未经数据验证的经验规则**。要用本项目的数据逐条判定为"数据支持 / 需修正 / 无证据"，并补充新发现 |
| 动画方案技能 | `skills/pipelines/animation/proposal-director.md`、`script-director.md` | 阶段 3：了解风格资产会在哪个环节、以什么方式被读取 |

OpenReel（`F:\AI_Tools\Agent-Video\openreel-video`）没有风格提取功能。它有字幕样式、文字和动画预设、"另存为模板"等能力，可以作为后续落地端（例如把毕导式花字做成模板）。本项目只需在阶段 3 的 `comparison.md` 末尾列出"哪些元素适合做成 OpenReel 模板"，不用实际制作。

## 目录结构
```
style-lab/
├── CLAUDE.md                  ← 本文件（任务说明）
├── raw/<creator>/<id>/        ← 原视频 mp4、弹幕 .danmaku.ass、封面（只读）
├── analysis/                  ← 自动分析结果（只读）
│   ├── manifest.json          ← id ↔ 原标题 / BV 号 / 文件路径
│   ├── metrics_all.json       ← 6 个视频的指标汇总
│   └── <id>/                  ← 单个视频的全部分析数据，见下方数据字典
├── scripts/analyze.py         ← 生成 analysis/ 的脚本（可扩展）
└── output/                    ← 你的产出都写在这里
    ├── pilot_report.md        ← 早期试点报告（仅 2 个视频、旧版指标，仅作参考）
    ├── work/                  ← 阶段 1：逐视频拆解笔记 <id>.md + 分析简报 <id>.brief.json
    ├── 3b1b/  bidao/          ← 阶段 2、3：每位创作者的风格资产
    └── comparison.md          ← 阶段 2：两人对比
```

## 样本
| id | 创作者 | 主题 |
|---|---|---|
| `3b1b_pi` | 3b1b | 方块碰撞为什么能算 π（相空间） |
| `3b1b_entropy` | 3b1b | 压缩即智能 Part1：重新发明熵 |
| `3b1b_nn` | 3b1b | 深度学习之神经网络的结构 |
| `bidao_pizza` | 毕导 | 吃披萨的绝妙方法（几何、曲率） |
| `bidao_light` | 毕导 | 光一直在欺骗你，只有开塞露能揭穿（折射率） |
| `bidao_blueberry` | 毕导 | 蓝莓为什么是蓝色的（结构色） |

**关于 3b1b 的翻译层：** B 站上是官方中文频道的双语版本。叙事结构和英文原话属于原作者，中文字幕属于译者。分析叙事时以英文 `transcript.txt` 为准；`subtitles.txt` 的中文仅作为"中文表达"的参考。

## 数据字典（`analysis/<id>/`）
| 文件 | 内容 | 可信度与注意事项 |
|---|---|---|
| `subtitles.txt / .json` | OCR 读取的烧录字幕，带时间戳，中文 `||` 英文 | **毕导文稿以此为准**（作者校对过的文字）。英文行 OCR 常丢空格。少数字幕会因 OCR 抖动重复出现 |
| `transcript.txt / .json` | whisper large-v3 转录（含词级时间戳） | **3b1b 以此为准**（英文原声，很准）。中文转录的专业词错得多（三萜 → "酸贴"），毕导的文稿优先用 subtitles |
| `sheets/sheet_NN.jpg` | 关键帧拼图，4×3 张，左上角是时间戳 | 看视觉语言的主要材料 |
| `frames/MMMSS.jpg` | 单张关键帧，文件名是秒数 | 需要看细节时用 |
| `screen_text.json` | 关键帧中的画面文字（不含字幕条），附相对字高 `h_rel` | `h_rel > 0.12` 视为大号花字或标题 |
| `shots.json` | 镜头切分（PySceneDetect） | 3b1b 的画面是连续变形，"镜头"概念弱，应结合 motion 看 |
| `motion.json` | 每秒画面变化强度（相邻采样帧的灰度差，每秒 2 次采样） | `static_share`：几乎静止的占比；`high_share`：剧烈变化（切镜、大运动）的占比 |
| `palette.json` | 关键帧 k-means 聚类出的 10 色（不含字幕条），附占比、饱和度、亮度 | |
| `danmaku.json` | 每 10 秒的弹幕数、z 分数曲线，以及高峰处的旁白、字幕和弹幕原文 | **弹幕是接口抽样**（每片几百到一千多条），只能在单片内部比较相对高低，不要跨片比较绝对数量。`cv` 越低表示全程越均匀 |
| `audio.json` | 每秒响度（dB） | |
| `metrics.json` | 上面各项的汇总指标 | `chars_per_min`（毕导）或 `words_per_min`（3b1b）按纯说话时间计算。毕导的字数取自字幕，字幕里含文献引用、括号旁白等非口播文字，比 whisper 多 7–18%，所以实际口播语速约低 10–15%（约 280–330 字/分） |

## 任务阶段

### 阶段 1：逐视频深度拆解 → `output/work/<id>.md` + `<id>.brief.json`
对 6 个视频逐一产出一份笔记，固定包含以下小节：
1. **一句话概括**，以及**核心问题**（视频要回答什么）。
2. **结构时间线**：按"节拍"切分全片，每拍写明时间段、功能标签、内容、所用手法。功能标签从这些里选，必要时可新增并说明：钩子 / 质疑前提 / 悬念 / 铺垫 / 实验 / 推导 / 类比 / 顿悟 / 反转 / 拟人或段子 / 应用与升华 / 预告 / 行动号召。
3. **开场前 60 秒逐句拆解**：钩子是怎么搭起来的。
4. **视觉语言清单**：配色、字体与字号、构图、动画或剪辑方式、信息图样式、反复出现的视觉元素（如 HUD、来源标注框）。
5. **语言与修辞**：人称、句式、提问方式、节奏、幽默类型、类比来源。附 3–5 条短引用作证据。
6. **弹幕验证**：z 分数高峰各对应哪个节拍、哪种手法；观众在那里的反应是什么（理解、抢答、接梗、质疑）。
7. **关键指标**：从 `metrics.json` 摘录，附一句解读。

同时产出 **`output/work/<id>.brief.json`**：一份符合 `video_analysis_brief.schema.json` 的分析简报。
- 数据从 `analysis/<id>/` 填入。`source.local_path` 指向 `raw/` 下的 mp4，`structure_analysis.scenes` 用笔记中的节拍，不用逐个镜头。
- 填好 `style_profile.closest_playbook` 和 `playbook_delta`（和哪个现有风格包最接近、差在哪里），以及 `replication_guidance`：复刻要点、需要定制的部分、和原作拉开差异的建议。
- 校验命令：在 OpenMontage 目录下执行 `.venv\Scripts\python.exe -c "import json,jsonschema; jsonschema.validate(json.load(open(r'<brief路径>',encoding='utf-8')), json.load(open('schemas/artifacts/video_analysis_brief.schema.json',encoding='utf-8'))); print('valid')"`。

### 阶段 2：创作者级综合 → `output/<creator>/style_profile.md` 和 `output/comparison.md`
- 对比同一位创作者的 3 个视频，区分**不变量**（风格核心）和**变量**（随题材变化的部分）。
- 量化指标给出**范围**（最小值–最大值），不是单个数。
- 归纳该创作者的**节拍模板**：典型的段落顺序和大致时长占比。
- `comparison.md`：两人在每个维度上的对比，以及"何时该用哪种风格"（按题材、时长、平台区分）。
- 在 `3b1b/style_profile.md` 中加一节"**现有规则核验**"：把 `storytelling.md` 和 `manim-usage.md` 中关于 3b1b 的每条规则列出来，逐条判定为"数据支持 / 需修正 / 无证据"，并附出处。

### 阶段 3：沉淀为可用资产 → `output/<creator>/`
1. **`playbook.yaml`**：OpenMontage 风格包。
   - **用生成器生成**：在 `output/<creator>/build_playbook.py` 里调用 `lib.playbook_generator.generate_playbook(name, context, base_playbook=...)`，选一个最接近的现有风格包作底（例如 3b1b 用 `minimalist-diagram`）。生成器只会自动处理 mood、pace、tone、colors、fonts 五项；其余字段（motion 的节奏参数、audio、overlays、quality_rules、chart_palette 等）在脚本里根据数据显式改写。最后把 dict 写到 `output/<creator>/playbook.yaml`。**不要调用 `save_playbook`**，它会直接写进 OpenMontage，留到阶段 4。脚本要保留，方便以后补充样本后重新生成。
   - **必须填 `taste_profile`**，按 `taste-direction.md` 的定义：design_read 以及 visual_variance、motion_intensity、information_density 三个 1–10 旋钮。旋钮取值要能用指标支撑，例如 motion_intensity 参考 `motion_high_share` 和 `cuts_per_min`。同时写 anti_patterns 和 quality_gates。
   - 命名用"受某人启发"的形式（如 `math-phase-space`、`lab-detective`），不要直接用人名。
   - 写完后必须用 schema 校验：在 OpenMontage 目录下执行 `.venv\Scripts\python.exe -c "import yaml; from styles.playbook_loader import validate_playbook; validate_playbook(yaml.safe_load(open(r'<path>', encoding='utf-8')))"`。
2. **`narrative_guide.md`**：写给"OpenMontage 的脚本 agent"读的叙事指南。
   - **按 `skills/meta/skill-creator.md` 的规范写**，版式参照 `skills/creative/storytelling.md`。
   - 内容包括：节拍模板（附各段时长比例）、钩子的写法（3–5 种模式 + 自拟的示例句）、语气和句式规则、幽默和类比的用法、该做与不该做，以及一个 3 分钟版本和一个 10 分钟版本的完整节拍示例。示例用新题材自拟，不复制原作。
   - **和 `storytelling.md` 不能矛盾**：凡是修正了现有规则的地方，写明"修正自 storytelling.md 某节，依据为…"。阶段 4 时由用户决定是否同步修改 storytelling.md。
3. **`exemplars.md`**：范例库。每个视频挑 3–5 个最能代表风格的片段：时间戳 + 手法名称 + 一句话说明为什么有效 + 不超过 2 句的短引用。
4. **`style_checklist.md`**：可量化的风格符合度检查表。例如"每分钟切镜数在 X–Y 之间""开场 N 秒内出现问题句"等。以后用 `scripts/analyze.py` 分析自己的成片，再对照这张表打分。

### 阶段 4（需用户同意）：安装到 OpenMontage
- 用 `save_playbook` 把风格包写入 `OpenMontage\styles\custom\<name>.yaml`（它会再做一次 schema 校验），把叙事指南复制到 `OpenMontage\skills\creative\style-<name>.md`。
- 6 份分析简报复制到 `OpenMontage\projects\style-references\`，供以后"参考某视频做一期"时直接引用。
- 在 `OpenMontage\skills\INDEX.md` 中登记（先读它，按它的格式写）。
- 如果阶段 2 判定 `storytelling.md` 或 `manim-usage.md` 中有"需修正"的规则，把修改方案以 diff 形式给用户审阅，经同意后再改。
- 告诉用户今后怎么调用，例如"用 math-phase-space 风格做一期讲傅里叶变换的视频"。

## 完成标准
- 6 份 `work/<id>.md` 齐全，每条结论都带 `[id mm:ss]` 出处；6 份 `work/<id>.brief.json` 都通过 schema 校验。
- 两份 playbook 都由 `build_playbook.py` 生成，包含 `taste_profile`，并通过 schema 校验。
- `storytelling.md` 和 `manim-usage.md` 中关于 3b1b 的现有规则都有核验结论。
- narrative_guide 足够具体：拿给一个没看过原视频的 agent，它也能按指南写出风格对路的脚本。
- style_checklist 中的每一项都能用 `analysis/` 里的指标或人工检查得到明确的"是 / 否"结果。
