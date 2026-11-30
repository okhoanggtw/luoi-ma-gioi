@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0" || exit /b 1
set "PYTHONIOENCODING=utf-8"
if "%~1"=="" (
    python "%~dp0lmg.py" auto
) else (
    python "%~dp0lmg.py" auto "%~1"
)
set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
