@echo off
rem Starts Photos in its own window. First run installs everything (a few minutes).
rem   Photos.bat            -> desktop app (own window)
rem   Photos.bat --browser  -> run in your web browser instead
cd /d "%~dp0"
set HF_HUB_DISABLE_SYMLINKS_WARNING=1
if not exist ".venv\Scripts\python.exe" (
    echo First run: installing, this takes a few minutes...
    python -m venv .venv || goto :error
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\pip.exe" install -r requirements.txt || goto :error
    powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_shortcuts.ps1"
)
if /i "%~1"=="--browser" (
    ".venv\Scripts\python.exe" -m app
) else (
    start "" ".venv\Scripts\pythonw.exe" -m app.desktop
)
goto :eof

:error
echo.
echo Setup failed. Make sure Python 3.12+ is installed from python.org.
pause
