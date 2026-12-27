@echo off
setlocal
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" "brang.py"
) else (
    py -3 "brang.py"
)

if errorlevel 1 (
    echo.
    echo Brang OS could not start. Make sure Python 3.8 or newer is installed,
    echo or run setup_brang_os.bat first.
    pause
)
