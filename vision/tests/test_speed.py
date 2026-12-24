"""Unit tests for metric speed estimation from a calibrated ground plane (vision/speed.py)."""

import pytest

from vision.speed import GroundPlane, SpeedEstimator, validate_speed_calibration

# Image 100x100 px. The calibration quad is the whole image: a road 10 m wide (x) and 20 m long (y),
# so 1 px = 0.1 m across and 0.2 m along the road.
CAL = {"image_points": [[0, 0], [1, 0], [1, 1], [0, 1]], "width_m": 10, "length_m": 20}


def test_ground_plane_maps_quad_corners_to_metres():
    ground = GroundPlane.from_config(CAL)

    pts = ground.to_metres([(0, 0), (100, 0), (100, 100), (0, 100), (50, 50)], 100, 100)

    assert pts[0] == pytest.approx((0, 20))  # far-left corner
    assert pts[1] == pytest.approx((10, 20))
    assert pts[2] == pytest.approx((10, 0))  # near-right corner
    assert pts[3] == pytest.approx((0, 0))
    assert pts[4] == pytest.approx((5, 10))


def test_ground_plane_undoes_perspective():
    # Trapezoid: far edge narrow (40..60 px), near edge wide (0..100 px), like a camera looking down a road.
    ground = GroundPlane.from_config(
        {"image_points": [[0.4, 0.0], [0.6, 0.0], [1.0, 1.0], [0.0, 1.0]], "width_m": 4, "length_m": 40}
    )

    far = ground.to_metres([(40, 0), (60, 0)], 100, 100)
    near = ground.to_metres([(0, 100), (100, 100)], 100, 100)

    # 20 px far away and 100 px close by are both the same 4 m lane width.
    assert far[1][0] - far[0][0] == pytest.approx(4)
    assert near[1][0] - near[0][0] == pytest.approx(4)


@pytest.mark.parametrize(
    "bad",
    [
        {"image_points": [[0, 0], [1, 0], [1, 1]], "width_m": 3, "length_m": 10},  # 3 points
        {"image_points": [[0, 0], [1, 0], [1, 1], [0, 1]], "width_m": 0, "length_m": 10},
        {"image_points": [[0, 0], [1, 0], [1, 1], [0, 1]], "width_m": 3, "length_m": -1},
        {"image_points": [[0, 0], [1.5, 0], [1, 1], [0, 1]], "width_m": 3, "length_m": 10},  # not 0..1
        {"image_points": [[0, 0], [0, 0], [0, 0], [0, 0]], "width_m": 3, "length_m": 10},  # degenerate
    ],
)
def test_invalid_calibration_is_rejected(bad):
    with pytest.raises(ValueError):
        validate_speed_calibration(bad)


def _feed(est, track_id, movement, ys, dt=0.1, x=50.0, t0=0.0):
    for i, y in enumerate(ys):
        est.update([(track_id, movement, (x, y))], t0 + i * dt, 100, 100)
    return t0 + (len(ys) - 1) * dt


def test_constant_speed_vehicle_is_measured_in_kmh():
    # Arrange: 5 px per 0.1 s along y = 1 m per 0.1 s = 10 m/s = 36 km/h
    est = SpeedEstimator(GroundPlane.from_config(CAL))

    # Act
    _feed(est, 1, "E0--s", [90 - 5 * i for i in range(20)])
    summary = est.summary()

    # Assert
    assert summary["E0--s"]["avg_speed_kmh"] == pytest.approx(36.0, abs=0.1)
    assert summary["E0--s"]["speed_samples"] == 1
    assert est.track_speeds()[1] == pytest.approx(36.0, abs=0.1)


def test_stopped_vehicle_is_not_counted_and_does_not_lower_the_average():
    est = SpeedEstimator(GroundPlane.from_config(CAL))

    _feed(est, 1, "E0--s", [90 - 5 * i for i in range(20)])  # 36 km/h
    _feed(est, 2, "E0--s", [60.0] * 30)  # waiting at the red light
    summary = est.summary()

    assert summary["E0--s"]["avg_speed_kmh"] == pytest.approx(36.0, abs=0.1)
    assert summary["E0--s"]["speed_samples"] == 1
    assert 2 not in est.track_speeds()


