from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app import __version__
from backend.app.audit import client_ip, record_audit
from backend.app.deps import AppContext, current_user, get_ctx, get_db
from backend.app.errors import ApiError
from backend.app.models import User
from backend.app.schemas import Health, LoginRequest, TicketResponse, TokenResponse, UserOut
from backend.app.security import create_token, verify_password

router = APIRouter(tags=["auth"])


@router.get("/health", response_model=Health)
def health(ctx: AppContext = Depends(get_ctx)) -> Health:
    return Health(
        status="ok",
        version=__version__,
        sim_mode=ctx.settings.sim_mode,  # type: ignore[arg-type]
        active_run_id=ctx.run_manager.active_run_id,
        camera_stream_mode=ctx.settings.camera_stream_mode,  # type: ignore[arg-type]
    )


@router.post("/auth/login", response_model=TokenResponse)
def login(
    body: LoginRequest, request: Request, ctx: AppContext = Depends(get_ctx), db: Session = Depends(get_db)
) -> TokenResponse:
    ip = client_ip(request)
    if ctx.login_guard is not None:
        wait = ctx.login_guard.remaining_lock_seconds(ip, body.username)
        if wait > 0:
            raise ApiError(
                429,
                "TOO_MANY_ATTEMPTS",
                f"Too many failed login attempts. Try again in {wait}s.",
                {"retry_after_s": wait},
            )
    user = db.scalar(select(User).where(User.username == body.username))
    if user is None or not verify_password(body.password, user.password_hash):
        locked_for = ctx.login_guard.record_failure(ip, body.username) if ctx.login_guard is not None else 0
        record_audit(
            db,
            action="auth.login_failed",
            resource_type="user",
            username=body.username,
            ip=ip,
            details={"locked_seconds": locked_for} if locked_for else {},
            commit=True,
        )
        raise ApiError(401, "INVALID_CREDENTIALS", "Wrong username or password")
    if not user.is_active:
        record_audit(
            db,
            action="auth.login_disabled",
            resource_type="user",
            resource_id=user.id,
            user=user,
            ip=ip,
            commit=True,
        )
        raise ApiError(403, "USER_DISABLED", "This account is disabled")
    if ctx.login_guard is not None:
        ctx.login_guard.record_success(ip, body.username)
    record_audit(db, action="auth.login", resource_type="user", resource_id=user.id, user=user, ip=ip, commit=True)
    token = create_token(
        user.id,
        user.role,
        ctx.settings.jwt_secret,
        ctx.settings.jwt_expire_minutes,
        token_version=int(getattr(user, "token_version", 1)),
    )
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(current_user)) -> User:
    return user


@router.post("/auth/ticket", response_model=TicketResponse)
def issue_ticket(ctx: AppContext = Depends(get_ctx), user: User = Depends(current_user)) -> TicketResponse:
    if ctx.tickets is None:
        raise ApiError(500, "TICKETS_UNAVAILABLE", "Ticket store not initialized")
    ticket, expires_in = ctx.tickets.issue(user.id)
    return TicketResponse(ticket=ticket, expires_in=expires_in)


@router.post("/auth/logout-all", response_model=UserOut)
def logout_all(request: Request, db: Session = Depends(get_db), user: User = Depends(current_user)) -> User:
    user.token_version = int(getattr(user, "token_version", 1)) + 1
    record_audit(
        db,
        action="auth.logout_all",
        resource_type="user",
        resource_id=user.id,
        user=user,
        ip=client_ip(request),
    )
    db.commit()
    db.refresh(user)
    return user
