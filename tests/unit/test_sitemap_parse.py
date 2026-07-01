"""Unit tests for sitemap XML parsing (no network)."""

from playground_core.sitemap import _parse_sitemap_xml


def test_parse_urlset():
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://example.com/a</loc></url>
  <url><loc>https://example.com/b</loc></url>
</urlset>"""
    kind, locs = _parse_sitemap_xml(xml)
    assert kind == "urlset"
    assert locs == ["https://example.com/a", "https://example.com/b"]


def test_parse_sitemap_index():
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <sitemap><loc>https://example.com/sitemap-1.xml</loc></sitemap>
</sitemapindex>"""
    kind, locs = _parse_sitemap_xml(xml)
    assert kind == "index"
    assert locs == ["https://example.com/sitemap-1.xml"]

