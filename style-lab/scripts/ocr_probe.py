"""Quick RapidOCR probe on a few keyframes: prints box y/height, text, score and timing."""
import sys
import time
from pathlib import Path

import cv2
from rapidocr_onnxruntime import RapidOCR

A = Path(__file__).resolve().parent.parent / "analysis"
eng = RapidOCR()
for rel in sys.argv[1:]:
    img = cv2.imread(str(A / rel))
    if img is None:
        print("missing", rel)
        continue
    t = time.time()
    res, _ = eng(img)
    print(rel, img.shape, f"{time.time() - t:.2f}s")
    for box, txt, score in res or []:
        print(f"   y={int(box[0][1])} h={int(box[2][1] - box[0][1])} {txt} {float(score):.2f}")
