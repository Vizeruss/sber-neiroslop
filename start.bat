@echo off
chcp 65001 >nul
rem ---------------------------------------------------------------------------
rem  Запуск всего проекта на Windows: бэкенд (FastAPI, :8000) и фронтенд
rem  (Vite, :5173). Подготовка окружения и запуск серверов — scripts\dev.mjs.
rem
rem  Использование:
rem    start.bat               режим разработки, браузер открывается
rem    start.bat --no-browser  без открытия браузера
rem ---------------------------------------------------------------------------
setlocal
cd /d "%~dp0"

where node >nul 2>nul
if not errorlevel 1 goto :run

echo Node.js не найден. Установите Node.js 22+ с https://nodejs.org/ и запустите файл снова.
pause
exit /b 1

:run
set "PYTHONUTF8=1"
node "scripts\dev.mjs" %*
set "EXIT_CODE=%ERRORLEVEL%"
if "%EXIT_CODE%"=="0" goto :done
rem 130 — Ctrl+C, 3221225786 — окно консоли закрыто: это не ошибка запуска.
if "%EXIT_CODE%"=="130" goto :done
if "%EXIT_CODE%"=="3221225786" goto :done

echo.
echo Запуск завершился с ошибкой ^(код %EXIT_CODE%^).
pause

:done
exit /b %EXIT_CODE%
