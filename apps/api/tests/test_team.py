"""AM-06 quick checks: invites, the merchandiser role and removing staff."""
import uuid
from datetime import datetime, timedelta, timezone

from sqlmodel import Session

from app import auth
from app.db import engine
from app.models import StoreInvite

from .conftest import auth as owner


def staff(uid="sana", email="sana@noorthread.example"):
    return {"Authorization": f"Bearer dev:{uid}:{email}"}


def invite(client, store, email="sana@noorthread.example"):
    r = client.post(f"/v1/stores/{store['id']}/invites", json={"email": email}, headers=owner())
    assert r.status_code == 201, r.text
    return r.json()


def token_of(created):
    return created["invite_url"].split("#token=", 1)[1]


def join(client, store, uid="sana", email="sana@noorthread.example"):
    created = invite(client, store, email)
    r = client.post("/v1/invites/accept", json={"token": token_of(created)}, headers=staff(uid, email))
    assert r.status_code == 200, r.text
    return r.json()


CHART = {"name": "Women tops", "chart_type": "ADULT", "unit": "CM", "fabric_stretch": "LOW", "ease_cm": 0,
         "rows": [{"label": "S", "chest_min": 80, "chest_max": 88, "waist_min": 62, "waist_max": 70},
                  {"label": "M", "chest_min": 88, "chest_max": 96, "waist_min": 70, "waist_max": 78}]}


def test_invite_link_is_shown_once_and_only_hashed(client, store):
    created = invite(client, store)
    assert "/invite/#token=" in created["invite_url"] and created["status"] == "pending"
    listed = client.get(f"/v1/stores/{store['id']}/invites", headers=owner()).json()
    assert len(listed) == 1 and "invite_url" not in listed[0]
    with Session(engine) as db:
        stored = db.get(StoreInvite, uuid.UUID(created["id"]))
        assert stored is not None and token_of(created) not in stored.token_hash
    preview = client.get(f"/v1/invites/preview?token={token_of(created)}").json()
    assert preview == {"store_name": "Noor & Thread", "email": "sana@noorthread.example", "status": "pending"}


def test_merchandiser_can_edit_charts_but_nothing_else(client, store):
    me = join(client, store)
    assert me["role"] == "MERCHANDISER" and me["store"]["id"] == store["id"] and me["business_name"] == "Noor & Thread"
    sid = store["id"]
    r = client.post(f"/v1/stores/{sid}/size-charts", json=CHART, headers=staff())
    assert r.status_code == 201
    assert client.get(f"/v1/stores/{sid}/size-charts", headers=staff()).status_code == 200
    for method, path in [("GET", "/v1/stores/overview"), ("GET", f"/v1/stores/{sid}/keys"),
                         ("POST", f"/v1/stores/{sid}/keys"), ("GET", f"/v1/stores/{sid}/domains"),
                         ("GET", f"/v1/stores/{sid}/members"), ("GET", f"/v1/stores/{sid}/invites"),
                         ("GET", "/v1/merchants/me")]:
        r = client.request(method, path, headers=staff(), json={"key_type": "TEST"} if method == "POST" else None)
        assert r.status_code == 403, (path, r.status_code)
    assert client.post("/v1/merchants/register", json={"business_name": "Mine"}, headers=staff()).status_code == 409


def test_invite_works_once_and_only_for_the_invited_email(client, store):
    created = invite(client, store)
    token = token_of(created)
    r = client.post("/v1/invites/accept", json={"token": token}, headers=staff("other", "other@example.com"))
    assert r.status_code == 403 and "sana@noorthread.example" in r.json()["detail"]
    # Email case doesn't matter.
    r = client.post("/v1/invites/accept", json={"token": token}, headers=staff("sana", "Sana@NoorThread.example"))
    assert r.status_code == 200
    r = client.post("/v1/invites/accept", json={"token": token}, headers=staff("sana2", "sana@noorthread.example"))
    assert r.status_code == 410 and "already been used" in r.json()["detail"]
    assert client.post("/v1/invites/accept", json={"token": "not-a-real-token"}, headers=staff()).status_code == 404


def test_unverified_email_cannot_accept(client, store, monkeypatch):
    created = invite(client, store)
    real = auth._verify_dev
    monkeypatch.setattr(auth, "_verify_dev",
                        lambda t: auth.FirebaseUser(**{**real(t).__dict__, "email_verified": False}))
    r = client.post("/v1/invites/accept", json={"token": token_of(created)}, headers=staff())
    assert r.status_code == 403 and "verify" in r.json()["detail"]


def test_cancelled_and_expired_invites_are_refused(client, store):
    first = invite(client, store)
    assert client.delete(f"/v1/stores/{store['id']}/invites/{first['id']}", headers=owner()).status_code == 204
    r = client.post("/v1/invites/accept", json={"token": token_of(first)}, headers=staff())
    assert r.status_code == 410 and "cancelled" in r.json()["detail"]
    second = invite(client, store)  # allowed again once the first is cancelled
    with Session(engine) as db:
        row = db.get(StoreInvite, uuid.UUID(second["id"]))
        assert row is not None
        row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.add(row)
        db.commit()
    r = client.post("/v1/invites/accept", json={"token": token_of(second)}, headers=staff())
    assert r.status_code == 410 and "expired" in r.json()["detail"]


def test_duplicate_and_own_email_invites_are_refused(client, store):
    invite(client, store)
    r = client.post(f"/v1/stores/{store['id']}/invites", json={"email": "SANA@noorthread.example"}, headers=owner())
    assert r.status_code == 409
    r = client.post(f"/v1/stores/{store['id']}/invites", json={"email": "owner@noorthread.example"}, headers=owner())
    assert r.status_code == 422
    r = client.post(f"/v1/stores/{store['id']}/invites", json={"email": "not an email"}, headers=owner())
    assert r.status_code == 422


def test_owner_account_cannot_join_another_store(client, store):
    client.post("/v1/merchants/register", json={"business_name": "Other Shop"}, headers=staff())
    created = invite(client, store)
    r = client.post("/v1/invites/accept", json={"token": token_of(created)}, headers=staff())
    assert r.status_code == 409


def test_removed_member_loses_access_at_once(client, store):
    join(client, store)
    members = client.get(f"/v1/stores/{store['id']}/members", headers=owner()).json()
    assert [m["email"] for m in members] == ["sana@noorthread.example"]
    r = client.delete(f"/v1/stores/{store['id']}/members/{members[0]['id']}", headers=owner())
    assert r.status_code == 204
    assert client.get(f"/v1/stores/{store['id']}/size-charts", headers=staff()).status_code == 404
    assert client.get("/v1/me", headers=staff()).status_code == 404


def test_staff_cannot_reach_another_stores_charts(client, store):
    join(client, store)
    other = {"Authorization": "Bearer dev:boss2:boss2@example.com"}
    client.post("/v1/merchants/register", json={"business_name": "Other"}, headers=other)
    sid = client.post("/v1/stores", json={"store_name": "Other", "platform": "CUSTOM"}, headers=other).json()["id"]
    assert client.get(f"/v1/stores/{sid}/size-charts", headers=staff()).status_code == 404


def test_owner_me(client, store):
    me = client.get("/v1/me", headers=owner()).json()
    assert me["role"] == "OWNER" and me["store"]["id"] == store["id"]
