@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0" || exit /b 1
set "PYTHONIOENCODING=utf-8"
set "MA=%~1"
if not defined MA set "MA=all"
python "%~dp0lmg.py" render "%MA%"
set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
