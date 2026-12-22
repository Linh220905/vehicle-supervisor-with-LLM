from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.audit import client_ip, record_audit
from backend.app.deps import admin_only, get_db
from backend.app.errors import ApiError
from backend.app.models import User
from backend.app.schemas import UserCreate, UserOut, UserUpdate
from backend.app.security import hash_password

router = APIRouter(prefix="/users", tags=["users"])


def _get(db: Session, user_id: str) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(404, "USER_NOT_FOUND", f"User {user_id} not found")
    return user


@router.get("", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), _: User = Depends(admin_only)) -> list[User]:
    return list(db.scalars(select(User).order_by(User.created_at)))


@router.post("", response_model=UserOut, status_code=201)
def create_user(
    body: UserCreate, request: Request, db: Session = Depends(get_db), admin: User = Depends(admin_only)
) -> User:
    if db.scalar(select(User).where(User.username == body.username)):
        raise ApiError(409, "USERNAME_TAKEN", f"Username {body.username!r} already exists")
    user = User(username=body.username, password_hash=hash_password(body.password), role=body.role)
    db.add(user)
    db.flush()
    record_audit(
        db,
        action="user.create",
        resource_type="user",
        resource_id=user.id,
        user=admin,
        ip=client_ip(request),
        details={"target_username": user.username, "role": user.role},
    )
    db.commit()
    db.refresh(user)
    return user


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: str,
    body: UserUpdate,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(admin_only),
) -> User:
    user = _get(db, user_id)
    if user.id == admin.id and (body.role not in (None, "admin") or body.is_active is False):
        raise ApiError(400, "CANNOT_DEMOTE_SELF", "You cannot remove your own admin access")
    changes: dict = {}
    revoke = False
    if body.password is not None:
        user.password_hash = hash_password(body.password)
        changes["password_reset"] = True
        revoke = True
    if body.role is not None:
        user.role = body.role
        changes["role"] = body.role
    if body.is_active is not None:
        user.is_active = body.is_active
        changes["is_active"] = body.is_active
        if not body.is_active:
            revoke = True
    if revoke:
        user.token_version = int(getattr(user, "token_version", 1)) + 1
    record_audit(
        db,
        action="user.update",
        resource_type="user",
        resource_id=user.id,
        user=admin,
        ip=client_ip(request),
        details=changes,
    )
    db.commit()
    db.refresh(user)
    return user


@router.delete("/{user_id}", response_model=UserOut)
def disable_user(
    user_id: str, request: Request, db: Session = Depends(get_db), admin: User = Depends(admin_only)
) -> User:
    """Disables (locks) the account; history that references the user is kept."""
    user = _get(db, user_id)
    if user.id == admin.id:
        raise ApiError(400, "CANNOT_DISABLE_SELF", "You cannot disable your own account")
    user.is_active = False
    user.token_version = int(getattr(user, "token_version", 1)) + 1
    record_audit(
        db,
        action="user.disable",
        resource_type="user",
        resource_id=user.id,
        user=admin,
        ip=client_ip(request),
        details={"target_username": user.username},
    )
    db.commit()
    db.refresh(user)
    return user
