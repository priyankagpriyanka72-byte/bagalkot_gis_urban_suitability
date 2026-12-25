@echo off
title Bagalkot GIS - Cloudflare Mobile Tunnel
cd /d "%~dp0"
cls
echo ========================================================
echo   Bagalkot GIS Portal - Cloudflare Tunnel Launcher
echo ========================================================
echo.
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" tunnel_service.py
) else (
    python tunnel_service.py
)
pause
