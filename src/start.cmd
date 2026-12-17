@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
    echo Set up the Python environment using README.md first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m src.sahayak.server
if errorlevel 1 pause
