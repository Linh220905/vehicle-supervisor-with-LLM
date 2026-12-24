"""Score automatic calibration methods against lane-marking ground truth (used by vision/eval_autocalib.py).

Every method sees the same tracks (same detector, tracker and stabiliser) and runs the same SpeedEstimator;
only the road-plane calibration differs. Reference speed = SpeedEstimator on the lane-marking calibration.
"""

from __future__ import annotations

import json
import pickle
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path

import cv2
import numpy as np

from vision.autocalib import Camera, scale_from_widths, track_vanishing_point, vertical_vanishing_point
from vision.speed import GroundPlane, SpeedEstimator

REPO_ROOT = Path(__file__).resolve().parents[1]
CAR_W, MOTO_W = 1.8, 0.74


def _speeds(plane: GroundPlane, frames, keep: Callable, size) -> dict[int, float]:
    est = SpeedEstimator(plane, window_s=1e9)
    for t, dets in frames:
        items = [(tid, "lane", ((x1 + x2) / 2, y2)) for x1, y1, x2, y2, lab, c, tid in dets if keep(tid, x1, x2, y2)]
        est.update(items, t, *size)
    return est.track_speeds()


def _metrics(auto: dict[int, float], ref: dict[int, float]) -> dict:
    common = [t for t in ref if t in auto]
    if not common:
        return {"n": 0}
    v = np.array([auto[t] for t in common])
    r = np.array([ref[t] for t in common])
    e = (v - r) / r * 100
    return {
        "n": len(common),
        "MAE_kmh": round(float(np.mean(np.abs(v - r))), 2),
        "bias_kmh": round(float(np.mean(v - r)), 2),
        "median_abs_pct": round(float(np.median(np.abs(e))), 1),
        "P90_abs_pct": round(float(np.percentile(np.abs(e), 90)), 1),
        "within_10pct": f"{int(np.sum(np.abs(e) <= 10))}/{len(common)}",
    }


def _uniform_plane(size, metres_per_px: float) -> GroundPlane:
    w, h = size
    return GroundPlane.from_config(
        {"image_points": [[0, 0], [1, 0], [1, 1], [0, 1]], "width_m": w * metres_per_px, "length_m": h * metres_per_px}
    )


def evaluate_one(cal_path: Path, dets_path: Path) -> dict:
    cal = json.loads(cal_path.read_text(encoding="utf-8"))
    data = pickle.load(open(dets_path, "rb"))
    frames, size = data["frames"], tuple(data["size"])
    truth_plane = GroundPlane.from_config(cal["speed_calibration"])
    x0, x1, y0, y1 = cal.get("speed_zone_m", [-4.0, 11.0, -1.0, 25.0])

    def in_zone(tid, bx1, bx2, by2) -> bool:
        ((X, Y),) = truth_plane.to_metres([((bx1 + bx2) / 2, by2)], *size)
        return x0 <= X <= x1 and y0 <= Y <= y1

    ref = _speeds(truth_plane, frames, in_zone, size)
    tracks: dict[int, list] = defaultdict(list)
    boxes: dict[str, list] = defaultdict(list)
    for _, dets in frames:
        for bx1, by1, bx2, by2, lab, c, tid in dets:
            tracks[tid].append(((bx1 + bx2) / 2, by2))
            if c >= 0.5 and in_zone(tid, bx1, bx2, by2):
                boxes[lab].append((bx1, by1, bx2, by2))

    vp = track_vanishing_point(tracks)
    reference_image = cv2.imread(str(REPO_ROOT / cal["reference_image"]))
    v3 = vertical_vanishing_point(reference_image, vp)
    results: dict[str, dict] = {}

    # B0: one metres-per-pixel factor for the whole image (cars' median width at their median row)
    car_px = [x2 - x1 for x1, _, x2, _ in boxes["car"]]
    results["B0 m/px co dinh (o to)"] = _metrics(
        _speeds(_uniform_plane(size, CAR_W / float(np.median(car_px))), frames, in_zone, size), ref
    )

    def run(name: str, cam: Camera, real_w: float, cls: str) -> None:
        cam = cam.with_scale(scale_from_widths(cam, boxes[cls], real_w))
        plane = GroundPlane.from_config(cam.ground_plane_config(tracks))
        m = _metrics(_speeds(plane, frames, in_zone, size), ref)
        m.update({"f_px": round(cam.focal), "f_from": cam.f_source})
        results[name] = m

    for hfov in (50, 60, 70, 80):
        cam = Camera.from_vps(vp, size, default_hfov_deg=hfov)
        run(f"M1 VP xe + FOV {hfov} + o to", cam, CAR_W, "car")
        run(f"M2 VP xe + FOV {hfov} + xe may", cam, MOTO_W, "motorcycle")
    if v3 is not None:
        cam = Camera.from_vps(vp, size, vp_vertical=v3)
        run("M3 VP xe + VP thang dung + o to", cam, CAR_W, "car")
        run("M3 VP xe + VP thang dung + xe may", cam, MOTO_W, "motorcycle")
    return {
        "video": cal_path.stem,
        "vp_road": [round(v) for v in vp],
        "vp_vertical": [round(v) for v in v3] if v3 is not None else None,
        "ref_vehicles": len(ref),
        "boxes": {k: len(v) for k, v in boxes.items()},
        "methods": results,
    }


def evaluate(pairs: list[tuple[Path, Path]]) -> list[dict]:
    out = [evaluate_one(c, d) for c, d in pairs]
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return out
