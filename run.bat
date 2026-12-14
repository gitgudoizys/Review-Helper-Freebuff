@echo off
REM Start Anime Review Studio, then open http://127.0.0.1:3000
cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (
  py -3 server.py
  goto :end
)

where python >nul 2>nul
if %errorlevel%==0 (
  python server.py
  goto :end
)

echo Python was not found. Install Python 3.9 or newer from https://www.python.org/downloads/
echo Tick "Add python.exe to PATH" in the installer.
pause

:end
