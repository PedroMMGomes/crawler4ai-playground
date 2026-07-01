"""Pytest configuration."""

import os
import sys

import pytest

# Crawl4AI + Rich on Windows: avoid UnicodeEncodeError in the console logger.
if sys.platform == "win32" and os.environ.get("PYTHONUTF8") != "1":
    os.environ["PYTHONUTF8"] = "1"


def pytest_configure(config):
    config.addinivalue_line("markers", "integration: real network + Playwright")


@pytest.fixture
def example_url() -> str:
    return "https://example.com"
