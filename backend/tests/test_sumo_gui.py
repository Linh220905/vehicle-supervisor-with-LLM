"""SUMO-GUI needs a display: a headless server rejects use_gui at creation instead of hanging the run."""

from backend.app.services import run_manager

RUN = {"scenario": "4way", "event_config": "special_vehicles", "controller": "maxpressure", "num_seconds": 60}


def test_gui_run_is_rejected_on_a_server_without_display(client, admin, settings, monkeypatch):
    # Arrange
    settings.sim_mode = "real"
    monkeypatch.setattr(run_manager, "display_available", lambda: False)

    # Act
    response = client.post("/api/runs", json={**RUN, "use_gui": True}, headers=admin)

    # Assert
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "SUMO_GUI_UNAVAILABLE"
    assert client.get("/api/health").json()["active_run_id"] is None


def test_display_detection_follows_the_environment(monkeypatch):
    monkeypatch.setattr(run_manager.sys, "platform", "linux")
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    assert run_manager.display_available() is False

    monkeypatch.setenv("DISPLAY", ":0")
    assert run_manager.display_available() is True

    monkeypatch.delenv("DISPLAY")
    monkeypatch.setattr(run_manager.sys, "platform", "win32")  # Windows and macOS always have a desktop
    assert run_manager.display_available() is True
