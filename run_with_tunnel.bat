@echo off
title Bagalkot GIS Portal - Mobile Access Tunnel
cd /d "%~dp0"
cls
echo ========================================================
echo   Bagalkot GIS Urban Suitability & Land Availability
echo   Secure Cloudflare Tunnel & Mobile Access Launcher
echo ========================================================
echo.
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" tunnel_service.py
) else (
    python tunnel_service.py
)
pause
