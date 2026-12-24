"""Queue clearance time of a lane ROI (vision/clearance.py)."""

import pytest

from vision.clearance import ClearanceEstimator, exit_edge
from vision.speed import GroundPlane

# 100 x 100 px image = road 10 m wide (x) and 20 m long (y); y = 100 px is the stop line (near edge).
CAL = {"image_points": [[0, 0], [1, 0], [1, 1], [0, 1]], "width_m": 10, "length_m": 20}
EXIT = ((0.0, 100.0), (100.0, 100.0))
W = H = 100


def test_exit_edge_is_the_lowest_edge_of_the_roi():
    roi = [(10, 20), (90, 20), (95, 98), (5, 96)]
    assert exit_edge(roi) == ((95, 98), (5, 96))


def test_clearance_from_measured_discharge_rate():
    # Arrange: one vehicle crosses the stop line every second; 5 vehicles are queued in the ROI
    est = ClearanceEstimator(EXIT, GroundPlane.from_config(CAL), window_s=30)
    queued = {100 + k: (50.0, 40.0 + 5 * k) for k in range(5)}
    for s in range(10):
        est.update({s: (50.0, 95.0), **queued}, inside={s, *queued}, now=s + 0.0, width=W, height=H)
        est.update({s: (50.0, 105.0), **queued}, inside=set(queued), now=s + 0.5, width=W, height=H)

    # Act
    r = est.estimate()

    # Assert: 10 exits in 9.5 s ~ 1.05 veh/s -> 5 vehicles take ~4.75 s
    assert r["basis"] == "discharge_rate"
    assert r["discharge_per_min"] == pytest.approx(63.2, abs=0.5)
    assert r["clearance_time_s"] == pytest.approx(4.75, abs=0.1)


def test_clearance_from_distance_and_lane_speed_when_nobody_has_exited_yet():
    est = ClearanceEstimator(EXIT, GroundPlane.from_config(CAL))
    # farthest vehicle at y = 0 px = 20 m before the stop line; lane moves at 10 m/s
    est.update({1: (50.0, 0.0), 2: (50.0, 60.0)}, inside={1, 2}, now=0.0, width=W, height=H, lane_speed_mps=10.0)

    r = est.estimate()

    assert r["basis"] == "distance_speed"
    assert r["clearance_time_s"] == pytest.approx(2.0, abs=0.01)
    assert r["discharge_per_min"] is None


def test_stopped_lane_gives_no_number():
    est = ClearanceEstimator(EXIT, GroundPlane.from_config(CAL))
    est.update({1: (50.0, 60.0)}, inside={1}, now=0.0, width=W, height=H, lane_speed_mps=0.2)

    r = est.estimate()

    assert r["basis"] == "stopped" and r["clearance_time_s"] is None


def test_empty_lane_clears_immediately():
    est = ClearanceEstimator(EXIT, None)
    est.update({}, inside=set(), now=0.0, width=W, height=H)

    r = est.estimate()

    assert r == {"vehicles": 0, "discharge_per_min": None, "clearance_time_s": 0.0, "basis": "empty"}


def test_vehicles_entering_across_the_line_are_not_exits():
    est = ClearanceEstimator(EXIT, None, min_window_s=0.0)
    for s in range(5):  # come from below the stop line into the ROI (wrong way / turning in)
        est.update({s: (50.0, 105.0)}, inside=set(), now=s + 0.0, width=W, height=H)
        est.update({s: (50.0, 95.0)}, inside={s}, now=s + 0.5, width=W, height=H)

    assert est.estimate()["discharge_per_min"] is None


def test_pipeline_reports_clearance_per_movement(monkeypatch):
    import numpy as np

    from vision.pipeline import CameraPipeline
    from vision.types import CameraConfig, Detection, RoiConfig

    clock = {"t": 0.0}
    monkeypatch.setattr("vision.pipeline.time.monotonic", lambda: clock["t"])
    # vehicle k drives down 10 px per 0.1 s and leaves the ROI (y > 100 px) after ~1 s; a new one every 0.5 s
    frames = []
    for i in range(80):
        frames.append(
            [
                Detection(45, y - 10, 55, y, "motorcycle", 0.9, k)
                for k in range(i // 5 + 1)
                if 0 < (y := 10 * (i - 5 * k)) < 130
            ]
        )

    class Scripted:
        def detect(self, frame):
            return frames.pop(0) if frames else []

    lane = RoiConfig("E0--s", [(0, 0), (1, 0), (1, 0.99), (0, 0.99)])
    config = CameraConfig(
        "cam_c", "mock", "4way", rois=[lane], detector="mock", detector_options={"speed_calibration": CAL}
    )
    pipe = CameraPipeline(config, detector=Scripted(), source=object())
    for _ in range(80):
        observation = pipe.process(np.zeros((100, 100, 3), np.uint8))
        clock["t"] += 0.1

    m = observation["movements"]["E0--s"]
    assert m["clearance_basis"] == "discharge_rate"
    assert m["discharge_per_min"] == pytest.approx(120, rel=0.15)  # one vehicle every 0.5 s
    assert m["clearance_time_s"] == pytest.approx(m["vehicle_count"] / 2.0, abs=0.6)


def test_unknown_speed_is_not_reported_as_stopped():
    est = ClearanceEstimator(EXIT, GroundPlane.from_config(CAL))
    est.update({1: (50.0, 60.0)}, inside={1}, now=0.0, width=W, height=H, lane_speed_mps=None)

    r = est.estimate()

    assert r["basis"] == "unknown" and r["clearance_time_s"] is None
