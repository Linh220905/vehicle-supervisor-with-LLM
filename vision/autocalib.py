"""Automatic speed calibration: a road-plane camera model from what the detector sees, no lane markings.

1. Road direction: vehicles drive straight, so the lines through their tracks meet at the road's
   vanishing point v1 (RANSAC over the tracks, turning vehicles are outliers).
2. Focal length / camera tilt, two options:
   - from the vertical vanishing point v3 of poles and building edges (LSD line segments):
     v1 and v3 are images of perpendicular directions, so f^2 = -(v1 - c) . (v3 - c);
     the ground normal is n = K^-1 v3;
   - or a default field of view, with the camera assumed level (no roll).
3. Ground plane: with camera height 1, pixel p -> ray r = K^-1 p -> ground point r / (n . r);
   coordinates along the road (v1) and across it.
4. Metric scale: median real width / ground width of the bottom edge of the boxes of one class.
   Motorcycles (with rider) are the ruler: 0.74 m wide on the lane-marking ground truth, the same near and
   far; car boxes were not (1.2-2.6 m, occluded and seen at an angle).

Lateral widths and rider heights do not depend on the focal length (checked), so they cannot replace step 2:
the focal length sets the scale along the road.

The result is written as a speed_calibration quad (vision/speed.py), so the rest of the pipeline is unchanged.
Accuracy against lane-marking ground truth: project_docs/speed_calibration.md, section 8.
"""

from __future__ import annotations

import math
import random
import statistics
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace

import cv2
import numpy as np

Point = tuple[float, float]
# Focal length range of road cameras, in image widths: horizontal field of view about 35-90 degrees.
# A vertical VP giving a focal length outside it (inconsistent building edges, e.g. AI-generated video)
# is not trusted; the default field of view is used instead.
PLAUSIBLE_FOCAL = (0.5, 1.6)
Line = tuple[float, float, float]  # a x + b y + c = 0 with a^2 + b^2 = 1


def fit_line(points: Sequence[Point]) -> Line:
    """Total least squares line through the points."""
    pts = np.asarray(points, float)
    mean = pts.mean(axis=0)
    _, _, vt = np.linalg.svd(pts - mean)
    a, b = vt[1]  # normal = direction of least variance
    return float(a), float(b), float(-(a * mean[0] + b * mean[1]))


def vanishing_point(lines: Sequence[Line]) -> Point:
    """Least squares point closest to all lines."""
    A = np.array([[a, b] for a, b, _ in lines])
    rhs = -np.array([c for *_, c in lines])
    x, y = np.linalg.lstsq(A, rhs, rcond=None)[0]
    return float(x), float(y)


def _intersect(l1: Line, l2: Line) -> Point | None:
    p = np.cross(np.array(l1), np.array(l2))
    if abs(p[2]) < 1e-12:
        return None
    return float(p[0] / p[2]), float(p[1] / p[2])


def _angle_to(line: Line, mid: Point, vp: Point) -> float:
    """Angle (degrees) between a line and the direction from its midpoint to vp."""
    a, b, _ = line
    dx, dy = vp[0] - mid[0], vp[1] - mid[1]
    norm = math.hypot(dx, dy)
    if norm < 1e-9:
        return 0.0
    return math.degrees(math.asin(min(1.0, abs(a * dx + b * dy) / norm)))


def robust_vanishing_point(
    segments: Sequence[tuple[Line, Point]],
    max_angle_deg: float = 1.5,
    iterations: int = 500,
    seed: int = 0,
    max_y: float | None = None,
) -> tuple[Point, int] | None:
    """RANSAC over pairs of (line, midpoint); returns the least squares VP of the inliers and their count.
    max_y: candidates lower in the image than this row are rejected (the road's VP is above the road)."""
    if len(segments) < 2:
        return None
    rng = random.Random(seed)
    best: list[int] = []
    for _ in range(iterations):
        i, j = rng.sample(range(len(segments)), 2)
        vp = _intersect(segments[i][0], segments[j][0])
        if vp is None or (max_y is not None and vp[1] > max_y):
            continue
        inliers = [k for k, (ln, mid) in enumerate(segments) if _angle_to(ln, mid, vp) <= max_angle_deg]
        if len(inliers) > len(best):
            best = inliers
    if len(best) < 2:
        return None
    return vanishing_point([segments[k][0] for k in best]), len(best)


