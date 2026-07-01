"""Crawl4AI helpers: scrape, link extraction, same-host BFS crawl."""

from __future__ import annotations

from collections import deque
from typing import Any
from urllib.parse import urljoin, urlparse

from crawl4ai import AsyncWebCrawler, BrowserConfig, CacheMode, CrawlerRunConfig

from playground_core.config import (
    MAP_BFS_MAX_DEPTH,
    MAX_BFS_DEPTH,
    MAX_CRAWL_PAGES,
    MAX_MAP_LINKS,
)
from playground_core.sitemap import collect_urls_from_sitemaps


def _markdown_to_str(markdown: Any) -> str:
    if markdown is None:
        return ""
    if hasattr(markdown, "raw_markdown"):
        return str(markdown.raw_markdown or "")
    return str(markdown)


def _collect_hrefs(links: dict[str, list[dict[str, Any]]]) -> list[str]:
    out: list[str] = []
    for key in ("internal", "external"):
        for item in links.get(key) or []:
            href = item.get("href")
            if href:
                out.append(href)
    return out


def _same_site(a: str, b: str) -> bool:
    try:
        pa, pb = urlparse(a), urlparse(b)
        return pa.netloc.lower() == pb.netloc.lower()
    except Exception:
        return False


def _query_match(url: str, query: str | None) -> bool:
    if not query or not str(query).strip():
        return True
    return str(query).strip().lower() in url.lower()


def _normalize_url(base: str, href: str) -> str | None:
    try:
        joined = urljoin(base, href)
        p = urlparse(joined)
        if p.scheme not in ("http", "https"):
            return None
        if not p.netloc:
            return None
        path = p.path or "/"
        clean = p._replace(fragment="").geturl()
        return clean.rstrip("/") or joined.split("?")[0]
    except Exception:
        return None


async def scrape_page(
    url: str,
) -> tuple[str, str | None, dict[str, Any], dict[str, list[dict[str, Any]]], bool, str | None]:
    """Returns markdown, optional cleaned_html, metadata, links dict, success, error_message."""
    config = CrawlerRunConfig(cache_mode=CacheMode.DISABLED)
    browser_cfg = BrowserConfig(headless=True, verbose=False)
    async with AsyncWebCrawler(config=browser_cfg) as crawler:
        container = await crawler.arun(url=url, config=config)
        result = container[0] if len(container) else container
        if not result.success:
            return "", None, {}, {}, False, result.error_message or "crawl failed"
        md = _markdown_to_str(result.markdown)
        html_out = result.cleaned_html or result.html or None
        meta = dict(result.metadata or {})
        meta.setdefault("status_code", result.status_code)
        links = result.links if isinstance(result.links, dict) else {}
        return md, html_out, meta, links, True, None


async def map_single_page_links(
    start_url: str, limit: int, query: str | None
) -> tuple[list[str], str | None]:
    """Legacy: links from first page only."""
    cap = min(limit, MAX_MAP_LINKS)
    _, _, _, links_dict, ok, err = await scrape_page(start_url)
    if not ok:
        return [], err
    hrefs = _collect_hrefs(links_dict)
    seen: set[str] = set()
    ordered: list[str] = []
    base = str(start_url).rstrip("/")
    for href in hrefs:
        n = _normalize_url(start_url, href)
        if not n:
            continue
        if not _same_site(base, n):
            continue
        if not _query_match(n, query):
            continue
        if n in seen:
            continue
        seen.add(n)
        ordered.append(n)
        if len(ordered) >= cap:
            break
    return ordered, None


async def bfs_map_urls(
    start_url: str, limit: int, max_depth: int, query: str | None
) -> tuple[list[str], str | None]:
    """BFS same-host link discovery; collects matching URLs until limit."""
    cap = min(limit, MAX_MAP_LINKS)
    start = str(start_url).rstrip("/")
    seen: set[str] = set()
    queue: deque[tuple[str, int]] = deque([(start, 0)])
    urls_out: list[str] = []
    err_all: str | None = None

    browser_cfg = BrowserConfig(headless=True, verbose=False)
    config = CrawlerRunConfig(cache_mode=CacheMode.DISABLED)

    async with AsyncWebCrawler(config=browser_cfg) as crawler:
        while queue and len(urls_out) < cap:
            url, depth = queue.popleft()
            if url in seen:
                continue
            seen.add(url)
            if _query_match(url, query):
                urls_out.append(url)
                if len(urls_out) >= cap:
                    break
            if depth >= max_depth:
                continue
            container = await crawler.arun(url=url, config=config)
            result = container[0] if len(container) else container
            if not result.success:
                err_all = result.error_message or "page failed"
                continue
            links_dict = result.links if isinstance(result.links, dict) else {}
            for href in _collect_hrefs(links_dict):
                n = _normalize_url(url, href)
                if not n or n in seen:
                    continue
                if not _same_site(start, n):
                    continue
                queue.append((n, depth + 1))

    if not urls_out and err_all:
        return [], err_all
    return urls_out[:cap], None


