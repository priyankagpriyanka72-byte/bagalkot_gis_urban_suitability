@echo off
cd /d "%~dp0"
echo ========================================================
echo   Bagalkot GIS Urban Suitability & Land Availability
echo ========================================================
echo   Laptop URL:      http://127.0.0.1:5000/
echo   Mobile Phone URL: http://192.168.50.249:5000/
echo   (Ensure phone is connected to the same Wi-Fi)
echo ========================================================
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" app.py
) else (
    python app.py
)
pause
