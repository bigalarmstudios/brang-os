@echo off
setlocal
cd /d "%~dp0"
title Brang OS Setup

echo.
echo Welcome to Brang OS Setup (TUI edition)
echo This only needs to be done once on this computer.
echo.

py -3 --version >nul 2>nul
if errorlevel 1 goto :python_missing

echo Python 3 is available. No extra packages are needed.
echo Setup complete. You can now double-click start_brang_os.bat.
pause
exit /b 0

:python_missing
echo Python 3 was not found on this computer.
echo Install Python 3.8 or newer from https://www.python.org/downloads/
echo and tick "Add Python to PATH" during installation.
start "" "https://www.python.org/downloads/"
pause
exit /b 1
