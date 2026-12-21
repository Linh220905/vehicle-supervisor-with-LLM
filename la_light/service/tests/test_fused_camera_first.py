"""Unit tests for Camera-first hybrid fusion (observation_source='fused')."""

from la_light.service.messages import fuse_occupancy


def test_fuse_occupancy_prefers_camera_and_falls_back_to_sumo():
    detector = {"E0--s": 10.0, "-E1--s": 25.0, "E2--s": None}
    camera = {
        "status": "ok",
        "movements": {
            "E0--s": {"vehicle_count": 6, "occupancy_est": 42.5},
            "E2--s": {"vehicle_count": 4, "occupancy_est": 30.0},
        },
    }
    merged, sources = fuse_occupancy(detector, camera)
    assert merged == {"E0--s": 42.5, "-E1--s": 25.0, "E2--s": 30.0}
    assert sources == {"E0--s": "camera", "-E1--s": "sumo", "E2--s": "camera"}


def test_fuse_occupancy_offline_camera_uses_all_sumo():
    detector = {"E0--s": 10.0, "-E1--s": 25.0}
    camera = {"status": "offline", "movements": {"E0--s": {"vehicle_count": 6, "occupancy_est": 42.5}}}
    merged, sources = fuse_occupancy(detector, camera)
    assert merged == detector
    assert sources == {"E0--s": "sumo", "-E1--s": "sumo"}
