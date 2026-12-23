@echo off
rem Starts the AI on this computer and opens the game. Close this window to stop.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run setup.bat first. & pause & exit /b 1)
if not exist web\dist\index.html (echo The game window is missing. In the folder web, run: npm install, then npm run build & pause & exit /b 1)
start "" /b cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:8811"
.venv\Scripts\python -m giveaway.server
pause
