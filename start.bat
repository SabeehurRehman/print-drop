@echo off
title PrintDrop - keep this window open
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo First run: setting up PrintDrop. This takes a minute...
  where py >nul 2>nul && (py -3 -m venv .venv) || (python -m venv .venv)
  if not exist ".venv\Scripts\python.exe" (
    echo.
    echo Python is not installed. Install it from https://www.python.org/downloads/
    echo and tick "Add python.exe to PATH" during install. Then run start.bat again.
    pause
    exit /b 1
  )
  ".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || (
    echo Could not install the required packages. Check the internet connection.
    pause
    exit /b 1
  )
)

:run
".venv\Scripts\python.exe" app.py
echo.
echo PrintDrop stopped. Restarting in 5 seconds (close this window to quit)...
timeout /t 5 >nul
goto run
