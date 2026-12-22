"""Audit log query endpoint (admin & supervisor only)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.deps import get_db, require_roles
from backend.app.models import AuditLog, User
from backend.app.schemas import AuditLogList, AuditLogOut

router = APIRouter(prefix="/audit-logs", tags=["audit"])
audit_reader = require_roles("admin", "supervisor")


@router.get("", response_model=AuditLogList)
def list_audit_logs(
    action: str | None = None,
    resource_type: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(audit_reader),
) -> AuditLogList:
    query = select(AuditLog)
    if action:
        query = query.where(AuditLog.action == action)
    if resource_type:
        query = query.where(AuditLog.resource_type == resource_type)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = list(db.scalars(query.order_by(AuditLog.id.desc()).offset(offset).limit(limit)))
    return AuditLogList(items=[AuditLogOut.model_validate(item) for item in items], total=total)
