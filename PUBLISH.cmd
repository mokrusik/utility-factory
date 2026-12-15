@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\publish-github.ps1" -Confirm
if errorlevel 1 echo Publication not completed. See the error above.
pause
