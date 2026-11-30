@echo off
setlocal
title LMG Studio - Sua, kiem tra va dung video
chcp 65001 >nul
set "PYTHONIOENCODING=utf-8"
python "%~dp0..\studio\demo_mot_nhap.py" --tung-buoc
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
exit /b %RESULT%
