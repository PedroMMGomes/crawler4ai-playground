"""Gateway serves /test without Vite build."""

from fastapi.testclient import TestClient

from gateway.main import app


def test_test_page_returns_html():
    client = TestClient(app)
    r = client.get("/test")
    assert r.status_code == 200
    assert "text/html" in r.headers.get("content-type", "")
    assert "POST /api/search" in r.text or "/api/search" in r.text
