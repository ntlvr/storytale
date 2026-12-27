@echo off
setlocal
cd /d "%~dp0"
if not defined LOVE_HOME set "LOVE_HOME=D:\LOVE"
set "RUNTIME=%LOVE_HOME%\love.exe"
if not exist "%RUNTIME%" set "RUNTIME=%ProgramFiles%\LOVE\love.exe"
if not exist "%RUNTIME%" (
  echo LOVE 11.5 required. Set LOVE_HOME to the folder containing love.exe
  pause
  exit /b 1
)
start "" "%RUNTIME%" . landscape
