@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" -m flask --app run activer-demo
pause
