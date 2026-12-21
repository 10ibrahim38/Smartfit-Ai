"""The MediaPipe pose model used by BM-01 photo measuring (Apache-2.0, ~9 MB, not stored in git).

It is downloaded once (the Dockerfile does this at build time) and checked against a fixed SHA-256, so the service
never runs a model that has changed without us knowing. Run `python -m app.pose_model` to fetch it locally.
"""
import hashlib
import urllib.request
from pathlib import Path

URL = ("https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/"
       "pose_landmarker_full.task")
SHA256 = "5134a3aad27a58b93da0088d431f366da362b44e3ccfbe3462b3827a839011b1"
PATH = Path(__file__).resolve().parent.parent / "model" / "pose_landmarker_full.task"


def _ok(path: Path) -> bool:
    return path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == SHA256


def ensure() -> Path:
    if _ok(PATH):
        return PATH
    tmp = PATH.with_suffix(".download")
    urllib.request.urlretrieve(URL, tmp)  # noqa: S310 (fixed https URL)
    if not _ok(tmp):
        tmp.unlink(missing_ok=True)
        raise RuntimeError("Pose model download failed its SHA-256 check")
    tmp.replace(PATH)
    return PATH


if __name__ == "__main__":
    print(ensure())
