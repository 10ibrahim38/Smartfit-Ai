"""AM-01, AM-02, AM-03 — server-side parts of TID1–TID10 (decision tables DT1, DT2, DT4, DT5)."""
from app.security import PREFIX_LEN

from .conftest import STORE_ORIGIN, auth

REGISTER = "/v1/merchants/register"


def test_tid1_register_valid(client):
    r = client.post(REGISTER, json={"business_name": "Noor & Thread"}, headers=auth())
    assert r.status_code == 201
    assert r.json()["business_name"] == "Noor & Thread"


def test_tid2_register_rejects_blank_name_and_duplicate(client, merchant):
    blank = client.post(REGISTER, json={"business_name": "  "}, headers=auth("u2", "a@b.example"))
    assert blank.status_code == 422
    assert client.post(REGISTER, json={"business_name": "Again"}, headers=auth()).status_code == 409


def test_tid4_me_with_valid_token(client, merchant):
    r = client.get("/v1/merchants/me", headers=auth())
    assert r.status_code == 200 and r.json()["email"] == "owner@noorthread.example"


def test_tid5_rejects_missing_or_tampered_token(client, merchant):
    assert client.get("/v1/merchants/me").status_code == 401
    assert client.get("/v1/merchants/me", headers={"Authorization": "Bearer tampered-token"}).status_code == 401


def test_unregistered_user_gets_404(client):
    assert client.get("/v1/merchants/me", headers=auth("new-user", "new@shop.example")).status_code == 404


def test_tid6_store_key_and_domain(client, store):
    k = client.post(f"/v1/stores/{store['id']}/keys", json={"key_type": "TEST"}, headers=auth()).json()
    assert k["raw_key"].startswith("pk_test_") and len(k["raw_key"]) == 40
    listed = client.get(f"/v1/stores/{store['id']}/keys", headers=auth()).json()
    assert "raw_key" not in listed[0] and listed[0]["key_prefix"] == k["raw_key"][:PREFIX_LEN]
    d = client.post(f"/v1/stores/{store['id']}/domains", json={"origin": STORE_ORIGIN + "/"}, headers=auth())
    assert d.status_code == 201 and d.json()["origin"] == STORE_ORIGIN


def test_live_keys_use_live_prefix(client, store):
    k = client.post(f"/v1/stores/{store['id']}/keys", json={"key_type": "LIVE"}, headers=auth()).json()
    assert k["raw_key"].startswith("pk_live_") and k["key_type"] == "LIVE"


def test_tid7_invalid_duplicate_and_unauthenticated_domain(client, store):
    url = f"/v1/stores/{store['id']}/domains"
    assert client.post(url, json={"origin": "noorthread.example"}, headers=auth()).status_code == 422
    assert client.post(url, json={"origin": "https://shop.example/products"}, headers=auth()).status_code == 422
    assert client.post(url, json={"origin": STORE_ORIGIN}, headers=auth()).status_code == 201
    assert client.post(url, json={"origin": STORE_ORIGIN}, headers=auth()).status_code == 409
    assert client.post(url, json={"origin": "https://shop2.example"}).status_code == 401


def test_remove_domain(client, store):
    url = f"/v1/stores/{store['id']}/domains"
    domain = client.post(url, json={"origin": STORE_ORIGIN}, headers=auth()).json()
    assert client.delete(f"{url}/{domain['id']}", headers=auth()).status_code == 204
    assert client.get(url, headers=auth()).json() == []
    assert client.delete(f"{url}/{domain['id']}", headers=auth()).status_code == 404


def test_other_merchant_cannot_touch_store(client, store):
    client.post(REGISTER, json={"business_name": "Other"}, headers=auth("u2", "o@x.example"))
    assert client.get(f"/v1/stores/{store['id']}/keys", headers=auth("u2", "o@x.example")).status_code == 404


def test_tid9_overview_with_store(client, store, live_key):
    r = client.get("/v1/stores/overview", headers=auth()).json()
    assert r["store"]["status"] == "CONNECTED"
    assert "widget.js" in r["embed_snippet"] and live_key[:PREFIX_LEN] in r["embed_snippet"]
    assert r["quota_used"] == 0 and r["quota_limit"] == 1000
    assert r["allowed_domains"] == 1 and r["active_keys"] == 1


def test_tid10_overview_without_store_and_signed_out(client, merchant):
    assert client.get("/v1/stores/overview", headers=auth()).json()["store"] is None
    assert client.get("/v1/stores/overview").status_code == 401
