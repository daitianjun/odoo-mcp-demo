$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

Set-Location $projectRoot

if (-not (Test-Path ".env")) {
    Write-Host "Missing .env file. Copy .env.example to .env and fill in the values first." -ForegroundColor Yellow
    exit 1
}

uv sync
uv run uvicorn odoo_mcp.main:app --host 127.0.0.1 --port 8080
