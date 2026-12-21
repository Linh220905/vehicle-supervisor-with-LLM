"""Detect active flashing roof lights (red/blue strobe) on tracked emergency vehicles.

This module inspects the top fraction of each `emergency` vehicle bounding box across
consecutive frames (keyed by ByteTrack `track_id`) without retraining the YOLO detector.
It distinguishes repeating red/blue HSV brightness oscillations (active emergency lights)
from static red decals, sunlight glare spikes, or slow illumination drift.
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
    ) -> None:
        self.window_size = int(window_size)
        self.min_frames = int(min_frames)
        self.roof_frac = float(roof_frac)
        self.min_ptp = float(min_ptp)
        self.min_transitions = int(min_transitions)
        self._history: dict[int, deque[tuple[float, float]]] = {}

    def _crop_roof(self, frame: np.ndarray, det: Detection) -> np.ndarray:
        h, w = frame.shape[:2]
        x1 = max(0, min(w, int(round(det.x1))))
        x2 = max(x1, min(w, int(round(det.x2))))
        y1 = max(0, min(h, int(round(det.y1))))
        box_h = max(1, int(round(det.y2 - det.y1)))
        y2 = max(y1, min(h, y1 + max(1, int(round(box_h * self.roof_frac)))))
        return frame[y1:y2, x1:x2]

    def update(self, frame: np.ndarray, detections: list[Detection]) -> list[LightStatus]:
        """Update histories for all `emergency` detections with a `track_id` and return their status."""
        results: list[LightStatus] = []
        for det in detections:
            if det.label != "emergency" or det.track_id is None:
                continue
            crop = self._crop_roof(frame, det)
            red_r, blue_r = roof_color_ratios(crop)
            buf = self._history.setdefault(det.track_id, deque(maxlen=self.window_size))
            buf.append((red_r, blue_r))
            results.append(self.evaluate(det.track_id))
        return results

    def evaluate(self, track_id: int) -> LightStatus:
        buf = self._history.get(track_id)
        if not buf:
            return LightStatus(track_id, False, 0.0, 0.0, 0.0, 0, 0)
        reds = [r for r, _ in buf]
        blues = [b for _, b in buf]
        red_ptp = max(reds) - min(reds)
        blue_ptp = max(blues) - min(blues)
        red_tx = _count_transitions(reds, self.min_ptp)
        blue_tx = _count_transitions(blues, self.min_ptp)
        transitions = max(red_tx, blue_tx)
        max_ptp = max(red_ptp, blue_ptp)
        ready = len(buf) >= self.min_frames
        is_flashing = ready and max_ptp >= self.min_ptp and transitions >= self.min_transitions
        amp_score = min(1.0, max_ptp / (3.0 * self.min_ptp))
        tx_score = min(1.0, transitions / (2.0 * self.min_transitions))
        confidence = round(0.5 * amp_score + 0.5 * tx_score, 3) if ready else 0.0
        return LightStatus(
            track_id=track_id,
            is_flashing=is_flashing,
            confidence=confidence,
            red_ptp=round(red_ptp, 4),
            blue_ptp=round(blue_ptp, 4),
            transitions=transitions,
            frames_seen=len(buf),
        )

    def reset(self) -> None:
        self._history.clear()
