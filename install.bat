@echo off
rem Installs Kairos-World in this folder and starts it. Safe to run again: it only adds what is missing.
rem   install.bat -Yes -NoStart     answer yes to everything, and don't open it afterwards
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\install.ps1" %*
if errorlevel 1 (
  echo.
  pause
  exit /b 1
)
