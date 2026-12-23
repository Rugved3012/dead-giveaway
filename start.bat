@echo off
rem Starts the AI on this computer and opens the game. Close this window to stop.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run setup.bat first. & pause & exit /b 1)
if not exist web\dist\index.html (echo The game window is missing. Run setup.bat first. & pause & exit /b 1)
.venv\Scripts\python -m giveaway.server --open
pause
