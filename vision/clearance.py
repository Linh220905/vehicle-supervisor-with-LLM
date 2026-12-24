"""Queue clearance time of a lane ROI: how long until the vehicles now in the lane have passed the stop line.

Exit line = the near edge of the ROI (its lowest edge in the image: the stop line side). Then

    discharge rate r = vehicles that crossed the exit line out of the ROI / elapsed time (last window_s)
    clearance_time_s = vehicles in the ROI / r                           (basis "discharge_rate")

Before anyone has crossed (red light just ended, short history) and with a calibrated road plane and a
moving lane:  clearance_time_s = distance from the farthest vehicle to the exit line / lane speed
(basis "distance_speed"). A lane measured as not moving gives no number (basis "stopped"), and so does a
lane whose speed is not known yet (basis "unknown", e.g. the first second of tracking); an empty
lane 0 s (basis "empty"). The rate is measured, so it already contains start-up delay and headways.
"""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Sequence

from vision.line_counter import crosses
from vision.speed import GroundPlane

Point = tuple[float, float]


def exit_edge(polygon: Sequence[Point]) -> tuple[Point, Point]:
    """The ROI edge closest to the camera: largest mean image y (the stop line side of an approach lane)."""
    pts = list(polygon)
    edges = [(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]
    return max(edges, key=lambda e: e[0][1] + e[1][1])


def _distance_to_line(p: Point, a: Point, b: Point) -> float:
    (ax, ay), (bx, by) = a, b
    length = math.hypot(bx - ax, by - ay)
    return abs((bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax)) / length if length else 0.0


class ClearanceEstimator:
    def __init__(
        self,
        exit_line: tuple[Point, Point],
        plane: GroundPlane | None = None,
        window_s: float = 30.0,
        min_window_s: float = 3.0,
        min_exits: int = 2,
        moving_mps: float = 1.0,
    ) -> None:
        self.exit_line = exit_line
        self.plane = plane
        self.window_s, self.min_window_s, self.min_exits = float(window_s), float(min_window_s), int(min_exits)
        self.moving_mps = float(moving_mps)
        self._last: dict[int, Point] = {}
        self._was_inside: set[int] = set()
        self._exits: deque[float] = deque()
        self._started: float | None = None
        self._now = 0.0
        self._inside: dict[int, Point] = {}
        self._lane_speed: float | None = None
        self._size = (1, 1)

    def update(
        self,
        points: dict[int, Point],
        inside: set[int],
        now: float,
        width: int,
        height: int,
        lane_speed_mps: float | None = None,
    ) -> None:
        """points: anchor (bottom centre) of every tracked vehicle this frame; inside: ids inside the ROI."""
        if self._started is None:
            self._started = now
        a, b = self.exit_line
        for tid, p in points.items():
            prev = self._last.get(tid)
            if prev is not None and tid in self._was_inside and tid not in inside and crosses(prev, p, a, b):
                self._exits.append(now)
            self._last[tid] = p
        while self._exits and now - self._exits[0] > self.window_s:
            self._exits.popleft()
        self._was_inside = set(inside)
        self._inside = {t: points[t] for t in inside if t in points}
        self._now, self._lane_speed, self._size = now, lane_speed_mps, (width, height)

    def estimate(self) -> dict:
        n = len(self._inside)
        elapsed = min(self.window_s, self._now - (self._started if self._started is not None else self._now))
        rate = (
            len(self._exits) / elapsed if elapsed >= self.min_window_s and len(self._exits) >= self.min_exits else None
        )
        out = {"vehicles": n, "discharge_per_min": round(rate * 60, 1) if rate else None}
        if n == 0:
            return {**out, "clearance_time_s": 0.0, "basis": "empty"}
        if rate:
            return {**out, "clearance_time_s": round(n / rate, 1), "basis": "discharge_rate"}
        if self._lane_speed is None:
            return {**out, "clearance_time_s": None, "basis": "unknown"}  # no speed yet: not the same as stopped
        if self.plane is not None and self._lane_speed >= self.moving_mps:
            w, h = self._size
            a, b = self.plane.to_metres(self.exit_line, w, h)
            far = max(_distance_to_line(P, a, b) for P in self.plane.to_metres(self._inside.values(), w, h))
            return {**out, "clearance_time_s": round(far / self._lane_speed, 1), "basis": "distance_speed"}
        return {**out, "clearance_time_s": None, "basis": "stopped"}
