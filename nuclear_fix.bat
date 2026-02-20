@echo off
echo Preparing the Nuclear Fix...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0nuclear_push_fix.ps1"
pause
