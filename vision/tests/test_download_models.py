"""Model weights download from the GitHub Release (vision/download_models.py), against a local HTTP server."""

import hashlib
import threading
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler

import pytest

from vision.download_models import ModelFile, download


@pytest.fixture
def server(tmp_path):
    root = tmp_path / "release"
    root.mkdir()
    handler = partial(SimpleHTTPRequestHandler, directory=str(root))
    handler.log_message = lambda *a, **k: None  # type: ignore[attr-defined]
    httpd = HTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield root, f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()


def _publish(root, name: str, data: bytes) -> ModelFile:
    (root / name).write_bytes(data)
    return ModelFile(name, hashlib.sha256(data).hexdigest(), len(data))


def test_downloads_and_verifies_a_missing_model(server, tmp_path):
    # Arrange
    root, base = server
    model = _publish(root, "m.pt", b"weights" * 1000)
    dest = tmp_path / "models"

    # Act
    status = download(model, dest, base_url=base)

    # Assert
    assert status == "downloaded"
    assert (dest / "m.pt").read_bytes() == b"weights" * 1000
    assert not list(dest.glob("*.part"))  # no temporary file left behind


def test_skips_a_model_that_is_already_there_and_valid(server, tmp_path):
    root, base = server
    model = _publish(root, "m.pt", b"abc")
    dest = tmp_path / "models"
    dest.mkdir()
    (dest / "m.pt").write_bytes(b"abc")

    assert download(model, dest, base_url=base) == "present"


def test_replaces_a_corrupted_local_file(server, tmp_path):
    root, base = server
    model = _publish(root, "m.pt", b"good weights")
    dest = tmp_path / "models"
    dest.mkdir()
    (dest / "m.pt").write_bytes(b"truncated")

    assert download(model, dest, base_url=base) == "downloaded"
    assert (dest / "m.pt").read_bytes() == b"good weights"


def test_a_checksum_mismatch_is_rejected_and_nothing_is_kept(server, tmp_path):
    root, base = server
    (root / "m.pt").write_bytes(b"tampered")
    model = ModelFile("m.pt", hashlib.sha256(b"expected").hexdigest(), 8)
    dest = tmp_path / "models"

    with pytest.raises(ValueError, match="checksum"):
        download(model, dest, base_url=base)
    assert not (dest / "m.pt").exists() and not list(dest.glob("*.part"))


def test_the_release_manifest_matches_the_default_detector():
    from vision.custom_detector import MODEL_CANDIDATES
    from vision.download_models import DEFAULT, MODELS

    assert DEFAULT == MODEL_CANDIDATES[0].name  # the detector's first choice is what a plain download fetches
    assert {p.name for p in MODEL_CANDIDATES} <= set(MODELS)
    assert all(len(m.sha256) == 64 and m.size > 1_000_000 for m in MODELS.values())
