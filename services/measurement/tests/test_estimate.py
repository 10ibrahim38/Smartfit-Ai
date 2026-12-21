"""BM-07 quick checks: plausible estimates, input limits, and the 'outside training data' flag."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
WOMAN = {"height_cm": 162, "weight_kg": 58, "age_bracket": "25-34", "gender": "FEMALE"}


def post(**changes):
    return client.post("/v1/estimate", json={**WOMAN, **changes})


def test_estimate_is_plausible():
    r = post()
    assert r.status_code == 200, r.text
    m = r.json()["measurements"]
    assert 78 <= m["chest_cm"] <= 95 and 65 <= m["waist_cm"] <= 85
    assert 88 <= m["hip_cm"] <= 105 and 32 <= m["shoulder_cm"] <= 40
    body = r.json()
    assert body["method"] == "no_photo_model" and not body["outside_training_range"]
    assert set(body["expected_error_cm"]) == {"chest", "waist", "hip", "shoulder"}


def test_heavier_means_larger_waist():
    assert post(weight_kg=80).json()["measurements"]["waist_cm"] > post().json()["measurements"]["waist_cm"]


def test_prefer_not_to_say_is_between_female_and_male():
    f = post().json()["measurements"]["shoulder_cm"]
    m = post(gender="MALE").json()["measurements"]["shoulder_cm"]
    p = post(gender="PREFER_NOT_TO_SAY").json()["measurements"]["shoulder_cm"]
    assert min(f, m) <= p <= max(f, m)


def test_limits_and_training_range():
    assert post(height_cm=119).status_code == 422
    assert post(weight_kg=201).status_code == 422
    assert post(age_bracket="16-17").status_code == 422
    assert post(height_cm=130).json()["outside_training_range"] is True
