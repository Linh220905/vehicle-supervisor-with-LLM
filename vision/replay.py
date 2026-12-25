"""Replay the per-second statistics of a pre-rendered camera video (CAMERA_STREAM_MODE=static).

`python -m vision.render_demo` runs the real pipeline (YOLO, tracking, speed, clearance) once and writes
<name>_yolo.mp4 plus <name>_yolo.json with one sample per second. A server without the detector (no
PyTorch, no weights) serves that MP4 to the browser; this class serves the matching numbers to a run, so
the LLM sees the same observation format as with a live CameraPipeline. The clip loops like the player.
"""

from __future__ import annotations

import bisect
import json
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from vision.counter import utc_now

# per-movement fields copied from a sample; a None value means unknown and is left out
FIELDS = ("vehicle_count", "occupancy_est", "classes", "avg_speed_kmh", "clearance_time_s", "discharge_per_min")


class ReplayObservation:
    def __init__(
        self,
        camera_id: str,
        samples: Sequence[dict],
        movement_id: str,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        usable = sorted((s for s in samples if isinstance(s.get("t"), int | float)), key=lambda s: s["t"])
        if not usable:
            raise ValueError("replay needs samples with a time 't'")
        if not movement_id:
            raise ValueError("replay needs the movement of the camera ROI")
        self.camera_id = camera_id
        self.movement_id = movement_id
        self._samples = usable
        self._times = [float(s["t"]) for s in usable]
        step = self._times[1] - self._times[0] if len(usable) > 1 else 1.0
        self._duration = self._times[-1] + step
        self._clock = clock
        self._started = clock()

    @classmethod
    def from_file(
        cls, camera_id: str, path: Path, movement_id: str, clock: Callable[[], float] = time.monotonic
    ) -> ReplayObservation:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(camera_id, data.get("samples") or [], movement_id, clock)

    def latest_observation(self) -> dict:
        elapsed = (self._clock() - self._started) % self._duration
        sample = self._samples[max(0, bisect.bisect_right(self._times, elapsed) - 1)]
        movement = {key: sample[key] for key in FIELDS if sample.get(key) is not None}
        return {
            "camera_id": self.camera_id,
            "captured_at": utc_now(),
            "status": "ok",
            "fps": None,
            "total_detections": int(sample.get("vehicle_count") or 0),
            "movements": {self.movement_id: movement},
            "emergency_movements": [self.movement_id] if sample.get("emergency_in_roi") else [],
            "source": "replay",
        }
