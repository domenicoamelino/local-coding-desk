@echo off
setlocal
node "%~dp0browser-kit\launch.mjs" %*
if errorlevel 1 pause
