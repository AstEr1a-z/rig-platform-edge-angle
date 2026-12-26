@echo off
chcp 65001 >nul
cd /d "%~dp0solution"
python run_experiments.py
python make_figures.py
pause
