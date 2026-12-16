# Starts the API and the UI. Usage:  .\start.ps1            (bank "preflight")
#                                  .\start.ps1 preflight-stage
param([string]$Bank = "preflight")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Test-Path .venv\Scripts\python.exe)) { throw "Run the setup steps in README.md first." }
$env:PREFLIGHT_BANK = $Bank
$api = Start-Process .venv\Scripts\python.exe -ArgumentList "-m uvicorn backend.main:app --port 8000" -NoNewWindow -PassThru
try {
    Write-Host "Bank: $Bank   Open http://localhost:5173   (Ctrl+C stops both)"
    npm --prefix frontend run dev
} finally {
    Stop-Process -Id $api.Id -Force -ErrorAction SilentlyContinue
}
