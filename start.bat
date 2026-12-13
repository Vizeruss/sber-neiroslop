@echo off
setlocal
cd /d "%~dp0EVRAZ_Develop_Final_v2"
call "start.bat" %*
exit /b %ERRORLEVEL%
