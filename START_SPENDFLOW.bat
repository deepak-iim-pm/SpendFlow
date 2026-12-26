@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>&1
if not errorlevel 1 (
    python app.py --open
) else (
    where py >nul 2>&1
    if errorlevel 1 (
        echo Python is not installed or not on PATH. Install Python 3.10 or later.
        pause
        exit /b 1
    )
    py -3 app.py --open
)
if errorlevel 1 pause
