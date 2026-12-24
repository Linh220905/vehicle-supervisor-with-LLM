"""The LLM snapshot carries the camera's queue clearance time (vision/clearance.py)."""

from unittest.mock import MagicMock

from la_light.llm.memory import EpisodeMemory
from la_light.service.camera_provider import CameraAwareToolsAdapter


def _env():
    env = MagicMock()
    env.get_junction_situation.return_value = {"emergency_vehicles": []}
    env.get_current_phase.return_value = "Phase-0"
    env.get_current_occupancy.return_value = {"E0--s": 20.0}
    env.get_previous_occupancy.return_value = {"E0--s": 10.0}
    env.get_available_actions.return_value = ["Phase-0", "Phase-1"]
    env.get_signal_phase_structure.return_value = {
        "Phase 0": {"phase_id": 0, "movements": ["E0--s"]},
        "Phase 1": {"phase_id": 1, "movements": ["-E1--s"]},
    }
    env.phase2movements = {0: ["E0--s"], 1: ["-E1--s"]}
    env.get_control_constraints.return_value = {}
    env.get_intersection_layout.return_value = {}
    env.get_emergency_vehicles.return_value = []
    env.get_traditional_decision.return_value = {}
    return env


def test_snapshot_includes_clearance_time_and_discharge_rate():
    camera = {
        "status": "ok",
        "captured_at": "t",
        "movements": {
            "E0--s": {
                "vehicle_count": 6,
                "occupancy_est": 35.0,
                "clearance_time_s": 7.5,
                "discharge_per_min": 48.0,
                "clearance_basis": "discharge_rate",
            },
            "-E1--s": {"vehicle_count": 0, "occupancy_est": 0.0, "clearance_time_s": None},
        },
    }
    adapter = CameraAwareToolsAdapter(_env(), EpisodeMemory(), lambda: camera, "fused")

    snapshot = adapter.begin_decision(10.0)

    lane = snapshot["camera"]["movements"]["E0--s"]
    assert lane["clearance_time_s"] == 7.5 and lane["discharge_per_min"] == 48.0
    assert "clearance_time_s" not in snapshot["camera"]["movements"]["-E1--s"]  # unknown is left out, not 0
