@echo off
setlocal EnableExtensions
cd /d "%~dp0"

if not exist ".venv\Scripts\activate.bat" (
  echo [AVISO] Cria o ambiente: python -m venv .venv
  echo         Depois: .venv\Scripts\activate.bat ^&^& pip install -e ".[dev]" ^&^& playwright install
  echo.
)

echo Iniciando 5 janelas: scrape 8001, map 8002, crawl 8003, search 8004, gateway 8080
echo Pagina de teste: http://127.0.0.1:8080/test
echo.

set "R=%~dp0run-uvicorn.cmd"

start "PG scrape :8001" cmd /k call "%R%" "services.scrape.main:app" 8001
timeout /t 1 /nobreak >nul

start "PG map :8002" cmd /k call "%R%" "services.map.main:app" 8002
timeout /t 1 /nobreak >nul

start "PG crawl :8003" cmd /k call "%R%" "services.crawl.main:app" 8003
timeout /t 1 /nobreak >nul

start "PG search :8004" cmd /k call "%R%" "services.search.main:app" 8004
timeout /t 2 /nobreak >nul

start "PG gateway :8080" cmd /k call "%R%" "gateway.main:app" 8080

echo.
echo Pronto. Fecha cada janela "PG ..." para parar esse servico.
endlocal