def test_box_jitter_does_not_inflate_speed():
    # A vehicle moving 1 m per 0.1 s whose box bottom jitters +-1 px (0.2 m) every frame.
    est = SpeedEstimator(GroundPlane.from_config(CAL))
    ys = [90 - 5 * i + (1 if i % 2 else -1) for i in range(20)]

    _feed(est, 1, "E0--s", ys)

    assert est.track_speeds()[1] == pytest.approx(36.0, rel=0.05)


def test_short_track_gives_no_speed():
    est = SpeedEstimator(GroundPlane.from_config(CAL), min_track_s=1.0)

    _feed(est, 1, "E0--s", [90, 85, 80])  # 0.2 s only

    assert est.summary() == {}


def test_median_over_vehicles_and_old_tracks_expire():
    est = SpeedEstimator(GroundPlane.from_config(CAL), window_s=5.0)

    _feed(est, 1, "E0--s", [90 - 5 * i for i in range(15)])  # 36 km/h
    _feed(est, 2, "E0--s", [90 - 2.5 * i for i in range(15)], t0=0.0)  # 18 km/h
    _feed(est, 3, "E0--s", [90 - 7.5 * i for i in range(12)], t0=0.0)  # 54 km/h
    assert est.summary()["E0--s"]["avg_speed_kmh"] == pytest.approx(36.0, abs=0.1)

    _feed(est, 4, "E0--s", [90 - 5 * i for i in range(15)], t0=20.0)  # tracks 1-3 now 18 s old
    summary = est.summary()["E0--s"]
    assert summary["speed_samples"] == 1
    assert summary["avg_speed_kmh"] == pytest.approx(36.0, abs=0.1)


def test_impossible_speed_from_id_switch_is_dropped():
    est = SpeedEstimator(GroundPlane.from_config(CAL))

    _feed(est, 1, "E0--s", [90, 90, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5])  # jumps 17 m in 0.1 s = 612 km/h

    assert 1 not in est.track_speeds()


# ---- CameraPipeline ---------------------------------------------------------------------------
def test_pipeline_adds_speed_to_the_observation(monkeypatch):
    import json
    from pathlib import Path

    import jsonschema
    import numpy as np

    from vision.pipeline import CameraPipeline
    from vision.types import CameraConfig, Detection, RoiConfig

    schema = json.loads((Path(__file__).resolve().parents[2] / "contracts" / "ws_messages.schema.json").read_text())
    obs_schema = {**schema["$defs"]["CameraObservation"], "$defs": schema["$defs"]}
    clock = {"t": 0.0}
    monkeypatch.setattr("vision.pipeline.time.monotonic", lambda: clock["t"])
    # 5 px per 0.1 s along y = 1 m per 0.1 s = 36 km/h (CAL: 0.2 m per px along the road)
    frames = [[Detection(45, 80 - 5 * i, 55, 90 - 5 * i, "motorcycle", 0.9, 7)] for i in range(15)]

    class Scripted:
        def detect(self, frame):
            return frames.pop(0) if frames else []

    lane = RoiConfig("E0--s", [(0, 0), (1, 0), (1, 1), (0, 1)])
    config = CameraConfig(
        "cam_s", "mock", "4way", rois=[lane], detector="mock", detector_options={"speed_calibration": CAL}
    )
    pipe = CameraPipeline(config, detector=Scripted(), source=object())
    for _ in range(15):
        observation = pipe.process(np.zeros((100, 100, 3), np.uint8))
        clock["t"] += 0.1

    movement = observation["movements"]["E0--s"]
    assert movement["avg_speed_kmh"] == pytest.approx(36.0, abs=0.1)
    assert movement["speed_samples"] == 1
    jsonschema.validate(observation, obs_schema)


def test_pipeline_turns_tracking_on_for_speed(monkeypatch):
    from vision.pipeline import CameraPipeline
    from vision.types import CameraConfig

    seen = {}

    class Dummy:
        def detect(self, frame):
            return []

    def fake_load(kind, confidence, options):
        seen.update(options)
        return Dummy()

    monkeypatch.setattr("vision.pipeline.load_detector", fake_load)
    config = CameraConfig(
        "cam_s", "mock", "4way", detector="custom", detector_options={"imgsz": 960, "speed_calibration": CAL}
    )
    pipe = CameraPipeline(config, source=object())
    assert seen == {"imgsz": 960, "track": True}  # the calibration is not passed to the detector
    assert pipe.speed is not None
