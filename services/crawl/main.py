"""Crawl microservice — port 8003."""

from fastapi import FastAPI

from playground_core.crawler_ops import bfs_crawl
from playground_core.schemas import CrawlPage, CrawlRequest, CrawlResponse

app = FastAPI(title="Playground Crawl", version="0.1.0")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "crawl"}


@app.post("/v1/crawl", response_model=CrawlResponse)
async def crawl(req: CrawlRequest) -> CrawlResponse:
    pages, err = await bfs_crawl(str(req.url), req.max_pages)
    if err and not pages:
        return CrawlResponse(pages=[], success=False, error=err)
    out = [CrawlPage(url=u, markdown=m) for u, m in pages]
    return CrawlResponse(pages=out, success=True, error=err)
