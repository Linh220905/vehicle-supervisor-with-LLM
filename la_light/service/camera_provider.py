"""Expose camera observations to the LLM agent (observation_source camera / fused)."""

from __future__ import annotations

from copy import deepcopy
from collections.abc import Callable

from la_light.llm.memory import EpisodeMemory
from la_light.llm.protocol import tool
from la_light.llm.tools import TSCToolsAdapter, TrafficStateProvider
from la_light.service.messages import camera_occupancy, fuse_occupancy, max_pressure, mp_phase_movements

CAMERA_PROMPT = {
    "camera": """
Camera mode: snapshot.occupancy comes from the roadside camera (vehicle boxes inside
lane regions, percent), not from loop detectors. snapshot.camera.status 'offline'
or a null reading means unknown demand, never zero demand. expert_advice is
computed from the same camera occupancy. get_camera_observation returns counts per
movement, vehicle classes, and line-crossing flow_per_min when available.
clearance_time_s (when present) is the estimated time in seconds for the vehicles now
queued in that movement's lane to pass the stop line once they can move (measured
discharge rate, or distance / lane speed); discharge_per_min is the measured rate.
Prefer giving green to movements whose queue needs longer to clear.
""",
    "fused": """
Fused mode (Camera-first hybrid): for each movement, snapshot.occupancy uses the
roadside camera reading when available and falls back to the SUMO loop detector
where the camera has no ROI or is offline (see snapshot.occupancy_sources).
expert_advice is computed from this fused occupancy. Null means unknown demand,
never zero demand. Use get_camera_observation for vehicle counts, classes, and
flow_per_min. clearance_time_s (when present) is the estimated time in seconds to clear
the queue of that movement; discharge_per_min is the measured discharge rate.
""",
}


class CameraAwareToolsAdapter(TSCToolsAdapter):
    """TSCToolsAdapter plus a camera snapshot field and a `get_camera_observation` tool."""

    def __init__(
        self,
        env: TrafficStateProvider,
        memory: EpisodeMemory,
        camera_provider: Callable[[], dict | None],
        observation_source: str,
    ):
        super().__init__(env, memory)
        if observation_source not in ("camera", "fused"):
            raise ValueError("CameraAwareToolsAdapter needs observation_source camera or fused")
        self.camera_provider = camera_provider
        self.observation_source = observation_source

    def _camera(self) -> dict | None:
        if "camera" not in self.cache:
            try:
                self.cache["camera"] = deepcopy(self.camera_provider())
            except Exception as exc:  # a broken camera must not break the decision
                self.cache["camera"] = {"status": "offline", "error": str(exc), "movements": {}}
        return self.cache["camera"]

    def get_traffic_snapshot(self) -> dict:
        if self.sim_time is None:
            raise RuntimeError("Call begin_decision before querying traffic tools")
        if "snapshot" in self.cache:
            return deepcopy(self.cache["snapshot"])
        snapshot = super().get_traffic_snapshot()
        camera = self._camera()
        compact = (
            None
            if camera is None
            else {
                "status": camera.get("status", "offline"),
                "captured_at": camera.get("captured_at"),
                "movements": {
                    m: {
                        "vehicle_count": v.get("vehicle_count"),
                        "occupancy_est": v.get("occupancy_est"),
                        **({"line_count": v["line_count"]} if "line_count" in v else {}),
                        **({"flow_per_min": v["flow_per_min"]} if "flow_per_min" in v else {}),
                        **({"avg_speed_px_s": v["avg_speed_px_s"]} if v.get("avg_speed_px_s") is not None else {}),
                        **({"avg_speed_kmh": v["avg_speed_kmh"]} if v.get("avg_speed_kmh") is not None else {}),
                        **(
                            {"clearance_time_s": v["clearance_time_s"]} if v.get("clearance_time_s") is not None else {}
                        ),
                        **(
                            {"discharge_per_min": v["discharge_per_min"]}
                            if v.get("discharge_per_min") is not None
                            else {}
                        ),
                        **(
                            {"emergency_flashing_count": v["emergency_flashing_count"]}
                            if v.get("emergency_flashing_count")
                            else {}
                        ),
                    }
                    for m, v in camera.get("movements", {}).items()
                },
            }
        )
        snapshot["camera"] = compact
        if self.observation_source == "camera":
            occupancy = camera_occupancy(camera)
            snapshot["occupancy"] = {movement: occupancy.get(movement) for movement in snapshot["occupancy"]}
            snapshot["occupancy_source"] = "camera"
            snapshot["expert_advice"] = {"method": "MP", **self._get_phase_recommendation()}
        else:
            fused, sources = fuse_occupancy(snapshot["occupancy"], camera)
            snapshot["occupancy"] = fused
            snapshot["occupancy_sources"] = sources
            snapshot["occupancy_source"] = "fused"
            snapshot["expert_advice"] = {"method": "MP", **self._get_phase_recommendation()}
        self.cache["snapshot"] = snapshot
        return deepcopy(snapshot)

    def _get_phase_recommendation(self) -> dict:
        if "recommendation" not in self.cache:
            phase_movements = mp_phase_movements(self.env)
            camera = self._camera()
            if self.observation_source == "camera":
                occ = camera_occupancy(camera)
                src = "camera"
            else:
                base = super().get_traffic_snapshot()["occupancy"]
                occ, _ = fuse_occupancy(base, camera)
                src = "fused"
            best, scores = max_pressure(phase_movements, occ)
            self.cache["recommendation"] = {
                "phase_scores": {f"Phase-{phase}": score for phase, score in scores.items()},
                "recommended_phase": f"Phase-{best}",
                "recommended_movements": phase_movements.get(str(best), []),
                "occupancy_source": src,
            }
        return self.cache["recommendation"]

    @tool(
        description=(
            "No arguments. Read the latest roadside camera observation: status, vehicle count, "
            "estimated occupancy and vehicle classes per movement. Offline or missing readings "
            "mean unknown demand."
        )
    )
    def get_camera_observation(self) -> dict:
        snapshot = self.get_traffic_snapshot()
        return {"sim_time": snapshot["sim_time"], "camera": deepcopy(self._camera())}
