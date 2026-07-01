"""Scrape microservice — port 8001."""

from fastapi import FastAPI

from playground_core.crawler_ops import scrape_page
from playground_core.schemas import ScrapeRequest, ScrapeResponse

app = FastAPI(title="Playground Scrape", version="0.1.0")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "scrape"}


@app.post("/v1/scrape", response_model=ScrapeResponse)
async def scrape(req: ScrapeRequest) -> ScrapeResponse:
    url = str(req.url)
    md, html, meta, _, ok, err = await scrape_page(url)
    if not ok:
        return ScrapeResponse(markdown="", html=None, metadata={}, success=False, error=err)
    if req.format == "html":
        return ScrapeResponse(markdown="", html=html or "", metadata=meta, success=True)
    return ScrapeResponse(markdown=md, html=None, metadata=meta, success=True)
