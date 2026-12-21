"""BM-01 gateway quick checks: photos go to the measurement service in memory and are never stored."""
from sqlmodel import Session, select

from app import measurement_client
from app.db import engine
from app.models import SizeRecommendation

from .conftest import STORE_ORIGIN
from .test_recommendation import ERRORS, session_id  # noqa: F401  (fixture)

JPEG = b"\xff\xd8\xff\xe0fake-jpeg-bytes"


def post(client, key, token, sid, files):
    return client.post(f"/v1/widget/recommendation/photo?key={key}",
                       data={"consent_token": token, "session_id": sid}, files=files, headers={"Origin": STORE_ORIGIN})


def test_photos_are_passed_through_and_not_stored(client, live_key, consent_token, session_id, monkeypatch):  # noqa: F811
    seen = {}

    def fake(height_cm, weight_kg, age_bracket, gender, front, side):
        seen.update(front=front, side=side, height=height_cm)
        return measurement_client.Estimate({"chest": 88.0, "waist": 70.0, "hip": 95.0, "shoulder": 37.0}, ERRORS,
                                           "photo_front_side", "bm01-test", False, True, None)
    monkeypatch.setattr(measurement_client, "measure", fake)
    r = post(client, live_key, consent_token, session_id,
             {"front": ("f.jpg", JPEG, "image/jpeg"), "side": ("s.jpg", JPEG + b"2", "image/jpeg")})
    assert r.status_code == 200, r.text
    assert r.json()["method"] == "photo_front_side" and r.json()["photo_used"] is True
    assert seen == {"front": JPEG, "side": JPEG + b"2", "height": 162}
    with Session(engine) as db:
        rec = db.exec(select(SizeRecommendation)).one()
        assert rec.method == "photo_front_side"
        assert not any(isinstance(v, bytes) for v in rec.model_dump().values())  # only numbers and labels kept


def test_fallback_note_and_bad_uploads(client, live_key, consent_token, session_id, monkeypatch):  # noqa: F811
    def fallback(*args):
        return measurement_client.Estimate({"chest": 88.0, "waist": 70.0, "hip": 95.0, "shoulder": 37.0}, ERRORS,
                                           "profile_fallback", "bm07", False, False, "We couldn’t open that photo.")
    monkeypatch.setattr(measurement_client, "measure", fallback)
    r = post(client, live_key, consent_token, session_id, {"front": ("f.jpg", JPEG, "image/jpeg")})
    assert r.json()["photo_used"] is False and r.json()["photo_note"] == "We couldn’t open that photo."
    assert post(client, live_key, consent_token, session_id,
                {"front": ("f.gif", b"GIF89a", "image/gif")}).status_code == 415
    big = b"0" * (5 * 1024 * 1024 + 1)
    assert post(client, live_key, consent_token, session_id,
                {"front": ("f.jpg", big, "image/jpeg")}).status_code == 413
    assert post(client, live_key, "wrong", session_id, {"front": ("f.jpg", JPEG, "image/jpeg")}).status_code == 401
