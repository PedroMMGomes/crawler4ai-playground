"""Integration tests — scrape service (Crawl4AI + Playwright)."""

import pytest
from fastapi.testclient import TestClient

from services.scrape.main import app


@pytest.mark.integration
def test_scrape_markdown_example_com(example_url: str):
    client = TestClient(app)
    r = client.post(
        "/v1/scrape",
        json={"url": example_url, "format": "markdown"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data.get("success") is True
    assert len(data.get("markdown", "")) > 10
