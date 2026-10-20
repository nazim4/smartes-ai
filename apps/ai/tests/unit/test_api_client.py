"""Tests for the estate app HTTPS client against a local mock server."""
from __future__ import annotations
import threading
import time
import pytest
import uvicorn
from src.api.client import EstateAppClient, EstateAppError

@pytest.fixture(scope="module")
def mock_server():
    from src.api.mock_server import app, ALERTS_RECEIVED
    ALERTS_RECEIVED.clear()
    config = uvicorn.Config(app, host="127.0.0.1", port=8765, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    time.sleep(1.0)
    yield "http://127.0.0.1:8765", ALERTS_RECEIVED
    server.should_exit = True
    thread.join(timeout=3)

@pytest.fixture
def client(mock_server):
    base_url, _ = mock_server
    c = EstateAppClient()
    c.base_url = base_url
    yield c
    c.close()

def test_fetch_config_returns_estates(client):
    cfg = client.fetch_config()
    assert "estates" in cfg
    assert cfg["estates"][0]["estateId"] == "est_demo"

def test_post_alert_succeeds_and_is_stored(client, mock_server):
    _, received = mock_server
    payload = {
        "alertId": "11111111-1111-4111-8111-111111111111",
        "estateId": "est_demo",
        "cameraId": "cam_demo",
        "behaviour": "LOITERING",
        "severity": "MEDIUM",
        "detectedAt": "2026-10-04T01:16:11Z",
        "description": "Person loitering near gate",
        "snapshots": ["https://example.com/1.jpg"],
    }
    resp = client.post_alert(payload)
    assert resp["ok"] is True
    assert len(received) == 1

def test_fetch_config_rejects_bad_key(client, monkeypatch):
    monkeypatch.setattr(client, "_auth_headers", lambda: {"x-ai-key": "wrong"})
    with pytest.raises(EstateAppError):
        client.fetch_config()

def test_post_alert_rejects_bad_signature(client, monkeypatch):
    monkeypatch.setattr("src.api.client.sign", lambda body: "deadbeef")
    with pytest.raises(EstateAppError):
        client.post_alert({"alertId": "x", "estateId": "y"})