@echo off
chcp 65001 >nul
setlocal
set "SCRIPT=%~dp0control.py"
set "PY=%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe"
if not exist "%PY%" set "PY=python"
if not exist "%SCRIPT%" goto missing
"%PY%" -X utf8 "%SCRIPT%" start
pause
exit /b
:missing
echo Eksik dosya. Python veya Bibliotheca klasoru tasinmis.
echo %SCRIPT%
pause
