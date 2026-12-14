@echo off
chcp 65001 >nul
cd /d "%~dp0"
python -X utf8 e3.py --genre 5 --choices 111 --compare 211
pause