async def map_links_hybrid(
    start_url: str,
    limit: int,
    mode: str = "auto",
    query: str | None = None,
) -> tuple[list[str], str | None, dict[str, int], list[str]]:
    """
    Sitemap + BFS + single-page (auto), or one layer per mode.
    Returns (links, fatal_error, sources_counts, warnings).
    """
    warnings: list[str] = []
    sources: dict[str, int] = {"sitemap": 0, "bfs": 0, "single": 0}
    ordered: list[str] = []
    seen: set[str] = set()
    cap = min(limit, MAX_MAP_LINKS)

    def add_list(urls: list[str], key: str) -> None:
        for u in urls:
            if u in seen:
                continue
            if not _query_match(u, query):
                continue
            seen.add(u)
            ordered.append(u)
            sources[key] = sources.get(key, 0) + 1
            if len(ordered) >= cap:
                return

    if mode == "links":
        single_urls, err = await map_single_page_links(start_url, cap, query)
        if err:
            return [], err, sources, warnings
        add_list(single_urls, "single")
        if not ordered:
            return [], "no links found on first page", sources, warnings
        return ordered[:cap], None, sources, warnings

    if mode == "sitemap":
        try:
            sm_urls, sm_warn = await collect_urls_from_sitemaps(
                start_url, cap, same_host_only=True
            )
            warnings.extend(sm_warn)
            add_list(sm_urls, "sitemap")
        except Exception as e:
            warnings.append(f"sitemap: {e}")
        if not ordered:
            return [], "no URLs from sitemap", sources, warnings
        return ordered[:cap], None, sources, warnings

    if mode == "bfs":
        bfs_urls, err = await bfs_map_urls(
            start_url, cap, MAP_BFS_MAX_DEPTH, query
        )
        if err:
            warnings.append(f"bfs: {err}")
        add_list(bfs_urls, "bfs")
        if not ordered:
            return [], err or "no URLs from BFS crawl", sources, warnings
        return ordered[:cap], None, sources, warnings

    # auto
    try:
        sm_urls, sm_warn = await collect_urls_from_sitemaps(
            start_url, cap, same_host_only=True
        )
        warnings.extend(sm_warn)
        add_list(sm_urls, "sitemap")
    except Exception as e:
        warnings.append(f"sitemap: {e}")

    need = cap - len(ordered)
    if need > 0:
        bfs_urls, err = await bfs_map_urls(
            start_url, need, MAP_BFS_MAX_DEPTH, query
        )
        if err:
            warnings.append(f"bfs: {err}")
        add_list(bfs_urls, "bfs")

    need = cap - len(ordered)
    if need > 0:
        single_urls, err = await map_single_page_links(start_url, need, query)
        if err:
            warnings.append(f"single page: {err}")
        add_list(single_urls, "single")

    if not ordered:
        return [], "no URLs discovered", sources, warnings
    return ordered[:cap], None, sources, warnings


async def map_links(start_url: str, limit: int) -> tuple[list[str], str | None]:
    """Backward-compatible: auto mode, no query."""
    links, err, _, _ = await map_links_hybrid(start_url, limit, "auto", None)
    return links, err


async def bfs_crawl(start_url: str, max_pages: int) -> tuple[list[tuple[str, str]], str | None]:
    """Breadth-first crawl same host only. Returns list of (url, markdown)."""
    max_pages = min(max_pages, MAX_CRAWL_PAGES)
    start = str(start_url).rstrip("/")
    seen: set[str] = set()
    queue: deque[tuple[str, int]] = deque([(start, 0)])
    pages: list[tuple[str, str]] = []
    err_all: str | None = None

    browser_cfg = BrowserConfig(headless=True, verbose=False)
    config = CrawlerRunConfig(cache_mode=CacheMode.DISABLED)

    async with AsyncWebCrawler(config=browser_cfg) as crawler:
        while queue and len(pages) < max_pages:
            url, depth = queue.popleft()
            if url in seen:
                continue
            seen.add(url)
            container = await crawler.arun(url=url, config=config)
            result = container[0] if len(container) else container
            if not result.success:
                err_all = result.error_message or "page failed"
                continue
            md = _markdown_to_str(result.markdown)
            pages.append((url, md))
            if depth >= MAX_BFS_DEPTH:
                continue
            links_dict = result.links if isinstance(result.links, dict) else {}
            for href in _collect_hrefs(links_dict):
                n = _normalize_url(url, href)
                if not n or n in seen:
                    continue
                if not _same_site(start, n):
                    continue
                queue.append((n, depth + 1))

    if not pages and err_all:
        return [], err_all
    return pages[:max_pages], None
