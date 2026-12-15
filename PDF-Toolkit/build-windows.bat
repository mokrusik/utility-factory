@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --onedir --name PDF-Toolkit app.py
if errorlevel 1 goto failed
echo Output: dist\PDF-Toolkit\PDF-Toolkit.exe
pause
exit /b 0
:failed
echo Build failed. See messages above.
pause
exit /b 1
