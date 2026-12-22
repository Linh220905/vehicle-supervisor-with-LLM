"""Which tracked vehicles are standing still, which have stalled (suspected incident) and how long the queues are.

Works on tracked detections in reference-frame pixels (after stabilisation), so camera drift is not motion.

Standing still
    A track is *stopped* when its anchor point (bottom-centre of the box) moved less than `still_move` x its box
    height over the last `window_s` seconds; it is *moving* again above `resume_factor` x that (hysteresis, so a
    creeping queue does not flicker). Box height makes one threshold work near and far from the camera. A track
    younger than half the window is not judged yet (counted as moving).

Stalled (StallDetector.incidents)
    A vehicle stopped for `stall_after_s` seconds or more *while the rest of its movement keeps flowing*: on average
    at least `min_flowing` of the other tracked vehicles in the same movement were moving during its stop. A queue at
    a red light stops everybody, so it is not reported; a broken-down car, a crash or a vehicle parked in a travel
    lane is. A stopped vehicle that loses its track id (occlusion) and is found again at the same place keeps its
    stop time.

Queue (per movement)
    stopped_count  : stopped vehicles in the movement's ROI.
    queue_count    : the longest chain of stopped vehicles along the road, neighbours at most `queue_gap_m` apart.
    queue_length_m : length of that chain in metres, from the first to the last stopped vehicle plus one car length.
                     Needs a ground calibration of the camera, `calib = {"vp_y": v, "f": f}` with normalised image
                     coordinates: distance from the camera ~ f / (y - vp_y) for a point on the road at height y
                     (vp_y: horizon / vanishing point row). Without one, queue_length_m is None and the chain is
                     built in pixels (neighbours at most 3 box heights apart).
"""

from __future__ import annotations

import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from vision.types import Detection

CAR_LENGTH_M = 5.0


@dataclass
class _Track:
    points: deque  # (t, x, y, box height)
    stopped: bool = False
    stopped_since: float | None = None
    flowing: list[float] = field(default_factory=list)  # share of other tracks moving, sampled during the stop
    movement: str | None = None
    label: str = "car"
    box: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    last_seen: float = 0.0


def _iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


