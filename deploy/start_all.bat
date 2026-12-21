@echo off
chcp 65001 >nul
setlocal
set "PYTHONIOENCODING=utf-8"
set "ROOT=%~dp0.."
set "BACKEND=%ROOT%\source\backend"
set "FRONTEND=%ROOT%\source\frontend\app"
title Family Assistant - One-click Start

echo ============================================================
echo   Family Assistant - One-click Start (backend 5000 + H5 5173)
echo ============================================================
echo.

if not exist "%BACKEND%\.env" (
  echo [ERROR] Missing source\backend\.env
  echo         Copy source\backend\.env.example to .env and fill DB password, JWT secrets, DeepSeek key.
  if /i not "%~1"=="--no-pause" pause
  exit /b 1
)
if not exist "%BACKEND%\venv\Scripts\python.exe" (
  echo [ERROR] Missing backend venv source\backend\venv
  echo         Follow the deployment manual in docs\ to create venv and install requirements.txt.
  if /i not "%~1"=="--no-pause" pause
  exit /b 1
)
if not exist "%FRONTEND%\node_modules" (
  echo [ERROR] Missing frontend dependencies source\frontend\app\node_modules
  echo         Run "npm install" in source\frontend\app first.
  if /i not "%~1"=="--no-pause" pause
  exit /b 1
)

echo [1/4] Pre-flight environment check ...
"%BACKEND%\venv\Scripts\python.exe" "%~dp0check_env.py" --preflight
if errorlevel 1 (
  echo.
  echo [ERROR] Pre-flight check failed. Fix the [FAIL] items above and retry.
  if /i not "%~1"=="--no-pause" pause
  exit /b 1
)

echo.
echo [2/4] Stopping previous project processes (if any) ...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0stop_all.ps1"
echo.

echo [3/4] Starting backend on port 5000 (new window) ...
start "FamilyAssistant-Backend-5000" /D "%BACKEND%" cmd /k "venv\Scripts\python.exe run.py"
echo [4/4] Starting H5 dev server on port 5173 (new window) ...
start "FamilyAssistant-H5-5173" /D "%FRONTEND%" cmd /k "npm run dev:h5"
echo.
echo Waiting up to 60 seconds for backend (5000) and H5 (5173) to become ready ...
"%BACKEND%\venv\Scripts\python.exe" "%~dp0check_env.py" --wait 60
set "CHK=%ERRORLEVEL%"
echo.
if "%CHK%"=="0" (
  echo Started successfully. Open in browser:
  echo   H5 user app    http://localhost:5173/
  echo   Admin login    http://localhost:5173/#/pages/admin/login
  echo   Backend health http://127.0.0.1:5000/api/v1/health
  echo   WeChat app     import source\miniprogram-1 in WeChat DevTools - miniprogramRoot is wechat
) else (
  echo Services are not fully ready. Check the [FAIL] items above and the two new windows.
)
echo.
echo Note: closing this window does NOT stop the services. Run deploy\stop_all.bat to stop them.
if /i not "%~1"=="--no-pause" pause
endlocal
