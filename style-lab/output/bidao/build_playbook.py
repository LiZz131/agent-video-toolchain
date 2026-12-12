"""Build the `lab-detective` playbook (毕导-inspired everyday-anomaly explainer, fully automated).

Run (after `source /f/AI_Tools/Agent-Video/env.sh`):
    F:/AI_Tools/Agent-Video/OpenMontage/.venv/Scripts/python.exe output/bidao/build_playbook.py

Base: `flat-motion-graphics` (pace fast, off-center framing), but the background is flipped to
"bright footage / stock first, dark source-frame as accent" per user decision (stage 2).
Main version assumes NO on-camera host and NO live shooting; see output/bidao/style_profile.md §7.
Does NOT call save_playbook (stage 4 installs it).
"""
import sys
from pathlib import Path

import yaml

OM = Path(r"F:\AI_Tools\Agent-Video\OpenMontage")
sys.path.insert(0, str(OM))
from lib.playbook_generator import generate_playbook  # noqa: E402
from styles.playbook_loader import validate_playbook  # noqa: E402

NAME = "lab-detective"
OUT = Path(__file__).resolve().parent / "playbook.yaml"

BG = "#F6F4EF"          # bright footage-first field (dark_share 0.30-0.42 in originals)
INK = "#1A1A1A"
BANNER = "#2F6FD8"      # blue banner with white text (theorem / step labels, 2/3)
HERO = "#FFD23F"        # yellow hero 花字 with black stroke (3/3)
KEY = "#FF8A00"         # keyword highlight in subtitles (2/3)
FRAME = "#0E1A2B"       # dark source-frame / theory panel accent

context = {
    "mood": "curious, mischievous, hands-on",
    "pace": "fast",
    "tone": "playful",                 # generator maps to category=motion-graphics
    "colors": {"primary": [BANNER, INK], "accent": [HERO, KEY, FRAME], "background": BG, "text": INK},
    "fonts": {"headings": "Noto Sans SC", "body": "Noto Sans SC"},
}
pb = generate_playbook(NAME, context, base_playbook="flat-motion-graphics")

pb["identity"]["best_for"] = ("从日常物品 / 生活争议切入的物理、化学、生物、数学科普（3-12 分钟），"
                              "全自动：画外音 + 实物特写素材 + 程序图解 + 花字 + 卡通/梗图插段")
pb["visual_language"]["color_palette"]["muted"] = "#666666"
pb["visual_language"]["composition"] = ("亮色实物特写为主，主体占画面中心或三分点；大号花字压在主体前或后；"
                                        "深色素材框 / 理论面板只在引用素材、原理图时出现，作为强调")
pb["visual_language"]["texture"] = "真实素材质感；花字平涂+描边；理论面板深色网格底"

pb["typography"]["headings"] = {"font": "Noto Sans SC", "weight": 900, "tracking": "0"}
pb["typography"]["body"] = {"font": "Noto Sans SC", "weight": 500, "line_height": 1.4}
pb["typography"]["stat_card"] = {"font": "Noto Sans SC", "weight": 900, "size_multiplier": 4.0}
pb["typography"]["weight_matrix"] = {"title": 900, "heading": 800, "body": 500, "caption": 400}

# Motion: cuts 11.8-18.4/min, median shot 2.37-3.47 s, p90 6.6-9.9 s, high_share 0.40-0.48
pb["motion"]["transitions"] = ["cut", "punch-in", "whip", "source-frame-in", "chapter-card"]
pb["motion"]["animation_style"] = "花字弹入带轻回弹；标注线快速绘出；反转处配速度线/震屏；卡通插段≤5 s"
pb["motion"]["pacing_rules"] = {
    "min_scene_hold_seconds": 1.0,
    "max_scene_hold_seconds": 8,         # p90 shot 6.6-9.9 s
    "text_card_hold_seconds": 1.5,
    "stat_card_hold_seconds": 2.0,
    "transition_duration_seconds": 0.2,
}
pb["motion"]["entrance"] = "pop-in（0.8→1.08→1.0）或 hard cut"
pb["motion"]["exit"] = "hard cut"

# Audio: speech-to-gap drop 3.9-8.0 dB -> continuous / intermittent BGM + SFX
pb["audio"] = {
    "voice_style": "单人画外音，口语、短句、反差处加重；约 5.0 字/秒（4.8-5.4）；不模仿任何真人主播的声音或口头禅",
    "music_mood": "轻快节奏型 BGM 全程铺底；悬念段换悬疑垫乐，揭晓 / 段子处切换或抬起",
    "music_volume": 0.18,
    "sfx_style": "花字弹入 pop、揭晓 hit、段子处喜剧音效；每个揭晓至少一个音效点",
    "ducking_threshold_db": -6,
    "voice_variation_allowed": True,
    "hero_moment_voice_shift": "揭晓句前半句压低、'竟然'处抬高并加重；揭晓后不留白，直接接梗或下一句",
    "transition_voice_shift": "替观众提问（'有的同学可能会说……'）时换成质疑语气",
}

