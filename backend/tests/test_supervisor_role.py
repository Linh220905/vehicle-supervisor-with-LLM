"""Tests for the supervisor role and Da Nang location seeding."""

from backend.scripts.seed_danang_locations import DANANG_INTERSECTIONS, seed_danang_locations

from .conftest import wait_for_status

RUN = {
    "scenario": "4way",
    "event_config": "scenarios/4way/events/special_vehicles_accident.yaml",
    "controller": "maxpressure",
    "num_seconds": 3000,
}


def test_supervisor_permissions(client, admin, make_user):
    sup = make_user("supervisor")

    # Can read runs, locations, and list LLM profiles (read-only).
    assert client.get("/api/locations", headers=sup).status_code == 200
    assert client.get("/api/llm-profiles", headers=sup).status_code == 200

    # Cannot manage users, create cameras/locations, or start runs.
    assert client.get("/api/users", headers=sup).status_code == 403
    assert client.post("/api/runs", json=RUN, headers=sup).status_code == 403
    assert (
        client.post(
            "/api/locations",
            json={"name": "X", "address": "Y", "latitude": 16.06, "longitude": 108.22},
            headers=sup,
        ).status_code
        == 403
    )

    # Can pause, resume, stop, and clear an override on an active run, but cannot create an override.
    run = client.post("/api/runs", json=RUN, headers=admin).json()
    wait_for_status(client, admin, run["id"], ("running",))
    assert (
        client.post(f"/api/runs/{run['id']}/override", json={"phase_id": 1, "hold_steps": 5}, headers=sup).status_code
        == 403
    )
    assert client.post(f"/api/runs/{run['id']}/pause", headers=sup).status_code == 200
    assert client.post(f"/api/runs/{run['id']}/resume", headers=sup).status_code == 200
    assert client.delete(f"/api/runs/{run['id']}/override", headers=sup).status_code == 200
    assert client.post(f"/api/runs/{run['id']}/stop", headers=sup).status_code == 200
    wait_for_status(client, admin, run["id"])


def test_seed_danang_locations_idempotent(client):
    with client.app.state.ctx.session_factory() as db:
        first = seed_danang_locations(db)
        second = seed_danang_locations(db)
    assert first == len(DANANG_INTERSECTIONS) == 10
    assert second == 0
