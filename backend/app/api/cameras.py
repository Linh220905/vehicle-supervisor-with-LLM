import asyncio
import re
import uuid
from pathlib import Path

import cv2
from fastapi import APIRouter, Depends, File, Request, UploadFile
from fastapi.responses import FileResponse, Response, StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.deps import AppContext, admin_only, any_user, get_ctx, get_db, operator_or_admin
from backend.app.errors import ApiError
from backend.app.models import Camera, CameraRoi, Run, User
from backend.app.schemas import CameraCreate, CameraObservation, CameraOut, CameraUpdate, RoiIn, VideoUploadOut
from backend.app.services.camera_service import default_rois

router = APIRouter(prefix="/cameras", tags=["cameras"])

VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v", ".mpg", ".mpeg", ".ts"}
# Network camera links OpenCV/FFmpeg can open: RTSP cameras, HTTP(S) MJPEG / HLS (.m3u8) streams.
STREAM_SCHEMES = ("rtsp://", "rtsps://", "http://", "https://")
CHUNK = 1024 * 1024


def _get(db: Session, camera_id: str) -> Camera:
    camera = db.get(Camera, camera_id)
    if camera is None:
        raise ApiError(404, "CAMERA_NOT_FOUND", f"Camera {camera_id} not found")
    return camera


def redact_credentials(uri: str) -> str:
    """rtsp://user:pass@host/x -> rtsp://***@host/x: camera logins are only shown to admins."""
    return re.sub(r"^([A-Za-z][A-Za-z0-9+.-]*://)[^/@]*@", r"\1***@", uri)


def _static_video_path(ctx: AppContext, camera: Camera) -> Path | None:
    """Resolve a pre-rendered YOLO MP4 for VPS static playback mode (no live inference)."""
    opts = camera.detector_options or {}
    raw = opts.get("static_video")
    if isinstance(raw, str) and raw.strip():
        candidate = Path(raw.strip())
        if not candidate.is_absolute():
            candidate = (Path(ctx.settings.videos_dir) / "precomputed" / candidate.name).resolve()
            if not candidate.exists():
                candidate = (REPO_ROOT / raw.strip()).resolve()
        if candidate.is_file():
            return candidate
    if camera.uri:
        stem = Path(camera.uri).stem
        fallback = (Path(ctx.settings.videos_dir) / "precomputed" / f"{stem}_yolo.mp4").resolve()
        if fallback.is_file():
            return fallback
    return None


REPO_ROOT = Path(__file__).resolve().parents[3]


def _resolve(raw: str) -> Path:
    """A path from the DB: absolute, or relative to the working directory, then to the repo root."""
    p = Path(raw).expanduser()
    return p if p.is_absolute() or p.exists() else REPO_ROOT / p


def _still_frame(camera: Camera) -> bytes | None:
    """A JPEG to draw ROIs on when no pipeline is running (static demo mode, preview not started).

    A stabilised (hand-held) camera's ROIs are in its reference image's coordinates, so that image is
    returned; otherwise a frame about 1 s into the video file. None for non-file sources or unreadable files.
    """
    reference = (camera.detector_options or {}).get("stabilize")
    if isinstance(reference, str) and reference.strip():
        image = cv2.imread(str(_resolve(reference.strip())))
    elif camera.source_type == "video_file" and camera.uri:
        cap = cv2.VideoCapture(str(_resolve(camera.uri)))
        fps = cap.get(cv2.CAP_PROP_FPS) or 0
        count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        if fps > 0 and count > 0:
            cap.set(cv2.CAP_PROP_POS_FRAMES, min(int(fps), count - 1))
        ok, image = cap.read()
        cap.release()
        image = image if ok else None
    else:
        return None
    if image is None:
        return None
    ok, jpeg = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return jpeg.tobytes() if ok else None


def _out(camera: Camera, ctx: AppContext, user: User) -> CameraOut:
    out = CameraOut.model_validate(camera)
    is_static = ctx.settings.camera_stream_mode == "static" and _static_video_path(ctx, camera) is not None
    out.preview_running = is_static or ctx.camera_service.is_running(camera.id)
    if user.role != "admin":
        out.uri = redact_credentials(out.uri)
    return out


def _ensure_not_in_use(ctx: AppContext, db: Session, camera_id: str) -> None:
    active_id = ctx.run_manager.active_run_id
    if active_id and (run := db.get(Run, active_id)) and run.camera_id == camera_id:
        raise ApiError(409, "CAMERA_IN_USE", "The active run uses this camera")


def _check(source_type: str, uri: str) -> None:
    if source_type in ("video_file", "rtsp") and not uri:
        raise ApiError(400, "CAMERA_URI_REQUIRED", f"{source_type} cameras need a uri")
    if source_type == "rtsp" and not uri.strip().lower().startswith(STREAM_SCHEMES):
        raise ApiError(400, "CAMERA_URI_INVALID", "Camera link must start with rtsp://, rtsps://, http:// or https://")


