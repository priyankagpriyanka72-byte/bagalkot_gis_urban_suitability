# Bagalkot GIS Urban Suitability Portal — Cloudflare Mobile Tunnel Launcher
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $ScriptDir

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "Bagalkot GIS Portal - Secure Cloudflare Tunnel Launcher" -ForegroundColor Green
Write-Host "========================================================" -ForegroundColor Cyan

if (Test-Path ".\.venv\Scripts\python.exe") {
    & ".\.venv\Scripts\python.exe" tunnel_service.py
} else {
    python tunnel_service.py
}
