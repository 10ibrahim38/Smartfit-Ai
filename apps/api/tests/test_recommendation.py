"""BM-02 size recommendation: matching rules and the widget endpoint (measurement service replaced by a stub)."""
import pytest

from app import measurement_client
from app.matching import match_size
from app.models import FabricStretch, FitPreference, SizeChartRow

from .conftest import STORE_ORIGIN, auth

ERRORS = {"chest": 2.7, "waist": 3.3, "hip": 2.1, "shoulder": 1.1}
SPEC = [("XS", 78, 82, 84, 88), ("S", 82, 86, 88, 92), ("M", 86, 91, 92, 97), ("L", 91, 97, 97, 103)]
ROWS = [SizeChartRow(position=i, label=lb, chest_min=c0, chest_max=c1, hip_min=h0, hip_max=h1)
        for i, (lb, c0, c1, h0, h1) in enumerate(SPEC)]


def body(chest, hip):
    return {"chest": chest, "waist": 72.0, "hip": hip, "shoulder": 37.0}


def test_middle_of_a_size():
    m = match_size(body(88.5, 94.5), ERRORS, ROWS, FitPreference.REGULAR, FabricStretch.LOW)
    assert m is not None and m.size == "M" and "inside this brand’s M range (86–91 cm)" in m.reason


def test_fit_preference_moves_a_boundary_case():
    slim = match_size(body(91, 97), ERRORS, ROWS, FitPreference.SLIM, FabricStretch.NONE)
    loose = match_size(body(91, 97), ERRORS, ROWS, FitPreference.LOOSE, FabricStretch.NONE)
    assert slim is not None and loose is not None
    assert slim.size == "M" and loose.size == "L" and "loose fit" in loose.reason


def test_outside_the_chart_gets_closest_size_and_low_confidence():
    small = match_size(body(70, 78), ERRORS, ROWS, FitPreference.REGULAR, FabricStretch.LOW)
    assert small is not None and small.size == "XS" and small.level == "Low" and "smallest size" in small.reason


def test_outside_training_range_caps_confidence():
    m = match_size(body(88.5, 94.5), ERRORS, ROWS, FitPreference.REGULAR, FabricStretch.LOW, True)
    assert m is not None and m.confidence <= 60


# ---------------------------------------------------------------- endpoint
@pytest.fixture
def stub_estimate(monkeypatch):
    def fake(height_cm, weight_kg, age_bracket, gender):
        return measurement_client.Estimate({"chest": 88.5, "waist": 71.0, "hip": 94.5, "shoulder": 37.0},
                                           ERRORS, "no_photo_model", "test", False)
    monkeypatch.setattr(measurement_client, "estimate", fake)


@pytest.fixture
def session_id(client, live_key, consent_token):
    profile = {"consent_token": consent_token, "height_cm": 162, "weight_kg": 58, "age_bracket": "25-34",
               "gender": "FEMALE", "fit_preference": "REGULAR"}
    r = client.post(f"/v1/widget/sessions?key={live_key}", json=profile, headers={"Origin": STORE_ORIGIN})
    assert r.status_code == 201
    return r.json()["session_id"]


def recommend(client, key, token, sid, **extra):
    payload = {"consent_token": token, "session_id": sid, **extra}
    return client.post(f"/v1/widget/recommendation?key={key}", json=payload, headers={"Origin": STORE_ORIGIN})


def test_recommendation_with_chart(client, store, live_key, consent_token, session_id, stub_estimate):
    chart = {"name": "Tops", "chart_type": "ADULT", "unit": "CM",
             "rows": [{"label": lb, "chest_min": c0, "chest_max": c1, "hip_min": h0, "hip_max": h1}
                      for lb, c0, c1, h0, h1 in SPEC]}
    assert client.post(f"/v1/stores/{store['id']}/size-charts", json=chart, headers=auth()).status_code == 201
    r = recommend(client, live_key, consent_token, session_id)
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["size"] == "M" and out["chart_name"] == "Tops" and 1 <= out["confidence"] <= 99
    assert out["measurements"]["chest_cm"] == 88.5 and out["typical_error_cm"] == 4


def test_no_chart_returns_measurements_only(client, live_key, consent_token, session_id, stub_estimate):
    r = recommend(client, live_key, consent_token, session_id)
    assert r.status_code == 200 and r.json()["size"] is None and "hasn’t added a size chart" in r.json()["reason"]


def test_wrong_token_or_service_down(client, live_key, consent_token, session_id, monkeypatch):
    assert recommend(client, live_key, "wrong-token", session_id).status_code == 401

    def down(*args):
        raise measurement_client.MeasurementUnavailable("down")
    monkeypatch.setattr(measurement_client, "estimate", down)
    assert recommend(client, live_key, consent_token, session_id).status_code == 503
