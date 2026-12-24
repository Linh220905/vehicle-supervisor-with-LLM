"""Evaluate automatic speed calibration (vision/autocalib.py) against the lane-marking ground truth.

The lane-marking calibration (data/calibration/*.json, project_docs/speed_calibration.md) gives reference
speeds. Automatic methods see only what the detector sees (boxes + tracks + the reference image) and are
scored per vehicle against those reference speeds.

    python -m vision.eval_autocalib dump data/calibration/IMG_9468.json --start 0 --seconds 30 \
        --out data/videos/speed/IMG_9468_dets.pkl
    python -m vision.eval_autocalib eval data/calibration/IMG_9468.json data/videos/speed/IMG_9468_dets.pkl \
        data/calibration/IMG_9472.json data/videos/speed/IMG_9472_dets.pkl
"""

from __future__ import annotations

import argparse
import json
import pickle
from pathlib import Path

import cv2

from vision.pipeline import warp_detection
from vision.stabilizer import Stabilizer, load_reference

REPO_ROOT = Path(__file__).resolve().parents[1]


def dump(cal_path: Path, start: float, seconds: float, fps: float, out: Path, model: str | None, imgsz: int) -> None:
    """Detections + track ids per frame, in reference-image coordinates (after stabilisation)."""
    from vision.custom_detector import CustomDetector

    cal = json.loads(cal_path.read_text(encoding="utf-8"))
    stabilizer = Stabilizer(load_reference(cal["reference_image"], REPO_ROOT))
    detector = CustomDetector(model, confidence=0.3, imgsz=imgsz, track=True)
    cap = cv2.VideoCapture(str(REPO_ROOT / cal["video"]))
    file_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step = max(1, round(file_fps / fps))
    first, last = int(start * file_fps), int((start + seconds) * file_fps)
    cap.set(cv2.CAP_PROP_POS_FRAMES, first)
    frames, size = [], None
    for index in range(first, last):
        ok, frame = cap.read()
        if not ok:
            break
        if (index - first) % step:
            continue
        size = (frame.shape[1], frame.shape[0])
        dets = [d for d in detector.detect(frame) if d.track_id is not None]
        H = stabilizer.update(frame, [(d.x1, d.y1, d.x2, d.y2) for d in dets])
        ref = [warp_detection(d, H) for d in dets]
        frames.append((index / file_fps, [(d.x1, d.y1, d.x2, d.y2, d.label, d.confidence, d.track_id) for d in ref]))
    out.parent.mkdir(parents=True, exist_ok=True)
    pickle.dump(
        {"calibration": str(cal_path), "size": size, "model": detector.model_path, "frames": frames}, open(out, "wb")
    )
    print(f"{out}: {len(frames)} frames")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dump")
    d.add_argument("calibration", type=Path)
    d.add_argument("--start", type=float, default=0.0)
    d.add_argument("--seconds", type=float, default=30.0)
    d.add_argument("--fps", type=float, default=10.0)
    d.add_argument("--out", type=Path, required=True)
    d.add_argument("--model", default="models/yolo12m_street_v6.pt")
    d.add_argument("--imgsz", type=int, default=960)
    e = sub.add_parser("eval")
    e.add_argument("pairs", nargs="+", help="calibration.json dets.pkl [calibration.json dets.pkl ...]")
    a = ap.parse_args()
    if a.cmd == "dump":
        dump(a.calibration, a.start, a.seconds, a.fps, a.out, a.model, a.imgsz)
    else:
        from vision.autocalib_eval import evaluate  # noqa: PLC0415

        evaluate([(Path(a.pairs[i]), Path(a.pairs[i + 1])) for i in range(0, len(a.pairs), 2)])


if __name__ == "__main__":
    main()
