"""Integration tests — crawl service (slow)."""

import pytest
from fastapi.testclient import TestClient

from services.crawl.main import app


@pytest.mark.integration
@pytest.mark.slow
def test_crawl_example_com_limited(example_url: str):
    client = TestClient(app)
    r = client.post(
        "/v1/crawl",
        json={"url": example_url, "max_pages": 2},
    )
    assert r.status_code == 200
    data = r.json()
    assert data.get("success") is True
    pages = data.get("pages") or []
    assert len(pages) >= 1
    assert all("url" in p for p in pages)
