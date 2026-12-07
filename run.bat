@echo off
title ClassCheck Server
echo ========================================================
echo  Starting ClassCheck (Single Port Mode - Port 5000)
echo ========================================================
cd /d "%~dp0backend"
echo Ensuring database is initialized...
python seed.py
echo Starting Flask server on http://localhost:5000 ...
start http://localhost:5000
python app.py
pause
