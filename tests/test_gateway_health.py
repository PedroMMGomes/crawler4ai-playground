"""Gateway health route does not require upstream (returns degraded)."""

from fastapi.testclient import TestClient

from gateway.main import app


def test_gateway_health_returns_json():
    client = TestClient(app)
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert "status" in body
    assert "services" in body
