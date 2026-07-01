from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, HttpUrl


class ScrapeRequest(BaseModel):
    url: HttpUrl
    format: Literal["markdown", "html"] = "markdown"


class ScrapeResponse(BaseModel):
    markdown: str = ""
    html: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    success: bool = True
    error: str | None = None


class MapRequest(BaseModel):
    url: HttpUrl
    limit: int = Field(default=100, ge=1, le=500)
    mode: Literal["auto", "sitemap", "bfs", "links"] = "auto"
    query: str | None = Field(default=None, max_length=500)


class MapResponse(BaseModel):
    links: list[str] = Field(default_factory=list)
    success: bool = True
    error: str | None = None
    sources: dict[str, int] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


class CrawlPage(BaseModel):
    url: str
    markdown: str = ""


class CrawlRequest(BaseModel):
    url: HttpUrl
    max_pages: int = Field(default=10, ge=1, le=100)


class CrawlResponse(BaseModel):
    pages: list[CrawlPage] = Field(default_factory=list)
    success: bool = True
    error: str | None = None


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=500)
    limit: int = Field(default=10, ge=1, le=25)


class SearchHit(BaseModel):
    title: str = ""
    url: str
    snippet: str = ""


class SearchResponse(BaseModel):
    results: list[SearchHit] = Field(default_factory=list)
    success: bool = True
    error: str | None = None
