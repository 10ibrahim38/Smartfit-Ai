"""WG-06 quick checks: on another product page the shopper's latest measurements are matched against that page's
chart, without measuring again, and only within the visit time limit."""
from datetime import timedelta

from sqlmodel import Session, select

from app import config, measurement_client
from app.db import engine
from app.models import ConsentRecord

from .conftest import STORE_ORIGIN, auth
from .test_recommendation import ERRORS, SPEC, session_id, stub_estimate  # noqa: F401  (fixtures)

JPEG = b"\xff\xd8\xff\xe0fake-jpeg-bytes"


def again(client, key, token, sid, lang="en", **extra):
    return client.post(f"/v1/widget/recommendation/again?key={key}",
                       json={"consent_token": token, "session_id": sid, **extra},
                       headers={"Origin": STORE_ORIGIN, "Accept-Language": lang})


def add_chart(client, store, name, shift=0):
    chart = {"name": name, "chart_type": "ADULT", "unit": "CM",
             "rows": [{"label": lb, "chest_min": c0 + shift, "chest_max": c1 + shift, "hip_min": h0 + shift,
                       "hip_max": h1 + shift} for lb, c0, c1, h0, h1 in SPEC]}
    r = client.post(f"/v1/stores/{store['id']}/size-charts", json=chart, headers=auth())
    assert r.status_code == 201
    return r.json()["id"]


def test_second_product_uses_its_own_chart(client, store, live_key, consent_token, session_id,  # noqa: F811
                                           monkeypatch):
    shirts = add_chart(client, store, "Shirts")
    kurtas = add_chart(client, store, "Kurtas", shift=-5)  # ranges 5 cm smaller: the same body needs one size up
    calls = []

    def fake(*args):
        calls.append(args)
        return measurement_client.Estimate({"chest": 88.5, "waist": 71.0, "hip": 94.5, "shoulder": 37.0}, ERRORS,
                                           "photo_front", "bm01-test", False, True, None)
    monkeypatch.setattr(measurement_client, "measure", fake)
    first = client.post(f"/v1/widget/recommendation/photo?key={live_key}",
                        data={"consent_token": consent_token, "session_id": session_id, "chart_id": shirts},
                        files={"front": ("f.jpg", JPEG, "image/jpeg")}, headers={"Origin": STORE_ORIGIN}).json()
    assert first["size"] == "M" and first["method"] == "photo_front"

    second = again(client, live_key, consent_token, session_id, chart_id=kurtas).json()
    assert len(calls) == 1  # nothing measured again
    assert second["chart_name"] == "Kurtas" and second["size"] == "L"
    assert second["method"] == "photo_front" and second["photo_used"] is True
    assert second["measurements"] == first["measurements"]
    assert second["typical_error_cm"] == first["typical_error_cm"] and "ur" in second["texts"]


def test_needs_a_result_and_the_right_shopper(client, store, live_key, consent_token, session_id,  # noqa: F811
                                              stub_estimate):  # noqa: F811
    r = again(client, live_key, consent_token, session_id)
    assert r.status_code == 404 and r.json()["detail"] == "No measurements for this visit yet."
    assert again(client, live_key, consent_token, session_id, lang="ur").json()["detail"].startswith("اس وزٹ")
    client.post(f"/v1/widget/recommendation?key={live_key}",
                json={"consent_token": consent_token, "session_id": session_id}, headers={"Origin": STORE_ORIGIN})
    assert again(client, live_key, consent_token, session_id).status_code == 200
    assert again(client, live_key, "wrong-token", session_id).status_code == 401


def test_visit_time_limit(client, store, live_key, consent_token, session_id, stub_estimate):  # noqa: F811
    client.post(f"/v1/widget/recommendation?key={live_key}",
                json={"consent_token": consent_token, "session_id": session_id}, headers={"Origin": STORE_ORIGIN})
    with Session(engine) as db:
        consent = db.exec(select(ConsentRecord).where(ConsentRecord.consent_token == consent_token)).one()
        consent.accepted_at = consent.accepted_at - timedelta(hours=config.VISIT_HOURS, minutes=1)
        db.add(consent)
        db.commit()
    r = again(client, live_key, consent_token, session_id)
    assert r.status_code == 401 and "restart from the 18+ check" in r.json()["detail"]
