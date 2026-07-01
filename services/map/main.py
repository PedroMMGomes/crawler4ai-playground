"""Map microservice — port 8002."""

from fastapi import FastAPI

from playground_core.crawler_ops import map_links_hybrid
from playground_core.schemas import MapRequest, MapResponse

app = FastAPI(title="Playground Map", version="0.1.0")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "map"}


@app.post("/v1/map", response_model=MapResponse)
async def map_site(req: MapRequest) -> MapResponse:
    links, err, sources, warnings = await map_links_hybrid(
        str(req.url),
        req.limit,
        mode=req.mode,
        query=req.query,
    )
    if err:
        return MapResponse(
            links=[],
            success=False,
            error=err,
            sources=sources,
            warnings=warnings,
        )
    return MapResponse(
        links=links,
        success=True,
        sources=sources,
        warnings=warnings,
    )
