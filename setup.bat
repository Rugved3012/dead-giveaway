@echo off
rem Installs everything Dead Giveaway needs into this folder. Needs Python 3.12, Node.js, an NVIDIA card with 6 GB and about 10 GB of disk.
cd /d "%~dp0"
where py >nul 2>nul && (py -3.12 -m venv .venv) || (python -m venv .venv)
if errorlevel 1 (echo Python 3.12 is missing. Get it from https://www.python.org/downloads/ & pause & exit /b 1)
.venv\Scripts\python -m pip install -r requirements.txt || (echo The installation stopped. Check the internet connection and run this again. & pause & exit /b 1)
echo Downloading the AI, 3.6 GB. This happens once.
.venv\Scripts\python -c "from huggingface_hub import snapshot_download as s; s('unsloth/Qwen3-4B-unsloth-bnb-4bit', allow_patterns=['*.json','*.safetensors','*.txt','*.jinja'])" || (echo The download stopped. Run this again, it continues where it was. & pause & exit /b 1)
echo Building the game window.
where npm >nul 2>nul || (echo Node.js is missing. Get it from https://nodejs.org and run this again. & pause & exit /b 1)
pushd web
call npm ci && call npm run build
if errorlevel 1 (popd & echo The game window could not be built. & pause & exit /b 1)
popd
echo Ready. Start the game with start.bat
pause
