@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if exist "%LocalAppData%\Programs\Python\Python312\python.exe" (
  "%LocalAppData%\Programs\Python\Python312\python.exe" -B -u -X utf8 setup_peers.py
) else (
  python -B -u -X utf8 setup_peers.py
)
if errorlevel 1 (pause & exit /b 1)
echo Finished.
pause
