@echo off
setlocal
chcp 65001 >nul
set "PYTHONIOENCODING=utf-8"
python "%~dp0tim_video_threads.py" %*
set "RESULT=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %RESULT%
