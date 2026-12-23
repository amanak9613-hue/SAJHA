@echo off
setlocal
cd /d "%~dp0"
echo SAJHA - standalone offline demo with SQLite and simulated payments.
echo Keep this window open. Press Ctrl+C here to stop.
python -u preview.py 5205
if errorlevel 1 pause
