"""Discover URLs via robots.txt and XML sitemaps (no Crawl4AI seeder required)."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections import deque
from urllib.parse import urljoin, urlparse

import httpx

from playground_core.config import (
    SITEMAP_HTTP_TIMEOUT_S,
    SITEMAP_MAX_BYTES,
    SITEMAP_MAX_INDEX_FETCHES,
)


def _origin_from_url(url: str) -> str:
    p = urlparse(url)
    return f"{p.scheme}://{p.netloc}"


def _same_host(a: str, b: str) -> bool:
    try:
        return urlparse(a).netloc.lower() == urlparse(b).netloc.lower()
    except Exception:
        return False


def _parse_sitemap_xml(content: str | bytes) -> tuple[str, list[str]]:
    """Return ('index'|'urlset', list of loc URLs)."""
    root = ET.fromstring(content)
    tag_local = root.tag.split("}")[-1].lower() if root.tag else ""
    kind = "index" if "sitemapindex" in tag_local else "urlset"
    locs: list[str] = []
    for el in root.iter():
        el_tag = el.tag.split("}")[-1].lower() if el.tag else ""
        if el_tag == "loc" and el.text and el.text.strip():
            locs.append(el.text.strip())
    return kind, locs


async def _fetch_text(client: httpx.AsyncClient, url: str) -> str | None:
    try:
        r = await client.get(
            url,
            follow_redirects=True,
            timeout=SITEMAP_HTTP_TIMEOUT_S,
        )
        if r.status_code != 200:
            return None
        body = r.content
        if len(body) > SITEMAP_MAX_BYTES:
            return None
        r.encoding = r.encoding or "utf-8"
        return body.decode(r.encoding, errors="replace")
    except Exception:
        return None


async def discover_sitemap_entry_points(origin: str, client: httpx.AsyncClient) -> list[str]:
    """robots.txt Sitemap: lines + common /sitemap.xml if none."""
    out: list[str] = []
    robots_url = urljoin(origin + "/", "/robots.txt")
    text = await _fetch_text(client, robots_url)
    if text:
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            low = line.lower()
            if low.startswith("sitemap:"):
                loc = line.split(":", 1)[1].strip()
                if loc:
                    out.append(loc)
    if not out:
        out.append(urljoin(origin + "/", "/sitemap.xml"))
        out.append(urljoin(origin + "/", "/sitemap_index.xml"))
    seen: set[str] = set()
    deduped: list[str] = []
    for u in out:
        if u not in seen:
            seen.add(u)
            deduped.append(u)
    return deduped


async def collect_urls_from_sitemaps(
    start_url: str,
    limit: int,
    same_host_only: bool,
) -> tuple[list[str], list[str]]:
    """
    Returns (page_urls, warnings). Follows sitemap indexes up to SITEMAP_MAX_INDEX_FETCHES.
    """
    warnings: list[str] = []
    origin = _origin_from_url(start_url)
    page_urls: list[str] = []
    seen_pages: set[str] = set()

    async with httpx.AsyncClient(headers={"User-Agent": "PlaygroundMap/1.0"}) as client:
        entry_points = await discover_sitemap_entry_points(origin, client)
        queue: deque[str] = deque(entry_points)
        seen_sitemaps: set[str] = set()
        index_fetches = 0

        while queue and len(page_urls) < limit and index_fetches < SITEMAP_MAX_INDEX_FETCHES:
            sm_url = queue.popleft()
            if sm_url in seen_sitemaps:
                continue
            seen_sitemaps.add(sm_url)
            index_fetches += 1

            raw = await _fetch_text(client, sm_url)
            if not raw:
                warnings.append(f"sitemap fetch failed or empty: {sm_url}")
                continue
            try:
                kind, locs = _parse_sitemap_xml(raw)
            except ET.ParseError as e:
                warnings.append(f"sitemap XML parse error {sm_url}: {e}")
                continue

            if kind == "index":
                for loc in locs:
                    if loc not in seen_sitemaps:
                        queue.append(loc)
            else:
                for loc in locs:
                    if same_host_only and not _same_host(loc, start_url):
                        continue
                    if loc not in seen_pages:
                        seen_pages.add(loc)
                        page_urls.append(loc)
                        if len(page_urls) >= limit:
                            break
                if len(page_urls) >= limit:
                    break

    return page_urls[:limit], warnings
