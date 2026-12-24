"""CameraPipeline: background thread running source -> detector -> counter, keeping the latest result.

Optional per camera (CameraConfig fields, or the same keys in detector_options):
- count_lines {movement_id: [[x1, y1], [x2, y2]]}: count vehicles crossing a line inside that movement's ROI
  (vision/line_counter.py). Adds line_count, line_classes and flow_per_min to observation["movements"][m].
  Turns ByteTrack on in the detector (track ids are needed) unless detector_options["track"] is set.
  Use target_fps >= 10: at 5 fps fast motorbikes jump too far between frames for the tracker.
- stabilize: true or "path/to/reference.jpg": compensate camera shake/drift (vision/stabilizer.py).
  Detections are mapped onto the reference frame before ROIs and lines are applied.
- speed_calibration {"image_points": 4 x [x, y] 0..1, "width_m", "length_m"}: a road rectangle of known
  size (e.g. one lane x N lane-marking periods, data/calibration/*.json). Adds avg_speed_kmh (median
  over vehicles) and speed_samples to observation["movements"][m] (vision/speed.py). Turns tracking on.
- With track ids (count_lines or speed_calibration): clearance_time_s, discharge_per_min and clearance_basis
  per movement (vision/clearance.py): time to clear the vehicles now in the ROI across its near edge.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import cv2
import numpy as np
from loguru import logger

from vision.clearance import ClearanceEstimator, exit_edge
from vision.counter import LaneCounter, utc_now
from vision.detector import VehicleDetector, load_detector
from vision.emergency_lights import EmergencyLightDetector
from vision.line_counter import LineCounter
from vision.speed import GroundPlane, SpeedEstimator
from vision.sources import FrameSource, PushFrameSource, open_source
from vision.stabilizer import Stabilizer, load_reference, warp_points
from vision.types import CameraConfig, Detection

REPO_ROOT = Path(__file__).resolve().parents[1]
PIPELINE_OPTIONS = (
    "count_lines",
    "stabilize",
    "speed_calibration",
)  # detector_options keys used by the pipeline, not the detector


def warp_detection(det: Detection, H: np.ndarray) -> Detection:
    """Box mapped through a homography (bounding box of the 4 warped corners)."""
    corners = warp_points([(det.x1, det.y1), (det.x2, det.y1), (det.x2, det.y2), (det.x1, det.y2)], H)
    xs, ys = [p[0] for p in corners], [p[1] for p in corners]
    return replace(det, x1=min(xs), y1=min(ys), x2=max(xs), y2=max(ys))


def annotate(
    frame: np.ndarray,
    counter: LaneCounter,
    detections: list[Detection],
    observation: dict,
    to_frame: np.ndarray | None = None,
    line_counter: LineCounter | None = None,
    in_roi: list[bool] | None = None,
) -> np.ndarray:
    """Draw ROIs (with count / occupancy), counting lines (with their count) and detection boxes.
    to_frame: homography reference -> this frame (stabilised cameras), ROIs and lines are drawn through it.
    in_roi: per detection, whether it is counted in an ROI. Counted boxes are red; the others (parked on the
    pavement, outside every ROI) thin grey, so the picture shows what is actually counted. None: all red."""
    out = frame.copy()
    h, w = out.shape[:2]
    font = cv2.FONT_HERSHEY_SIMPLEX
    k = max(1.0, w / 640)  # sizes below are for a 640 px wide frame; scale up for HD cameras
    line = max(1, round(k))
    for i, det in enumerate(detections):
        counted = in_roi is None or in_roi[i]
        color, thickness = ((0, 0, 255), line) if counted else ((160, 160, 160), max(1, line // 2))
        cv2.rectangle(out, (int(det.x1), int(det.y1)), (int(det.x2), int(det.y2)), color, thickness)
    for movement_id, polygon in counter.polygons(w, h):
        ring = list(polygon.exterior.coords)
        cx, cy = polygon.representative_point().coords[0]
        if to_frame is not None:
            ring = warp_points(ring, to_frame)
            ((cx, cy),) = warp_points([(cx, cy)], to_frame)
        cv2.polylines(out, [np.array(ring, dtype=np.int32)], True, (255, 255, 0), line)
        count = str(observation["movements"].get(movement_id, {}).get("vehicle_count", 0))
        (tw, th), _ = cv2.getTextSize(count, font, 0.4 * k, line)
        x, y = int(cx - tw / 2), int(cy + th / 2)
        pad = round(2 * k)
        cv2.rectangle(out, (x - pad, y - th - pad), (x + tw + pad, y + pad), (0, 0, 0), -1)
        cv2.putText(out, count, (x, y), font, 0.4 * k, (255, 255, 255), line, cv2.LINE_AA)
    if line_counter is not None:
        for movement_id, (a, b) in line_counter.pixel_lines(w, h).items():
            if to_frame is not None:
                a, b = warp_points([a, b], to_frame)
            pa, pb = (int(a[0]), int(a[1])), (int(b[0]), int(b[1]))
            cv2.line(out, pa, pb, (0, 0, 255), 2 * line, cv2.LINE_AA)
            text = f"{movement_id}: {observation['movements'].get(movement_id, {}).get('line_count', 0)}"
            org = (min(pa[0], pb[0]), min(pa[1], pb[1]) - round(4 * k))
            cv2.putText(out, text, org, font, 0.45 * k, (0, 0, 0), line + 2, cv2.LINE_AA)
            cv2.putText(out, text, org, font, 0.45 * k, (0, 0, 255), line, cv2.LINE_AA)
    rows = [
        f"{m}: {v['vehicle_count']} veh {v['occupancy_est']:.0f}%"
        + (f"  passed {v['line_count']} ({v['flow_per_min']:.0f}/min)" if "line_count" in v else "")
        for m, v in sorted(observation["movements"].items())
    ]
    rows.append(f"total {observation['total_detections']}  {observation.get('fps') or 0:.1f} fps")
    scale, step, margin = 0.38 * k, round(14 * k), round(4 * k)
    width = max(cv2.getTextSize(row, font, scale, line)[0][0] for row in rows) + 2 * margin
    cv2.rectangle(out, (margin, margin), (margin + width, 2 * margin + step * len(rows)), (0, 0, 0), -1)
    for i, row in enumerate(rows):
        cv2.putText(out, row, (2 * margin, margin + step * (i + 1)), font, scale, (255, 255, 255), line, cv2.LINE_AA)
    return out


class CameraPipeline:
    def __init__(
        self, config: CameraConfig, detector: VehicleDetector | None = None, source: FrameSource | None = None
    ) -> None:
        self.config = config
        options = dict(config.detector_options or {})
        lines = config.count_lines or options.get("count_lines") or {}
        stabilize = config.stabilize or options.get("stabilize") or False
        detector_options = {k: v for k, v in options.items() if k not in PIPELINE_OPTIONS}
        speed_calibration = options.get("speed_calibration")
        if lines or speed_calibration:
            detector_options.setdefault("track", True)  # crossing a line / measuring speed needs track ids
        self.detector = detector or load_detector(config.detector, config.confidence, detector_options)
        self.source = source or open_source(config)
        self.counter = LaneCounter(config.rois, config.anchor)
        self.line_counter = LineCounter(lines, config.rois, config.anchor) if lines else None
        self.speed = SpeedEstimator(GroundPlane.from_config(speed_calibration)) if speed_calibration else None
        self._clearance: dict[str, ClearanceEstimator] = {}  # per movement, built on the first tracked frame
        self.light_detector = EmergencyLightDetector()
        self.stabilizer: Stabilizer | None = None
        if stabilize:
            reference = load_reference(stabilize, REPO_ROOT) if isinstance(stabilize, str) else None
            self.stabilizer = Stabilizer(reference)
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._observation: dict | None = None
        self._raw_jpeg: bytes | None = None
        self._annotated_jpeg: bytes | None = None
        self._last_frame_at: float | None = None
        self._frame_times: deque[float] = deque(maxlen=20)
        self.last_error: str | None = None

    # ---- lifecycle -----------------------------------------------------------
    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name=f"camera-{self.config.camera_id}", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)
        self.source.close()

    @property
    def running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def push_frame(self, frame: np.ndarray) -> None:
        """Feed a frame from another thread (only for PushFrameSource-based cameras)."""
        if not isinstance(self.source, PushFrameSource):
            raise TypeError("push_frame needs a push-based source (sumo_screenshot)")
        self.source.push(frame)

    def _loop(self) -> None:
        period = 1.0 / self.config.target_fps if self.config.target_fps > 0 else 0.0
        while not self._stop.is_set():
            started = time.monotonic()
            try:
                frame = self.source.read()
                if frame is not None:
                    self.process(frame)
                    self.last_error = None
            except Exception as exc:  # keep the camera thread alive; report offline via staleness
                if self.last_error != str(exc):
                    logger.warning("Camera {} error: {}", self.config.camera_id, exc)
                self.last_error = str(exc)
            self._stop.wait(max(0.0, period - (time.monotonic() - started)) or 0.01)

    # ---- processing ------------------------------------------------------------
    def process(self, frame: np.ndarray) -> dict:
        h, w = frame.shape[:2]
        detections = [d for d in self.detector.detect(frame) if d.confidence >= self.config.confidence]
        now = time.monotonic()
        self._frame_times.append(now)
        fps = None
        if len(self._frame_times) >= 2:
            span = self._frame_times[-1] - self._frame_times[0]
            fps = (len(self._frame_times) - 1) / span if span > 0 else None
        status = "degraded" if fps is not None and fps < 0.5 * self.config.target_fps else "ok"
        to_frame = None
        counted = detections
        if self.stabilizer is not None:
            H = self.stabilizer.update(frame, [(d.x1, d.y1, d.x2, d.y2) for d in detections])
            to_frame = np.linalg.inv(H)
            counted = [warp_detection(d, H) for d in detections]
        observation = self.counter.count(counted, w, h, self.config.camera_id, fps, status)
        if self.line_counter is not None:
            self.line_counter.update(counted, w, h)
            for movement_id, flow in self.line_counter.summary().items():
                entry = observation["movements"].setdefault(
                    movement_id, {"vehicle_count": 0, "occupancy_est": 0.0, "classes": {}}
                )
                entry.update(flow)
        light_statuses = self.light_detector.update(frame, detections)
        flashing_ids = {s.track_id for s in light_statuses if s.is_flashing}
        roi_groups = self.counter.assign(counted, w, h)
        if flashing_ids:
            for (movement_id, _), group in zip(self.counter.polygons(w, h), roi_groups, strict=True):
                hits = sum(1 for d in group if d.track_id in flashing_ids)
                if hits:
                    entry = observation["movements"].setdefault(
                        movement_id, {"vehicle_count": 0, "occupancy_est": 0.0, "classes": {}}
                    )
                    entry["emergency_flashing_count"] = entry.get("emergency_flashing_count", 0) + hits
        if self.speed is not None:
            self._update_speed(observation, roi_groups, now, w, h)
        self._update_clearance(observation, counted, roi_groups, now, w, h)
        assigned = {id(d) for group in roi_groups for d in group}
        in_roi = [id(d) in assigned for d in counted]  # counted[i] is detections[i], warped when stabilised
        annotated = annotate(frame, self.counter, detections, observation, to_frame, self.line_counter, in_roi)
        raw_ok, raw = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        ann_ok, ann = cv2.imencode(".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 80])
        with self._lock:
            self._observation = observation
            self._raw_jpeg = raw.tobytes() if raw_ok else None
            self._annotated_jpeg = ann.tobytes() if ann_ok else None
            self._last_frame_at = now
        return observation

    def _update_clearance(self, observation: dict, counted: list, roi_groups: list, now: float, w: int, h: int) -> None:
        """Queue clearance time per movement (vision/clearance.py). Needs track ids (tracking on)."""
        points = {d.track_id: d.anchor_point(self.config.anchor) for d in counted if d.track_id is not None}
        if not points and not self._clearance:
            return  # no tracker: nothing to measure
        plane = self.speed.ground if self.speed is not None else None
        for (movement_id, polygon), group in zip(self.counter.polygons(w, h), roi_groups, strict=True):
            est = self._clearance.get(movement_id)
            if est is None:
                est = self._clearance[movement_id] = ClearanceEstimator(exit_edge(polygon.exterior.coords[:-1]), plane)
            entry = observation["movements"].setdefault(
                movement_id, {"vehicle_count": 0, "occupancy_est": 0.0, "classes": {}}
            )
            kmh = entry.get("avg_speed_kmh")
            inside = {d.track_id for d in group if d.track_id is not None}
            est.update(points, inside, now, w, h, kmh / 3.6 if kmh is not None else None)
            r = est.estimate()
            entry.update(
                {
                    "clearance_time_s": r["clearance_time_s"],
                    "discharge_per_min": r["discharge_per_min"],
                    "clearance_basis": r["basis"],
                }
            )

    def _update_speed(self, observation: dict, roi_groups: list, now: float, w: int, h: int) -> None:
        items = [
            (d.track_id, movement_id, d.anchor_point(self.config.anchor))
            for (movement_id, _), group in zip(self.counter.polygons(w, h), roi_groups, strict=True)
            for d in group
            if d.track_id is not None
        ]
        self.speed.update(items, now, w, h)
        for movement_id, speed in self.speed.summary().items():
            entry = observation["movements"].setdefault(
                movement_id, {"vehicle_count": 0, "occupancy_est": 0.0, "classes": {}}
            )
            entry.update(speed)

    # ---- outputs -------------------------------------------------------------
    def latest_observation(self) -> dict:
        with self._lock:
            observation = deepcopy(self._observation)
            last = self._last_frame_at
        if observation is None or last is None or time.monotonic() - last > self.config.stale_seconds:
            return {
                "camera_id": self.config.camera_id,
                "captured_at": utc_now(),
                "status": "offline",
                "fps": None,
                "total_detections": 0,
                "movements": {},
                "error": self.last_error,
            }
        return observation

    def latest_jpeg(self, annotated: bool = True) -> bytes | None:
        with self._lock:
            return self._annotated_jpeg if annotated else self._raw_jpeg
