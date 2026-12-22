"""Check EmergencyLightDetector on real emergency-vehicle photos (stills, so the flashing is simulated).

Needs a YOLO-format folder with images/ and labels/ (class 0 = emergency vehicle), by default
B:/CNPM/data_emergency_street (not in the repo: third-party photos). For each labelled vehicle, 15 frames are made:
- negative clip: the photo as it is, the box jittering by up to +-4 px and the brightness by +-6 % each frame
  (a moving vehicle, lights steady or off). Must NOT be reported as flashing.
- positive clip: every 2nd-3rd frame the bright saturated red/blue pixels are switched off (turned grey), the
  others show the photo, with the same jitter. Only for photos whose lights are on (enough bright red/blue pixels
  in the roof or grille region, see LIT_MIN). Must be reported as flashing.

  python -m vision.tools.check_emergency_lights [folder]
"""

from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np

from vision.emergency_lights import EmergencyLightDetector, roof_color_ratios
from vision.types import Detection

LIT_MIN = 0.012  # share of bright red/blue pixels in a region for "lights look on" (lit grille LEDs: 0.014-0.018)


def lights_off(img: np.ndarray) -> np.ndarray:
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    lit = (s >= 120) & (v >= 175) & ((h <= 12) | (h >= 168) | ((h >= 95) & (h <= 135)))
    out = img.copy()
    grey = cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    out[lit] = (grey[lit] * 0.6).astype(np.uint8)
    return out


def clip(img, box, rng, flashing: bool):
    x1, y1, x2, y2 = box
    off = lights_off(img)
    frames, dets = [], []
    for i in range(15):
        f = off if flashing and (i // 2) % 2 == 1 else img
        f = np.clip(f.astype(np.float32) * (1 + rng.uniform(-0.06, 0.06)), 0, 255).astype(np.uint8)
        j = rng.integers(-4, 5, size=4)
        frames.append(f)
        dets.append(Detection(x1 + j[0], y1 + j[1], x2 + j[2], y2 + j[3], "emergency", 0.9, 1))
    return frames, dets


def main(folder: str = "B:/CNPM/data_emergency_street") -> None:
    root = Path(folder)
    rng = np.random.default_rng(0)
    neg = [0, 0]
    pos = [0, 0]
    det_ref = EmergencyLightDetector()
    for img_path in sorted((root / "images").glob("*")):
        lab = root / "labels" / (img_path.stem + ".txt")
        img = cv2.imread(str(img_path))
        if img is None or not lab.exists():
            continue
        h, w = img.shape[:2]
        for line in lab.read_text().splitlines():
            c, x, y, bw, bh = map(float, line.split()[:5])
            if int(c) != 0:
                continue
            box = (
                max(0, (x - bw / 2) * w),
                max(0, (y - bh / 2) * h),
                min(w, (x + bw / 2) * w),
                min(h, (y + bh / 2) * h),
            )
            if box[2] - box[0] < 24 or box[3] - box[1] < 24:
                continue
            ref = Detection(*box, "emergency", 0.9, 1)
            lit = max(max(roof_color_ratios(det_ref._crop(img, ref, r))) for r in ("roof", "front"))
            for flashing in (False, True):
                if flashing and lit < LIT_MIN:
                    continue
                d = EmergencyLightDetector()
                frames, dets = clip(img, box, rng, flashing)
                for f, dd in zip(frames, dets, strict=True):
                    status = d.update(f, [dd])[0]
                tally = pos if flashing else neg
                tally[0] += status.is_flashing == flashing
                tally[1] += 1
                if status.is_flashing != flashing:
                    print(f"  wrong: {img_path.name[:40]} flashing={flashing} -> {status}")
    print(f"steady/off vehicles not flagged: {neg[0]}/{neg[1]}")
    print(f"simulated strobes detected:      {pos[0]}/{pos[1]}")


if __name__ == "__main__":
    main(*sys.argv[1:])
