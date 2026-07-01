"""Integration tests — DuckDuckGo search (network)."""

import pytest
from fastapi.testclient import TestClient

from services.search.main import app


@pytest.mark.integration
def test_search_python():
    client = TestClient(app)
    r = client.post(
        "/v1/search",
        json={"query": "python programming", "limit": 3},
    )
    assert r.status_code == 200
    data = r.json()
    assert data.get("success") is True
    results = data.get("results") or []
    assert len(results) >= 1
    assert all("url" in x for x in results)
