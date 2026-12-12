"""Build the `math-phase-space` playbook (3b1b-inspired guided-derivation style).

Run (after `source /f/AI_Tools/Agent-Video/env.sh`):
    F:/AI_Tools/Agent-Video/OpenMontage/.venv/Scripts/python.exe output/3b1b/build_playbook.py

Uses lib.playbook_generator.generate_playbook() on top of `minimalist-diagram`.
Every number below is traced to style-lab analysis data; see output/3b1b/style_profile.md.
Re-run after adding samples. Does NOT call save_playbook (stage 4 installs it).
"""
import sys
from pathlib import Path

import yaml

OM = Path(r"F:\AI_Tools\Agent-Video\OpenMontage")
sys.path.insert(0, str(OM))
from lib.playbook_generator import generate_playbook  # noqa: E402
from styles.playbook_loader import validate_playbook  # noqa: E402

NAME = "math-phase-space"
OUT = Path(__file__).resolve().parent / "playbook.yaml"

# Palette (Okabe-Ito colour-blind-safe hues): black field (dark_share 0.85-0.88) + semantic accents. Hues deliberately NOT the
# original channel's blue/brown; only the principle "each colour has one meaning, yellow = focus".
FOCUS = "#F0E442"      # current focus / highlight box (yellow = focus, 3/3)
OBJ_A = "#56B4E9"      # object / quantity A
OBJ_B = "#E69F00"      # object / quantity B, or negative direction
REGION = "#009E73"     # target region / positive / result
TEXT = "#F5F5F0"

context = {
    "mood": "focused, patient, quietly delighted",
    "pace": "deliberate",
    "tone": "educational",           # generator maps to category=minimalist
    "colors": {"primary": [TEXT, "#BDBDBD"], "accent": [FOCUS, OBJ_A, OBJ_B, REGION],
               "background": "#000000", "text": TEXT},
    "fonts": {"headings": "Noto Serif SC", "body": "Noto Sans SC"},
}
pb = generate_playbook(NAME, context, base_playbook="minimalist-diagram")

pb["identity"]["best_for"] = ("一条推理链为核心的数学 / 物理 / CS 概念（证明、算法、'为什么某公式成立'），"
                              "8 分钟以上中长视频；全部画面可由 Manim / Remotion 代码生成")
pb["visual_language"]["color_palette"]["muted"] = "#8C8C8C"
pb["visual_language"]["composition"] = ("居中主图 + 大量留白；常驻双区：一区放抽象图（公式 / 坐标 / 网络），"
                                        "一区放具体例子（实物模型 / 数值样例），两区同步变化")
pb["visual_language"]["texture"] = "纯黑平涂，无纹理，无渐变；线条细而清晰"

pb["typography"]["code"] = {"font": "JetBrains Mono", "weight": 400}
pb["typography"]["stat_card"] = {"font": "Noto Serif SC", "weight": 600, "size_multiplier": 2.0}
pb["typography"]["headings"]["weight"] = 600
pb["typography"]["weight_matrix"] = {"title": 600, "heading": 600, "body": 400, "caption": 300}

# Motion: cuts 1.2-2.0/min, median shot 12.8-32.7 s, static_share 0.39-0.68, high_share 0.025-0.061
pb["motion"]["transitions"] = ["transform", "zoom-into-inset", "fade"]
pb["motion"]["animation_style"] = ("build_then_hold：逐个元素绘入 / 变形（smooth，无回弹），"
                                   "每步搭完后画面保持、旁白继续讲；用连续变形代替硬切")
pb["motion"]["pacing_rules"] = {
    "min_scene_hold_seconds": 4.0,       # holds after each build step
    "max_scene_hold_seconds": 90,        # p90 shot length 84-123 s
    "text_card_hold_seconds": 5.0,
    "stat_card_hold_seconds": 5.0,
    "transition_duration_seconds": 1.2,  # transforms, not cuts
}
pb["motion"]["entrance"] = "draw-in（路径绘制）或 write（公式逐字写出）"
pb["motion"]["exit"] = "fade-out 或 transform 成下一步"

