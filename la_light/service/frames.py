"""Per-second SUMO frames for the web view (a lightweight stand-in for SUMO-GUI).

`net_geometry` reads the road network once (lanes, junction shapes, signal links) and is sent with
`run.static`. During a run `FrameRecorder` reads the signal state and every vehicle at each SUMO
second and the session sends it as `step.frame`. `mock_frames` builds the same frames for mock mode.
"""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from functools import lru_cache
from typing import Any

from la_light.runtime import PROJECT_ROOT

DEFAULT_LANE_WIDTH = 3.2
MAX_VEHICLES = 400  # bounds a frame's size on a jammed network
EMERGENCY_TOKENS = ("ambulance", "rescue", "police", "fire", "emergency")
OBSTACLE_TOKENS = ("parked_car", "barrier", "accident")
CLASS_KINDS = {"motorcycle": "motorcycle", "moped": "motorcycle", "bus": "bus", "coach": "bus", "truck": "truck",
               "trailer": "truck", "delivery": "truck", "emergency": "emergency"}  # fmt: skip


def _shape(text: str | None) -> list[list[float]]:
    points = []
    for pair in (text or "").split():
        x, y = pair.split(",")[:2]
        points.append([round(float(x), 2), round(float(y), 2)])
    return points


def _movement(connection: ET.Element) -> str | None:
    edge, turn = connection.get("from") or "", (connection.get("dir") or "").lower()
    if edge.startswith(":") or turn not in ("l", "s", "r"):  # pedestrian crossings start inside the junction
        return None
    return f"{edge}--{turn}"


@lru_cache(maxsize=8)
def net_geometry(scenario: str, tls_id: str) -> dict:
    """Lanes, junction outlines and the signal links of `tls_id` from scenarios/<scenario>/env/<scenario>.net.xml."""
    root = ET.parse(PROJECT_ROOT / "scenarios" / scenario / "env" / f"{scenario}.net.xml").getroot()
    lanes = [
        {
            "id": lane.get("id"),
            "shape": _shape(lane.get("shape")),
            "width": float(lane.get("width") or DEFAULT_LANE_WIDTH),
            "sidewalk": lane.get("allow") == "pedestrian",
        }
        for edge in root.iter("edge")
        if not edge.get("function")  # internal lanes, crossings and walking areas lie inside the junction shape
        for lane in edge.iter("lane")
    ]
    junctions = [
        {"id": node.get("id"), "shape": _shape(node.get("shape"))}
        for node in root.iter("junction")
        if node.get("type") != "internal" and node.get("shape")
    ]
    links = sorted(
        (
            {"index": int(c.get("linkIndex")), "lane": f"{c.get('from')}_{c.get('fromLane')}", "movement": _movement(c)}
            for c in root.iter("connection")
            if c.get("tl") == tls_id and c.get("linkIndex") is not None
        ),
        key=lambda link: link["index"],
    )
    points = [p for item in lanes + junctions for p in item["shape"]]
    if not points:
        raise ValueError(f"no geometry in the {scenario} network")
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return {
        "tls_id": tls_id,
        "bounds": [min(xs), min(ys), max(xs), max(ys)],
        "lanes": lanes,
        "junctions": junctions,
        "links": links,
    }


def vehicle_kind(type_id: str, vehicle_class: str) -> str:
    type_id = type_id.lower()
    if any(token in type_id for token in OBSTACLE_TOKENS):
        return "obstacle"
    if any(token in type_id for token in EMERGENCY_TOKENS):
        return "emergency"
    return CLASS_KINDS.get(vehicle_class, "car")


