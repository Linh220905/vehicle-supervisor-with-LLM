import threading

import pytest

from la_light.service.config import LLMSettings, RunConfig
from la_light.service.controllers import LLMController
from la_light.service.mock_session import MockSession
from la_light.service.session import SimulationSession

from .conftest import FakeEnv


def make_config(**overrides) -> RunConfig:
    values = dict(
        run_id="run_test",
        scenario="4way",
        event_config_path="scenarios/4way/events/special_vehicles.yaml",
        controller="maxpressure",
    )
    values.update(overrides)
    return RunConfig(**values)


def run_with_fake_env(config, env, controller=None):
    events = []
    session = SimulationSession(config, events.append, env_factory=lambda cfg, dt: env, controller=controller)
    summary = session.run()
    return session, summary, events


def types(events):
    return [e["type"] for e in events]


def test_maxpressure_session_emits_valid_messages(fake_env, ws_validator):
    _, summary, events = run_with_fake_env(make_config(), fake_env)
    for event in events:
        ws_validator.validate(event)
    assert types(events)[:2] == ["run.status", "run.static"]
    assert types(events)[-2:] == ["run.status", "run.summary"]
    assert summary.status == "finished" and summary.steps == 6
    assert fake_env.actions == [3] * 6  # MP recommends Phase-3
    assert fake_env.closed


def test_alerts_fire_once_per_transition(ws_validator):
    env = FakeEnv(steps=6, emergency_at=2, failure_at=3)
    _, _, events = run_with_fake_env(make_config(), env)
    codes = [e["data"]["code"] for e in events if e["type"] == "event.alert"]
    assert codes.count("EMERGENCY_APPROACHING") == 1
    assert codes.count("SENSOR_FAILURE") == 1
    states = [e["data"] for e in events if e["type"] == "step.state"]
    assert states[-1]["occupancy"]["E2--s"] is None  # missing reading stays null


def test_fixtime_cycles_phases(fake_env):
    _, _, _ = run_with_fake_env(make_config(controller="fixtime"), fake_env)
    assert fake_env.actions == [0, 1, 2, 3, 0, 1]


def test_override_and_stop_from_other_thread(ws_validator):
    env = FakeEnv(steps=1000)
    events = []
    gate = threading.Event()

    def on_event(event):
        events.append(event)
        if event["type"] == "step.decision" and event["data"]["step"] == 1:
            session.override_phase(2, hold_steps=2, user_id="usr_1")
        if event["type"] == "step.decision" and event["data"]["step"] == 5:
            gate.set()
            session.stop()

    session = SimulationSession(make_config(controller="manual"), on_event, env_factory=lambda c, d: env)
    summary = session.run()
    assert gate.is_set()
    assert summary.status == "stopped" and summary.overrides == 2
    decisions = [e["data"] for e in events if e["type"] == "step.decision"]
    assert [d["source"] for d in decisions[:5]] == ["manual", "manual", "manual_override", "manual_override", "manual"]
    assert decisions[2]["override"] == {"user_id": "usr_1", "remaining_steps": 1}
    assert env.actions[2:5] == [2, 2, 2]  # manual holds the overridden phase afterwards
    assert "stopping" in [e["data"]["status"] for e in events if e["type"] == "run.status"]
    for event in events:
        ws_validator.validate(event)


def test_pause_and_resume():
    env = FakeEnv(steps=4)
    events = []

    def on_event(event):
        events.append(event)
        if event["type"] == "step.decision" and event["data"]["step"] == 0:
            session.pause()
            threading.Timer(0.05, session.resume).start()

    session = SimulationSession(make_config(), on_event, env_factory=lambda c, d: env)
    assert session.run().status == "finished"
    statuses = [e["data"]["status"] for e in events if e["type"] == "run.status"]
    assert statuses == ["running", "paused", "running", "finished"]


def test_env_failure_reports_failed_status():
    class Broken(FakeEnv):
        def step(self, action):
            raise RuntimeError("TraCI connection closed")

    events = []
    session = SimulationSession(make_config(), events.append, env_factory=lambda c, d: Broken())
    summary = session.run()
    assert summary.status == "failed" and "TraCI" in summary.error
    assert events[-1]["type"] == "run.summary"


