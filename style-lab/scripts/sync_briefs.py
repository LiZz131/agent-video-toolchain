"""Sync per-scene fields of output/work/<id>.brief.json from analysis/<id>/beats_metrics.json
and visual_modes.json (both produced by `analyze.py --extras`).

Usage: python scripts/sync_briefs.py <id> [<id> ...]
Fields written per scene (matched by scene_index == beat idx): beat_label, secondary,
production_method, motion_type, hold_pattern (only when build_then_hold), and
start/end times. style_profile.visual_modes is replaced with the 10 s grid census.
"""
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent

for i in sys.argv[1:]:
    bp = LAB / "output" / "work" / f"{i}.brief.json"
    brief = json.loads(bp.read_text(encoding="utf-8"))
    bm = json.loads((LAB / "analysis" / i / "beats_metrics.json").read_text(encoding="utf-8"))
    vm = json.loads((LAB / "analysis" / i / "visual_modes.json").read_text(encoding="utf-8"))
    beats = {b["idx"]: b for b in bm["beats"]}
    for sc in brief["structure_analysis"]["scenes"]:
        b = beats[sc["scene_index"]]
        sc["start_time"], sc["end_time"] = b["start"], b["end"]
        sc["beat_label"] = b["label"]
        if b.get("secondary"):
            sc["beat_secondary"] = b["secondary"]
        else:
            sc.pop("beat_secondary", None)
        sc["production_method"] = b["production_method"]
        sc["motion_type"] = b["motion_type"]
        if b.get("hold_pattern"):
            sc["hold_pattern"] = b["hold_pattern"]
        else:
            sc.pop("hold_pattern", None)
    brief["structure_analysis"]["total_scenes"] = len(brief["structure_analysis"]["scenes"])
    brief["style_profile"]["visual_modes"] = {
        "basis": "每 10 s 一帧网格（analysis/%s/grid10），10 类，见 output/work/_tags.md" % i,
        "distinct": vm["distinct_modes_total"], "per_minute_mean": vm["modes_per_minute_mean"],
        "primary_switches_per_min": vm["primary_mode_switches_per_min"],
        "frame_share": vm["frame_share_by_mode"]}
    bp.write_text(json.dumps(brief, ensure_ascii=False, indent=2), encoding="utf-8")
    print(i, "synced", len(beats), "beats")
