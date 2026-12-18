"""Video upload (POST /api/cameras/videos) and network camera links."""

import time
from pathlib import Path

import cv2
import numpy as np


def make_video(path: Path, frames: int = 12, size=(64, 48)) -> Path:
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10, size)
    for i in range(frames):
        frame = np.zeros((size[1], size[0], 3), np.uint8)
        frame[:, : (i * 5) % size[0]] = (0, 255, 0)
        writer.write(frame)
    writer.release()
    return path


def upload(client, headers, name: str, data: bytes):
    return client.post("/api/cameras/videos", files={"file": (name, data, "video/mp4")}, headers=headers)


def uploads_dir(settings) -> Path:
    return Path(settings.videos_dir) / "uploads"


def test_upload_video_then_use_it_as_a_camera(client, admin, settings, tmp_path):
    data = make_video(tmp_path / "junction.mp4").read_bytes()
    response = upload(client, admin, "Ngã tư Lê Duẩn.mp4", data)
    assert response.status_code == 201, response.text
    body = response.json()
    stored = Path(body["uri"])
    assert stored.parent == uploads_dir(settings).resolve() and stored.read_bytes() == data
    assert stored.suffix == ".mp4" and stored.name.isascii()
    assert (body["width"], body["height"], body["size_bytes"]) == (64, 48, len(data))
    assert body["filename"] == "Ngã tư Lê Duẩn.mp4" and body["duration_seconds"] > 0

    camera = client.post(
        "/api/cameras", json={"name": "uploaded", "source_type": "video_file", "uri": body["uri"]}, headers=admin
    ).json()
    assert client.post(f"/api/cameras/{camera['id']}/preview/start", headers=admin).status_code == 200
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        if client.get(f"/api/cameras/{camera['id']}/snapshot.jpg", headers=admin).status_code == 200:
            break
        time.sleep(0.05)
    else:
        raise AssertionError("uploaded video produced no frame")
    client.post(f"/api/cameras/{camera['id']}/preview/stop", headers=admin)


def test_upload_rejects_other_file_types_and_undecodable_videos(client, admin, settings):
    response = upload(client, admin, "run.exe", b"MZ\x90\x00")
    assert response.status_code == 400 and response.json()["error"]["code"] == "VIDEO_TYPE_NOT_ALLOWED"
    response = upload(client, admin, "fake.mp4", b"this is not a video" * 100)
    assert response.status_code == 400 and response.json()["error"]["code"] == "VIDEO_UNREADABLE"
    response = upload(client, admin, "empty.mp4", b"")
    assert response.status_code == 400 and response.json()["error"]["code"] == "VIDEO_EMPTY"
    folder = uploads_dir(settings)
    assert not folder.exists() or not any(folder.iterdir()), "rejected uploads must not stay on disk"


def test_upload_size_limit(client, admin, settings, tmp_path):
    client.app.state.ctx.settings.max_upload_mb = 0
    response = upload(client, admin, "big.mp4", make_video(tmp_path / "big.mp4").read_bytes())
    assert response.status_code == 413 and response.json()["error"]["code"] == "VIDEO_TOO_LARGE"
    folder = uploads_dir(settings)
    assert not folder.exists() or not any(folder.iterdir())


def test_upload_file_name_cannot_escape_the_upload_folder(client, admin, settings, tmp_path):
    data = make_video(tmp_path / "v.mp4").read_bytes()
    for name in ("../../evil.mp4", "..\\..\\evil.mp4", "C:\\Windows\\evil.mp4", "/etc/evil.mp4"):
        response = upload(client, admin, name, data)
        assert response.status_code == 201, (name, response.text)
        assert Path(response.json()["uri"]).parent == uploads_dir(settings).resolve()
    assert not (tmp_path / "evil.mp4").exists()


def test_only_admins_upload(client, make_user, tmp_path):
    data = make_video(tmp_path / "v.mp4").read_bytes()
    for role in ("operator", "viewer"):
        assert upload(client, make_user(role), "v.mp4", data).status_code == 403
    assert client.post("/api/cameras/videos", files={"file": ("v.mp4", data)}).status_code == 401


def test_network_camera_links(client, admin):
    for uri in (
        "rtsp://user:pass@192.168.1.10:554/stream1",
        "rtsps://cam.example/live",
        "http://192.168.1.20:8080/video.mjpg",
        "https://example.com/live/index.m3u8",
    ):
        response = client.post("/api/cameras", json={"name": "net", "source_type": "rtsp", "uri": uri}, headers=admin)
        assert response.status_code == 201, (uri, response.text)
    for uri in ("file:///etc/passwd", "C:/videos/a.mp4", "ftp://cam/x", "javascript:alert(1)"):
        response = client.post("/api/cameras", json={"name": "net", "source_type": "rtsp", "uri": uri}, headers=admin)
        assert response.status_code == 400 and response.json()["error"]["code"] == "CAMERA_URI_INVALID", uri
