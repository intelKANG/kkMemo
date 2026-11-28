@echo off
setlocal
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "SCRIPT_DIR=%~dp0"
if "%SCRIPT_DIR:~-1%"=="\" set "SCRIPT_DIR=%SCRIPT_DIR:~0,-1%"

where py >nul 2>nul
if errorlevel 1 goto :use_python
py -3 -c "import sys" >nul 2>nul
if errorlevel 1 goto :use_python

py -3 "%SCRIPT_DIR%\99-system\scripts\kkmemo_cli.py" --repo-root "%SCRIPT_DIR%" %*
exit /b %ERRORLEVEL%

:use_python
python "%SCRIPT_DIR%\99-system\scripts\kkmemo_cli.py" --repo-root "%SCRIPT_DIR%" %*
exit /b %ERRORLEVEL%