def llm_settings():
    return LLMSettings(api_key="sk-test", model="fake", base_url="http://localhost")


def test_llm_controller_uses_tools_and_explains(fake_env, fake_llm_factory, ws_validator):
    llm, factory = fake_llm_factory(
        [
            {"tool": "get_emergency_vehicles"},
            '{"decision": 1, "explanation": "Ambulance on E0--l, phase 1 serves it."}',
        ]
        + ['{"decision": 3, "explanation": "Highest pressure."}'] * 10
    )
    config = make_config(controller="llm", llm=llm_settings())
    controller = LLMController(config.llm, client_factory=factory)
    _, summary, events = run_with_fake_env(config, fake_env, controller)
    decisions = [e["data"] for e in events if e["type"] == "step.decision"]
    assert decisions[0]["phase_id"] == 1 and decisions[0]["source"] == "llm"
    assert decisions[0]["tool_calls"][0]["name"] == "get_emergency_vehicles"
    assert decisions[0]["matches_mp"] is False and decisions[0]["mp_phase_id"] == 3
    assert summary.llm_decisions == 6 and summary.fallbacks == 0
    for event in events:
        ws_validator.validate(event)


def test_llm_api_error_falls_back_to_mp(fake_env, fake_llm_factory):
    _, factory = fake_llm_factory([ConnectionError("no network")] * 20)
    config = make_config(controller="llm", llm=llm_settings())
    _, summary, events = run_with_fake_env(config, fake_env, LLMController(config.llm, client_factory=factory))
    decisions = [e["data"] for e in events if e["type"] == "step.decision"]
    assert all(d["source"] == "traditional_fallback" and d["phase_id"] == 3 for d in decisions)
    assert summary.fallbacks == 6
    assert any(e["type"] == "event.alert" and e["data"]["code"] == "LLM_FALLBACK" for e in events)


INVALID_REPLIES = [
    pytest.param('{"decision": 9, "explanation": "phase 9 does not exist"}', id="phase-out-of-range"),
    pytest.param("I would turn the lights green for the north.", id="no-json"),
]


@pytest.mark.parametrize("invalid", INVALID_REPLIES)
def test_llm_invalid_phase_is_retried_once_without_tools(invalid, fake_env, fake_llm_factory, ws_validator):
    """TC-SAFE-01b, FR-10.2: an invalid answer gets one tool-less reminder; a valid retry is used."""
    llm, factory = fake_llm_factory(
        [invalid, '{"decision": 1, "explanation": "Corrected."}'] + ['{"decision": 3, "explanation": "ok"}'] * 10
    )
    config = make_config(controller="llm", llm=llm_settings())
    _, summary, events = run_with_fake_env(config, fake_env, LLMController(config.llm, client_factory=factory))
    first = next(e["data"] for e in events if e["type"] == "step.decision")
    assert first["phase_id"] == 1 and first["source"] == "llm"
    assert "tools" in llm.requests[0] and "tools" not in llm.requests[1]  # the reminder allows no tool calls
    assert fake_env.actions[0] == 1 and summary.fallbacks == 0
    for event in events:
        ws_validator.validate(event)


@pytest.mark.parametrize("invalid", INVALID_REPLIES)
def test_llm_invalid_phase_twice_falls_back_to_mp(invalid, fake_env, fake_llm_factory):
    """TC-SAFE-01b, FR-10.2, FR-16.2: still invalid after the reminder -> Max-Pressure, never phase 9."""
    llm, factory = fake_llm_factory([invalid, invalid] + ['{"decision": 0, "explanation": "ok"}'] * 10)
    config = make_config(controller="llm", llm=llm_settings())
    _, summary, events = run_with_fake_env(config, fake_env, LLMController(config.llm, client_factory=factory))
    first = next(e["data"] for e in events if e["type"] == "step.decision")
    assert first["source"] == "traditional_fallback" and first["phase_id"] == 3  # FakeEnv MP = Phase-3
    assert len(llm.requests) == 2 + (summary.steps - 1)  # exactly one reminder, then one call per later step
    assert fake_env.actions[0] == 3 and all(0 <= a < fake_env._la_phase_num for a in fake_env.actions)
    alerts = [e["data"] for e in events if e["type"] == "event.alert" and e["data"]["code"] == "LLM_FALLBACK"]
    assert summary.fallbacks == 1 and len(alerts) == 1 and alerts[0]["details"]["step"] == 0