def track_vanishing_point(
    tracks: dict[int, Sequence[Point]], min_travel_px: float = 60.0, max_rms_px: float = 4.0
) -> Point:
    """Road direction VP from vehicle tracks (anchor points, any order in time).
    Only straight tracks are used (RMS distance to their fitted line <= max_rms_px): at an intersection
    many vehicles turn, so pass the part of each track inside the approach-lane ROI."""
    segments = []
    for points in tracks.values():
        pts = np.asarray(points, float)
        if len(pts) < 4 or np.linalg.norm(pts[-1] - pts[0]) < min_travel_px:
            continue
        line = fit_line(pts)
        rms = float(np.sqrt(np.mean((pts @ np.array(line[:2]) + line[2]) ** 2)))
        if rms > max_rms_px:
            continue
        segments.append((line, (float(pts[:, 0].mean()), float(pts[:, 1].mean()))))
    top = min(float(np.min(np.asarray(p, float)[:, 1])) for p in tracks.values() if len(p))
    found = robust_vanishing_point(segments, max_angle_deg=2.0, max_y=top)
    if found is None:
        raise ValueError("Not enough straight vehicle tracks to find the road direction")
    return found[0]


def vertical_vanishing_point(
    image: np.ndarray, vp_road: Point | None = None, max_tilt_deg: float = 20.0, min_len: float = 40.0
) -> Point | None:
    """VP of near-vertical line segments (poles, building edges), or None if there are too few.
    Segments pointing at the road's vanishing point (lane markings, kerbs) are left out."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    lsd = cv2.createLineSegmentDetector()
    found = lsd.detect(gray)[0]
    if found is None:
        return None
    segments = []
    for x1, y1, x2, y2 in found.reshape(-1, 4):
        length = math.hypot(x2 - x1, y2 - y1)
        if length < min_len or math.degrees(math.atan2(abs(x2 - x1), abs(y2 - y1))) > max_tilt_deg:
            continue
        line, mid = fit_line([(x1, y1), (x2, y2)]), ((x1 + x2) / 2, (y1 + y2) / 2)
        if vp_road is not None and _angle_to(line, mid, vp_road) < 3.0:
            continue
        segments.append((line, mid))
    result = robust_vanishing_point(segments, max_angle_deg=1.0, iterations=1500)
    if result is None or result[1] < 8:
        return None
    return result[0]


def focal_from_vps(v1: Point, v3: Point, center: Point) -> float | None:
    """Focal length (px) from the VPs of two perpendicular directions, principal point at the centre."""
    d = -((v1[0] - center[0]) * (v3[0] - center[0]) + (v1[1] - center[1]) * (v3[1] - center[1]))
    return math.sqrt(d) if d > 0 else None


@dataclass(frozen=True)
class Camera:
    K: np.ndarray
    n: np.ndarray  # unit ground normal, camera coordinates, pointing to the ground
    along: np.ndarray  # unit road direction on the ground
    across: np.ndarray
    size: tuple[int, int]
    scale: float = 1.0  # metres per ground unit (camera height = 1 unit)
    f_source: str = "default"

    @classmethod
    def from_vps(
        cls,
        vp_road: Point,
        size: tuple[int, int],
        f: float | None = None,
        vp_vertical: Point | None = None,
        default_hfov_deg: float = 60.0,
    ) -> Camera:
        w, h = size
        c = (w / 2, h / 2)
        source = "given" if f else "default"
        if f is None and vp_vertical is not None:
            f = focal_from_vps(vp_road, vp_vertical, c)
            source = "vertical_vp" if f else "default"
            if f is not None and not (PLAUSIBLE_FOCAL[0] * w <= f <= PLAUSIBLE_FOCAL[1] * w):
                f, source = None, "default (vertical VP implausible)"
        if f is None:
            f = (w / 2) / math.tan(math.radians(default_hfov_deg) / 2)
        K = np.array([[f, 0, c[0]], [0, f, c[1]], [0, 0, 1.0]])
        Ki = np.linalg.inv(K)
        d = Ki @ np.array([vp_road[0], vp_road[1], 1.0])
        d /= np.linalg.norm(d)
        vertical_ok = vp_vertical is not None and source == "vertical_vp"
        if vertical_ok:
            n = Ki @ np.array([vp_vertical[0], vp_vertical[1], 1.0])
            n /= np.linalg.norm(n)
            d = d - n * (n @ d)
            d /= np.linalg.norm(d)
        else:  # level camera: the image x axis is parallel to the ground
            x = np.array([1.0, 0.0, 0.0])
            x = x - d * (x @ d)
            n = np.cross(d, x / np.linalg.norm(x))
        n = n / np.linalg.norm(n)
        if n[1] < 0:  # ground is below the camera: image y grows downwards
            n = -n
        across = np.cross(d, n)
        return cls(K, n, d, across / np.linalg.norm(across), (w, h), 1.0, source)

    @property
    def focal(self) -> float:
        return float(self.K[0, 0])

    def with_scale(self, scale: float) -> Camera:
        return replace(self, scale=float(scale))

    def to_ground(self, points: Iterable[Point]) -> np.ndarray:
        """(across, along) in metres (ground units * scale) for image points below the horizon."""
        pts = np.asarray(list(points), float).reshape(-1, 2)
        rays = np.linalg.inv(self.K) @ np.vstack([pts.T, np.ones(len(pts))])
        X = rays / (self.n @ rays)
        return np.stack([self.across @ X, self.along @ X], axis=1) * self.scale

    def to_image(self, ground: Iterable[Point]) -> np.ndarray:
        g = np.asarray(list(ground), float).reshape(-1, 2) / self.scale
        X = self.n[:, None] + np.outer(self.across, g[:, 0]) + np.outer(self.along, g[:, 1])
        p = self.K @ X
        return (p[:2] / p[2]).T

    def ground_plane_config(self, tracks: dict[int, Sequence[Point]]) -> dict:
        """A speed_calibration quad (vision/speed.py) covering the middle of where vehicles drove."""
        pts = np.concatenate([np.asarray(p, float).reshape(-1, 2) for p in tracks.values() if len(p)])
        g = self.to_ground(pts)
        w, h = self.size
        for lo, hi in ((20, 80), (30, 70), (40, 60)):  # shrink until the quad is inside the image
            a0, a1 = np.percentile(g[:, 0], [lo, hi])
            b0, b1 = np.percentile(g[:, 1], [lo, hi])
            corners = self.to_image([(a0, b1), (a1, b1), (a1, b0), (a0, b0)])
            if np.all((corners >= 0) & (corners <= [w, h])) and a1 - a0 > 1e-6 and b1 - b0 > 1e-6:
                return {
                    "image_points": [[float(x / w), float(y / h)] for x, y in corners],
                    "width_m": float(a1 - a0),
                    "length_m": float(b1 - b0),
                }
        raise ValueError("Could not place a calibration quad inside the image")


def scale_from_widths(camera: Camera, boxes: Iterable[tuple[float, float, float, float]], real_width_m: float) -> float:
    """Metres per ground unit: median of real width / ground width of each box's bottom edge."""
    unit = camera.with_scale(1.0)
    ratios = []
    for x1, _, x2, y2 in boxes:
        g = unit.to_ground([(x1, y2), (x2, y2)])
        width = float(np.linalg.norm(g[1] - g[0]))
        if width > 1e-6 and np.all(np.isfinite(g)):
            ratios.append(real_width_m / width)
    if not ratios:
        raise ValueError("No boxes to take the scale from")
    return statistics.median(ratios)
