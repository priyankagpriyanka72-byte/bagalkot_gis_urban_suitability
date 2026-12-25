# Bagalkot GIS Urban Suitability Portal PowerShell Launcher
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $ScriptDir

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "Starting Bagalkot GIS Urban Suitability Portal" -ForegroundColor Green
Write-Host "Local URL: http://127.0.0.1:5000" -ForegroundColor Yellow
Write-Host "========================================================" -ForegroundColor Cyan

if (Test-Path ".\.venv\Scripts\python.exe") {
    & ".\.venv\Scripts\python.exe" app.py
} else {
    python app.py
}
