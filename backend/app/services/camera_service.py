"""Owns the running CameraPipeline objects (one per camera)."""

from __future__ import annotations

import threading
from pathlib import Path

from loguru import logger

from backend.app.errors import ApiError
from backend.app.models import Camera
from vision.pipeline import CameraPipeline
from vision.replay import ReplayObservation
from vision.sources import mock_rois
from vision.types import CameraConfig, RoiConfig


REPO_ROOT = Path(__file__).resolve().parents[3]


def static_video_path(videos_dir: str, camera: Camera) -> Path | None:
    """The pre-rendered YOLO MP4 of a camera (static playback mode), or None."""
    opts = camera.detector_options or {}
    raw = opts.get("static_video")
    if isinstance(raw, str) and raw.strip():
        candidate = Path(raw.strip())
        if not candidate.is_absolute():
            candidate = (Path(videos_dir) / "precomputed" / candidate.name).resolve()
            if not candidate.exists():
                candidate = (REPO_ROOT / raw.strip()).resolve()
        if candidate.is_file():
            return candidate
    if camera.uri:
        fallback = (Path(videos_dir) / "precomputed" / f"{Path(camera.uri).stem}_yolo.mp4").resolve()
        if fallback.is_file():
            return fallback
    return None


def static_replay(videos_dir: str, camera: Camera) -> ReplayObservation | None:
    """Replay of the statistics written next to the pre-rendered MP4 (<name>_yolo.json), or None."""
    video = static_video_path(videos_dir, camera)
    stats = video.with_suffix(".json") if video else None
    if stats is None or not stats.is_file() or not camera.rois:
        return None
    try:
        return ReplayObservation.from_file(camera.id, stats, camera.rois[0].movement_id)
    except (ValueError, OSError) as exc:  # a broken file falls back to the live pipeline path
        logger.warning("Camera {}: cannot replay {}: {}", camera.id, stats, exc)
        return None


def camera_config(camera: Camera) -> CameraConfig:
    return CameraConfig(
        camera_id=camera.id,
        source_type=camera.source_type,  # type: ignore[arg-type]
        uri=camera.uri or (camera.scenario if camera.source_type == "mock" else ""),
        rois=[RoiConfig(r.movement_id, [tuple(p) for p in r.polygon]) for r in camera.rois],
        detector=camera.detector,  # type: ignore[arg-type]
        detector_options=dict(camera.detector_options or {}),
        target_fps=camera.target_fps,
        confidence=camera.confidence,
        anchor=camera.anchor,  # type: ignore[arg-type]
    )


def default_rois(source_type: str, scenario: str) -> list[dict]:
    if source_type != "mock":
        return []
    return [{"movement_id": r.movement_id, "polygon": [list(p) for p in r.polygon]} for r in mock_rois(scenario)]


class CameraService:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._pipelines: dict[str, CameraPipeline] = {}
        self._configs: dict[str, CameraConfig] = {}

    def get(self, camera_id: str) -> CameraPipeline | None:
        with self._lock:
            return self._pipelines.get(camera_id)

    def is_running(self, camera_id: str) -> bool:
        pipeline = self.get(camera_id)
        return bool(pipeline and pipeline.running)

    def start(self, camera: Camera) -> CameraPipeline:
        config = camera_config(camera)
        with self._lock:
            current = self._pipelines.get(camera.id)
            if current and current.running and self._configs.get(camera.id) == config:
                return current
        if current:
            current.stop()
        try:
            pipeline = CameraPipeline(config)
        except NotImplementedError as exc:
            raise ApiError(400, "DETECTOR_NOT_IMPLEMENTED", str(exc)) from exc
        except (FileNotFoundError, RuntimeError, ValueError, ImportError, TypeError) as exc:
            raise ApiError(400, "CAMERA_START_FAILED", f"{type(exc).__name__}: {exc}") from exc
        pipeline.start()
        with self._lock:
            self._pipelines[camera.id] = pipeline
            self._configs[camera.id] = config
        logger.info("Camera {} started ({})", camera.id, camera.source_type)
        return pipeline

    def stop(self, camera_id: str) -> None:
        with self._lock:
            pipeline = self._pipelines.pop(camera_id, None)
            self._configs.pop(camera_id, None)
        if pipeline:
            pipeline.stop()

    def shutdown(self) -> None:
        for camera_id in list(self._pipelines):
            self.stop(camera_id)
