"""Integration tests — map service."""

import pytest
from fastapi.testclient import TestClient

from services.map.main import app


@pytest.mark.integration
def test_map_example_com(example_url: str):
    client = TestClient(app)
    r = client.post(
        "/v1/map",
        json={"url": example_url, "limit": 20},
    )
    assert r.status_code == 200
    data = r.json()
    assert data.get("success") is True
    assert isinstance(data.get("links"), list)
    assert len(data["links"]) >= 1
    assert "sources" in data
    assert isinstance(data.get("warnings"), list)
