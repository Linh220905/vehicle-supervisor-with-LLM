"""Authentication and role checks for EVERY REST route.

PERMISSIONS is the single source of truth: each /api route must be listed with the roles allowed to call it,
so a new route without a decision fails test_every_route_has_a_permission. For each route:
- no token / a bad token -> 401 (public routes excepted);
- a role that is not allowed -> 403, before the body is validated or the resource looked up;
- an allowed role -> anything but 401/403 (dummy ids give 404, empty bodies 422).
"""

import base64
import json
from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt

from .conftest import login

PUBLIC = "public"
ANY = {"viewer", "operator", "supervisor", "admin"}
CONTROL = {"supervisor", "operator", "admin"}
OPERATOR = {"operator", "admin"}
ADMIN = {"admin"}

PERMISSIONS: dict[tuple[str, str], set[str] | str] = {
    ("GET", "/api/health"): PUBLIC,
    ("POST", "/api/auth/login"): PUBLIC,
    ("GET", "/api/auth/me"): ANY,
    ("POST", "/api/auth/ticket"): ANY,
    ("POST", "/api/auth/logout-all"): ANY,
    # audit logs
    ("GET", "/api/audit-logs"): {"supervisor", "admin"},
    # users
    ("GET", "/api/users"): ADMIN,
    ("POST", "/api/users"): ADMIN,
    ("PATCH", "/api/users/{user_id}"): ADMIN,
    ("DELETE", "/api/users/{user_id}"): ADMIN,
    # LLM profiles (API keys)
    ("GET", "/api/llm-profiles"): CONTROL,
    ("POST", "/api/llm-profiles"): ADMIN,
    ("PATCH", "/api/llm-profiles/{profile_id}"): ADMIN,
    ("DELETE", "/api/llm-profiles/{profile_id}"): ADMIN,
    ("POST", "/api/llm-profiles/{profile_id}/test"): ADMIN,
    # cameras
    ("GET", "/api/cameras"): ANY,
    ("POST", "/api/cameras"): ADMIN,
    ("POST", "/api/cameras/videos"): ADMIN,
    ("GET", "/api/cameras/{camera_id}"): ANY,
    ("PATCH", "/api/cameras/{camera_id}"): ADMIN,
    ("DELETE", "/api/cameras/{camera_id}"): ADMIN,
    ("POST", "/api/cameras/{camera_id}/preview/start"): OPERATOR,
    ("POST", "/api/cameras/{camera_id}/preview/stop"): OPERATOR,
    ("GET", "/api/cameras/{camera_id}/observation"): ANY,
    ("GET", "/api/cameras/{camera_id}/snapshot.jpg"): ANY,
    ("GET", "/api/cameras/{camera_id}/video"): ANY,
    ("GET", "/api/cameras/{camera_id}/stream"): ANY,
    # locations (map)
    ("GET", "/api/locations"): ANY,
    ("POST", "/api/locations"): ADMIN,
    ("GET", "/api/locations/{location_id}"): ANY,
    ("PATCH", "/api/locations/{location_id}"): ADMIN,
    ("DELETE", "/api/locations/{location_id}"): ADMIN,
    # runs
    ("GET", "/api/runs"): ANY,
    ("POST", "/api/runs"): OPERATOR,
    ("GET", "/api/runs/compare"): ANY,
    ("GET", "/api/runs/{run_id}"): ANY,
    ("GET", "/api/runs/{run_id}/steps"): ANY,
    ("GET", "/api/runs/{run_id}/overrides"): ANY,
    ("GET", "/api/runs/{run_id}/export"): ANY,
    ("POST", "/api/runs/{run_id}/pause"): CONTROL,
    ("POST", "/api/runs/{run_id}/resume"): CONTROL,
    ("POST", "/api/runs/{run_id}/stop"): CONTROL,
    ("POST", "/api/runs/{run_id}/override"): OPERATOR,
    ("DELETE", "/api/runs/{run_id}/override"): CONTROL,
    # scenarios
    ("GET", "/api/scenarios"): ANY,
    ("POST", "/api/scenarios/{scenario}/events"): OPERATOR,
    ("GET", "/api/scenarios/{scenario}/events/{name}"): ANY,
}


def api_routes(app) -> set[tuple[str, str]]:
    """Every REST operation, read from the app's OpenAPI schema (included routers are not in app.routes)."""
    return {
        (method.upper(), path)
        for path, operations in app.openapi()["paths"].items()
        if path.startswith("/api")
        for method in operations
        if method in ("get", "post", "put", "patch", "delete")
    }


def concrete(path: str) -> str:
    """Fill path parameters with ids that do not exist (scenario must be valid to reach the auth check)."""
    return path.replace("{scenario}", "4way").replace("{name}", "missing").replace("{", "missing_").replace("}", "")


def call(client, method: str, path: str, headers: dict | None = None):
    kwargs = {"headers": headers or {}}
    if method in ("POST", "PATCH"):
        kwargs["json"] = {}
    return client.request(method, concrete(path), **kwargs)


def test_every_route_has_a_permission(client):
    routes = api_routes(client.app)
    assert routes - PERMISSIONS.keys() == set(), "new route(s): add them to PERMISSIONS"
    assert PERMISSIONS.keys() - routes == set(), "PERMISSIONS lists route(s) that no longer exist"


