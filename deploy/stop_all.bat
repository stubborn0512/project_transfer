@echo off
chcp 65001 >nul
setlocal
echo ============================================================
echo   Family Assistant - Stop project backend / H5 dev server
echo ============================================================
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0stop_all.ps1"
echo.
if /i not "%~1"=="--no-pause" pause
endlocal