class FrameRecorder:
    """Reads one frame per SUMO second. Call `capture` from the simulation thread only."""

    def __init__(self, conn: Any, tls_id: str) -> None:
        self.conn = conn
        self.tls_id = tls_id
        self._last_time: float | None = None
        self._described: dict[str, tuple[str, float]] = {}

    def _describe(self, vehicle_id: str) -> tuple[str, float]:
        vehicle = self.conn.vehicle
        kind = vehicle_kind(vehicle.getTypeID(vehicle_id), vehicle.getVehicleClass(vehicle_id))
        return kind, round(float(vehicle.getLength(vehicle_id)), 1)

    def capture(self) -> dict | None:
        """The frame of the current SUMO second, or None if that second was already captured."""
        sim_time = float(self.conn.simulation.getTime())
        if sim_time == self._last_time:
            return None
        self._last_time = sim_time
        vehicle = self.conn.vehicle
        ids = list(vehicle.getIDList())[:MAX_VEHICLES]
        # rebuilt each frame so vehicles that left the network are forgotten
        self._described = {vid: self._described.get(vid) or self._describe(vid) for vid in ids}
        vehicles = []
        for vid in ids:
            x, y = vehicle.getPosition(vid)
            kind, length = self._described[vid]
            vehicles.append([vid, round(float(x), 2), round(float(y), 2), round(float(vehicle.getAngle(vid)), 1),
                             kind, length])  # fmt: skip
        return {
            "sim_time": sim_time,
            "tls_state": self.conn.trafficlight.getRedYellowGreenState(self.tls_id),
            "vehicles": vehicles,
        }


def signal_state(
    links: list[dict], green: set[str], permissive: set[str] = frozenset(), yellow: set[str] = frozenset()
) -> str:
    """SUMO-style state string (one char per link index) for the movements that are green or yellow."""
    size = max((link["index"] for link in links), default=-1) + 1
    state = ["r"] * size
    for link in links:
        movement = link["movement"]
        if movement in yellow:
            state[link["index"]] = "y"
        elif movement in green:
            state[link["index"]] = "g" if movement in permissive else "G"
    return "".join(state)


def _queue_positions(lane: dict, count: int, length: float = 4.5, gap: float = 2.0) -> list[tuple[float, float, float]]:
    """(x, y, angle) of `count` vehicles queued back from the stop line of a straight lane."""
    (x0, y0), (x1, y1) = lane["shape"][-2], lane["shape"][-1]
    span = math.hypot(x1 - x0, y1 - y0) or 1.0
    ux, uy = (x1 - x0) / span, (y1 - y0) / span
    angle = round(math.degrees(math.atan2(ux, uy)) % 360, 1)  # SUMO: clockwise from north
    spots = []
    for i in range(count):
        back = 1.0 + i * (length + gap)
        if back > span:
            break
        spots.append((round(x1 - ux * back, 2), round(y1 - uy * back, 2), angle))
    return spots


def mock_frames(
    geometry: dict,
    start_time: float,
    seconds: int,
    phase_movements: dict[str, list[str]],
    previous_phase: int,
    phase: int,
    occupancy: dict[str, float | None],
    emergency_movement: str | None = None,
    yellow_seconds: int = 3,
) -> list[dict]:
    """Synthetic frames for one mock step: queues sized by occupancy, yellow after a phase change."""
    lanes = {lane["id"]: lane for lane in geometry["lanes"]}
    lane_of: dict[str, dict] = {}
    for link in geometry["links"]:
        lane = lanes.get(link["lane"])
        if link["movement"] and lane is not None and len(lane["shape"]) >= 2:
            lane_of.setdefault(link["movement"], lane)
    green = set(phase_movements.get(str(phase), []))
    was_green = set(phase_movements.get(str(previous_phase), []))
    frames = []
    for second in range(seconds):
        in_yellow = phase != previous_phase and second < yellow_seconds
        yellow = was_green - green if in_yellow else set()
        state = signal_state(geometry["links"], set() if in_yellow else green, yellow=yellow)
        vehicles = []
        for movement, lane in sorted(lane_of.items()):
            served = movement in green and not in_yellow
            count = max(0, round((occupancy.get(movement) or 0.0) / 10) - (second if served else 0))
            for i, (x, y, angle) in enumerate(_queue_positions(lane, count)):
                vehicles.append([f"{movement}.{i}", x, y, angle, "car", 4.5])
        if emergency_movement in lane_of:
            x, y, angle = _queue_positions(lane_of[emergency_movement], 1)[0]
            vehicles.append(["ambulance_00", x, y, angle, "emergency", 6.5])
        frames.append({"sim_time": float(start_time + second), "tls_state": state, "vehicles": vehicles})
    return frames
