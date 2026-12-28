"""WG-05 quick checks: the gateway answers the widget in Urdu when asked, and always sends both languages."""
from app import i18n
from app.matching import match_size
from app.models import FabricStretch, FitPreference

from .conftest import STORE_ORIGIN, auth
from .test_recommendation import ERRORS, ROWS, SPEC, body, session_id, stub_estimate  # noqa: F401

UR = {"Origin": STORE_ORIGIN, "Accept-Language": "ur-PK,ur;q=0.9,en;q=0.8"}


def test_language_from_header():
    assert i18n.lang_of("ur") == "ur" and i18n.lang_of("ur-PK,en;q=0.5") == "ur"
    assert i18n.lang_of("en-GB,ur;q=0.5") == "en" and i18n.lang_of(None) == "en"


def test_reasons_come_in_both_languages():
    m = match_size(body(91, 97), ERRORS, ROWS, FitPreference.LOOSE, FabricStretch.NONE)
    assert m is not None and m.size == "L"
    assert "loose fit" in m.reason
    assert "ڈھیلی فٹنگ" in m.reason_ur and "L" in m.reason_ur and "سینٹی میٹر" in m.reason_ur
    small = match_size(body(70, 78), ERRORS, ROWS, FitPreference.REGULAR, FabricStretch.LOW)
    assert small is not None and "سب سے چھوٹے سائز XS" in small.reason_ur.replace("\u2066", "").replace("\u2069", "")


def test_recommendation_in_urdu(client, store, live_key, consent_token, session_id, stub_estimate):  # noqa: F811
    chart = {"name": "Tops", "chart_type": "ADULT", "unit": "CM",
             "rows": [{"label": lb, "chest_min": c0, "chest_max": c1, "hip_min": h0, "hip_max": h1}
                      for lb, c0, c1, h0, h1 in SPEC]}
    assert client.post(f"/v1/stores/{store['id']}/size-charts", json=chart, headers=auth()).status_code == 201
    r = client.post(f"/v1/widget/recommendation?key={live_key}",
                    json={"consent_token": consent_token, "session_id": session_id}, headers=UR)
    out = r.json()
    assert r.status_code == 200 and out["size"] == "M"
    assert out["reason"] == out["texts"]["ur"]["reason"] and "سائز \u2066M\u2069" in out["reason"]
    assert "inside this brand’s M range" in out["texts"]["en"]["reason"]


def test_no_chart_message_in_urdu(client, live_key, consent_token, session_id, stub_estimate):  # noqa: F811
    r = client.post(f"/v1/widget/recommendation?key={live_key}",
                    json={"consent_token": consent_token, "session_id": session_id}, headers=UR)
    assert r.json()["reason"] == i18n.NO_CHART_UR


def test_errors_in_urdu(client, live_key):
    r = client.post(f"/v1/widget/consent?key={live_key}", json={"age_confirmed": False, "policy_version": "2026-11"},
                    headers=UR)
    assert r.status_code == 422 and r.json()["detail"] == i18n.ERRORS_UR["Only adults (18+) can give consent."]
    r = client.post(f"/v1/widget/consent?key={live_key}", json={"age_confirmed": False, "policy_version": "2026-11"},
                    headers={"Origin": STORE_ORIGIN})
    assert r.json()["detail"] == "Only adults (18+) can give consent."
    # Dashboard (merchant) errors stay in English.
    assert client.get("/v1/merchants/me", headers={**auth("nobody", "n@x.example"), "Accept-Language": "ur"}
                      ).json()["detail"] == "Merchant account not registered."


def test_photo_notes_in_urdu():
    assert i18n.photo_note_ur("front:no_person", "x") == "تصویر میں کوئی فرد نظر نہیں آیا۔"
    assert i18n.photo_note_ur("side:not_side", "x").startswith("ہم نے صرف آپ کی سامنے کی تصویر")
    assert i18n.photo_note_ur("disagree", "x") == i18n.DISAGREE_UR
    assert i18n.photo_note_ur("front:new_problem", "English note") == "English note"
    assert i18n.photo_note_ur(None, None) is None


def test_rate_limit_message_in_urdu():
    assert "سیکنڈ" in i18n.too_many(12, "ur") and "12" in i18n.too_many(12, "ur")