def _probe_video(path: Path) -> tuple[int, int, float | None, float | None]:
    """(width, height, fps, duration_seconds) if OpenCV can decode a frame, else ApiError 400."""
    cap = cv2.VideoCapture(str(path))
    try:
        ok, frame = cap.read()
        if not ok or frame is None:
            raise ApiError(400, "VIDEO_UNREADABLE", "The server cannot decode this video (codec or file broken)")
        fps = cap.get(cv2.CAP_PROP_FPS) or None
        frames = cap.get(cv2.CAP_PROP_FRAME_COUNT) or None
        duration = round(frames / fps, 2) if fps and frames else None
        return int(frame.shape[1]), int(frame.shape[0]), round(fps, 2) if fps else None, duration
    finally:
        cap.release()


def _set_rois(camera: Camera, rois: list[RoiIn] | list[dict]) -> None:
    camera.rois.clear()
    for roi in rois:
        data = roi if isinstance(roi, dict) else roi.model_dump()
        camera.rois.append(CameraRoi(movement_id=data["movement_id"], polygon=data["polygon"]))


@router.get("", response_model=list[CameraOut])
def list_cameras(
    ctx: AppContext = Depends(get_ctx), db: Session = Depends(get_db), user: User = Depends(any_user)
) -> list[CameraOut]:
    return [_out(c, ctx, user) for c in db.scalars(select(Camera).order_by(Camera.created_at))]


@router.post("", response_model=CameraOut, status_code=201)
def create_camera(
    body: CameraCreate,
    ctx: AppContext = Depends(get_ctx),
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
) -> CameraOut:
    _check(body.source_type, body.uri)
    data = body.model_dump(exclude={"rois"})
    if body.source_type == "mock":
        data["uri"] = body.scenario
        if body.rois is None:
            data["anchor"] = "center"  # mock scene is top-down
    camera = Camera(**data)
    _set_rois(camera, body.rois if body.rois is not None else default_rois(body.source_type, body.scenario))
    db.add(camera)
    db.commit()
    db.refresh(camera)
    return _out(camera, ctx, user)


@router.post("/videos", response_model=VideoUploadOut, status_code=201)
def upload_video(
    file: UploadFile = File(..., description="Video file (mp4, mov, avi, mkv, webm, ...)"),
    ctx: AppContext = Depends(get_ctx),
    _: User = Depends(admin_only),
) -> VideoUploadOut:
    """Store a video on the server so a client can create a video_file camera without access to its disk."""
    original = Path(file.filename or "video").name
    extension = Path(original).suffix.lower()
    if extension not in VIDEO_EXTENSIONS:
        raise ApiError(400, "VIDEO_TYPE_NOT_ALLOWED", f"Allowed: {', '.join(sorted(VIDEO_EXTENSIONS))}")
    stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(original).stem).strip("._")[:60] or "video"
    folder = Path(ctx.settings.videos_dir) / "uploads"
    folder.mkdir(parents=True, exist_ok=True)
    target = (folder / f"{uuid.uuid4().hex[:8]}_{stem}{extension}").resolve()
    limit = ctx.settings.max_upload_mb * 1024 * 1024
    size = 0
    try:
        with target.open("wb") as out:
            while chunk := file.file.read(CHUNK):
                size += len(chunk)
                if size > limit:
                    raise ApiError(413, "VIDEO_TOO_LARGE", f"Video is larger than {ctx.settings.max_upload_mb} MB")
                out.write(chunk)
        if size == 0:
            raise ApiError(400, "VIDEO_EMPTY", "The uploaded file is empty")
        width, height, fps, duration = _probe_video(target)
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    finally:
        file.file.close()
    return VideoUploadOut(
        uri=str(target),
        filename=original,
        size_bytes=size,
        width=width,
        height=height,
        fps=fps,
        duration_seconds=duration,
    )


@router.get("/{camera_id}", response_model=CameraOut)
def get_camera(
    camera_id: str, ctx: AppContext = Depends(get_ctx), db: Session = Depends(get_db), user: User = Depends(any_user)
) -> CameraOut:
    return _out(_get(db, camera_id), ctx, user)


@router.patch("/{camera_id}", response_model=CameraOut)
def update_camera(
    camera_id: str,
    body: CameraUpdate,
    ctx: AppContext = Depends(get_ctx),
    db: Session = Depends(get_db),
    user: User = Depends(admin_only),
) -> CameraOut:
    camera = _get(db, camera_id)
    # Saving restarts the camera pipeline: mid-run that drops frames (CAMERA_OFFLINE) and
    # swaps ROIs halfway through the experiment, so edits wait until the run ends.
    _ensure_not_in_use(ctx, db, camera_id)
    for key, value in body.model_dump(exclude_unset=True, exclude={"rois"}).items():
        if value is not None:
            setattr(camera, key, value)
    if camera.source_type == "mock":
        camera.uri = camera.scenario
    _check(camera.source_type, camera.uri)
    if body.rois is not None:
        _set_rois(camera, body.rois)
    db.commit()
    db.refresh(camera)
    if ctx.camera_service.is_running(camera.id):  # apply new ROIs/settings to the running preview
        ctx.camera_service.start(camera)
    return _out(camera, ctx, user)


