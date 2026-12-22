"""Audit logging helper for security- and control-sensitive actions."""

from __future__ import annotations

from typing import Any

from fastapi import Request
from sqlalchemy.orm import Session

from backend.app.models import AuditLog, User


def client_ip(request: Request | None) -> str:
    if request is None:
        return ""
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",", 1)[0].strip()
    return request.client.host if request.client else ""


def record_audit(
    db: Session,
    *,
    action: str,
    resource_type: str = "",
    resource_id: str | None = None,
    user: User | None = None,
    username: str | None = None,
    ip: str = "",
    details: dict[str, Any] | None = None,
    commit: bool = False,
) -> AuditLog:
    entry = AuditLog(
        user_id=user.id if user else None,
        username=user.username if user else (username or ""),
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        ip_address=ip,
        details=details or {},
    )
    db.add(entry)
    if commit:
        db.commit()
    return entry
