@echo off
title Local Coding Desk - keep open to stay connected
python -B "%~dp0open-desk.py"
if errorlevel 1 pause
