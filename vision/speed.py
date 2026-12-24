"""Vehicle speed in km/h from a calibrated road plane (planar homography).

Calibration (per camera, drawn once on the reference frame, see project_docs/speed_calibration.md):
a quadrilateral on the road whose real size is known, given as 4 normalized image points in the order
far-left, far-right, near-right, near-left, plus its real width_m (across the road) and length_m (along it).
Lane markings give both: Vietnamese lane-dividing dashes (QCVN 41, vach 2.1) repeat with a fixed period,
so a quad spanning N dash periods between two lane lines is N * period long and one lane wide.

    H = getPerspectiveTransform(quad_px -> rectangle [0, width_m] x [0, length_m])
    P = H . p                      p: bottom-centre of the box (where the wheels touch the road), P in metres
    v_k = |P(t_k) - P(t_k - tau)| / tau    for every frame k of a track, tau >= 1 s (smooths box jitter)
    v_track = median_k v_k         over samples where the vehicle is moving (v_k >= 1 m/s)
    v_lane = median of v_track     over the vehicles of that movement seen in the last window_s seconds

The homography holds for the whole (flat) road plane, not only inside the quad, so vehicles in the
neighbouring lanes are measured too. Stopped vehicles do not pull the average down; a jump faster than
max_mps (tracker id switch) restarts the track.
"""

from __future__ import annotations

import math
import statistics
from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass, field

import cv2
import numpy as np

Point = tuple[float, float]


def validate_speed_calibration(cal: dict) -> dict:
    """{"image_points": 4 x [x, y] normalized 0..1, "width_m": > 0, "length_m": > 0} -> cleaned copy."""
    points = cal.get("image_points") if isinstance(cal, dict) else None
    if not points or len(points) != 4:
        raise ValueError(
            "speed_calibration.image_points needs exactly 4 points (far-left, far-right, near-right, near-left)"
        )
    pts = [(float(x), float(y)) for x, y in points]
    if not all(0.0 <= v <= 1.0 for p in pts for v in p):
        raise ValueError("speed_calibration.image_points must use normalized 0..1 coordinates")
    contour = np.array(pts, np.float32)
    if abs(cv2.contourArea(contour)) < 1e-4 or not cv2.isContourConvex(contour):
        raise ValueError("speed_calibration.image_points must form a convex quadrilateral")
    width_m, length_m = float(cal.get("width_m", 0)), float(cal.get("length_m", 0))
    if not (width_m > 0 and length_m > 0):
        raise ValueError("speed_calibration.width_m and length_m must be positive (metres)")
    return {"image_points": [list(p) for p in pts], "width_m": width_m, "length_m": length_m}


@dataclass(frozen=True)
class GroundPlane:
    image_points: tuple[Point, ...]  # normalized, far-left, far-right, near-right, near-left
    width_m: float
    length_m: float
    _cache: dict = field(default_factory=dict, compare=False, repr=False)

    @classmethod
    def from_config(cls, cal: dict) -> GroundPlane:
        clean = validate_speed_calibration(cal)
        return cls(tuple(tuple(p) for p in clean["image_points"]), clean["width_m"], clean["length_m"])

    def homography(self, width: int, height: int) -> np.ndarray:
        """3x3 matrix: pixel (in a width x height frame) -> metres on the road."""
        key = (width, height)
        if key not in self._cache:
            src = np.float32([(x * width, y * height) for x, y in self.image_points])
            w, ln = self.width_m, self.length_m
            dst = np.float32([(0, ln), (w, ln), (w, 0), (0, 0)])
            self._cache[key] = cv2.getPerspectiveTransform(src, dst)
        return self._cache[key]

    def to_metres(self, points: Iterable[Point], width: int, height: int) -> list[Point]:
        pts = np.asarray(list(points), np.float64).reshape(-1, 1, 2)
        if len(pts) == 0:
            return []
        out = cv2.perspectiveTransform(pts, self.homography(width, height)).reshape(-1, 2)
        return [(float(x), float(y)) for x, y in out]


@dataclass
class _Track:
    movement: str
    points: deque = field(default_factory=deque)  # (t, (X, Y) metres)
    samples: list[float] = field(default_factory=list)  # m/s
    last_seen: float = 0.0


class SpeedEstimator:
    def __init__(
        self,
        ground: GroundPlane,
        tau_s: float = 1.0,
        min_moving_mps: float = 1.0,
        max_mps: float = 40.0,
        window_s: float = 60.0,
        min_track_s: float | None = None,
    ) -> None:
        self.ground = ground
        self.tau_s = float(min_track_s if min_track_s is not None else tau_s)
        self.min_moving_mps = float(min_moving_mps)
        self.max_mps = float(max_mps)
        self.window_s = float(window_s)
        self._tracks: dict[int, _Track] = {}
        self._now = 0.0

    def update(self, items: Iterable[tuple[int, str, Point]], now: float, width: int, height: int) -> None:
        """items: (track_id, movement_id, anchor point in pixels) for the vehicles inside an ROI this frame."""
        items = list(items)
        self._now = now
        metres = self.ground.to_metres([p for _, _, p in items], width, height)
        for (track_id, movement, _), P in zip(items, metres, strict=True):
            track = self._tracks.get(track_id)
            if track is None:
                track = self._tracks[track_id] = _Track(movement)
            track.movement, track.last_seen = movement, now
            pts = track.points
            if pts:
                t_prev, P_prev = pts[-1]
                dt = now - t_prev
                if dt <= 0:
                    continue
                if math.dist(P, P_prev) / dt > self.max_mps:  # id switch / bad box: start over
                    pts.clear()
                    track.samples.clear()
            pts.append((now, P))
            while len(pts) >= 2 and now - pts[1][0] >= self.tau_s:  # keep one point at least tau old
                pts.popleft()
            t0, P0 = pts[0]
            if now - t0 >= self.tau_s:
                v = math.dist(P, P0) / (now - t0)
                if v >= self.min_moving_mps:
                    track.samples.append(v)
        for tid in [t for t, tr in self._tracks.items() if now - tr.last_seen > self.window_s]:
            del self._tracks[tid]

    def track_speeds(self) -> dict[int, float]:
        """km/h per track that has at least one moving sample."""
        return {tid: statistics.median(tr.samples) * 3.6 for tid, tr in self._tracks.items() if tr.samples}

    def summary(self) -> dict[str, dict]:
        """Per movement: avg_speed_kmh (median over vehicles, km/h) and speed_samples (number of vehicles)."""
        per_movement: dict[str, list[float]] = {}
        for tid, kmh in self.track_speeds().items():
            track = self._tracks[tid]
            if self._now - track.last_seen <= self.window_s:
                per_movement.setdefault(track.movement, []).append(kmh)
        return {
            m: {"avg_speed_kmh": round(statistics.median(v), 1), "speed_samples": len(v)}
            for m, v in per_movement.items()
        }
