import os
import tempfile

import pytest

_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
os.environ["DATABASE_URL"] = f"sqlite:///{_db.name}"
os.environ["AUTH_MODE"] = "dev"

from fastapi.testclient import TestClient  # noqa: E402
from sqlmodel import SQLModel  # noqa: E402

from app.db import engine  # noqa: E402
from app.main import app  # noqa: E402

STORE_ORIGIN = "https://noorthread.example"


@pytest.fixture(autouse=True)
def fresh_db():
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    yield


@pytest.fixture
def client():
    return TestClient(app)


def auth(uid="owner", email="owner@noorthread.example"):
    return {"Authorization": f"Bearer dev:{uid}:{email}"}


@pytest.fixture
def merchant(client):
    r = client.post("/v1/merchants/register", json={"business_name": "Noor & Thread"}, headers=auth())
    assert r.status_code == 201
    return r.json()


@pytest.fixture
def store(client, merchant):
    r = client.post("/v1/stores", json={"store_name": "Noor & Thread", "platform": "SHOPIFY"}, headers=auth())
    assert r.status_code == 201
    return r.json()


@pytest.fixture
def live_key(client, store):
    r = client.post(f"/v1/stores/{store['id']}/keys", json={"key_type": "TEST"}, headers=auth())
    assert r.status_code == 201
    client.post(f"/v1/stores/{store['id']}/domains", json={"origin": STORE_ORIGIN}, headers=auth())
    return r.json()["raw_key"]


@pytest.fixture
def consent_token(client, live_key):
    r = client.post(f"/v1/widget/consent?key={live_key}", json={"age_confirmed": True, "policy_version": "2026-11"},
                    headers={"Origin": STORE_ORIGIN})
    assert r.status_code == 201
    return r.json()["consent_token"]