class StallDetector:
    def __init__(
        self,
        window_s: float = 2.0,
        still_move: float = 0.25,
        resume_factor: float = 1.6,
        stall_after_s: float = 30.0,
        min_flowing: float = 0.5,
        queue_gap_m: float = 12.0,
        calib: dict | None = None,
        forget_after_s: float = 5.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.window_s = float(window_s)
        self.still_move = float(still_move)
        self.resume_factor = float(resume_factor)
        self.stall_after_s = float(stall_after_s)
        self.min_flowing = float(min_flowing)
        self.queue_gap_m = float(queue_gap_m)
        self.calib = dict(calib) if calib else None
        if self.calib is not None and not {"vp_y", "f"} <= set(self.calib):
            raise ValueError('calib needs {"vp_y": ..., "f": ...} (normalised image coordinates)')
        self.forget_after_s = float(forget_after_s)
        self.clock = clock
        self._tracks: dict[int, _Track] = {}
        self._ended_stops: list[
            tuple[float, tuple, float]
        ] = []  # (ended at, box, stopped since) of lost stopped tracks
        self._size: tuple[int, int] = (1, 1)

    # ---- per frame ------------------------------------------------------------------------------
    def update(self, detections: list[Detection], movement_of: list[str | None], width: int, height: int) -> None:
        """detections in reference pixels, movement_of[i] = the movement whose ROI holds detections[i] (or None)."""
        now = self.clock()
        self._size = (width, height)
        for det, movement in zip(detections, movement_of, strict=True):
            if det.track_id is None:
                continue
            tid = int(det.track_id)
            tr = self._tracks.get(tid)
            box = (det.x1, det.y1, det.x2, det.y2)
            if tr is None:
                tr = self._tracks[tid] = _Track(points=deque())
                self._inherit_stop(tr, box, now)
            x, y = det.anchor_point("bottom_center")
            tr.points.append((now, x, y, max(det.y2 - det.y1, 1.0)))
            while tr.points and now - tr.points[0][0] > self.window_s:
                tr.points.popleft()
            tr.movement, tr.label, tr.box, tr.last_seen = movement, det.label, box, now
            self._judge(tr, now)
        for tid in [t for t, tr in self._tracks.items() if now - tr.last_seen > self.forget_after_s]:
            tr = self._tracks.pop(tid)
            if tr.stopped and tr.stopped_since is not None:
                self._ended_stops.append((now, tr.box, tr.stopped_since))
        self._ended_stops = [e for e in self._ended_stops if now - e[0] <= 2 * self.forget_after_s]
        # flow of each movement this frame, for the stall rule
        seen = [tr for tr in self._tracks.values() if tr.last_seen == now and tr.movement is not None]
        for tr in seen:
            if tr.stopped:
                others = [o for o in seen if o is not tr and o.movement == tr.movement]
                if others:
                    tr.flowing.append(sum(not o.stopped for o in others) / len(others))

    def _inherit_stop(self, tr: _Track, box, now: float) -> None:
        """A new id on a spot where a stopped vehicle was just lost: same vehicle, keep its stop time."""
        for i, (_, old_box, since) in enumerate(self._ended_stops):
            if _iou(box, old_box) >= 0.5:
                tr.stopped, tr.stopped_since = True, since
                del self._ended_stops[i]
                return

    def _judge(self, tr: _Track, now: float) -> None:
        pts = tr.points
        if len(pts) < 3 or pts[-1][0] - pts[0][0] < 0.5 * self.window_s:
            return  # too young: keep the current state (moving for a new track)
        k = max(1, min(3, len(pts) // 3))  # average a few points at each end against box jitter
        a = np.mean([(p[1], p[2]) for p in list(pts)[:k]], axis=0)
        b = np.mean([(p[1], p[2]) for p in list(pts)[-k:]], axis=0)
        h = float(np.median([p[3] for p in pts]))
        span = max(pts[-1][0] - pts[0][0], 1e-6)
        move = float(np.hypot(*(b - a))) / h * (self.window_s / span)  # box heights per window
        if not tr.stopped and move < self.still_move:
            tr.stopped, tr.stopped_since, tr.flowing = True, now, []
        elif tr.stopped and move > self.resume_factor * self.still_move:
            tr.stopped, tr.stopped_since, tr.flowing = False, None, []

    # ---- outputs ------------------------------------------------------------------------------------
    def is_stopped(self, track_id: int | None) -> bool:
        tr = self._tracks.get(int(track_id)) if track_id is not None else None
        return bool(tr and tr.stopped)

    def incidents(self) -> list[dict]:
        now = self.clock()
        w, h = self._size
        out = []
        for tid, tr in sorted(self._tracks.items()):
            if not tr.stopped or tr.stopped_since is None or tr.movement is None or now - tr.last_seen > 1.0:
                continue
            stopped_s = now - tr.stopped_since
            flowing = float(np.mean(tr.flowing)) if tr.flowing else 0.0
            if stopped_s >= self.stall_after_s and flowing >= self.min_flowing:
                x1, y1, x2, y2 = tr.box
                out.append(
                    {
                        "track_id": tid,
                        "movement_id": tr.movement,
                        "label": tr.label,
                        "stopped_s": round(stopped_s, 1),
                        "others_moving": round(flowing, 2),
                        "box": [round(x1 / w, 4), round(y1 / h, 4), round(x2 / w, 4), round(y2 / h, 4)],
                    }
                )
        return out

    def _distance_m(self, y_px: float) -> float | None:
        if self.calib is None:
            return None
        dy = y_px / self._size[1] - float(self.calib["vp_y"])
        return float(self.calib["f"]) / dy if dy > 1e-3 else None

    def queues(self) -> dict[str, dict]:
        """Per movement: stopped_count, queue_count, queue_length_m (None without calib)."""
        now = self.clock()
        groups: dict[str, list[_Track]] = {}
        for tr in self._tracks.values():
            if tr.movement is not None and now - tr.last_seen <= 1.0:
                groups.setdefault(tr.movement, []).append(tr)
        out = {}
        for movement, tracks in groups.items():
            stopped = [t for t in tracks if t.stopped]
            out[movement] = {"stopped_count": len(stopped), "queue_count": 0, "queue_length_m": None}
            if not stopped:
                if self.calib is not None:
                    out[movement]["queue_length_m"] = 0.0
                continue
            if self.calib is not None:
                pos = [(self._distance_m(t.box[3]), t) for t in stopped]
                pos = sorted((d, t) for d, t in pos if d is not None)
                gap = [self.queue_gap_m] * len(pos)
            else:
                pos = sorted(((t.box[3], t) for t in stopped), key=lambda p: p[0])
                gap = [3.0 * max(t.box[3] - t.box[1], 1.0) for _, t in pos]
            best, best_span, start = 1, (pos[0][0], pos[0][0]) if pos else (0, 0), 0
            for i in range(1, len(pos) + 1):  # split where neighbours are too far apart, keep the longest chain
                if i == len(pos) or abs(pos[i][0] - pos[i - 1][0]) > max(gap[i], gap[i - 1]):
                    if i - start > best:
                        best, best_span = i - start, (pos[start][0], pos[i - 1][0])
                    start = i
            out[movement]["queue_count"] = best if pos else 0
            if self.calib is not None and pos:
                out[movement]["queue_length_m"] = round(abs(best_span[1] - best_span[0]) + CAR_LENGTH_M, 1)
        return out
