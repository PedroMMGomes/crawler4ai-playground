"""BFF gateway — port 8080. Proxies to microservices and serves SPA (production)."""

from __future__ import annotations

import os
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

SCRAPE_URL = os.getenv("SCRAPE_SERVICE_URL", "http://127.0.0.1:8001")
MAP_URL = os.getenv("MAP_SERVICE_URL", "http://127.0.0.1:8002")
CRAWL_URL = os.getenv("CRAWL_SERVICE_URL", "http://127.0.0.1:8003")
SEARCH_URL = os.getenv("SEARCH_SERVICE_URL", "http://127.0.0.1:8004")
TIMEOUT = float(os.getenv("GATEWAY_TIMEOUT_S", "120"))

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent
WEB_DIST = REPO_ROOT / "web" / "dist"
STATIC_DIR = REPO_ROOT / "static"
SIMPLE_HTML = STATIC_DIR / "simple.html"

app = FastAPI(title="Playground Gateway", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def _proxy(method: str, base: str, path: str, request: Request) -> JSONResponse:
    url = f"{base.rstrip('/')}{path}"
    body = await request.body()
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            r = await client.request(
                method,
                url,
                content=body if body else None,
                headers={"content-type": request.headers.get("content-type", "application/json")},
            )
    except httpx.RequestError as e:
        raise HTTPException(status_code=502, detail=f"upstream unavailable: {e}") from e
    try:
        data = r.json()
    except Exception:
        data = {"raw": r.text}
    return JSONResponse(content=data, status_code=r.status_code)


@app.get("/health")
async def health():
    checks = {}
    async with httpx.AsyncClient(timeout=5.0) as client:
        for name, base in [
            ("scrape", SCRAPE_URL),
            ("map", MAP_URL),
            ("crawl", CRAWL_URL),
            ("search", SEARCH_URL),
        ]:
            try:
                r = await client.get(f"{base.rstrip('/')}/health")
                checks[name] = r.status_code == 200
            except httpx.RequestError:
                checks[name] = False
    ok = all(checks.values())
    return {"status": "ok" if ok else "degraded", "services": checks}


@app.api_route("/api/scrape", methods=["POST"])
async def api_scrape(request: Request):
    return await _proxy("POST", SCRAPE_URL, "/v1/scrape", request)


@app.api_route("/api/map", methods=["POST"])
async def api_map(request: Request):
    return await _proxy("POST", MAP_URL, "/v1/map", request)


@app.api_route("/api/crawl", methods=["POST"])
async def api_crawl(request: Request):
    return await _proxy("POST", CRAWL_URL, "/v1/crawl", request)


@app.api_route("/api/search", methods=["POST"])
async def api_search(request: Request):
    return await _proxy("POST", SEARCH_URL, "/v1/search", request)


@app.get("/test")
async def simple_test_page():
    """Página HTML mínima para testar os serviços (não precisa de npm build)."""
    if SIMPLE_HTML.is_file():
        return FileResponse(SIMPLE_HTML, media_type="text/html; charset=utf-8")
    raise HTTPException(status_code=404, detail="static/simple.html not found")


def _serve_index():
    index = WEB_DIST / "index.html"
    if index.is_file():
        return FileResponse(index)
    raise HTTPException(404)


if WEB_DIST.is_dir() and (WEB_DIST / "index.html").is_file():
    assets_dir = WEB_DIST / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/")
    async def spa_root():
        return _serve_index()

    @app.get("/playground")
    async def spa_playground():
        return _serve_index()

    @app.get("/{full_path:path}")
    async def spa_fallback(full_path: str):
        if full_path.startswith("api"):
            raise HTTPException(404)
        return _serve_index()
else:

    @app.get("/")
    async def no_ui_root():
        return {
            "message": "Vite UI not built. Use /test for a simple tester, or: cd web && npm install && npm run build",
            "test_page": "/test",
            "health": "/health",
            "api": "POST /api/scrape | /api/map | /api/crawl | /api/search",
        }