@router.delete("/{camera_id}", status_code=204)
def delete_camera(
    camera_id: str, ctx: AppContext = Depends(get_ctx), db: Session = Depends(get_db), _: User = Depends(admin_only)
) -> None:
    camera = _get(db, camera_id)
    _ensure_not_in_use(ctx, db, camera_id)
    ctx.camera_service.stop(camera_id)
    db.delete(camera)
    db.commit()


@router.post("/{camera_id}/preview/start", response_model=CameraOut)
def start_preview(
    camera_id: str,
    ctx: AppContext = Depends(get_ctx),
    db: Session = Depends(get_db),
    user: User = Depends(operator_or_admin),
) -> CameraOut:
    camera = _get(db, camera_id)
    if ctx.settings.camera_stream_mode == "static" and _static_video_path(ctx, camera) is not None:
        return _out(camera, ctx, user)
    if camera.source_type == "sumo_screenshot":
        raise ApiError(400, "PREVIEW_UNAVAILABLE", "sumo_screenshot cameras only produce frames during a GUI run")
    ctx.camera_service.start(camera)
    return _out(camera, ctx, user)


@router.post("/{camera_id}/preview/stop", response_model=CameraOut)
def stop_preview(
    camera_id: str,
    ctx: AppContext = Depends(get_ctx),
    db: Session = Depends(get_db),
    user: User = Depends(operator_or_admin),
) -> CameraOut:
    camera = _get(db, camera_id)
    _ensure_not_in_use(ctx, db, camera_id)
    ctx.camera_service.stop(camera_id)
    return _out(camera, ctx, user)


@router.get("/{camera_id}/observation", response_model=CameraObservation)
def observation(
    camera_id: str, ctx: AppContext = Depends(get_ctx), db: Session = Depends(get_db), _: User = Depends(any_user)
) -> dict:
    _get(db, camera_id)
    pipeline = ctx.camera_service.get(camera_id)
    if pipeline is None:
        return {"camera_id": camera_id, "status": "offline", "movements": {}, "error": "Camera is not running"}
    return pipeline.latest_observation()


@router.get(
    "/{camera_id}/snapshot.jpg",
    response_class=Response,
    responses={200: {"content": {"image/jpeg": {}}}, 409: {"description": "Camera not running"}},
)
def snapshot(
    camera_id: str,
    annotated: bool = True,
    ctx: AppContext = Depends(get_ctx),
    db: Session = Depends(get_db),
    _: User = Depends(any_user),
) -> Response:
    camera = _get(db, camera_id)
    pipeline = ctx.camera_service.get(camera_id)
    jpeg = pipeline.latest_jpeg(annotated) if pipeline else None
    if jpeg is None and pipeline is None:  # nothing running: a still frame of the source, for ROI drawing
        jpeg = _still_frame(camera)
    if jpeg is None:
        raise ApiError(409, "NO_FRAME", "No frame yet: start the camera preview or a run that uses it")
    return Response(jpeg, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@router.get(
    "/{camera_id}/video",
    response_class=FileResponse,
    responses={200: {"content": {"video/mp4": {}}}, 404: {"description": "No pre-rendered video configured"}},
)
def static_video(
    camera_id: str,
    ctx: AppContext = Depends(get_ctx),
    db: Session = Depends(get_db),
    _: User = Depends(any_user),
) -> FileResponse:
    """Serve a pre-rendered YOLO-annotated MP4 for VPS mode (zero live inference)."""
    camera = _get(db, camera_id)
    path = _static_video_path(ctx, camera)
    if path is None:
        raise ApiError(404, "STATIC_VIDEO_NOT_FOUND", "No pre-rendered video configured for this camera")
    return FileResponse(path, media_type="video/mp4", headers={"Cache-Control": "public, max-age=3600"})


@router.get(
    "/{camera_id}/stream",
    response_class=StreamingResponse,
    responses={200: {"content": {"multipart/x-mixed-replace": {}}}},
)
async def stream(
    camera_id: str,
    request: Request,
    annotated: bool = True,
    ctx: AppContext = Depends(get_ctx),
    db: Session = Depends(get_db),
    _: User = Depends(any_user),
) -> StreamingResponse:
    camera = _get(db, camera_id)
    period = 1.0 / max(1.0, min(camera.target_fps, 15.0))

    async def frames():
        last = None
        while not await request.is_disconnected():
            pipeline = ctx.camera_service.get(camera_id)
            jpeg = pipeline.latest_jpeg(annotated) if pipeline else None
            if jpeg is not None and jpeg is not last:
                last = jpeg
                yield (
                    b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                    + str(len(jpeg)).encode()
                    + b"\r\n\r\n"
                    + jpeg
                    + b"\r\n"
                )
            await asyncio.sleep(period)

    return StreamingResponse(frames(), media_type="multipart/x-mixed-replace; boundary=frame")
