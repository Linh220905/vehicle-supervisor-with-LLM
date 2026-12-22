"""Short-lived tickets for WebSocket and MJPEG stream endpoints.

Avoids putting long-lived JWT bearer tokens into query strings (?token=),
where they could leak into access logs or browser history.
"""

from __future__ import annotations

import secrets
import threading
import time


class TicketStore:
    def __init__(self, ttl_seconds: float = 60.0) -> None:
        self.ttl_seconds = ttl_seconds
        self._lock = threading.Lock()
        # ticket -> (user_id, expires_at, single_use)
        self._tickets: dict[str, tuple[str, float, bool]] = {}

    def issue(self, user_id: str, *, ttl_seconds: float | None = None, single_use: bool = False) -> tuple[str, int]:
        ttl = self.ttl_seconds if ttl_seconds is None else ttl_seconds
        ticket = "tkt_" + secrets.token_urlsafe(24)
        expires_at = time.monotonic() + ttl
        with self._lock:
            self._prune(time.monotonic())
            self._tickets[ticket] = (user_id, expires_at, single_use)
        return ticket, int(ttl)

    def verify(self, ticket: str | None) -> str | None:
        if not ticket:
            return None
        now = time.monotonic()
        with self._lock:
            entry = self._tickets.get(ticket)
            if entry is None:
                return None
            user_id, expires_at, single_use = entry
            if expires_at <= now:
                self._tickets.pop(ticket, None)
                return None
            if single_use:
                self._tickets.pop(ticket, None)
            return user_id

    def _prune(self, now: float) -> None:
        expired = [k for k, (_, exp, _) in self._tickets.items() if exp <= now]
        for k in expired:
            self._tickets.pop(k, None)
