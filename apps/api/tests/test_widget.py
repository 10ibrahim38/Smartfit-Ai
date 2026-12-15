"""WG-01, WG-02, WG-03 — server-side parts of TID8, TID11–TID18 (decision tables DT3, DT6, DT7)."""
import pytest

from .conftest import STORE_ORIGIN, auth

ORIGIN = {"Origin": STORE_ORIGIN}
CONSENT_BODY = {"age_confirmed": True, "policy_version": "2026-11"}


def test_tid11_widget_config_from_allowed_origin(client, live_key):
    r = client.get(f"/v1/widget/config?key={live_key}", headers=ORIGIN)
    assert r.status_code == 200 and r.json()["store_name"] == "Noor & Thread"
    assert r.headers["access-control-allow-origin"] == STORE_ORIGIN


def test_tid8_non_allowed_origin_is_forbidden(client, live_key):
    other = {"Origin": "https://other-shop.example"}
    r = client.get(f"/v1/widget/config?key={live_key}", headers=other)
    assert r.status_code == 403 and "access-control-allow-origin" not in r.headers
    pre = client.options(f"/v1/widget/config?key={live_key}", headers={**other, "Access-Control-Request-Method": "GET"})
    assert pre.status_code == 403


def test_preflight_allowed_origin(client, live_key):
    pre = client.options(f"/v1/widget/consent?key={live_key}",
                         headers={**ORIGIN, "Access-Control-Request-Method": "POST"})
    assert pre.status_code == 204 and pre.headers["access-control-allow-origin"] == STORE_ORIGIN


def test_tid12_missing_or_unknown_key(client, live_key):
    assert client.get("/v1/widget/config", headers=ORIGIN).status_code == 401
    assert client.get("/v1/widget/config?key=pk_test_invalid000", headers=ORIGIN).status_code == 401


def test_removed_domain_is_rejected(client, store, live_key):
    url = f"/v1/stores/{store['id']}/domains"
    domain = client.get(url, headers=auth()).json()[0]
    client.delete(f"{url}/{domain['id']}", headers=auth())
    assert client.get(f"/v1/widget/config?key={live_key}", headers=ORIGIN).status_code == 403


def test_tid15_consent_recorded(client, consent_token):
    assert len(consent_token) >= 24


def test_consent_requires_adult_confirmation(client, live_key):
    body = {**CONSENT_BODY, "age_confirmed": False}
    assert client.post(f"/v1/widget/consent?key={live_key}", json=body, headers=ORIGIN).status_code == 422


def profile(token, **overrides):
    body = {"consent_token": token, "height_cm": 170, "weight_kg": 70, "age_bracket": "25-34",
            "gender": "FEMALE", "fit_preference": "REGULAR"}
    body.update(overrides)
    return body


def new_consent(client, key):
    return client.post(f"/v1/widget/consent?key={key}", json=CONSENT_BODY, headers=ORIGIN).json()["consent_token"]


@pytest.mark.parametrize("h,w", [(120, 35), (220, 200)])
def test_tid16_boundaries_accepted(client, live_key, h, w):
    body = profile(new_consent(client, live_key), height_cm=h, weight_kg=w)
    assert client.post(f"/v1/widget/sessions?key={live_key}", json=body, headers=ORIGIN).status_code == 201


@pytest.mark.parametrize("field,value", [("height_cm", 119), ("height_cm", 221), ("weight_kg", 34), ("weight_kg", 201)])
def test_tid17_just_outside_ranges_rejected(client, consent_token, live_key, field, value):
    body = profile(consent_token, **{field: value})
    assert client.post(f"/v1/widget/sessions?key={live_key}", json=body, headers=ORIGIN).status_code == 422


def test_tid18_missing_field_minor_bracket_invalid_consent(client, consent_token, live_key):
    url = f"/v1/widget/sessions?key={live_key}"
    body = profile(consent_token)
    body.pop("fit_preference")
    assert client.post(url, json=body, headers=ORIGIN).status_code == 422
    assert client.post(url, json=profile(consent_token, age_bracket="13-17"), headers=ORIGIN).status_code == 422
    assert client.post(url, json=profile("invalid-token"), headers=ORIGIN).status_code == 401


def test_one_session_per_consent(client, consent_token, live_key):
    url = f"/v1/widget/sessions?key={live_key}"
    assert client.post(url, json=profile(consent_token), headers=ORIGIN).status_code == 201
    assert client.post(url, json=profile(consent_token), headers=ORIGIN).status_code == 409


def test_session_counts_toward_monthly_quota(client, consent_token, live_key):
    client.post(f"/v1/widget/sessions?key={live_key}", json=profile(consent_token), headers=ORIGIN)
    assert client.get("/v1/stores/overview", headers=auth()).json()["quota_used"] == 1


def test_same_origin_get_uses_referer(client, live_key):
    # Browsers omit Origin on same-origin GETs; the Referer's origin is checked instead.
    ok = client.get(f"/v1/widget/config?key={live_key}", headers={"Referer": STORE_ORIGIN + "/products/linen-shirt"})
    assert ok.status_code == 200
    bad = client.get(f"/v1/widget/config?key={live_key}", headers={"Referer": "https://other-shop.example/p"})
    assert bad.status_code == 403
