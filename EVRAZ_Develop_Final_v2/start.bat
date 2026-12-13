@echo off
setlocal
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 (
  echo Node.js is required. Install Node.js 22 or newer and retry.
  pause
  exit /b 1
)
set "PYTHONUTF8=1"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "scripts\configure-gigachat.ps1"
if errorlevel 1 (
  echo GigaChat setup failed.
  pause
  exit /b 1
)
node "scripts\dev.mjs" %*
set "EXIT_CODE=%ERRORLEVEL%"
if "%EXIT_CODE%"=="0" exit /b 0
if "%EXIT_CODE%"=="130" exit /b 0
if "%EXIT_CODE%"=="3221225786" exit /b 0
echo Startup failed with exit code %EXIT_CODE%.
pause
exit /b %EXIT_CODE%
