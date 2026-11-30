@echo off
cd /d "%~dp0"
pip install -r requirements.txt
where ffmpeg >nul 2>nul || winget install --id Gyan.FFmpeg -e
echo.
echo Cai dat xong. Mo lai cua so neu vua cai FFmpeg.
pause