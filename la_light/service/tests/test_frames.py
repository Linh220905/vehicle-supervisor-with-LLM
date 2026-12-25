"""Per-second SUMO frames for the web SUMO view (la_light/service/frames.py)."""

from types import SimpleNamespace

from la_light.service.config import RunConfig
from la_light.service.frames import FrameRecorder, mock_frames, net_geometry, signal_state, vehicle_kind
from la_light.service.mock_session import MockSession
from la_light.service.session import SimulationSession
from la_light.service.tests.conftest import FakeEnv


class FakeConn:
    """The few TraCI calls FrameRecorder makes."""

    def __init__(self) -> None:
        self.time = 0.0
        self.described: list[str] = []
        self.simulation = SimpleNamespace(getTime=lambda: self.time)
        self.trafficlight = SimpleNamespace(getRedYellowGreenState=lambda tls: "GGry")
        types = {"veh_1": ("background", "passenger"), "amb": ("ambulance", "emergency"), "moto": ("m", "motorcycle")}
        self.vehicle = SimpleNamespace(
            getIDList=lambda: list(types),
            getPosition=lambda vid: (10.0 + self.time, 5.0),
            getAngle=lambda vid: 90.0,
            getTypeID=lambda vid: self._describe(vid, types[vid][0]),
            getVehicleClass=lambda vid: types[vid][1],
            getLength=lambda vid: 4.5,
        )

    def _describe(self, vid: str, type_id: str) -> str:
        self.described.append(vid)
        return type_id


def test_geometry_of_the_4way_network_has_its_lanes_and_signal_links():
    geometry = net_geometry("4way", "J1")

    lane_ids = {lane["id"] for lane in geometry["lanes"]}
    assert {"E0_1", "-E1_2", "E2_3"} <= lane_ids
    assert not any(lane_id.startswith(":") for lane_id in lane_ids)  # internal lanes are inside the junction shape
    movements = [link["movement"] for link in geometry["links"]]
    assert len(geometry["links"]) == 16 and [link["index"] for link in geometry["links"]] == list(range(16))
    assert {"E0--l", "E0--s", "E0--r", "-E3--l"} <= set(movements)
    assert movements[12:] == [None] * 4  # pedestrian crossings
    xmin, ymin, xmax, ymax = geometry["bounds"]
    assert xmin < 101.25 < xmax and ymin < 62.43 < ymax  # junction J1


def test_vehicle_kind_from_type_and_class():
    assert vehicle_kind("ambulance", "emergency") == "emergency"
    assert vehicle_kind("rescue_fire", "passenger") == "emergency"
    assert vehicle_kind("parked_car", "passenger") == "obstacle"
    assert vehicle_kind("background", "motorcycle") == "motorcycle"
    assert vehicle_kind("background", "passenger") == "car"


def test_recorder_captures_each_sumo_second_once():
    # Arrange
    conn = FakeConn()
    recorder = FrameRecorder(conn, "J1")

    # Act
    first = recorder.capture()
    repeat = recorder.capture()  # the step callback runs before and after each SUMO step
    conn.time = 1.0
    second = recorder.capture()

    # Assert
    assert repeat is None
    assert first["tls_state"] == "GGry" and second["sim_time"] == 1.0
    assert second["vehicles"][0] == ["veh_1", 11.0, 5.0, 90.0, "car", 4.5]
    assert {v[0]: v[4] for v in second["vehicles"]} == {"veh_1": "car", "amb": "emergency", "moto": "motorcycle"}
    assert conn.described == ["veh_1", "amb", "moto"]  # type looked up once per vehicle


def test_signal_state_marks_green_permissive_and_yellow_links():
    movements = ["a--s", "a--l", "b--s", None]
    links = [{"index": i, "lane": f"lane_{i}", "movement": m} for i, m in enumerate(movements)]

    assert signal_state(links, green={"a--s", "a--l"}, permissive={"a--l"}) == "Ggrr"
    assert signal_state(links, green=set(), yellow={"b--s"}) == "rryr"


def test_mock_frames_show_yellow_after_a_phase_change_then_green():
    geometry = net_geometry("4way", "J1")
    phases = {"0": ["E0--s", "-E1--s"], "1": ["E2--s"]}

    frames = mock_frames(geometry, 10.0, 5, phases, previous_phase=0, phase=1, occupancy={"E2--s": 40.0})

    index = {link["movement"]: link["index"] for link in geometry["links"] if link["movement"]}
    assert [f["sim_time"] for f in frames] == [10.0, 11.0, 12.0, 13.0, 14.0]
    assert frames[0]["tls_state"][index["E0--s"]] == "y" and frames[0]["tls_state"][index["E2--s"]] == "r"
    assert frames[3]["tls_state"][index["E2--s"]] == "G" and frames[3]["tls_state"][index["E0--s"]] == "r"
    assert len(frames[0]["vehicles"]) == 4  # 40 % occupancy -> a queue of 4


class SteppingEnv(FakeEnv):
    """FakeEnv with a per-SUMO-step callback (like BaseTSCEnvWrapper) and a TraCI connection."""

    def __init__(self) -> None:
        super().__init__(steps=2)
        self.simulation_step_callback = None
        self.conn = FakeConn()
        self.unwrapped = SimpleNamespace(trip_info=None, tsc_env=SimpleNamespace(sumo=self.conn))

    def set_simulation_step_callback(self, callback):
        self.simulation_step_callback = callback

    def step(self, action: int):
        for _ in range(5):  # five SUMO seconds per decision
            self.simulation_step_callback()
            self.conn.time += 1
        return super().step(action)


def _config(**extra) -> RunConfig:
    return RunConfig(
        run_id="run_frames", scenario="4way", event_config_path="x.yaml", controller="maxpressure", **extra
    )


def test_session_sends_a_frame_every_sumo_second_and_the_road_geometry(ws_validator):
    events: list[dict] = []
    env = SteppingEnv()

    SimulationSession(_config(), events.append, env_factory=lambda cfg, dt: env).run()

    for event in events:
        ws_validator.validate(event)
    static = next(e["data"] for e in events if e["type"] == "run.static")
    assert static["geometry"]["tls_id"] == "J1"
    frames = [e["data"] for e in events if e["type"] == "step.frame"]
    assert [f["sim_time"] for f in frames] == [float(t) for t in range(10)]


def test_session_without_a_sumo_connection_sends_no_frames(fake_env, ws_validator):
    events: list[dict] = []

    SimulationSession(_config(), events.append, env_factory=lambda cfg, dt: fake_env).run()

    assert not [e for e in events if e["type"] == "step.frame"]
    assert next(e["data"] for e in events if e["type"] == "run.static")["geometry"] is not None


def test_a_failing_frame_capture_does_not_break_the_run():
    events: list[dict] = []
    env = SteppingEnv()
    env.conn.vehicle.getIDList = lambda: (_ for _ in ()).throw(RuntimeError("traci gone"))

    summary = SimulationSession(_config(), events.append, env_factory=lambda cfg, dt: env).run()

    assert summary.status == "finished"
    assert not [e for e in events if e["type"] == "step.frame"]


def test_mock_session_sends_frames_too(ws_validator):
    events: list[dict] = []

    MockSession(_config(num_seconds=30), events.append, step_seconds=0).run()

    frames = [e for e in events if e["type"] == "step.frame"]
    assert len(frames) >= 30
    for event in events:
        ws_validator.validate(event)
