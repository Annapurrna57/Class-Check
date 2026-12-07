@echo off
title ClassCheck Development Launcher
echo ========================================================
echo  Starting ClassCheck in Development Mode (Flask + Vite)
echo ========================================================
cd /d "%~dp0backend"
echo Ensuring database is initialized...
python seed.py
echo Starting Backend API on http://127.0.0.1:5000 ...
start "ClassCheck Backend" cmd /k "python app.py"

cd /d "%~dp0frontend"
echo Starting Vite Frontend with Hot-Reloading...
start "ClassCheck Frontend" cmd /k "npm run dev"

echo.
echo ClassCheck is running!
echo Backend API: http://127.0.0.1:5000
echo Frontend UI: Check the Vite console window (usually http://localhost:5173 or 5175)
echo.
pause
