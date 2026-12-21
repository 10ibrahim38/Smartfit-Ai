"""AM-07: rotate a key with a 24-hour grace period, or revoke it immediately."""
import uuid
from datetime import datetime, timedelta, timezone

from sqlmodel import Session

from app.db import engine
from app.models import ApiKey

from .conftest import STORE_ORIGIN, auth


def widget_config(client, raw_key):
    return client.get(f"/v1/widget/config?key={raw_key}", headers={"Origin": STORE_ORIGIN}).status_code


def first_key_id(client, store):
    return client.get(f"/v1/stores/{store['id']}/keys", headers=auth()).json()[0]["id"]


def test_rotate_keeps_old_key_working_for_24_hours(client, store, live_key):
    key_id = first_key_id(client, store)
    r = client.post(f"/v1/stores/{store['id']}/keys/{key_id}/rotate", headers=auth())
    assert r.status_code == 201, r.text
    new = r.json()
    assert new["key_type"] == "TEST" and new["status"] == "active" and new["raw_key"] != live_key
    left = datetime.fromisoformat(new["old_key_expires_at"]) - datetime.now(timezone.utc)
    assert timedelta(hours=23, minutes=59) < left <= timedelta(hours=24)

    # Both keys work during the grace period; the old one is listed as "expiring" and cannot be rotated again.
    assert widget_config(client, live_key) == 200 and widget_config(client, new["raw_key"]) == 200
    statuses = {k["id"]: k["status"] for k in client.get(f"/v1/stores/{store['id']}/keys", headers=auth()).json()}
    assert statuses == {key_id: "expiring", new["id"]: "active"}
    assert client.post(f"/v1/stores/{store['id']}/keys/{key_id}/rotate", headers=auth()).status_code == 409

    # After the grace period the old key is rejected.
    with Session(engine) as db:
        old = db.get(ApiKey, uuid.UUID(key_id))
        assert old is not None
        old.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.add(old)
        db.commit()
    assert widget_config(client, live_key) == 401 and widget_config(client, new["raw_key"]) == 200
    assert client.get("/v1/stores/overview", headers=auth()).json()["active_keys"] == 1


def test_revoke_blocks_immediately(client, store, live_key):
    key_id = first_key_id(client, store)
    r = client.post(f"/v1/stores/{store['id']}/keys/{key_id}/revoke", headers=auth())
    assert r.status_code == 200 and r.json()["status"] == "revoked"
    assert widget_config(client, live_key) == 401
    assert client.post(f"/v1/stores/{store['id']}/keys/{key_id}/revoke", headers=auth()).status_code == 200
    assert client.post(f"/v1/stores/{store['id']}/keys/{key_id}/rotate", headers=auth()).status_code == 409


def test_other_merchant_cannot_touch_the_key(client, store, live_key):
    key_id = first_key_id(client, store)
    other = auth("intruder", "x@other.example")
    client.post("/v1/merchants/register", json={"business_name": "Other"}, headers=other)
    for action in ("rotate", "revoke"):
        assert client.post(f"/v1/stores/{store['id']}/keys/{key_id}/{action}", headers=other).status_code == 404
    assert widget_config(client, live_key) == 200
