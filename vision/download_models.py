"""Download the YOLO weights from the GitHub Release (they are not stored in git).

    python -m vision.download_models          # the default model (yolo12m_street_v6.pt)
    python -m vision.download_models --all    # all models of the release

Files go to models/. A file already there with the right SHA-256 is kept; a missing or corrupted one is
downloaded to a temporary file, verified, then moved into place (never a half-written .pt).
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import tempfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = REPO_ROOT / "models"
RELEASE_URL = "https://github.com/Linh220905/vehicle-supervisor-with-LLM-/releases/download/models-v1"


@dataclass(frozen=True)
class ModelFile:
    name: str
    sha256: str
    size: int


MODELS: dict[str, ModelFile] = {
    m.name: m
    for m in (
        ModelFile("yolo12m_street_v6.pt", "683861df520479f3c65b8749a26c0e00c1137e1daa5353b26c0b661e6f586182", 40834862),
        ModelFile("yolo12m_street_v5.pt", "e400d5ba97f1395659dcb39dc526312feada731bc86c10179915a178a84e59d7", 40834158),
        ModelFile("traffic_best.pt", "fcdf8fba1c3bf42ef7b231554e4c706b608d4915e6281a03a94178b8238e78e6", 19191450),
    )
}
DEFAULT = "yolo12m_street_v6.pt"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(model: ModelFile, dest_dir: Path = MODELS_DIR, base_url: str = RELEASE_URL, timeout: float = 60) -> str:
    """Make dest_dir/<name> the verified file: "present" or "downloaded"; ValueError on a bad checksum."""
    target = dest_dir / model.name
    if target.exists() and _sha256(target) == model.sha256:
        return "present"
    dest_dir.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{model.name}.", suffix=".part", dir=dest_dir)
    tmp = Path(tmp_name)
    try:
        with open(fd, "wb") as out, urllib.request.urlopen(f"{base_url}/{model.name}", timeout=timeout) as resp:
            shutil.copyfileobj(resp, out, 1 << 20)
        actual = _sha256(tmp)
        if actual != model.sha256:
            raise ValueError(f"{model.name}: checksum mismatch (got {actual[:12]}…, expected {model.sha256[:12]}…)")
        tmp.replace(target)
    finally:
        tmp.unlink(missing_ok=True)
    return "downloaded"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all", action="store_true", help="every model of the release, not only the default")
    ap.add_argument("--dest", type=Path, default=MODELS_DIR)
    a = ap.parse_args()
    for name in MODELS if a.all else [DEFAULT]:
        model = MODELS[name]
        print(f"{name} ({model.size / 1e6:.0f} MB): {download(model, a.dest)}")


if __name__ == "__main__":
    main()
