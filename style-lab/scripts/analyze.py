"""Per-video style analysis for style-lab.

Usage (run with the OpenMontage venv python, after `source env.sh`):
    python analyze.py <id> [<id> ...]      # ids from analysis/manifest.json
    python analyze.py --all
    python analyze.py --all --skip transcribe   # reuse existing transcripts

Outputs go to style-lab/analysis/<id>/:
    transcript.json / .txt   faster-whisper large-v3 (word timestamps) - original audio language
    subtitles.json / .txt    OCR of burned-in subtitles (author-proofread text; zh + en lines)
    shots.json               PySceneDetect shot boundaries
    motion.json              visual-change curve (2 samples/s) - animation tempo, works for 3b1b
    frames/*.jpg, sheets/*.jpg   keyframes and 4x3 contact sheets (timestamps burned in)
    screen_text.json         OCR of on-screen text in keyframes, subtitle strip excluded
    palette.json             k-means colour palette over keyframes
    danmaku.json             danmaku density curve, z-score peaks with narration/subtitle context
    audio.json               per-second loudness
    metrics.json             headline numbers for cross-video comparison
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

LAB = Path(__file__).resolve().parent.parent
MANIFEST = LAB / "analysis" / "manifest.json"
LANG = {"3b1b": "en", "bidao": "zh"}
ZH_PROMPT = "以下是普通话视频的旁白，使用简体中文和标点符号。"
SUB_TOP = 0.80  # burned-in subtitles live in the bottom 20% of the frame
CJK = re.compile(r"[一-鿿]")


def load_manifest() -> dict[str, dict]:
    return {e["id"]: e for e in json.loads(MANIFEST.read_text(encoding="utf-8"))}


def dump(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def fmt_ts(sec: float) -> str:
    m, s = divmod(int(sec), 60)
    return f"{m:02d}:{s:02d}"


_OCR = None


def ocr_engine():
    global _OCR
    if _OCR is None:
        from rapidocr_onnxruntime import RapidOCR

        # default det_limit_type='min' upscales thin strips ~8x and is 30x slower
        _OCR = RapidOCR(det_limit_type="max", det_limit_side_len=960, intra_op_num_threads=8)
    return _OCR


def ocr(img) -> list[tuple[list, str, float]]:
    res, _ = ocr_engine()(img, use_cls=False)
    return [(b, t, float(s)) for b, t, s in (res or []) if float(s) >= 0.6]


# ---------------------------------------------------------------- transcript
_WHISPER = None


def transcribe(video: Path, lang: str, out: Path) -> list[dict]:
    global _WHISPER
    from faster_whisper import WhisperModel

    if _WHISPER is None:
        _WHISPER = WhisperModel("large-v3", device="cuda", compute_type="float16")
    segs, _ = _WHISPER.transcribe(
        str(video), language=lang, vad_filter=True, beam_size=5, word_timestamps=True,
        initial_prompt=ZH_PROMPT if lang == "zh" else None, condition_on_previous_text=False,
    )
    rows = []
    for s in segs:
        rows.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
                     "words": [[round(w.start, 2), round(w.end, 2)] for w in (s.words or [])]})
    dump(out / "transcript.json", rows)
    (out / "transcript.txt").write_text(
        "\n".join(f"[{fmt_ts(r['start'])}] {r['text']}" for r in rows), encoding="utf-8")
    return rows


def speech_seconds(transcript: list[dict], gap: float = 0.35) -> float:
    """Total voiced time from word timestamps; pauses longer than `gap` are not counted."""
    spans = sorted(w for r in transcript for w in r.get("words", []))
    if not spans:
        return sum(r["end"] - r["start"] for r in transcript)
    total, (cs, ce) = 0.0, spans[0]
    for s, e in spans[1:]:
        if s - ce <= gap:
            ce = max(ce, e)
        else:
            total += ce - cs
            cs, ce = s, e
    return total + ce - cs


# ------------------------------------------- subtitle OCR + motion (1 pass)
def norm(s: str) -> str:
    return re.sub(r"[\s，。,.!！?？、：:；;\"'“”‘’（）()]", "", s)


def same_line(prev: dict, zh: str, en: str) -> bool:
    """Same subtitle as the previous sample? Chinese line decides; English only if no Chinese.
    Fuzzy match absorbs OCR jitter between frames (e.g. 'ind' vs 'find')."""
    from difflib import SequenceMatcher

    a, b = (norm(prev["zh"]), norm(zh)) if (zh or prev["zh"]) else (norm(prev["en"]), norm(en))
    return bool(a) and bool(b) and SequenceMatcher(None, a, b).ratio() >= 0.8


def subtitles_and_motion(video: Path, out: Path, rate: float = 2.0) -> tuple[list[dict], dict]:
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    step = max(1, round(fps / rate))
    subs: list[dict] = []
    diffs: list[float] = []
    prev_small = None
    idx = 0
    while True:
        ok = cap.grab()
        if not ok:
            break
        if idx % step == 0:
            ok, img = cap.retrieve()
            if not ok:
                break
            t = idx / fps
            H = img.shape[0]
            top = int(H * SUB_TOP)
            # motion: mean abs diff of a small grey thumbnail, subtitle strip excluded
            small = cv2.resize(cv2.cvtColor(img[:top], cv2.COLOR_BGR2GRAY), (96, 54)).astype(np.float32)
            if prev_small is not None:
                diffs.append(float(np.abs(small - prev_small).mean()))
            prev_small = small
            # subtitles
            lines = sorted(ocr(img[top:]), key=lambda r: r[0][0][1])
            zh = " ".join(t_ for _, t_, _ in lines if CJK.search(t_))
            en = " ".join(t_ for _, t_, _ in lines if not CJK.search(t_))
            if subs and same_line(subs[-1], zh, en):
                subs[-1]["end"] = round(t + 1 / rate, 2)
            elif zh or en:
                subs.append({"start": round(t, 2), "end": round(t + 1 / rate, 2), "zh": zh, "en": en})
        idx += 1
    cap.release()
    dump(out / "subtitles.json", subs)
    (out / "subtitles.txt").write_text(
        "\n".join(f"[{fmt_ts(s['start'])}] {s['zh']}" + (f"  ||  {s['en']}" if s["en"] else "") for s in subs),
        encoding="utf-8")
    d = np.array(diffs) if diffs else np.zeros(1)
    per_sec = [round(float(d[i : i + int(rate)].mean()), 2) for i in range(0, len(d), int(rate))]
    motion = {"samples_per_second": rate, "per_second": per_sec, "mean": round(float(d.mean()), 2),
              "p90": round(float(np.percentile(d, 90)), 2),
              "static_share": round(float((d < 1.0).mean()), 3),     # near-frozen frames
              "high_share": round(float((d > 15.0).mean()), 3)}      # cuts / big motion
    dump(out / "motion.json", motion)
    return subs, motion


# --------------------------------------------------------------------- shots
def detect_shots(video: Path, out: Path, duration: float) -> list[dict]:
    from scenedetect import AdaptiveDetector, detect

    scenes = detect(str(video), AdaptiveDetector())
    shots = [{"start": round(a.seconds, 2), "end": round(b.seconds, 2)} for a, b in scenes]
    if not shots:
        shots = [{"start": 0.0, "end": round(duration, 2)}]
    for s in shots:
        s["len"] = round(s["end"] - s["start"], 2)
    dump(out / "shots.json", shots)
    return shots


# ------------------------------------------------- frames, text & palette
def sample_times(shots: list[dict], every: float = 15.0, cap: int = 96) -> list[float]:
    """One frame per shot midpoint, plus every `every` s inside long shots."""
    ts: list[float] = []
    for s in shots:
        ts.append((s["start"] + s["end"]) / 2)
        t = s["start"] + every
        while t < s["end"] - every / 2:
            ts.append(t)
            t += every
    ts = sorted(set(round(t, 2) for t in ts))
    if len(ts) > cap:
        idx = np.linspace(0, len(ts) - 1, cap).round().astype(int)
        ts = [ts[i] for i in sorted(set(idx))]
    return ts


def grab_frames(video: Path, times: list[float], out: Path):
    fdir = out / "frames"
    fdir.mkdir(exist_ok=True)
    for old in fdir.glob("*.jpg"):
        old.unlink()
    cap = cv2.VideoCapture(str(video))
    frames = []
    for t in times:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, img = cap.read()
        if ok:
            cv2.imwrite(str(fdir / f"{int(t):05d}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 88])
            frames.append((t, img))
    cap.release()
    return frames


def contact_sheets(frames, out: Path, cols: int = 4, rows: int = 3) -> int:
    sdir = out / "sheets"
    sdir.mkdir(exist_ok=True)
    for old in sdir.glob("*.jpg"):
        old.unlink()
    per, n = cols * rows, 0
    for i in range(0, len(frames), per):
        tiles = []
        for t, img in frames[i : i + per]:
            im = cv2.resize(img, (480, int(480 * img.shape[0] / img.shape[1])))
            cv2.rectangle(im, (0, 0), (78, 24), (0, 0, 0), -1)
            cv2.putText(im, fmt_ts(t), (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            tiles.append(im)
        h = max(t.shape[0] for t in tiles)
        tiles = [cv2.copyMakeBorder(t, 0, h - t.shape[0], 0, 0, cv2.BORDER_CONSTANT) for t in tiles]
        while len(tiles) % cols:
            tiles.append(np.zeros_like(tiles[0]))
        grid = np.vstack([np.hstack(tiles[r : r + cols]) for r in range(0, len(tiles), cols)])
        n += 1
        cv2.imwrite(str(sdir / f"sheet_{n:02d}.jpg"), grid, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return n


def screen_text(frames, out: Path) -> dict:
    rows = []
    for t, img in frames:
        H, W = img.shape[:2]
        items = []
        for box, txt, score in ocr(img):
            ys = [p[1] for p in box]
            if min(ys) >= H * SUB_TOP:  # subtitle strip - covered by subtitles.json
                continue
            xs = [p[0] for p in box]
            items.append({"text": txt, "h_rel": round((max(ys) - min(ys)) / H, 3),
                          "x_rel": round(min(xs) / W, 2), "y_rel": round(min(ys) / H, 2)})
        rows.append({"t": round(t, 2), "at": fmt_ts(t), "items": items})
    with_text = [r for r in rows if r["items"]]
    heights = [i["h_rel"] for r in rows for i in r["items"]]
    res = {"frames": rows,
           "frames_with_text_share": round(len(with_text) / max(len(rows), 1), 3),
           "big_text_frames_share": round(sum(any(i["h_rel"] > 0.12 for i in r["items"]) for r in rows)
                                          / max(len(rows), 1), 3),  # 花字 / title-sized text
           "median_text_h_rel": round(float(np.median(heights)), 3) if heights else 0}
    dump(out / "screen_text.json", res)
    return res


def palette(frames, out: Path, k: int = 10) -> list[dict]:
    px = np.vstack([cv2.resize(img[: int(img.shape[0] * SUB_TOP)], (96, 44), interpolation=cv2.INTER_AREA)
                    .reshape(-1, 3) for _, img in frames]).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 0.5)
    _, labels, centers = cv2.kmeans(px, k, None, crit, 4, cv2.KMEANS_PP_CENTERS)
    share = np.bincount(labels.ravel(), minlength=k) / len(labels)
    rows = []
    for c, s in sorted(zip(centers, share), key=lambda x: -x[1]):
        b, g, r = (int(v) for v in c)
        hsv = cv2.cvtColor(np.uint8([[[b, g, r]]]), cv2.COLOR_BGR2HSV)[0, 0]
        rows.append({"hex": f"#{r:02X}{g:02X}{b:02X}", "share": round(float(s), 3),
                     "sat": int(hsv[1]), "val": int(hsv[2])})
    dump(out / "palette.json", rows)
    return rows


# ------------------------------------------------------------------- danmaku
_ASS_RE = re.compile(r"^Dialogue:[^,]*,(\d+):(\d+):([\d.]+),[^,]*,[^,]*,(?:[^,]*,){5}(.*)$")


def danmaku(ass: Path, duration: float, transcript, subs, out: Path, bin_s: int = 10) -> dict:
    items = []
    for line in ass.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = _ASS_RE.match(line)
        if m:
            t = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
            items.append((t, re.sub(r"\{[^}]*\}", "", m[4]).strip()))
    nb = int(duration // bin_s) + 1
    hist = np.zeros(nb, int)
    for t, _ in items:
        hist[min(int(t // bin_s), nb - 1)] += 1
    # danmaku are an API sample: compare bins *within* a video via z-score
    z = (hist - hist.mean()) / (hist.std() + 1e-9)
    peaks = []
    for b in np.argsort(-z):
        if z[b] < 1.0 or len(peaks) >= 8:
            break
        if all(abs(b - p) * bin_s >= 30 for p in peaks):
            peaks.append(int(b))
    rows = []
    for b in sorted(peaks):
        lo, hi = b * bin_s, (b + 1) * bin_s
        said = " ".join(r["text"] for r in transcript if r["end"] > lo - 10 and r["start"] < hi)
        sub = " ".join(s["zh"] for s in subs if s["end"] > lo - 10 and s["start"] < hi)
        rows.append({"at": fmt_ts(lo), "count": int(hist[b]), "z": round(float(z[b]), 2),
                     "narration": said, "subtitle_zh": sub,
                     "danmaku": [c for t, c in items if lo <= t < hi][:15]})
    res = {"total": len(items), "bin_seconds": bin_s, "curve": hist.tolist(),
           "z_curve": np.round(z, 2).tolist(), "peaks": rows,
           "first_minute_share": round(float(hist[: 60 // bin_s].sum() / max(len(items), 1)), 3),
           "cv": round(float(hist.std() / (hist.mean() + 1e-9)), 3)}  # low cv = evenly engaging
    dump(out / "danmaku.json", res)
    return res


# --------------------------------------------------------------------- audio
def loudness(video: Path, out: Path) -> dict:
    sr = 8000
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-ac", "1", "-ar", str(sr),
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    n = len(a) // sr
    db = 20 * np.log10(np.sqrt((a[: n * sr].reshape(n, sr) ** 2).mean(1) + 1e-12))
    res = {"per_second_db": np.round(db, 1).tolist(), "mean_db": round(float(db.mean()), 1),
           "p10_db": round(float(np.percentile(db, 10)), 1), "p90_db": round(float(np.percentile(db, 90)), 1),
           "dynamic_range_db": round(float(np.percentile(db, 90) - np.percentile(db, 10)), 1)}
    dump(out / "audio.json", res)
    return res


# ------------------------------------------------------------------- metrics
def metrics(entry, duration, transcript, subs, shots, motion, st, pal, dm, aud) -> dict:
    lang = LANG[entry["creator"]]
    speech = speech_seconds(transcript)
    if lang == "zh":  # count characters from the proofread subtitles when available
        text = "".join(s["zh"] for s in subs) or "".join(r["text"] for r in transcript)
        units, unit = len(CJK.findall(text)), "chars_per_min"
    else:
        units, unit = len(" ".join(r["text"] for r in transcript).split()), "words_per_min"
    lens = np.array([s["len"] for s in shots])
    return {
        "id": entry["id"], "creator": entry["creator"], "duration_s": round(duration, 1),
        "speech_ratio": round(speech / duration, 3), unit: round(units / (speech / 60), 1) if speech else 0,
        "subtitle_lines": len(subs),
        "shots": len(shots), "cuts_per_min": round((len(shots) - 1) / (duration / 60), 2),
        "shot_len_median_s": round(float(np.median(lens)), 2), "shot_len_mean_s": round(float(lens.mean()), 2),
        "shot_len_p90_s": round(float(np.percentile(lens, 90)), 2),
        "motion_mean": motion["mean"], "motion_static_share": motion["static_share"],
        "motion_high_share": motion["high_share"],
        "screen_text_frames_share": st["frames_with_text_share"],
        "big_text_frames_share": st["big_text_frames_share"],
        "palette_top3": [p["hex"] for p in pal[:3]],
        "dark_share": round(sum(p["share"] for p in pal if p["val"] < 60), 3),
        "danmaku_total": dm["total"], "danmaku_cv": dm["cv"], "danmaku_first_minute_share": dm["first_minute_share"],
        "loudness_mean_db": aud["mean_db"], "loudness_range_db": aud["dynamic_range_db"],
    }


def run(entry: dict, skip: set[str]) -> dict:
    video = LAB / entry["video"]
    out = LAB / "analysis" / entry["id"]
    out.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(video))
    duration = cap.get(cv2.CAP_PROP_FRAME_COUNT) / (cap.get(cv2.CAP_PROP_FPS) or 30)
    cap.release()

    def step(name):
        print(f"[{entry['id']}] {name} ...", flush=True)

    tpath = out / "transcript.json"
    if "transcribe" in skip and tpath.exists():
        transcript = json.loads(tpath.read_text(encoding="utf-8"))
    else:
        step("transcribe (whisper large-v3)")
        transcript = transcribe(video, LANG[entry["creator"]], out)
    step("subtitle OCR + motion")
    subs, motion = subtitles_and_motion(video, out)
    step("shots")
    shots = detect_shots(video, out, duration)
    step("keyframes, sheets, on-screen text, palette")
    frames = grab_frames(video, sample_times(shots), out)
    nsheets = contact_sheets(frames, out)
    st = screen_text(frames, out)
    pal = palette(frames, out)
    step("danmaku + audio")
    dm = danmaku(LAB / entry["danmaku"], duration, transcript, subs, out)
    aud = loudness(video, out)
    m = metrics(entry, duration, transcript, subs, shots, motion, st, pal, dm, aud)
    m["keyframes"], m["contact_sheets"] = len(frames), nsheets
    dump(out / "metrics.json", m)
    print(json.dumps(m, ensure_ascii=False), flush=True)
    return m


# ------------------------------------------------------------ extras (stage 1)
# Added for stage-1 style analysis. Reads only existing analysis/<id>/*.json, never
# re-runs OCR/whisper, and writes NEW files:
#   extras.json         >=1s word gaps (pauses) + Chinese speech-rate estimates
#   beats_metrics.json  per-beat motion / cuts / danmaku stats, when
#                       output/work/<id>.beats.json exists (beats written by the analyst)
PAUSE_MIN = 1.0      # a "deliberate silence" candidate: gap between consecutive words >= 1 s
REVEAL_WINDOW = 10.0  # a pause counts as post-reveal if it starts within this many s after reveal_at
ZH_SUB_FACTOR = 0.87  # bidao subtitles carry citations/asides: subtitle chars x 0.87 ~ spoken chars


def _load(out: Path, name: str):
    return json.loads((out / name).read_text(encoding="utf-8"))


def word_gaps(transcript: list[dict], min_gap: float = PAUSE_MIN) -> list[dict]:
    spans = sorted(tuple(w) for r in transcript for w in r.get("words", []))
    segs = sorted(transcript, key=lambda r: r["start"])

    def seg_text(t):
        best = min(segs, key=lambda r: 0 if r["start"] <= t <= r["end"] else min(abs(r["start"] - t), abs(r["end"] - t)))
        return best["text"]

    gaps = []
    for (s0, e0), (s1, e1) in zip(spans, spans[1:]):
        if s1 - e0 >= min_gap:
            gaps.append({"start": round(e0, 2), "end": round(s1, 2), "dur": round(s1 - e0, 2),
                         "at": fmt_ts(e0), "before": seg_text(e0)[-60:], "after": seg_text(s1)[:60]})
    return gaps


# --- per-scene motion_type thresholds (OpenMontage's 3 classes) ---------------------------
# Inputs: the per-second slice of motion.json["per_second"] inside the scene (mean abs grey
# diff of a 96x54 thumbnail, subtitle strip excluded). FROZEN/HIGH reuse motion.json's
# own static (<1) and high (>15) cut-offs so per-scene and whole-video numbers agree.
MOTION_FROZEN = 1.0          # a second with change < 1.0 is "near-frozen"
MOTION_HIGH = 15.0           # a second with change > 15 is a cut or big motion
STATIC_IMAGE_MIN_FROZEN = 0.6   # >= 60% frozen seconds          -> static_image
MOTION_CLIP_MIN_MEDIAN = 3.0    # median change >= 3 (continuous) -> motion_clip
MOTION_CLIP_MIN_HIGH = 0.2      # or >= 20% high-change seconds   -> motion_clip
#                                 everything else                 -> animated_still
GRID_STEP = 10.0             # visual-mode census: one frame every 10 s (removes keyframe-density bias)


def classify_motion(per_sec: list[float]) -> str:
    if not per_sec:
        return "static_image"
    a = np.array(per_sec)
    if (a < MOTION_FROZEN).mean() >= STATIC_IMAGE_MIN_FROZEN:
        return "static_image"
    if np.median(a) >= MOTION_CLIP_MIN_MEDIAN or (a > MOTION_HIGH).mean() >= MOTION_CLIP_MIN_HIGH:
        return "motion_clip"
    return "animated_still"


def grid_frames(entry: dict) -> list[float]:
    """Frames every GRID_STEP s -> analysis/<id>/grid10/ (+ 6x5 contact sheets). Skips if present."""
    out = LAB / "analysis" / entry["id"] / "grid10"
    if out.exists() and any(out.glob("sheet_*.jpg")):
        return sorted(int(p.stem) for p in out.glob("[0-9]*.jpg"))
    out.mkdir(exist_ok=True)
    cap = cv2.VideoCapture(str(LAB / entry["video"]))
    dur = cap.get(cv2.CAP_PROP_FRAME_COUNT) / (cap.get(cv2.CAP_PROP_FPS) or 30)
    tiles, times = [], []
    t = 0.0
    while t < dur - 0.5:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, img = cap.read()
        if ok:
            cv2.imwrite(str(out / f"{int(t):05d}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 85])
            im = cv2.resize(img, (256, int(256 * img.shape[0] / img.shape[1])))
            cv2.rectangle(im, (0, 0), (52, 16), (0, 0, 0), -1)
            cv2.putText(im, fmt_ts(t), (2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1)
            tiles.append(im)
            times.append(int(t))
        t += GRID_STEP
    cap.release()
    cols, rows = 6, 5
    h = max(x.shape[0] for x in tiles)
    tiles = [cv2.copyMakeBorder(x, 0, h - x.shape[0], 0, 0, cv2.BORDER_CONSTANT) for x in tiles]
    for n, i in enumerate(range(0, len(tiles), cols * rows), 1):
        page = tiles[i : i + cols * rows]
        while len(page) % cols:
            page.append(np.zeros_like(tiles[0]))
        grid = np.vstack([np.hstack(page[r : r + cols]) for r in range(0, len(page), cols)])
        cv2.imwrite(str(out / f"sheet_{n:02d}.jpg"), grid, [cv2.IMWRITE_JPEG_QUALITY, 82])
    return times


GAP_HOP_S = 0.05      # audio-gap check: 50 ms frames
GAP_MARGIN = 3        # inter-word frames must be >= 3 frames (150 ms) away from any word


def audio_gaps(entry: dict) -> dict:
    """BGM check: loudness of inter-word gaps vs speech, at 50 ms resolution -> audio_gaps.json.
    A small speech-to-gap drop (~5 dB) means a continuous music bed; ~14-20 dB means near-silence."""
    from scipy.ndimage import binary_erosion
    out = LAB / "analysis" / entry["id"]
    if (out / "audio_gaps.json").exists():
        return _load(out, "audio_gaps.json")
    sr = 16000
    hop = int(sr * GAP_HOP_S)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(LAB / entry["video"]), "-ac", "1", "-ar", str(sr),
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    n = len(x) // hop
    db = 20 * np.log10(np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-9)
    m = np.zeros(n, bool)
    for r in _load(out, "transcript.json"):
        for s, e in r.get("words", []):
            m[int(s / GAP_HOP_S): int(e / GAP_HOP_S) + 1] = True
    g = binary_erosion(~m, iterations=GAP_MARGIN)
    res = {"speech_median_db": round(float(np.median(db[m])), 1), "gap_median_db": round(float(np.median(db[g])), 1),
           "speech_to_gap_drop_db": round(float(np.median(db[m]) - np.median(db[g])), 1),
           "gap_time_share": round(float(g.sum() / n), 3),
           "note": "drop ~5 dB = continuous BGM; ~14-20 dB = near-silent gaps. gap_time_share = inter-word silence share"}
    dump(out / "audio_gaps.json", res)
    return res


def extras(entry: dict) -> dict:
    out = LAB / "analysis" / entry["id"]
    audio_gaps(entry)
    tr = _load(out, "transcript.json")
    subs = _load(out, "subtitles.json")
    speech = speech_seconds(tr)
    zh_sub = len(CJK.findall("".join(s["zh"] for s in subs)))
    res = {"speech_seconds": round(speech, 1), "zh_chars_subtitles": zh_sub,
           "zh_chars_per_min_subtitles": round(zh_sub / (speech / 60), 1)}
    if LANG[entry["creator"]] == "zh":
        zh_wh = len(CJK.findall("".join(r["text"] for r in tr)))
        res.update({"zh_chars_whisper": zh_wh, "zh_chars_per_min_whisper": round(zh_wh / (speech / 60), 1),
                    "zh_chars_per_min_subtitles_x0.87": round(zh_sub * ZH_SUB_FACTOR / (speech / 60), 1),
                    "subtitle_over_whisper": round(zh_sub / max(zh_wh, 1), 3)})
    else:  # 3b1b: official Chinese subtitle chars over the English speaking time
        en = len(" ".join(r["text"] for r in tr).split())
        res.update({"en_words": en, "en_words_per_min": round(en / (speech / 60), 1),
                    "note": "zh rate = official zh subtitle chars / English voiced seconds"})
    res["zh_chars_per_sec"] = round(res.get("zh_chars_per_min_whisper", res["zh_chars_per_min_subtitles"]) / 60, 2)
    gaps = word_gaps(tr)
    res["pauses_min_s"] = PAUSE_MIN
    res["pauses"] = gaps
    res["pauses_per_min"] = round(len(gaps) / (speech / 60), 2)
    dump(out / "extras.json", res)

    bpath = LAB / "output" / "work" / f"{entry['id']}.beats.json"
    if bpath.exists():
        beats = json.loads(bpath.read_text(encoding="utf-8"))
        motion = _load(out, "motion.json")["per_second"]
        shots = _load(out, "shots.json")
        dm = _load(out, "danmaku.json")
        z, bin_s = dm["z_curve"], dm["bin_seconds"]
        rows = []
        for b in beats:
            lo, hi = b["start"], b["end"]
            ps = motion[int(lo): max(int(hi), int(lo) + 1)]
            cuts = sum(1 for s in shots[1:] if lo <= s["start"] < hi)
            zs = z[int(lo // bin_s): max(int(hi // bin_s), int(lo // bin_s) + 1)]
            a = np.array(ps) if ps else np.zeros(1)
            mt = classify_motion(ps)
            pm = b.get("production_method")
            rows.append({"idx": b["idx"], "start": lo, "end": hi, "label": b["label"],
                         "secondary": b.get("secondary"), "production_method": pm,
                         "hold_pattern": "build_then_hold" if (mt == "static_image" and pm == "programmatic_animation") else None,
                         "motion_mean": round(float(a.mean()), 2), "motion_median": round(float(np.median(a)), 2),
                         "static_share": round(float((a < MOTION_FROZEN).mean()), 2),
                         "high_share": round(float((a > MOTION_HIGH).mean()), 2),
                         "motion_type": mt, "cuts": cuts,
                         "cuts_per_min": round(cuts / max((hi - lo) / 60, 1e-9), 1),
                         "danmaku_z_mean": round(float(np.mean(zs)), 2), "danmaku_z_max": round(float(np.max(zs)), 2),
                         "pauses": [g for g in gaps if lo <= g["start"] < hi]})
        # deliberate-silence test: pauses right after reveal moments vs. everywhere else
        reveals = [t for b in beats for t in b.get("reveal_at", [])]
        post = [g for g in gaps if any(0 <= g["start"] - t <= REVEAL_WINDOW for t in reveals)]
        hit = [t for t in reveals if any(0 <= g["start"] - t <= REVEAL_WINDOW for g in gaps)]
        other = [g for g in gaps if g not in post]
        other_time = max(speech - len(reveals) * REVEAL_WINDOW, 1)
        silence = {"reveal_window_s": REVEAL_WINDOW, "reveals": reveals,
                   "reveals_followed_by_pause": len(hit), "reveal_hit_rate": round(len(hit) / max(len(reveals), 1), 2),
                   "post_reveal_pauses": post, "other_pauses": len(other),
                   "baseline_hit_rate": round(1 - float(np.exp(-len(other) / other_time * REVEAL_WINDOW)), 2),
                   "note": "baseline = P(>=1 pause in a random 10 s window) from non-reveal pause rate (Poisson)"}
        dump(out / "beats_metrics.json", {"beats": rows, "silence_test": silence})
        res["beats_metrics"] = True

    # visual-mode variety (feeds taste_profile.visual_variance): fixed 10 s grid frames,
    # hand-tagged by the analyst as time ranges in output/work/<id>.modes.json
    times = grid_frames(entry)
    mpath = LAB / "output" / "work" / f"{entry['id']}.modes.json"
    if mpath.exists():
        spec = json.loads(mpath.read_text(encoding="utf-8"))
        tag = {}
        for lo, hi, modes in spec["ranges"]:  # [start_s, end_s] inclusive, applied to grid times
            for t in times:
                if lo <= t <= hi:
                    tag[t] = modes
        untagged = [t for t in times if t not in tag]
        dur = _load(out, "metrics.json")["duration_s"]
        per_min = []
        for m0 in range(0, int(dur // 60) + 1):
            ms = {x for t in times if m0 * 60 <= t < (m0 + 1) * 60 and t in tag for x in tag[t]}
            if ms:
                per_min.append(len(ms))
        prim = [tag[t][0] for t in times if t in tag]
        switches = sum(1 for a_, b_ in zip(prim, prim[1:]) if a_ != b_)
        share = {m: round(sum(m in tag[t] for t in tag) / max(len(tag), 1), 3)
                 for m in sorted({x for v in tag.values() for x in v})}
        vm = {"vocab": spec.get("vocab"), "grid_frames": len(times), "untagged": untagged,
              "distinct_modes_total": len(share), "frame_share_by_mode": share,
              "modes_per_minute_mean": round(float(np.mean(per_min)), 2) if per_min else 0,
              "modes_per_minute_max": max(per_min) if per_min else 0,
              "primary_mode_switches_per_min": round(switches / (dur / 60), 2),
              "grid_step_s": GRID_STEP,
              "note": "fixed 10 s grid frames (analysis/<id>/grid10), same density for every video"}
        dump(out / "visual_modes.json", vm)
        res["visual_modes"] = {k: vm[k] for k in ("distinct_modes_total", "modes_per_minute_mean",
                                                  "primary_mode_switches_per_min", "untagged")}
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--skip", nargs="*", default=[])
    ap.add_argument("--extras", action="store_true", help="only compute extras.json / beats_metrics.json")
    a = ap.parse_args()
    man = load_manifest()
    ids = list(man) if a.all else a.ids
    if not ids:
        sys.exit("give ids or --all; known: " + ", ".join(man))
    if a.extras:
        for i in ids:
            r = extras(man[i])
            print(i, json.dumps({k: v for k, v in r.items() if k != "pauses"}, ensure_ascii=False))
        return
    results = [run(man[i], set(a.skip)) for i in ids]
    if a.all:
        dump(LAB / "analysis" / "metrics_all.json", results)


if __name__ == "__main__":
    main()