@pytest.mark.parametrize("route", sorted(k for k, v in PERMISSIONS.items() if v != PUBLIC))
def test_route_rejects_missing_and_bad_tokens(client, route):
    method, path = route
    for headers in (None, {"Authorization": "Bearer not-a-jwt"}, {"Authorization": "Basic YWRtaW46YWRtaW4xMjM="}):
        response = call(client, method, path, headers)
        assert response.status_code == 401, (route, headers, response.status_code, response.text)


@pytest.fixture
def role_headers(client, admin, make_user):
    return {"admin": admin, "operator": make_user("operator"), "viewer": make_user("viewer")}


def test_roles_on_every_route(client, role_headers):
    failures = []
    for (method, path), allowed in sorted(PERMISSIONS.items()):
        if allowed == PUBLIC or path == "/api/auth/logout-all":
            continue
        for role, headers in role_headers.items():
            status = call(client, method, path, headers).status_code
            if role in allowed and status in (401, 403):
                failures.append(f"{role} should reach {method} {path}, got {status}")
            if role not in allowed and status != 403:
                failures.append(f"{role} must get 403 on {method} {path}, got {status}")
    assert not failures, "\n".join(failures)


def unsigned_token(claims: dict) -> str:
    """alg=none token (no signature): must never be accepted."""
    part = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()  # noqa: E731
    return f"{part({'alg': 'none', 'typ': 'JWT'})}.{part(claims)}."


def test_token_signed_with_another_secret_or_expired_is_rejected(client, admin, settings):
    me = client.get("/api/auth/me", headers=admin).json()
    soon = datetime.now(timezone.utc) + timedelta(hours=1)
    forged = jwt.encode({"sub": me["id"], "role": "admin", "exp": soon}, "guessed-secret", algorithm="HS256")
    expired = jwt.encode(
        {"sub": me["id"], "role": "admin", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        settings.jwt_secret,
        algorithm="HS256",
    )
    unsigned = unsigned_token({"sub": me["id"], "role": "admin", "exp": int(soon.timestamp())})
    for token in (forged, expired, unsigned):
        assert client.get("/api/users", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_role_comes_from_the_database_not_the_token(client, admin, settings):
    """A viewer cannot promote itself by editing its token, and a demotion applies to tokens already issued."""
    viewer = client.post(
        "/api/users", json={"username": "viewer1", "password": "secret123", "role": "viewer"}, headers=admin
    ).json()
    soon = datetime.now(timezone.utc) + timedelta(hours=1)
    self_promoted = jwt.encode(
        {"sub": viewer["id"], "role": "admin", "exp": soon}, settings.jwt_secret, algorithm="HS256"
    )
    assert client.get("/api/users", headers={"Authorization": f"Bearer {self_promoted}"}).status_code == 403

    operator = client.post(
        "/api/users", json={"username": "operator1", "password": "secret123", "role": "operator"}, headers=admin
    ).json()
    operator_headers = login(client, "operator1", "secret123")
    assert client.get("/api/llm-profiles", headers=operator_headers).status_code == 200
    client.patch(f"/api/users/{operator['id']}", json={"role": "viewer"}, headers=admin)
    assert client.get("/api/llm-profiles", headers=operator_headers).status_code == 403


def test_locked_user_loses_access_immediately(client, admin):
    user = client.post(
        "/api/users", json={"username": "locked1", "password": "secret123", "role": "operator"}, headers=admin
    ).json()
    headers = login(client, "locked1", "secret123")
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    assert client.delete(f"/api/users/{user['id']}", headers=admin).status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401
    response = client.post("/api/auth/login", json={"username": "locked1", "password": "secret123"})
    assert response.status_code == 403 and response.json()["error"]["code"] == "USER_DISABLED"


def test_password_hash_is_never_returned(client, admin):
    client.post("/api/users", json={"username": "hashed1", "password": "secret123", "role": "viewer"}, headers=admin)
    body = client.get("/api/users", headers=admin).text
    assert "secret123" not in body and "password" not in body.lower()


def test_websocket_requires_a_valid_token(client):
    from starlette.websockets import WebSocketDisconnect

    for url in ("/ws/runs/run_x", "/ws/runs/run_x?token=bad"):
        with pytest.raises(WebSocketDisconnect) as info, client.websocket_connect(url) as ws:
            ws.receive_json()
        assert info.value.code == 4401


def test_camera_login_in_the_link_is_only_shown_to_admins(client, role_headers):
    link = "rtsp://cam_user:S3cret!@192.168.1.10:554/stream1"
    camera = client.post(
        "/api/cameras", json={"name": "ip", "source_type": "rtsp", "uri": link}, headers=role_headers["admin"]
    ).json()
    assert camera["uri"] == link
    for role in ("operator", "viewer"):
        headers = role_headers[role]
        listed = [c for c in client.get("/api/cameras", headers=headers).json() if c["id"] == camera["id"]]
        single = client.get(f"/api/cameras/{camera['id']}", headers=headers).json()
        for out in (listed[0], single):
            assert out["uri"] == "rtsp://***@192.168.1.10:554/stream1", (role, out["uri"])
        body = client.get("/api/locations", headers=headers).text + client.get("/api/runs", headers=headers).text
        assert "S3cret" not in body
    assert client.get(f"/api/cameras/{camera['id']}", headers=role_headers["admin"]).json()["uri"] == link
