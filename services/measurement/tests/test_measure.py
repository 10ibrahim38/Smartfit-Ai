"""BM-01 quick checks: photo problems fall back to the profile estimate; oversized photos are refused."""
import cv2
import numpy as np
from fastapi.testclient import TestClient

from app.main import app

PROFILE = {"height_cm": "175", "weight_kg": "72", "age_bracket": "25-34", "gender": "MALE"}


def jpeg(img: np.ndarray) -> bytes:
    return cv2.imencode(".jpg", img)[1].tobytes()


def test_unreadable_photo_falls_back():
    with TestClient(app) as c:
        r = c.post("/v1/measure", data=PROFILE, files={"front": ("f.jpg", b"not an image", "image/jpeg")})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["method"] == "profile_fallback" and body["photo_used"] is False
    assert body["photo_note"] and body["photo_note_code"].startswith("front:") and body["measurements"]["chest_cm"] > 0


def test_photo_without_person_falls_back():
    with TestClient(app) as c:
        blank = jpeg(np.full((800, 600, 3), 200, np.uint8))
        r = c.post("/v1/measure", data=PROFILE, files={"front": ("f.jpg", blank, "image/jpeg")})
    assert r.json()["method"] == "profile_fallback"
    assert "person" in r.json()["photo_note"] and r.json()["photo_note_code"] == "front:no_person"


def test_large_photo_is_refused():
    with TestClient(app) as c:
        r = c.post("/v1/measure", data=PROFILE, files={"front": ("f.jpg", b"0" * (5 * 1024 * 1024 + 1), "image/jpeg")})
    assert r.status_code == 413


def test_profile_limits_apply():
    with TestClient(app) as c:
        r = c.post("/v1/measure", data={**PROFILE, "height_cm": "300"}, files={"front": ("f.jpg", b"x", "image/jpeg")})
    assert r.status_code == 422
