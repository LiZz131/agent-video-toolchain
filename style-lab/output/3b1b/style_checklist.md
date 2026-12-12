# math-phase-space 风格符合度检查表

**用法**
- **S 部分**：脚本阶段使用，人工阅读 `script.json` 判断。
- **V 部分**：成片阶段使用。先运行
  `python scripts/analyze.py <id>` 和 `python scripts/analyze.py <id> --extras`，
  再按 `metrics.json`、`extras.json`、`beats_metrics.json`、`visual_modes.json`、`audio_gaps.json` 中的数值判断。
- 每项只判"是 / 否"。
- **★ 为必过项**：任一项未通过即不合格。其余项按通过比例计分，≥80% 为风格对路。
- 阈值取自 3 个原片的范围（见 `style_profile.md`），向外放宽约 10%。标注"倾向"的项不设为必过。

## S：脚本检查（13 项）

| # | 检查项 | 判定方法 | 是否必过 |
|---|---|---|---|
| S1 | 核心问题句出现在 ≤60 s 处，且不晚于全片的 15%（时长 ≤3 分钟时为 ≤20%） | 看第一个含核心问句的 section 的 `start_seconds` | ★ |
| S2 | 核心问题出现之前，旁白里没有说出答案的机制 | 人工检查开场各 section | ★ |
| S3 | `beat_type` 为 demonstration 或 transformation 的 section，加上顿悟（style_label 为"顿悟"）的 section，时长合计 ≥55% | 用 `metadata.sections` 汇总 | ★ |
| S4 | 存在一个"朴素尝试"或"朴素定义"，并在后文被修正或证明失效 | 人工检查（倾向，2/3） | |
| S5 | 每个推导或顿悟 section 都写了 `hold_time_seconds` ≥ 4 | 检查 `metadata.sections` | ★ |
| S6 | 顿悟 section 的 `delivery_cues` 满足：pace 为 slow 或 measured，`pause_after_seconds` 在 0.3–1.0 之间，`emphasis_words` 非空 | 检查 section | |
| S7 | 主结论之后有"严谨补丁"段（说明近似条件、适用边界或修正） | style_label 中有"严谨补丁" | ★ |
| S8 | 结尾有总结（复述推理链），强调思路本身，并回到开场的朴素尝试或开场画面；可以推广到其他领域，有续集时才预告；**不以给观众出题结尾** | 人工检查（3/3：pi 13:05–14:56，nn 片尾，entropy 片尾） | |
| S9 | 生活类比 ≤1 个，且紧接着映射回数学对象；没有给数学操作硬套外号或自造术语（如"原料""探针"） | 人工计数 | |
| S10 | 总字数与目标时长的偏差在 ±20% 以内；超出时在 proposal 里写明原因。目标时长按所用音色的实测字速估算（yunjian 为 4.04 字/秒），不得为满足本项删去人称、连接词或必要的解释 | 统计所有 section 的 `provider_text` 字数 | |
| S11 | `metadata.sections` 中每个 visual 只描述一个视觉想法，并声明了黄色焦点对象 | 人工检查 | |
| S12 | 出现具体数值、矩阵或公式结果的 section 都有 `numeric_check`，且复算正确 | 人工复算 | ★ |
| S13 | 语气："我们"≥5‰、"你"≥5‰；没有讲解者自述（"我数了一下"）、说教（"看完你就能……"）、口号式压缩（"只有两步"）；关键机制先讲直觉再写公式 | 统计人称密度，再逐句朗读检查（规则见 skills/creative/style-math-phase-space.md Step 5，案例见 notes/语气问题.md） | ★ |

## V：成片检查（10 项）

| # | 检查项 | 数据来源 | 阈值 | 是否必过 |
|---|---|---|---|---|
| V1 | 切镜频率 | metrics.json `cuts_per_min` | ≤ 3.0 | ★ |
| V2 | 镜头中位长 | `shot_len_median_s` | ≥ 8 s（长片）；≥ 5 s（≤3 分钟） | |
| V3 | 画面静止秒占比 | `motion_static_share` | ≥ 0.35 | ★ |
| V4 | 剧烈变化秒占比 | `motion_high_share` | ≤ 0.08 | |
| V5 | 暗色占比 | `dark_share` | ≥ 0.75 | ★ |
| V6 | 程序动画在网格帧中的占比 | visual_modes.json `frame_share_by_mode.program_anim` | ≥ 0.75 | ★ |
| V7 | 每分钟视觉模式数 | `modes_per_minute_mean` | ≤ 2.5 | |
| V8 | 说话与空档的响度落差（检验是否没有持续 BGM） | audio_gaps.json `speech_to_gap_drop_db` | ≥ 10 dB | |
| V9 | 中文字速 | extras.json：中文字数 ÷ `speech_seconds` | 4.1–4.8 字/秒（首次 TTS 后按校准值调整） | ★ |
| V10 | 推导与顿悟节拍的 motion_type | beats_metrics.json | ≥50% 判为 static_image 或 animated_still（即"画一步、停住讲"） | |

## 不计分的观察项（倾向或无证据，仅记录）

- 揭晓后 10 s 内有 ≥1 s 停顿的比例（beats_metrics `silence_test`）。原片为 3/13，**无证据**，不作要求。
- 弹幕高峰是否落在"具体、可抢答"的步骤上（倾向，3/3，但证据弱）。
