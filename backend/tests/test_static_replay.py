"""CAMERA_STREAM_MODE=static: a run with a camera replays the pre-rendered statistics, it never loads YOLO."""

import json

from backend.tests.conftest import wait_for_status

RUN = {"scenario": "4way", "event_config": "special_vehicles", "controller": "maxpressure", "num_seconds": 60}
SAMPLE = {"t": 0.0, "vehicle_count": 7, "occupancy_est": 42.0, "classes": {"motorcycle": 7}, "avg_speed_kmh": 28.5,
          "clearance_time_s": 3.1, "discharge_per_min": 120.0, "clearance_basis": "discharge_rate",
          "emergency_in_roi": 0}  # fmt: skip
ROI = [{"movement_id": "E0--s", "polygon": [[0.1, 0.1], [0.9, 0.1], [0.9, 0.9], [0.1, 0.9]]}]


def _camera(client, admin, static_video: str) -> dict:
    # detector "custom" with weights that do not exist: starting the live pipeline would fail
    response = client.post(
        "/api/cameras",
        json={
            "name": "replayed", "source_type": "video_file", "uri": "data/videos/raw/junction.MOV",
            "scenario": "4way", "detector": "custom",
            "detector_options": {"static_video": static_video, "model_path": "models/missing.pt"}, "rois": ROI,
        },
        headers=admin,
    )  # fmt: skip
    assert response.status_code == 201, response.text
    return response.json()


def test_static_mode_run_uses_the_prerendered_statistics(client, admin, settings, tmp_path):
    # Arrange
    settings.camera_stream_mode = "static"
    precomputed = tmp_path / "videos" / "precomputed"
    precomputed.mkdir(parents=True)
    (precomputed / "junction_yolo.mp4").write_bytes(b"\x00")
    (precomputed / "junction_yolo.json").write_text(json.dumps({"samples": [SAMPLE]}), encoding="utf-8")
    camera = _camera(client, admin, "junction_yolo.mp4")

    # Act
    response = client.post(
        "/api/runs", json={**RUN, "observation_source": "camera", "camera_id": camera["id"]}, headers=admin
    )

    # Assert
    assert response.status_code == 201, response.text
    run_id = response.json()["id"]
    assert wait_for_status(client, admin, run_id)["status"] == "finished"
    steps = client.get(f"/api/runs/{run_id}/steps", headers=admin).json()["items"]
    movement = steps[0]["state"]["camera"]["movements"]["E0--s"]
    assert movement["vehicle_count"] == 7 and movement["avg_speed_kmh"] == 28.5
    assert steps[0]["state"]["camera"]["status"] == "ok"


def test_static_mode_without_statistics_still_reports_the_missing_detector(client, admin, settings, tmp_path):
    settings.camera_stream_mode = "static"
    precomputed = tmp_path / "videos" / "precomputed"
    precomputed.mkdir(parents=True)
    (precomputed / "junction_yolo.mp4").write_bytes(b"\x00")  # video but no .json next to it
    camera = _camera(client, admin, "junction_yolo.mp4")

    response = client.post(
        "/api/runs", json={**RUN, "observation_source": "camera", "camera_id": camera["id"]}, headers=admin
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "CAMERA_START_FAILED"
