@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist .venv (
  python -m venv .venv || (echo Python is not installed. Get it from python.org & pause & exit /b 1)
)
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\pip install -r requirements.txt pyinstaller
.venv\Scripts\pyinstaller --noconfirm --onefile --windowed --name InboxSweep --icon assets\icon.ico --add-data "assets;assets" --collect-data qtawesome --hidden-import keyring.backends.Windows --paths app app\main.py
echo.
echo Done: dist\InboxSweep.exe
pause
