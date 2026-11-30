@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0" || exit /b 1
set "PYTHONIOENCODING=utf-8"
set "MA=%~1"
if not defined MA set /p "MA=Nhap ma video can kiem tra, vd 15: "
if not defined MA exit /b 1
python "%~dp0lmg.py" check "%MA%"
set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
