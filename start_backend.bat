@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  set "PY=%~dp0.venv\Scripts\python.exe"
) else (
  set "PY=python"
)
cd backend
"%PY%" -c "import fastapi,uvicorn,dotenv,multipart" 2>nul
if errorlevel 1 (
  echo Install backend dependencies: python -m pip install -r requirements.txt
  pause
  exit /b 1
)
start "" http://127.0.0.1:8000/fallback
"%PY%" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
pause