def camera_obs(status="ok"):
    return {
        "camera_id": "cam_1",
        "captured_at": None,
        "status": status,
        "fps": 5.0,
        "total_detections": 3,
        "movements": {}
        if status == "offline"
        else {"E0--s": {"vehicle_count": 3, "occupancy_est": 80.0, "classes": {"car": 3}}},
    }


def test_camera_mode_mp_and_llm_snapshot(fake_env, fake_llm_factory, ws_validator):
    llm, factory = fake_llm_factory(
        [{"tool": "get_camera_observation"}] + ['{"decision": 0, "explanation": "Camera sees queue on E0--s."}'] * 10
    )
    config = make_config(
        controller="llm", llm=llm_settings(), observation_source="camera", camera_observation_provider=camera_obs
    )
    controller = LLMController(config.llm, "camera", camera_obs, client_factory=factory)
    _, _, events = run_with_fake_env(config, fake_env, controller)
    first = [e["data"] for e in events if e["type"] == "step.decision"][0]
    assert first["phase_id"] == 0 and first["mp_phase_id"] == 0  # camera MP: E0--s is in phase 0
    assert first["tool_calls"][0]["name"] == "get_camera_observation"
    prompt = llm.requests[0]["messages"][0]["content"]
    assert "Camera mode" in prompt
    user = llm.requests[0]["messages"][1]["content"]
    assert '"occupancy_source":"camera"' in user
    state = [e["data"] for e in events if e["type"] == "step.state"][0]
    assert state["occupancy_source"] == "camera" and state["occupancy"]["E0--s"] == 80.0
    for event in events:
        ws_validator.validate(event)


def test_camera_offline_alert(fake_env):
    config = make_config(observation_source="fused", camera_observation_provider=lambda: camera_obs("offline"))
    _, _, events = run_with_fake_env(config, fake_env)
    codes = [e["data"]["code"] for e in events if e["type"] == "event.alert"]
    assert codes.count("CAMERA_OFFLINE") == 1


def offline_then(ok_after: int):
    """Camera provider that is offline for the first `ok_after` calls, then sees traffic."""
    calls = {"n": 0}

    def provider():
        calls["n"] += 1
        return camera_obs("offline" if calls["n"] <= ok_after else "ok")

    return provider


def test_camera_mode_cycles_phases_while_camera_offline(ws_validator):
    """TC-SAFE-08: camera-only run, camera lost -> fixed 20 s greens in turn instead of MP stuck on phase 0."""
    env = FakeEnv(steps=10)  # one decision every 5 s
    config = make_config(observation_source="camera", camera_observation_provider=lambda: camera_obs("offline"))
    _, summary, events = run_with_fake_env(config, env)
    assert env.actions == [0, 0, 0, 0, 1, 1, 1, 1, 2, 2]
    decisions = [e["data"] for e in events if e["type"] == "step.decision"]
    assert all(d["source"] == "fixtime" and d["mp_phase_id"] is None for d in decisions)
    assert "Camera offline" in decisions[0]["explanation"]
    codes = [e["data"]["code"] for e in events if e["type"] == "event.alert"]
    assert codes.count("CAMERA_OFFLINE") == 1 and summary.status == "finished"
    for event in events:
        ws_validator.validate(event)


def test_camera_offline_rotation_skips_the_llm_and_ends_when_the_camera_returns(fake_env, fake_llm_factory):
    llm, factory = fake_llm_factory(['{"decision": 2, "explanation": "Camera back."}'] * 10)
    provider = offline_then(ok_after=4)
    config = make_config(
        controller="llm", llm=llm_settings(), observation_source="camera", camera_observation_provider=provider
    )
    controller = LLMController(config.llm, "camera", provider, client_factory=factory)
    _, _, events = run_with_fake_env(config, fake_env, controller)
    sources = [e["data"]["source"] for e in events if e["type"] == "step.decision"]
    assert sources == ["fixtime"] * 4 + ["llm"] * 2
    assert fake_env.actions[-2:] == [2, 2]
    assert len(llm.requests) == 2  # the LLM is only asked once the camera is back


