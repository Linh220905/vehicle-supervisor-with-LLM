"""Replay of the per-second statistics of a pre-rendered camera video (vision/replay.py)."""

import json

import pytest

from vision.replay import ReplayObservation

SAMPLES = [
    {"t": 0.0, "vehicle_count": 9, "occupancy_est": 9.65, "classes": {"motorcycle": 9}, "avg_speed_kmh": None,
     "clearance_time_s": None, "discharge_per_min": None, "clearance_basis": "unknown", "emergency_in_roi": 0},
    {"t": 1.0, "vehicle_count": 4, "occupancy_est": 16.9, "classes": {"car": 1, "motorcycle": 3},
     "avg_speed_kmh": 30.7, "clearance_time_s": 1.3, "discharge_per_min": 191.9, "clearance_basis": "discharge_rate",
     "emergency_in_roi": 1},
]  # fmt: skip


class FakeClock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


def test_plays_the_sample_of_the_elapsed_second_on_the_camera_movement():
    # Arrange
    clock = FakeClock()
    replay = ReplayObservation("cam_1", SAMPLES, "E0--s", clock=clock)

    # Act
    clock.now += 1.4
    obs = replay.latest_observation()

    # Assert
    assert obs["status"] == "ok" and obs["camera_id"] == "cam_1"
    movement = obs["movements"]["E0--s"]
    assert movement["vehicle_count"] == 4 and movement["occupancy_est"] == 16.9
    assert movement["avg_speed_kmh"] == 30.7 and movement["clearance_time_s"] == 1.3
    assert movement["classes"] == {"car": 1, "motorcycle": 3}
    assert obs["emergency_movements"] == ["E0--s"]


def test_unknown_values_are_left_out_instead_of_reported_as_zero():
    replay = ReplayObservation("cam_1", SAMPLES, "E0--s", clock=FakeClock())

    movement = replay.latest_observation()["movements"]["E0--s"]

    assert movement["vehicle_count"] == 9
    assert "avg_speed_kmh" not in movement and "clearance_time_s" not in movement
    assert replay.latest_observation()["emergency_movements"] == []


def test_loops_like_the_video_player_after_the_last_second():
    clock = FakeClock()
    replay = ReplayObservation("cam_1", SAMPLES, "E0--s", clock=clock)

    clock.now += 2.2  # the 2 s clip has restarted: second 0.2 again

    assert replay.latest_observation()["movements"]["E0--s"]["vehicle_count"] == 9


def test_loads_the_json_written_by_render_demo(tmp_path):
    path = tmp_path / "cam_yolo.json"
    path.write_text(json.dumps({"samples": SAMPLES, "median_speed_kmh": 30.7}), encoding="utf-8")

    replay = ReplayObservation.from_file("cam_1", path, "E0--s", clock=FakeClock())

    assert replay.latest_observation()["movements"]["E0--s"]["vehicle_count"] == 9


@pytest.mark.parametrize("samples", [[], [{"vehicle_count": 1}]])
def test_rejects_a_file_without_usable_samples(samples):
    with pytest.raises(ValueError):
        ReplayObservation("cam_1", samples, "E0--s")


def test_needs_a_movement_to_report_on():
    with pytest.raises(ValueError):
        ReplayObservation("cam_1", SAMPLES, "")
