"""NFR-05 quick checks: per-IP and per-key limits on widget endpoints, 429 with Retry-After, key guessing capped."""
from datetime import timedelta

import pytest

from app import config, ratelimit

from .conftest import STORE_ORIGIN


@pytest.fixture
def small_limits(monkeypatch):
    monkeypatch.setattr(config, "RATE_LIMITS", {"config": (3, 5), "profile": (3, 5), "recommend": (3, 5),
                                                "photo": (2, 4)})
    monkeypatch.setattr(config, "RATE_LIMIT_BAD_KEY_PER_IP", 3)
    start, _ = ratelimit.window()  # one fixed window, so a minute boundary during the test can't reset the counts
    monkeypatch.setattr(ratelimit, "window", lambda: (start, 30))


def get_config(client, key, ip="203.0.113.5"):
    return client.get(f"/v1/widget/config?key={key}",
                      headers={"Origin": STORE_ORIGIN, "X-Forwarded-For": ip})


def test_per_ip_limit_gives_429_with_retry_after_and_cors(client, live_key, small_limits):
    assert [get_config(client, live_key).status_code for _ in range(3)] == [200, 200, 200]
    r = get_config(client, live_key)
    assert r.status_code == 429
    assert 1 <= int(r.headers["Retry-After"]) <= 60 and "Too many tries" in r.json()["detail"]
    assert r.headers["Access-Control-Allow-Origin"] == STORE_ORIGIN  # the widget can read the message
    assert r.headers["Access-Control-Expose-Headers"] == "Retry-After"
    assert get_config(client, live_key, ip="198.51.100.7").status_code == 200  # another shopper is not affected


def test_per_key_limit_covers_all_ips(client, live_key, small_limits):
    codes = [get_config(client, live_key, ip=f"198.51.100.{i}").status_code for i in range(6)]
    assert codes == [200] * 5 + [429]


def test_groups_are_separate(client, live_key, small_limits):
    for _ in range(4):
        get_config(client, live_key)
    r = client.post(f"/v1/widget/consent?key={live_key}", json={"age_confirmed": True, "policy_version": "2026-11"},
                    headers={"Origin": STORE_ORIGIN, "X-Forwarded-For": "203.0.113.5"})
    assert r.status_code == 201


def test_key_guessing_is_capped(client, live_key, small_limits):
    assert [get_config(client, f"pk_test_wrong{i}").status_code for i in range(3)] == [401] * 3
    assert get_config(client, live_key).status_code == 429  # this IP is now blocked, even with a valid key
    assert get_config(client, live_key, ip="198.51.100.9").status_code == 200


def test_client_ip_ignores_faked_forwarded_entries(client, live_key, small_limits):
    # The caller can put anything first in X-Forwarded-For; Cloud Run appends the real address last.
    codes = [get_config(client, live_key, ip=f"10.0.0.{i}, 203.0.113.5").status_code for i in range(4)]
    assert codes == [200, 200, 200, 429]


def test_window_resets_after_a_minute(client, live_key, small_limits, monkeypatch):
    for _ in range(3):
        get_config(client, live_key)
    assert get_config(client, live_key).status_code == 429
    start, _ = ratelimit.window()
    monkeypatch.setattr(ratelimit, "window", lambda: (start + timedelta(minutes=1), 60))
    assert get_config(client, live_key).status_code == 200


def test_can_be_switched_off(client, live_key, small_limits, monkeypatch):
    monkeypatch.setattr(config, "RATE_LIMIT_ENABLED", False)
    assert all(get_config(client, live_key).status_code == 200 for _ in range(6))


def test_limits_from_environment_text():
    limits = config._parse_limits("photo=5/50, config=100/2000")
    assert limits["photo"] == (5, 50) and limits["config"] == (100, 2000) and limits["profile"] == (20, 600)
