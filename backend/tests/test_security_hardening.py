"""Tests for login brute-force protection, token revocation, tickets, audit logs, and security headers."""

from backend.app.login_guard import LoginGuard
from backend.app.tickets import TicketStore


def test_login_guard_locks_after_five_failures():
    guard = LoginGuard(max_attempts=5, window_seconds=300, lock_seconds=120)
    for i in range(4):
        assert guard.record_failure("1.2.3.4", "alice", now=100.0 + i) == 0
    assert guard.record_failure("1.2.3.4", "alice", now=104.0) == 120
    assert guard.remaining_lock_seconds("1.2.3.4", "alice", now=110.0) > 0
    assert guard.remaining_lock_seconds("1.2.3.4", "alice", now=230.0) == 0


def test_ticket_store_expiration_and_single_use():
    store = TicketStore(ttl_seconds=60)
    tkt, ttl = store.issue("usr_1", single_use=True)
    assert tkt.startswith("tkt_") and ttl == 60
    assert store.verify(tkt) == "usr_1"
    assert store.verify(tkt) is None  # consumed


def test_security_headers_and_login_lockout_endpoint(client, admin):
    res = client.get("/api/health")
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"
    assert res.headers.get("referrer-policy") == "strict-origin-when-cross-origin"

    for _ in range(5):
        bad = client.post("/api/auth/login", json={"username": "admin", "password": "wrong-password"})
        assert bad.status_code == 401
    locked = client.post("/api/auth/login", json={"username": "admin", "password": "wrong-password"})
    assert locked.status_code == 429 and locked.json()["error"]["code"] == "TOO_MANY_ATTEMPTS"


def test_ticket_auth_token_revocation_and_audit_logs(client, admin, make_user):
    tkt = client.post("/api/auth/ticket", headers=admin)
    assert tkt.status_code == 200 and tkt.json()["ticket"].startswith("tkt_")
    me = client.get(f"/api/auth/me?ticket={tkt.json()['ticket']}")
    assert me.status_code == 200 and me.json()["username"] == "admin"

    # Audit log readable by admin & supervisor, forbidden for operator & viewer
    sup = make_user("supervisor")
    op = make_user("operator")
    assert client.get("/api/audit-logs", headers=admin).status_code == 200
    assert client.get("/api/audit-logs", headers=sup).status_code == 200
    assert client.get("/api/audit-logs", headers=op).status_code == 403

    # Logout-all revokes the previous JWT immediately
    revoked = client.post("/api/auth/logout-all", headers=admin)
    assert revoked.status_code == 200
    after = client.get("/api/auth/me", headers=admin)
    assert after.status_code == 401 and after.json()["error"]["code"] == "TOKEN_REVOKED"
