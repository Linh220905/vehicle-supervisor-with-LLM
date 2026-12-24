"""ROI drawing needs a frame even when no live pipeline runs (static demo mode, camera not started)."""

from pathlib import Path

import cv2
import numpy as np

from backend.tests.test_camera_uploads import make_video


def _jpeg_size(content: bytes) -> tuple[int, int]:
    img = cv2.imdecode(np.frombuffer(content, np.uint8), cv2.IMREAD_COLOR)
    return img.shape[1], img.shape[0]


def test_video_camera_gives_a_still_frame_without_a_running_pipeline(client, admin, tmp_path):
    # Arrange
    video = make_video(tmp_path / "junction.mp4", frames=20, size=(64, 48))
    camera = client.post(
        "/api/cameras", json={"name": "still", "source_type": "video_file", "uri": str(video)}, headers=admin
    ).json()

    # Act: nobody started the preview
    snap = client.get(f"/api/cameras/{camera['id']}/snapshot.jpg?annotated=false", headers=admin)

    # Assert
    assert snap.status_code == 200, snap.text
    assert snap.headers["content-type"] == "image/jpeg" and snap.content[:2] == b"\xff\xd8"
    assert _jpeg_size(snap.content) == (64, 48)


def test_stabilised_camera_gives_its_reference_image(client, admin, tmp_path):
    # The ROIs of a hand-held camera are drawn on its stabiliser reference, so that is the frame to show.
    video = make_video(tmp_path / "shaky.mp4", size=(64, 48))
    reference = tmp_path / "ref.jpg"
    cv2.imwrite(str(reference), np.full((96, 128, 3), 200, np.uint8))
    camera = client.post(
        "/api/cameras",
        json={
            "name": "shaky",
            "source_type": "video_file",
            "uri": str(video),
            "detector_options": {"stabilize": str(reference)},
        },
        headers=admin,
    ).json()

    snap = client.get(f"/api/cameras/{camera['id']}/snapshot.jpg?annotated=false", headers=admin)

    assert snap.status_code == 200 and _jpeg_size(snap.content) == (128, 96)


def test_unreadable_video_still_reports_no_frame(client, admin, tmp_path):
    missing = Path(tmp_path / "gone.mp4")
    missing.write_bytes(b"not a video")
    camera = client.post(
        "/api/cameras", json={"name": "broken", "source_type": "video_file", "uri": str(missing)}, headers=admin
    ).json()

    snap = client.get(f"/api/cameras/{camera['id']}/snapshot.jpg", headers=admin)

    assert snap.status_code == 409
