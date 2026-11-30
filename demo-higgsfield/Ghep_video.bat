@echo off
setlocal DisableDelayedExpansion
set "intro=%~f1"
pushd "%~dp0" || exit /b 1

set "body=%~dp0..\studio\projects\36\out\36_final.mp4"
set "kind=higgsfield"
if not defined intro set "intro=%~dp0intro.mp4"
if "%~1"=="" if not exist "%intro%" (
    set "intro=%~dp0intro_du_phong.mp4"
    set "kind=du_phong"
)
if /i "%intro%"=="%~dp0intro_du_phong.mp4" set "kind=du_phong"

if not exist "%body%" (
    echo Khong tim thay video 36 goc trong studio\projects\36\out.
    goto failed
)
if not exist "%intro%" (
    echo Khong tim thay video mo dau. Keo file MP4 tha vao Ghep_video.bat.
    goto failed
)

set "ffmpeg="
if defined FFMPEG_EXE if exist "%FFMPEG_EXE%" set "ffmpeg=%FFMPEG_EXE%"
if not defined ffmpeg if exist "%~dp0ffmpeg.exe" set "ffmpeg=%~dp0ffmpeg.exe"
if not defined ffmpeg for /f "delims=" %%F in ('where ffmpeg.exe 2^>nul') do if not defined ffmpeg set "ffmpeg=%%F"
if not defined ffmpeg for /d %%D in ("%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*") do for /d %%V in ("%%~fD\ffmpeg*") do if not defined ffmpeg if exist "%%~fV\bin\ffmpeg.exe" set "ffmpeg=%%~fV\bin\ffmpeg.exe"
if not defined ffmpeg set "known_ffmpeg=%USERPROFILE%\.codex\visualizations\2026\11\19\01a1f3e4-73df-7b82-a279-c0565b8099ae\portable\BAO_TANG_SO_NHOM_2\node_modules\ffmpeg-static\ffmpeg.exe"
if not defined ffmpeg if exist "%known_ffmpeg%" set "ffmpeg=%known_ffmpeg%"
if not defined ffmpeg (
    echo Khong tim thay FFmpeg. Hay them FFmpeg vao PATH hoac dat ffmpeg.exe canh file BAT.
    goto failed
)

:new_name
set "output=%~dp0video_36_%kind%_%RANDOM%_%RANDOM%.mp4"
if exist "%output%" goto new_name
set "work=%output%.part"
if exist "%work%" goto new_name

echo Dang xuat video 36 voi 3 giay mo dau [%kind%]...
"%ffmpeg%" -hide_banner -loglevel error -stats -n -i "%body%" -i "%intro%" -filter_complex "[0:v]scale=720:1280,setsar=1,fps=30[base];[1:v]scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,setsar=1,fps=30,trim=duration=3,setpts=PTS-STARTPTS[intro];[base][intro]overlay=eof_action=pass:repeatlast=0:enable='lt(t,3)'[video]" -map "[video]" -map 0:a:0 -c:v libx264 -preset ultrafast -crf 23 -pix_fmt yuv420p -c:a copy -movflags +faststart -f mp4 "%work%"
if errorlevel 1 goto failed
move /-y "%work%" "%output%" <nul >nul
if errorlevel 1 goto failed

echo.
echo Da xuat: "%output%"
if /i "%~2"=="--no-preview" goto done
start "" "%output%"
goto done

:failed
if defined work if exist "%work%" del /q "%work%"
if /i not "%~2"=="--no-preview" pause
popd
exit /b 1

:done
popd
exit /b 0
