"""Measure vehicle speeds (km/h) on a video file with a lane-marking calibration (vision/speed.py).

    python -m vision.measure_speed data/calibration/IMG_9468.json --start 20 --seconds 40 --fps 10 \
        --out data/videos/speed/IMG_9468

Per frame: YOLO + ByteTrack -> Stabilizer (frame -> reference image the calibration was drawn on) ->
bottom-centre of each box -> metres on the road -> SpeedEstimator. Time is the video timestamp
(frame index / file fps), not the wall clock, so the result does not depend on how fast the CPU is.

Writes <out>.mp4 (annotated), <out>_tracks.csv (one row per vehicle), <out>_points.csv (every position)
and <out>_summary.json.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

from vision.speed import GroundPlane, SpeedEstimator
from vision.stabilizer import Stabilizer, load_reference, warp_points

REPO_ROOT = Path(__file__).resolve().parents[1]


def in_zone(P: tuple[float, float], zone: list[float]) -> bool:
    x0, x1, y0, y1 = zone
    return x0 <= P[0] <= x1 and y0 <= P[1] <= y1


def draw(frame, ground, to_frame, zone, dets, speeds, labels, size) -> np.ndarray:
    out = frame.copy()
    w, h = size
    Hinv = np.linalg.inv(ground.homography(w, h))
    x0, x1, y0, y1 = zone
    for y in np.arange(np.ceil(y0 / 4) * 4, y1 + 0.01, 4.0):  # one line per dash period (4 m)
        a, b = warp_points(warp_points([(x0, y), (x1, y)], Hinv), to_frame)
        cv2.line(out, tuple(map(int, a)), tuple(map(int, b)), (0, 200, 255), 1, cv2.LINE_AA)
        cv2.putText(out, f"{y:.0f} m", (int(a[0]) - 60, int(a[1])), 0, 0.6, (0, 200, 255), 2, cv2.LINE_AA)
    quad = [(x * w, y * h) for x, y in ground.image_points]
    cv2.polylines(out, [np.int32(warp_points(quad, to_frame))], True, (0, 255, 0), 2)
    for d in dets:
        tid = d.track_id
        kmh = speeds.get(tid)
        color = (0, 0, 255) if kmh is not None else (160, 160, 160)
        cv2.rectangle(out, (int(d.x1), int(d.y1)), (int(d.x2), int(d.y2)), color, 2)
        text = f"#{tid} {labels.get(tid, d.label)}" + (f" {kmh:.0f} km/h" if kmh is not None else "")
        org = (int(d.x1), int(d.y1) - 6)
        cv2.putText(out, text, org, 0, 0.6, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(out, text, org, 0, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
    return out


def run(cal_path: Path, start: float, seconds: float, fps: float, out: Path, model: str | None, imgsz: int) -> dict:
    from vision.custom_detector import CustomDetector  # heavy import (torch) only when actually measuring

    cal = json.loads(cal_path.read_text(encoding="utf-8"))
    ground = GroundPlane.from_config(cal["speed_calibration"])
    zone = cal.get("speed_zone_m", [-4.0, 11.0, -1.0, 25.0])
    stabilizer = Stabilizer(load_reference(cal["reference_image"], REPO_ROOT))
    detector = CustomDetector(model, confidence=0.3, imgsz=imgsz, track=True)
    estimator = SpeedEstimator(ground, window_s=1e9)

    cap = cv2.VideoCapture(str(REPO_ROOT / cal["video"]))
    file_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step = max(1, round(file_fps / fps))
    first, last = int(start * file_fps), int((start + seconds) * file_fps)
    cap.set(cv2.CAP_PROP_POS_FRAMES, first)
    out.parent.mkdir(parents=True, exist_ok=True)
    writer = None
    votes: dict[int, Counter] = {}
    seen: dict[int, list[float]] = {}  # track -> [first t, last t]
    points: list[list] = []  # per frame and vehicle in the zone: t, track, raw pixel, reference pixel, metres
    index = first
    while index < last:
        ok, frame = cap.read()
        if not ok:
            break
        if (index - first) % step:
            index += 1
            continue
        t = index / file_fps
        h, w = frame.shape[:2]
        dets = [d for d in detector.detect(frame) if d.track_id is not None]
        H = stabilizer.update(frame, [(d.x1, d.y1, d.x2, d.y2) for d in dets])
        anchors = warp_points([((d.x1 + d.x2) / 2, d.y2) for d in dets], H)
        metres = ground.to_metres(anchors, w, h)
        items = []
        for d, p, P in zip(dets, anchors, metres, strict=True):
            if in_zone(P, zone):
                items.append((d.track_id, "lane", p))
                raw = ((d.x1 + d.x2) / 2, d.y2)
                points.append([round(t, 3), d.track_id, *(round(v, 1) for v in (*raw, *p)), *(round(v, 2) for v in P)])
                votes.setdefault(d.track_id, Counter())[d.label] += d.confidence
                seen.setdefault(d.track_id, [t, t])[1] = t
        estimator.update(items, t, w, h)
        labels = {tid: c.most_common(1)[0][0] for tid, c in votes.items()}
        annotated = draw(frame, ground, np.linalg.inv(H), zone, dets, estimator.track_speeds(), labels, (w, h))
        if writer is None:
            writer = cv2.VideoWriter(str(out) + ".mp4", cv2.VideoWriter_fourcc(*"mp4v"), file_fps / step, (w, h))
        writer.write(annotated)
        index += 1
    cap.release()
    if writer is not None:
        writer.release()

    speeds = estimator.track_speeds()
    labels = {tid: c.most_common(1)[0][0] for tid, c in votes.items()}
    rows = [
        {
            "track_id": tid,
            "label": labels.get(tid, "?"),
            "first_t": round(seen[tid][0], 2),
            "last_t": round(seen[tid][1], 2),
            "speed_kmh": round(kmh, 1),
        }
        for tid, kmh in sorted(speeds.items())
    ]
    with open(str(out) + "_tracks.csv", "w", newline="", encoding="utf-8") as fh:
        writer_csv = csv.DictWriter(fh, fieldnames=["track_id", "label", "first_t", "last_t", "speed_kmh"])
        writer_csv.writeheader()
        writer_csv.writerows(rows)
    with open(str(out) + "_points.csv", "w", newline="", encoding="utf-8") as fh:
        writer_pts = csv.writer(fh)
        writer_pts.writerow(["t", "track_id", "x_px", "y_px", "x_ref", "y_ref", "X_m", "Y_m"])
        writer_pts.writerows(points)
    by_class: dict[str, list[float]] = {}
    for r in rows:
        by_class.setdefault(r["label"], []).append(r["speed_kmh"])
    summary = {
        "calibration": str(cal_path),
        "segment_s": [start, start + seconds],
        "processed_fps": round(file_fps / step, 2),
        "vehicles_measured": len(rows),
        "median_kmh": round(statistics.median([r["speed_kmh"] for r in rows]), 1) if rows else None,
        "by_class": {
            k: {"n": len(v), "median_kmh": round(statistics.median(v), 1), "min": min(v), "max": max(v)}
            for k, v in sorted(by_class.items())
        },
        "stabilizer_failed_frames": stabilizer.failed,
    }
    Path(str(out) + "_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("calibration", type=Path)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--seconds", type=float, default=30.0)
    ap.add_argument("--fps", type=float, default=10.0)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--model", default=None)
    ap.add_argument("--imgsz", type=int, default=960)
    a = ap.parse_args()
    print(
        json.dumps(run(a.calibration, a.start, a.seconds, a.fps, a.out, a.model, a.imgsz), indent=2, ensure_ascii=False)
    )


if __name__ == "__main__":
    main()
