<p align="center">
  <img src="docs/readme-hero.png" alt="crawler4ai-playground — search · scrape · map · crawl" width="100%">
</p>

<h1 align="center">🕸️ crawler4ai-playground</h1>
<p align="center"><strong>Playground local de microsserviços (FastAPI + Crawl4AI) com front-end Vite — estilo Firecrawl.</strong></p>

<p align="center">
  <img alt="status" src="https://img.shields.io/badge/status-produção-22D3EE?style=flat-square">
  <img alt="backend" src="https://img.shields.io/badge/backend-FastAPI-009688?logo=fastapi&logoColor=white&style=flat-square">
  <img alt="engine" src="https://img.shields.io/badge/engine-Crawl4AI-0E7490?style=flat-square">
  <img alt="frontend" src="https://img.shields.io/badge/frontend-Vite-646CFF?logo=vite&logoColor=white&style=flat-square">
  <img alt="testes" src="https://img.shields.io/badge/testes-pytest-brightgreen?style=flat-square">
</p>

---

# Playground (Search · Scrape · Map · Crawl)

Local microservices (FastAPI + [Crawl4AI](https://docs.crawl4ai.com/)) with a small Vite front-end, similar in **workflow** to the [Firecrawl Playground](https://www.firecrawl.dev/playground).

## Ethics & rate limits

Integration tests hit real public URLs (e.g. `example.com`). Use reasonable `max_pages` / `limit` values. Respect `robots.txt` and site terms; this project is for **local development and learning** only.

## Setup

On **Windows**, set UTF-8 mode so Crawl4AI’s Rich logger does not crash the console (`UnicodeEncodeError`):

```powershell
$env:PYTHONUTF8 = "1"
```

```bash
cd crawler4ai-playground
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
playwright install
```

`playwright-stealth` is pinned to **1.0.6** in `pyproject.toml` because newer releases changed the public API (`StealthConfig`) expected by Crawl4AI.

## Run microservices (4 terminals or one script)

Default ports: scrape `8001`, map `8002`, crawl `8003`, search `8004`, gateway `8080`.

```powershell
# From repo root, with venv active:
uvicorn services.scrape.main:app --host 127.0.0.1 --port 8001
uvicorn services.map.main:app --host 127.0.0.1 --port 8002
uvicorn services.crawl.main:app --host 127.0.0.1 --port 8003
uvicorn services.search.main:app --host 127.0.0.1 --port 8004
uvicorn gateway.main:app --host 127.0.0.1 --port 8080
```

Or: `powershell -File scripts/start_all.ps1` (starts all in background jobs).

**Windows (mais simples):** dá duplo clique em **`start.bat`** na raiz do repo — abre **5 janelas** (uma por serviço). Usa `run-uvicorn.cmd` para evitar problemas com caminhos com espaços.

Em todos os terminais, na raiz do repo (onde está `pyproject.toml`), para o Python encontrar `gateway` e `services`.

## Testar os serviços (página simples, sem npm)

1. Com os cinco processos acima a correr, abre no browser: **`http://127.0.0.1:8080/test`**
2. Usa os botões para chamar **Search**, **Scrape**, **Map** e **Crawl** (mesmo origin que o gateway).
3. Estado dos backends: **`http://127.0.0.1:8080/health`**

Exemplo rápido com `curl` (PowerShell, com `curl.exe` do Windows):

```powershell
curl.exe -s http://127.0.0.1:8080/health
curl.exe -s -X POST http://127.0.0.1:8080/api/scrape -H "Content-Type: application/json" -d "{\"url\":\"https://example.com\",\"format\":\"markdown\"}"
```

## Web UI

```bash
cd web
npm install
npm run build
```

Then open `http://127.0.0.1:8080/` (gateway serves `web/dist`).

**Dev (hot reload):** keep gateway + services running, then `cd web && npm run dev` — Vite proxies `/api` to `http://127.0.0.1:8080`.

## Tests

```bash
pytest tests -m "not integration"
pytest tests -m integration
```

Search integration tests require network access and may fail if DuckDuckGo blocks automated requests.

## Map (modos)

`POST /api/map` aceita `mode` e `query` opcionais:

| `mode` | Comportamento |
|--------|----------------|
| `auto` (default) | sitemap (`robots.txt` + XML) → BFS raso no mesmo host → links da primeira página |
| `sitemap` | só `sitemap.xml` / índice |
| `bfs` | só descoberta por links (Playwright) |
| `links` | só âncoras da URL inicial (legado) |

`query` filtra URLs que contenham o texto (substring, case-insensitive). A resposta inclui `sources` (contagens por tipo) e `warnings`.

## Environment (gateway)

| Variable | Default |
|----------|---------|
| `SCRAPE_SERVICE_URL` | `http://127.0.0.1:8001` |
| `MAP_SERVICE_URL` | `http://127.0.0.1:8002` |
| `CRAWL_SERVICE_URL` | `http://127.0.0.1:8003` |
| `SEARCH_SERVICE_URL` | `http://127.0.0.1:8004` |
| `GATEWAY_TIMEOUT_S` | `120` |

---

<sub>Capa: OpenAI gpt-image-2.</sub>
