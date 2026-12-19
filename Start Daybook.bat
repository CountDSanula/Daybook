@echo off
cd /d "%~dp0"
py -3 "%~dp0daybook.py"
if errorlevel 1 pause
