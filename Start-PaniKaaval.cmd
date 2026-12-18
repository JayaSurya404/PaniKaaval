@echo off
cd /d "%~dp0"
curl.exe -fsS --max-time 2 http://127.0.0.1:8371/health 2>nul | findstr /C:"DynamoDB Local" >nul
if not errorlevel 1 (
    start "" "http://127.0.0.1:8371/"
    exit /b 0
)
if not exist ".venv\Scripts\python.exe" goto setup
if not exist "web\out\index.html" goto setup
echo Starting PaniKaaval. Keep this window open while using the dashboard.
".venv\Scripts\python.exe" -m scripts.local --open
if errorlevel 1 pause
exit /b
:setup
echo Follow the local setup in README.md first.
pause