def test_camera_offline_rotation_only_applies_to_camera_mode():
    """Fused falls back to detectors and fixed-time/manual keep their own rule, so none of them rotate."""
    offline = lambda: camera_obs("offline")  # noqa: E731
    env = FakeEnv(steps=6)
    _, _, events = run_with_fake_env(make_config(observation_source="fused", camera_observation_provider=offline), env)
    assert {e["data"]["source"] for e in events if e["type"] == "step.decision"} == {"maxpressure"}
    env = FakeEnv(steps=6)
    config = make_config(controller="manual", observation_source="camera", camera_observation_provider=offline)
    _, _, events = run_with_fake_env(config, env)
    assert {e["data"]["source"] for e in events if e["type"] == "step.decision"} == {"manual"}


def test_mock_session_cycles_phases_while_camera_offline(ws_validator):
    events = []
    config = make_config(
        observation_source="camera", num_seconds=200, camera_observation_provider=lambda: camera_obs("offline")
    )
    MockSession(config, events.append, step_seconds=0).run()
    decisions = [e["data"] for e in events if e["type"] == "step.decision"]
    assert all(d["source"] == "fixtime" and d["matches_mp"] is None for d in decisions)
    assert len({d["phase_id"] for d in decisions}) == 4  # every 4way phase gets a green
    for event in events:
        ws_validator.validate(event)


def test_config_validation():
    with pytest.raises(ValueError):
        make_config(controller="llm").validate()
    with pytest.raises(ValueError):
        make_config(observation_source="camera").validate()


@pytest.mark.parametrize(("green", "valid"), [(3, False), (4, True), (3599, True), (3600, False)])
def test_fixtime_green_respects_minimum_green(green, valid):
    """NFR-12: a fixed-time green lasts 4-3599 s (TransSimHub needs more than the 3 s yellow)."""
    config = make_config(controller="fixtime", fixtime_green_seconds=green)
    if valid:
        config.validate()
    else:
        with pytest.raises(ValueError, match="between 4 and 3599"):
            config.validate()


@pytest.mark.parametrize("controller", ["llm", "maxpressure", "fixtime", "manual"])
@pytest.mark.parametrize("scenario", ["3way", "4way"])
def test_mock_session_contract(controller, scenario, ws_validator):
    events = []
    config = make_config(
        controller=controller, scenario=scenario, num_seconds=420, llm=llm_settings() if controller == "llm" else None
    )
    summary = MockSession(config, events.append, step_seconds=0).run()
    assert summary.status == "finished" and summary.steps > 10
    for event in events:
        ws_validator.validate(event)
    codes = {e["data"]["code"] for e in events if e["type"] == "event.alert"}
    assert {"EMERGENCY_APPROACHING", "ACCIDENT", "SENSOR_FAILURE"} <= codes


def test_mock_lane_ids_match_real_network():
    from la_light.service.mock_session import mock_static

    four = mock_static("4way", "llm", "detector")["layout"]
    assert four["-E1--r"]["lane_ids"] == ["-E1_1"] and four["-E1--l"]["lane_ids"] == ["-E1_3"]
    three = mock_static("3way", "llm", "detector")["layout"]
    assert three["E0--s"]["lane_ids"] == ["E0_1", "E0_2"] and three["E0--l"]["lane_ids"] == ["E0_3"]
    events = []
    MockSession(make_config(num_seconds=200), events.append, step_seconds=0).run()
    accident = next(e["data"]["accidents"][0] for e in events if e["type"] == "step.state" and e["data"]["accidents"])
    assert accident["affected_movements"] == ["-E1--r"]


def test_mock_session_stop_and_override():
    events = []

    def on_event(event):
        events.append(event)
        if event["type"] == "step.decision" and event["data"]["step"] == 0:
            session.override_phase(1, 1, "usr_1")
        if event["type"] == "step.decision" and event["data"]["step"] == 3:
            session.stop()

    session = MockSession(make_config(controller="maxpressure"), on_event, step_seconds=0)
    summary = session.run()
    assert summary.status == "stopped" and summary.overrides == 1
    decisions = [e["data"] for e in events if e["type"] == "step.decision"]
    assert decisions[1]["source"] == "manual_override" and decisions[1]["phase_id"] == 1
