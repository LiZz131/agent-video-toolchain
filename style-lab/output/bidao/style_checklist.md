# lab-detective 风格符合度检查表（全自动版）

**用法：**
- **S 部分**（脚本阶段）：人工对照 `script.json` 判定。
- **V 部分**（成片阶段）：先运行 `analyze.py <id>` 和 `analyze.py <id> --extras`，再按输出的数值判定。
- 每项只判"是 / 否"。**★ 为必过项**；其余项的通过率 ≥80% 即视为风格对路。
- 阈值取自 3 个原片的数值范围，再适度放宽。

## S：脚本检查（14 项）

| # | 检查项 | 判定方法 | 必过 |
|---|---|---|---|
| S1 | 核心问题出现在 ≤60 s 处，且在全片前 15% 以内 | 第一个核心问句所在 section 的 `start_seconds` | ★ |
| S2 | 开场有一句反常识断言或质疑常识的问句，且切入点是日常物品或生活争议 | 人工 | ★ |
| S3 | 至少 3 个可视证据，每个都写了 `metadata.sections.<id>.evidence_type` | 计数 | ★ |
| S4 | 有"结果"的证据都是 `stock_photo` 或 `diagram`，**没有用 `ai_ambient` 冒充结果** | 检查 evidence_type | ★ |
| S5 | 小揭晓（`reveal: true` 或含"竟然 / 居然"的揭晓句）平均间隔 ≤150 s；时长 ≤3 分钟的片子至少 2 个 | 计数 | ★ |
| S6 | 至少 1 处"替观众说出质疑"，紧接着给出证据回应 | 人工 | |
| S7 | 至少 1 处伏笔回扣：结尾或顿悟处提到开场的物品或案例 | 人工 | |
| S8 | 每个揭晓 section 的 `delivery_cues.pause_after_seconds` ≤ 0.3 | 检查 | |
| S9 | 段子 3–7 处（短片可以 ≥1），段子(过场) ≤1 处且 ≤20 s；删掉段子后知识链仍完整 | 人工 | |
| S10 | 收尾包含：生活应用 + 一句升华 + 行动号召 | 人工 | |
| S11 | 总字数在 目标秒数 × 4.35（5.0 字/秒 × 0.87）的 ±10% 以内 | 字数统计 | ★ |
| S12 | 不含任何模仿真人主播的口头禅、自称或人设 | 人工 | ★ |
| S13 | 每个证据 section 和引用素材 section 同时写了 `source_ref`（知识出处）和 `asset_source`（素材授权） | 检查 | ★ |
| S14 | 每个 `reveal: true` 的 section 至少有一个反差词（竟然 / 居然 / 没想到） | 人工 | |

## V：成片检查（10 项）

| # | 检查项 | 数据 | 阈值 | 必过 |
|---|---|---|---|---|
| V1 | 每分钟切镜数 | metrics `cuts_per_min` | 10–20 | ★ |
| V2 | 镜头时长中位数 | `shot_len_median_s` | 2–4 s | |
| V3 | 画面几乎静止的时长占比 | `motion_static_share` | ≤ 0.10 | ★ |
| V4 | 剧烈变化的时长占比 | `motion_high_share` | ≥ 0.30 | |
| V5 | 视觉模式种类 | visual_modes `distinct_modes_total` | ≥ 6 | ★ |
| V6 | 每分钟出现的视觉模式数 | `modes_per_minute_mean` | ≥ 3.0 | |
| V7 | 暗色占比（检查是否以亮色素材为主） | `dark_share` | ≤ 0.50 | ★ |
| V8 | 说话与空档的响度落差（检查是否有持续 BGM） | audio_gaps `speech_to_gap_drop_db` | ≤ 9 dB | |
| V9 | 中文语速 | extras：whisper 字数 ÷ speech_seconds | 4.8–5.4 字/秒（首次 TTS 后按校准值调整） | ★ |
| V10 | 揭晓后 10 s 内出现 ≥1 s 停顿的比例 | beats_metrics `silence_test.reveal_hit_rate` | ≤ 0.3 | |
