@echo off
rem Opens Kairos-World at http://127.0.0.1:8830 and starts its model engine in the background.
rem Uses the Python that install.bat set up here (.venv), or the one on your PATH.
cd /d "%~dp0"
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import fastapi, uvicorn, yaml, pydantic, httpx" 2>nul
if errorlevel 1 (
  echo Kairos-World isn't installed yet. Run install.bat first.
  pause
  exit /b 1
)
title Kairos-World
"%PY%" -m kworld serve --engine --open %*
if errorlevel 1 pause
