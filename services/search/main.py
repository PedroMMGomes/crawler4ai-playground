"""Search microservice — port 8004 (DuckDuckGo HTML via duckduckgo-search)."""

from __future__ import annotations

import asyncio

from duckduckgo_search import DDGS
from fastapi import FastAPI

from playground_core.schemas import SearchHit, SearchRequest, SearchResponse

app = FastAPI(title="Playground Search", version="0.1.0")


def _ddg_search(query: str, limit: int) -> list[SearchHit]:
    out: list[SearchHit] = []
    with DDGS() as ddgs:
        for r in ddgs.text(query, max_results=limit):
            href = r.get("href") or r.get("url") or ""
            if not href:
                continue
            out.append(
                SearchHit(
                    title=str(r.get("title") or ""),
                    url=href,
                    snippet=str(r.get("body") or ""),
                )
            )
    return out


@app.get("/health")
async def health():
    return {"status": "ok", "service": "search"}


@app.post("/v1/search", response_model=SearchResponse)
async def search(req: SearchRequest) -> SearchResponse:
    try:
        results = await asyncio.to_thread(_ddg_search, req.query, req.limit)
        return SearchResponse(results=results, success=True)
    except Exception as e:
        return SearchResponse(results=[], success=False, error=str(e))
