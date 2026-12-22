"""Detect active flashing lights (red/blue strobe) on tracked emergency vehicles.

Two regions of each `emergency` box are watched across consecutive frames (keyed by ByteTrack `track_id`),
without retraining the YOLO detector:
- roof  : top `roof_frac` of the box (light bar);
- front : rows `front_rows` of the box, central `front_width` (LED strobes in the grille / bumper, common on
          Vietnamese and European ambulances and fire trucks; on a vehicle seen from behind: the rear strobes).
A region flashes when its share of bright, saturated red or blue pixels oscillates: peak-to-peak at least
`min_ptp` (absolute) and at least `rel_ptp` x its median (so a red fire-truck body that jitters with the box is
not a strobe), with `min_transitions` hysteresis crossings. Static red decals / blue livery, a single glare spike
and slow lighting drift are rejected.

Defaults (roof only, min_ptp 0.02, no relative test) are the original detector. The front region and rel_ptp are
opt-in (regions=("roof", "front")) and NOT tuned yet. Checked 22/12/2026 on 52 real emergency-vehicle photos
(B:/CNPM/data_emergency_street) with simulated strobes and a box jittering +-4 px (vision/tools/
check_emergency_lights.py): defaults flag 15/52 steady vehicles and find 25/35 strobes; roof+front with min_ptp
0.008 / rel_ptp 0.35 finds 35/35 strobes but flags 26/52 steady vehicles. Lit grille LEDs cover only 0.014-0.018
of the grille region (roof light bars 0.017-0.037); fire-truck red paint is a static 0.06-0.20 and Battenburg blue
livery 0.02-0.03, which box jitter turns into false oscillations.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import cv2
import numpy as np

from vision.types import Detection


@dataclass(frozen=True)
class LightStatus:
    track_id: int
    is_flashing: bool
    confidence: float
    red_ptp: float
    blue_ptp: float
    transitions: int
    frames_seen: int
    region: str = ""


def roof_color_ratios(crop_bgr: np.ndarray) -> tuple[float, float]:
    """Return (red_ratio, blue_ratio) of bright, saturated pixels in a BGR roof crop."""
    if crop_bgr.size == 0:
        return 0.0, 0.0
    hsv = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2HSV)
    sat = hsv[:, :, 1]
    val = hsv[:, :, 2]
    hue = hsv[:, :, 0]
    bright = (sat >= 120) & (val >= 175)
    total = float(crop_bgr.shape[0] * crop_bgr.shape[1])
    red = bright & ((hue <= 12) | (hue >= 168))
    blue = bright & (hue >= 95) & (hue <= 135)
    return float(np.count_nonzero(red)) / total, float(np.count_nonzero(blue)) / total


def _count_transitions(values: list[float], min_ptp: float) -> int:
    """Count hysteresis crossings across the midpoint to reject flat noise and single spikes."""
    if len(values) < 4:
        return 0
    low, high = min(values), max(values)
    ptp = high - low
    if ptp < min_ptp:
        return 0
    mid = 0.5 * (low + high)
    band = 0.15 * ptp
    state = 0  # -1 low, +1 high
    transitions = 0
    for v in values:
        if v >= mid + band:
            new_state = 1
        elif v <= mid - band:
            new_state = -1
        else:
            continue
        if state != 0 and new_state != state:
            transitions += 1
        state = new_state
    return transitions


class EmergencyLightDetector:
    """Temporal red/blue strobe classifier for tracked `emergency` detections."""

    def __init__(
        self,
        window_size: int = 15,
        min_frames: int = 6,
        roof_frac: float = 0.35,
        min_ptp: float = 0.02,
        min_transitions: int = 3,
        rel_ptp: float = 0.0,
        front_rows: tuple[float, float] = (0.45, 0.85),
        front_width: float = 0.8,
        regions: tuple[str, ...] = ("roof",),
    ) -> None:
        self.window_size = int(window_size)
        self.min_frames = int(min_frames)
        self.roof_frac = float(roof_frac)
        self.min_ptp = float(min_ptp)
        self.min_transitions = int(min_transitions)
        self.rel_ptp = float(rel_ptp)
        self.front_rows = (float(front_rows[0]), float(front_rows[1]))
        self.front_width = float(front_width)
        unknown = set(regions) - {"roof", "front"}
        if unknown or not regions:
            raise ValueError(f"regions must be a non-empty subset of ('roof', 'front'), got {regions}")
        self.regions = tuple(regions)
        self._history: dict[tuple[int, str], deque[tuple[float, float]]] = {}

    def _crop(self, frame: np.ndarray, det: Detection, region: str) -> np.ndarray:
        h, w = frame.shape[:2]
        bw, bh = max(1.0, det.x2 - det.x1), max(1.0, det.y2 - det.y1)
        if region == "roof":
            top, bottom, margin = 0.0, self.roof_frac, 0.0
        else:
            top, bottom = self.front_rows
            margin = (1.0 - self.front_width) / 2
        x1 = max(0, min(w, int(round(det.x1 + margin * bw))))
        x2 = max(x1, min(w, int(round(det.x2 - margin * bw))))
        y1 = max(0, min(h, int(round(det.y1 + top * bh))))
        y2 = min(h, max(y1 + 1, int(round(det.y1 + bottom * bh))))
        return frame[y1:y2, x1:x2]

    def _crop_roof(self, frame: np.ndarray, det: Detection) -> np.ndarray:
        return self._crop(frame, det, "roof")

    def update(self, frame: np.ndarray, detections: list[Detection]) -> list[LightStatus]:
        """Update histories for all `emergency` detections with a `track_id` and return their status."""
        results: list[LightStatus] = []
        for det in detections:
            if det.label != "emergency" or det.track_id is None:
                continue
            for region in self.regions:
                red_r, blue_r = roof_color_ratios(self._crop(frame, det, region))
                buf = self._history.setdefault((det.track_id, region), deque(maxlen=self.window_size))
                buf.append((red_r, blue_r))
            results.append(self.evaluate(det.track_id))
        return results

    def _evaluate_region(self, track_id: int, region: str) -> LightStatus:
        buf = self._history.get((track_id, region))
        if not buf:
            return LightStatus(track_id, False, 0.0, 0.0, 0.0, 0, 0, region)
        ready = len(buf) >= self.min_frames
        best = (0, 0.0, 0.0)  # (transitions, ptp, required ptp) of the channel that flashes most
        ptps = []
        for values in ([r for r, _ in buf], [b for _, b in buf]):
            ptp = max(values) - min(values)
            ptps.append(ptp)
            need = max(self.min_ptp, self.rel_ptp * float(np.median(values)))
            tx = _count_transitions(values, need)
            if (tx, ptp) > best[:2]:
                best = (tx, ptp, need)
        transitions, ptp, need = best
        if transitions == 0:  # no channel passed: report the larger swing against the absolute floor
            ptp, need = max(ptps), self.min_ptp
        is_flashing = ready and ptp >= need and transitions >= self.min_transitions
        amp_score = min(1.0, ptp / (3.0 * need))
        tx_score = min(1.0, transitions / (2.0 * self.min_transitions))
        confidence = round(0.5 * amp_score + 0.5 * tx_score, 3) if ready else 0.0
        return LightStatus(
            track_id=track_id,
            is_flashing=is_flashing,
            confidence=confidence,
            red_ptp=round(ptps[0], 4),
            blue_ptp=round(ptps[1], 4),
            transitions=transitions,
            frames_seen=len(buf),
            region=region,
        )

    def evaluate(self, track_id: int) -> LightStatus:
        """Status of the region that looks most like a strobe (flashing first, then confidence)."""
        return max(
            (self._evaluate_region(track_id, r) for r in self.regions),
            key=lambda s: (s.is_flashing, s.confidence),
        )

    def forget(self, active_track_ids: set[int]) -> None:
        """Drop histories of tracks that are gone."""
        for key in [k for k in self._history if k[0] not in active_track_ids]:
            del self._history[key]

    def reset(self) -> None:
        self._history.clear()
