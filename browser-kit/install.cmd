@echo off
setlocal
pushd "%~dp0"
call npm.cmd ci --ignore-scripts --no-fund || exit /b 1
node setup.mjs install || exit /b 1
popd
