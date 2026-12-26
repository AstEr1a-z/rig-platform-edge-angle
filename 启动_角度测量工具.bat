@echo off
chcp 65001 >nul
cd /d "%~dp0solution"
where python >nul 2>nul
if errorlevel 1 (
  "C:\Program Files\Python312\python.exe" measure_app.py
) else (
  python measure_app.py
)
if errorlevel 1 pause
