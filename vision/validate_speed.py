"""Independent checks of vision/measure_speed.py.

Mode "cross" (default): the ROI method. The calibration quad spans exactly N dash periods (20 m). Its far
and near edges are lines across the road at known positions, so for every vehicle that drives through,

    v_cross = length_m / (t_near - t_far) * 3.6       (km/h)

with the crossing times interpolated between frames. This uses no homography and no estimator (1 s windows,
median), only the tracked box bottom in reference coordinates, so it checks vision/speed.py on all vehicles.

    python -m vision.validate_speed data/calibration/IMG_9468.json data/videos/speed/IMG_9468

Mode "dash": count lane dashes passed per second in the raw frames, for a few vehicles.
For a few tracked vehicles (from <out>_points.csv) and every processed frame, the two lane lines of the
vehicle's lane are searched in the *raw* frame (no homography): along each line the bright dash segments
are found and their front ends (dash tops) give rows y_k that are exactly k * period metres apart on the road.
The vehicle's position is the fractional dash index at its bottom row,

    s = k + (y_vehicle - y_k) / (y_(k+1) - y_k)      (averaged over the left and right lane line)

and its speed the slope of s * period over time (least squares): v_ref = d(s * period)/dt * 3.6 km/h.
This uses only the dash period (4 m), not the calibration quad, the homography or the lane width, so it
checks the whole chain detector -> tracker -> stabiliser -> homography -> estimator. The stabiliser is used
only to find where the lane line is in each shaken frame, not to measure.

    python -m vision.validate_speed data/calibration/IMG_9468.json data/videos/speed/IMG_9468 --mode dash \
        --lines "703,638,623,953" "827,635,889,930" --tracks 166 418 637 24
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

from vision.stabilizer import Stabilizer, load_reference, warp_points

REPO_ROOT = Path(__file__).resolve().parents[1]


def dash_tops(gray: np.ndarray, a: tuple, b: tuple, half: int = 7, min_len: int = 3) -> list[float]:
    """Rows where a dash starts (far end), walking along the line a -> b (image y increasing)."""
    (xa, ya), (xb, yb) = a, b
    rows = np.arange(int(max(0, ya)), int(min(gray.shape[0] - 1, yb)))
    if len(rows) < 10:
        return []
    xs = xa + (rows - ya) * (xb - xa) / (yb - ya)
    peak = np.array([gray[y, max(0, int(x) - half) : int(x) + half + 1].max() for y, x in zip(rows, xs, strict=True)])
    base = np.median(peak)
    on = peak > base + (np.percentile(peak, 98) - base) * 0.45
    tops, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]:
                j += 1
            if j - i >= min_len:
                tops.append(float(rows[i]))
            i = j
        else:
            i += 1
    return tops


def frac_index(y: float, tops: list[float]) -> float | None:
    """Fractional position of row y between dash tops, counted from the first top."""
    for k in range(len(tops) - 1):
        if tops[k] <= y <= tops[k + 1]:
            return k + (y - tops[k]) / (tops[k + 1] - tops[k])
    return None


def unwrap(s: np.ndarray) -> np.ndarray:
    """The index counts from the first dash visible in each frame; when that dash changes (shake,
    occlusion) the index jumps by a whole number. Remove those jumps: motion between frames is small."""
    out = s.copy()
    for i in range(1, len(out)):
        step = out[i] - out[i - 1]
        out[i:] -= round(step - 0.0) if abs(step) > 0.5 else 0
    return out


def extend(line: tuple, height: int) -> tuple:
    """Line through 2 points, extended from 45 % of the image height to the bottom."""
    (x1, y1), (x2, y2) = line
    at = lambda y: x1 + (y - y1) * (x2 - x1) / (y2 - y1)  # noqa: E731
    y_top, y_bot = 0.45 * height, height - 2
    return (at(y_top), y_top), (at(y_bot), y_bot)


def side(p: tuple, a: tuple, b: tuple) -> float:
    """Signed distance-like value of p from the line a-b."""
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def crossing_time(track: list[tuple[float, float, float]], a: tuple, b: tuple) -> float | None:
    """First time the track (t, x, y) crosses the infinite line a-b, linearly interpolated."""
    for (t0, *p0), (t1, *p1) in zip(track, track[1:], strict=False):
        s0, s1 = side(p0, a, b), side(p1, a, b)
        if s0 == 0:
            return t0
        if (s0 < 0) != (s1 < 0):
            return t0 + (t1 - t0) * s0 / (s0 - s1)
    return None


def cross_check(a: argparse.Namespace) -> None:
    cal = json.loads(a.calibration.read_text(encoding="utf-8"))
    fl, fr, nr, nl = (tuple(p) for p in cal["method"]["quad_px"])
    length = cal["speed_calibration"]["length_m"]
    tracks = defaultdict(list)
    for r in csv.DictReader(open(f"{a.run}_points.csv", encoding="utf-8")):
        tracks[int(r["track_id"])].append((float(r["t"]), float(r["x_ref"]), float(r["y_ref"])))
    rows = {int(r["track_id"]): r for r in csv.DictReader(open(f"{a.run}_tracks.csv", encoding="utf-8"))}
    out = []
    for tid, track in sorted(tracks.items()):
        t_far, t_near = crossing_time(track, fl, fr), crossing_time(track, nl, nr)
        if tid not in rows or t_far is None or t_near is None or t_near - t_far <= 0.3:
            continue  # not driven through the whole quad (or only the estimator measured it)
        v_cross = length / (t_near - t_far) * 3.6
        v = float(rows[tid]["speed_kmh"])
        out.append(
            {
                "track_id": tid,
                "label": rows[tid]["label"],
                "t_far": round(t_far, 2),
                "seconds": round(t_near - t_far, 2),
                "v_cross_kmh": round(v_cross, 1),
                "v_algorithm_kmh": v,
                "error_pct": round((v - v_cross) / v_cross * 100, 1),
            }
        )
    errors = np.array([r["error_pct"] for r in out])
    diffs = np.array([r["v_algorithm_kmh"] - r["v_cross_kmh"] for r in out])
    summary = {
        "vehicles": len(out),
        "mean_abs_error_kmh": round(float(np.mean(np.abs(diffs))), 2) if len(out) else None,
        "mean_error_kmh": round(float(np.mean(diffs)), 2) if len(out) else None,
        "median_abs_error_pct": round(float(np.median(np.abs(errors))), 1) if len(out) else None,
        "p90_abs_error_pct": round(float(np.percentile(np.abs(errors), 90)), 1) if len(out) else None,
        "within_5pct": int(np.sum(np.abs(errors) <= 5)),
        "within_10pct": int(np.sum(np.abs(errors) <= 10)),
    }
    with open(f"{a.run}_validation.csv", "w", newline="", encoding="utf-8") as fh:
        if out:
            w = csv.DictWriter(fh, fieldnames=list(out[0]))
            w.writeheader()
            w.writerows(out)
    Path(f"{a.run}_validation.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({"summary": summary, "worst": sorted(out, key=lambda r: -abs(r["error_pct"]))[:8]}, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("calibration", type=Path)
    ap.add_argument("run", help="output prefix of measure_speed (reads _points.csv and _tracks.csv)")
    ap.add_argument("--mode", choices=["cross", "dash"], default="cross")
    ap.add_argument("--lines", nargs=2, help='dash mode: left and right lane line in the reference "x1,y1,x2,y2"')
    ap.add_argument("--tracks", nargs="+", type=int, help="dash mode: track ids to check")
    ap.add_argument("--period", type=float, default=4.0)
    a = ap.parse_args()
    if a.mode == "cross":
        cross_check(a)
        return
    if not (a.lines and a.tracks):
        ap.error("--mode dash needs --lines and --tracks")

    cal = json.loads(a.calibration.read_text(encoding="utf-8"))
    ref = load_reference(cal["reference_image"], REPO_ROOT)
    lines_ref = []
    for spec in a.lines:
        x1, y1, x2, y2 = (float(v) for v in spec.split(","))
        lines_ref.append(extend(((x1, y1), (x2, y2)), ref.shape[0]))
    points = defaultdict(list)
    for r in csv.DictReader(open(f"{a.run}_points.csv", encoding="utf-8")):
        if int(r["track_id"]) in a.tracks:
            points[int(r["track_id"])].append((float(r["t"]), float(r["x_px"]), float(r["y_px"])))
    measured = {int(r["track_id"]): float(r["speed_kmh"]) for r in csv.DictReader(open(f"{a.run}_tracks.csv"))}
    labels = {int(r["track_id"]): r["label"] for r in csv.DictReader(open(f"{a.run}_tracks.csv"))}

    cap = cv2.VideoCapture(str(REPO_ROOT / cal["video"]))
    fps = cap.get(cv2.CAP_PROP_FPS)
    stab = Stabilizer(ref)
    results = []
    for tid in a.tracks:
        per_line: list[list[tuple[float, float]]] = [[] for _ in lines_ref]  # (t, fractional dash index)
        for t, _, y in points[tid]:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(t * fps)))
            ok, frame = cap.read()
            if not ok:
                continue
            to_frame = np.linalg.inv(stab.update(frame))
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(float)
            for i, line in enumerate(lines_ref):
                p, q = warp_points(line, to_frame)  # where the lane line is in this (shaken) raw frame
                s = frac_index(y, dash_tops(gray, p, q))
                if s is not None:
                    per_line[i].append((t, s))
        slopes, frames = [], 0
        for samples in per_line:
            if len(samples) < 5:
                continue
            ts = np.array([t for t, _ in samples])
            ss = unwrap(np.array([s for _, s in samples]))
            slopes.append(abs(np.polyfit(ts, ss * a.period, 1)[0]))
            frames = max(frames, len(ts))
        v = measured.get(tid)
        if not slopes:
            results.append({"track_id": tid, "label": labels.get(tid), "error": "too few frames with dashes"})
            continue
        v_ref = float(np.mean(slopes)) * 3.6
        results.append(
            {
                "track_id": tid,
                "label": labels.get(tid),
                "frames": frames,
                "lines_used": len(slopes),
                "v_dash_kmh": round(v_ref, 1),
                "v_algorithm_kmh": v,
                "error_pct": round((v - v_ref) / v_ref * 100, 1) if v else None,
            }
        )
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