# Audio: speech-to-gap drop 13.5-20 dB -> near-silent bed
pb["audio"] = {
    "voice_style": "单人旁白，平静、清晰、略带好奇；'我们一起推'与'我对你说'交替，语速约 4.4 字/秒（4.1-4.8）",
    "music_mood": "几乎无配乐；如需，仅用极轻钢琴 / 环境垫底，段落转折处可短暂抬起",
    "music_volume": 0.04,
    "sfx_style": "无或极少；不为每个动画配音效",
    "ducking_threshold_db": -2,
    "voice_variation_allowed": True,
    "hero_moment_voice_shift": "顿悟句稍慢、降调，句末留 0.5-1 s；画面保持 ≥4 s（旁白可继续）",
    "transition_voice_shift": "'但是……'重新挂起问题时语气上扬，短停后再进入下一段",
}

pb["asset_generation"]["image_prompt_prefix"] = "minimal mathematical diagram, pure black background, thin bright lines, "
pb["asset_generation"]["image_negative_prompt"] = "photorealistic, busy, gradient, texture, cartoon mascot, 3d render"
pb["asset_generation"]["diagram_style"] = "黑底细线；每个视频先定一张语义色表，黄色只留给当前焦点"
pb["asset_generation"]["consistency_anchors"] = [
    "Pure black (#000000) background in every derivation scene",
    f"Yellow ({FOCUS}) is reserved for the current focus / highlight box",
    "Each colour keeps one meaning for the whole video",
    "Abstract diagram and concrete example share the frame and move together",
]

pb["overlays"] = {
    "stat_card": {"bg": "#000000", "border": FOCUS, "text": TEXT, "radius": 0, "shadow": "none"},
    "key_term": {"bg": "#000000", "text": FOCUS, "radius": 0},
    "section_title": {"bg": "#000000", "text": TEXT, "accent": FOCUS},
    "code_block": {"bg": "#111111", "text": "#D9D9D9", "highlight": FOCUS},
}

pb["quality_rules"] = [
    "开场 60 秒内出现核心问题句，且不揭示机制（3/3）",
    "推导 + 顿悟 ≥ 55% 叙事时长（实测 58-64%）",
    "每个推导步骤 build 后画面保持 ≥4 s；不用硬切推进推导",
    "切镜 ≤ 3 次/分（实测 1.2-2.0）；画面静止秒占比 ≥ 0.35",
    "黄色只用于当前焦点；同一颜色全片只有一个含义",
    "主结论后有一段严谨补丁（近似条件 / 适用边界 / 现代修正）",
    "结尾把方法推广到至少一个其他领域，并给出一个开放问题或续集预告",
    "屏幕文字只放标签、公式、关键词，不复述整句旁白",
]

pb["taste_profile"] = {
    "design_read": ("中长篇推导型解释：让观众在黑底上'亲手'重走一遍推理，安静、耐心、可信；"
                    "每个画面只服务当前一步，留出读图时间"),
    # visual modes 5-7, 1.82-2.06 modes/min, program_anim 82-93% of grid frames
    "visual_variance": 3,
    # cuts 1.2-2.0/min, high_share 0.025-0.061, static_share 0.39-0.68
    "motion_intensity": 2,
    # 86-99% of frames carry labels/formulas but one idea per beat (48-53 s beats)
    "information_density": 6,
    "palette_discipline": "黑底 + 4 个语义强调色；黄=焦点；不用渐变、不用装饰色",
    "layout_variation": "两种场景族：抽象图+具体例子的双区帧（主力）；居中字卡/表格（总结、对照）",
    "reference_strategy": "无需 AI 参考图；先画出第一帧的双区布局草图，确认语义色表后再批量写动画",
    "anti_patterns": [
        "为了'节奏感'而硬切或加转场特效",
        "一次把整张图全部画出",
        "顿悟后立刻跳下一个话题，不给画面保持",
        "生活类比堆砌（原作每片 0-1 个）",
        "使用原作的角色形象或频道配色",
        "AI 视频生成的画面替代可计算的图解",
    ],
    "quality_gates": [
        "关掉声音只看画面，能看出推理的顺序",
        "随机抽一帧，黄色标出的东西就是此刻旁白在讲的东西",
        "前 60 秒能说出核心问题，但说不出答案",
    ],
}
pb["chart_palette"] = [FOCUS, OBJ_A, OBJ_B, REGION, "#BDBDBD"]
pb["color_rules"] = {"harmony_type": "triadic", "contrast_validation": True, "colorblind_safe": True}

validate_playbook(pb)
OUT.write_text(yaml.safe_dump(pb, allow_unicode=True, sort_keys=False), encoding="utf-8")
print("wrote", OUT)
