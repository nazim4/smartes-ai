"""
Smoke test for the FastAPI app.

Proves the app imports cleanly and /health responds. Runs in CI on every
push that touches apps/ai/.
"""

from fastapi.testclient import TestClient

from src.main import app


def test_health_returns_ok():
    with TestClient(app) as client:
        r = client.get("/health")
        assert r.status_code == 200
        body = r.json()
        assert body["ok"] is True
        assert body["version"] == "0.1.0"
        assert "uptime_s" in body
        assert body["cameras"] == 0


def test_root_returns_service_metadata():
    with TestClient(app) as client:
        r = client.get("/")
        assert r.status_code == 200
        body = r.json()
        assert body["service"] == "smartes-ai"
        assert body["docs"] == "/docs"