pb["asset_generation"]["image_prompt_prefix"] = "bright macro product photo of everyday object, clean light background, high detail, "
pb["asset_generation"]["image_negative_prompt"] = "dark moody, text, watermark, fake lab result, celebrity, real person likeness"
pb["asset_generation"]["diagram_style"] = "深色网格面板上的亮色线条图解，中英双语小标题；结论处用黄色圈注或细白线标注"
pb["asset_generation"]["consistency_anchors"] = [
    "Bright, light-background close-ups of the everyday object in every evidence shot",
    f"Hero captions: ultra-bold black-stroked yellow ({HERO}) text",
    f"Theory / quoted material appears only inside a dark panel ({FRAME}) with a source label",
    "Each video picks one subject colour from the object itself (e.g. blueberry blue) and reuses it",
]
pb["asset_generation"]["default_vignette"] = False

pb["overlays"] = {
    "hero_title": {"text": HERO, "border": "#000000", "accent": KEY},
    "section_title": {"bg": "#FFFFFF", "text": INK, "accent": INK},     # chapter card (light 个例)
    "key_term": {"bg": BANNER, "text": "#FFFFFF", "radius": 2},          # blue banner
    "stat_card": {"bg": FRAME, "border": HERO, "text": "#FFFFFF", "radius": 4},
    "provider_chip": {"bg": "#000000", "text": "#FFFFFF", "radius": 2},  # "素材来源于 X"
    "stat_reveal": {"text": HERO, "highlight": KEY},
}

pb["quality_rules"] = [
    "核心问题在 60 秒内出现，并以一句反常识断言或质疑常识的问句开场（3/3）",
    "每 80-150 s 至少一个由证据推出的小揭晓（实测 80-146 s）",
    "切镜 10-20 次/分，镜头中位 2-4 s（实测 11.8-18.4 / 2.4-3.5）",
    "每分钟至少 3 种视觉模式；主模式每分钟切换 ≥3 次",
    "凡展示'结果'的镜头只用真实图库素材或程序图解；AI 生成画面只做空镜、氛围，不冒充实验结果",
    "引用素材一律进深色素材框并标注来源；只用可授权素材",
    "至少一次'替观众说出质疑'，至少一处伏笔回扣",
    "揭晓后 1 s 内接下一句或一个梗，不留静默",
    "收尾 = 生活应用 + 一句升华 + 行动号召",
]

pb["taste_profile"] = {
    "design_read": ("大众向生活科学侦探：用日常物品勾起'等等，这不对吧'，再用一串眼见为实的证据和反差揭晓"
                    "把定理翻译成生活常识；热闹、好笑、可信"),
    # 8-9 visual modes, 3.38-3.73 modes/min, primary switches 3.5-3.75/min
    "visual_variance": 8,
    # cuts 11.8-18.4/min, high_share 0.398-0.482, static_share 0.03-0.083
    "motion_intensity": 8,
    # one claim per shot; screen text frames 0.375-0.656, big text 0.125-0.417
    "information_density": 4,
    "palette_discipline": "亮色素材为底；题材主色 1 个 + 黄色花字 + 橙色关键词；深色只给素材框 / 理论面板",
    "layout_variation": "场景族：实物特写+花字；深色理论面板；深色引用素材框；卡通/梗图插段；章节字卡",
    "reference_strategy": "每支片先定题材主色与 1 张实物特写参考图；卡通插段角色先出 1 张定妆图",
    "anti_patterns": [
        "长时间单一画面（>8 s 无变化）",
        "用 AI 生成画面冒充实验或测量结果",
        "揭晓后留长静默",
        "模仿任何真人主播的形象、人设、口头禅或声音",
        "低俗梗作为主要笑点",
        "引用素材不标来源",
    ],
    "quality_gates": [
        "前 60 秒能复述出'哪条常识被质疑了'",
        "每个揭晓都有一个画面证据（素材或图解）",
        "删掉所有段子后知识链仍完整",
    ],
}
pb["chart_palette"] = [BANNER, HERO, KEY, "#2BB673", "#E5484D"]
pb["color_rules"] = {"harmony_type": "complementary", "contrast_validation": True, "colorblind_safe": True}

validate_playbook(pb)
OUT.write_text(yaml.safe_dump(pb, allow_unicode=True, sort_keys=False), encoding="utf-8")
print("wrote", OUT)
