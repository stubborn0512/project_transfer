@echo off
chcp 65001 >nul
cd /d "%~dp0..\source\backend"

echo ============================================
echo   Family Assistant - Backend Server
echo ============================================
echo.

echo [1/2] Stopping old backend on port 5000 ...
for /L %%i in (1,1,3) do (
  for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":5000" ^| findstr "LISTENING"') do taskkill /F /PID %%a >nul 2>&1
  ping -n 2 127.0.0.1 >nul 2>&1
)

echo [2/2] Starting backend at 0.0.0.0:5000 ...
echo Keep this window open. Close it to stop backend.
echo.
"venv\Scripts\python.exe" run.py
echo.
echo Backend stopped.
pause
