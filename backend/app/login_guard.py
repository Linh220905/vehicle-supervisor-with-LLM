"""In-memory brute-force protection for /api/auth/login."""

from __future__ import annotations

import threading
import time
from collections import deque


class LoginGuard:
    """Tracks failed login attempts per (ip, username) inside a rolling window."""

    def __init__(self, max_attempts: int = 5, window_seconds: float = 300.0, lock_seconds: float = 300.0) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.lock_seconds = lock_seconds
        self._lock = threading.Lock()
        self._failures: dict[str, deque[float]] = {}
        self._locked_until: dict[str, float] = {}

    @staticmethod
    def _key(ip: str, username: str) -> str:
        return f"{ip or 'unknown'}::{username.strip().lower()}"

    def remaining_lock_seconds(self, ip: str, username: str, now: float | None = None) -> int:
        ts = time.monotonic() if now is None else now
        key = self._key(ip, username)
        with self._lock:
            until = self._locked_until.get(key, 0.0)
            if until > ts:
                return max(1, int(until - ts))
            self._locked_until.pop(key, None)
            return 0

    def record_failure(self, ip: str, username: str, now: float | None = None) -> int:
        """Record a failed attempt; return lock duration in seconds if locked."""
        ts = time.monotonic() if now is None else now
        key = self._key(ip, username)
        with self._lock:
            bucket = self._failures.setdefault(key, deque())
            cutoff = ts - self.window_seconds
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            bucket.append(ts)
            if len(bucket) >= self.max_attempts:
                self._locked_until[key] = ts + self.lock_seconds
                bucket.clear()
                return int(self.lock_seconds)
            return 0

    def record_success(self, ip: str, username: str) -> None:
        key = self._key(ip, username)
        with self._lock:
            self._failures.pop(key, None)
            self._locked_until.pop(key, None)

    def reset(self) -> None:
        with self._lock:
            self._failures.clear()
            self._locked_until.clear()
