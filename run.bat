@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist .venv (
  echo Setting up for the first time...
  python -m venv .venv || (echo Python is not installed. Get it from python.org & pause & exit /b 1)
  .venv\Scripts\python -m pip install --upgrade pip
  .venv\Scripts\pip install -r requirements.txt
)
start "" .venv\Scripts\pythonw app\main.py
