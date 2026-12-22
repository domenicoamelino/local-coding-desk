@echo off
setlocal
cd /d "%~dp0" || exit /b 1
title OpenCode Peers - Tech Lead and Developer
if exist "%LocalAppData%\Programs\Python\Python312\python.exe" (
  "%LocalAppData%\Programs\Python\Python312\python.exe" -B -u -X utf8 peers.py
) else (
  python -B -u -X utf8 peers.py
)
if errorlevel 1 pause
