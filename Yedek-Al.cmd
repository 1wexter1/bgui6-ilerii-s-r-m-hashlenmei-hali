@echo off
setlocal
cd /d "%~dp0" || exit /b 1
chcp 65001 >nul
python -X utf8 backup.py --al
if errorlevel 1 echo Yedek alinamadi. Yukaridaki hatayi kontrol edin.
pause
