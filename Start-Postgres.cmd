@echo off
setlocal
cd /d "%~dp0"
python -B postgres_demo.py %*
if errorlevel 1 pause
