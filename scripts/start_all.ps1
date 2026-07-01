$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root
$env:PYTHONUTF8 = "1"

function Start-Uvicorn([string]$Module, [int]$Port) {
  Start-Job -Name "uvicorn-$Port" -ScriptBlock {
    param($R, $M, $P)
    Set-Location $R
    & python -m uvicorn $M --host 127.0.0.1 --port $P
  } -ArgumentList $root, $Module, $Port
}

Start-Uvicorn "services.scrape.main:app" 8001
Start-Uvicorn "services.map.main:app" 8002
Start-Uvicorn "services.crawl.main:app" 8003
Start-Uvicorn "services.search.main:app" 8004
Start-Uvicorn "gateway.main:app" 8080

Write-Host "Started background jobs. Gateway: http://127.0.0.1:8080/health"
Write-Host "Logs: Receive-Job -Name uvicorn-8080 -Keep"
Write-Host "Stop: Get-Job | Remove-Job -Force"
