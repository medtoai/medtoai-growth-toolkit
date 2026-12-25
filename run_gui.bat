@echo off
setlocal
cd /d "%~dp0"

REM Use local virtual environment if present; otherwise fall back to py / python
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" source\main.py
) else (
  where py >nul 2>nul
  if %errorlevel%==0 (
    py source\main.py
  ) else (
    python source\main.py
  )
)

if %errorlevel% neq 0 (
  echo.
  echo Application exited with error code %errorlevel%.
  pause
)
