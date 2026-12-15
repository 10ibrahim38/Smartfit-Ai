"""Service endpoints: health check, public dashboard config and the widget script."""
import app.main as main


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_public_config_has_no_secrets(client):
    body = client.get("/v1/public-config").json()
    assert body["auth_mode"] == "dev" and body["policy_version"] == "2026-11"
    assert set(body["firebase"]) == {"apiKey", "authDomain", "projectId", "appId"}


def test_widget_js_missing_returns_404(client, tmp_path, monkeypatch):
    monkeypatch.setattr(main, "STATIC", tmp_path)
    assert client.get("/widget.js").status_code == 404


def test_widget_js_served_with_cors(client, tmp_path, monkeypatch):
    (tmp_path / "widget.js").write_text("console.log('smartfit')")
    monkeypatch.setattr(main, "STATIC", tmp_path)
    r = client.get("/widget.js")
    assert r.status_code == 200 and r.headers["access-control-allow-origin"] == "*"
    assert r.headers["content-type"].startswith("application/javascript")
