@echo off
setlocal
chcp 65001 >nul
set "PYTHONIOENCODING=utf-8"
python "%~dp0..\studio\demo_mot_nhap.py"
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
exit /b %RESULT%
