@echo off
title Divine Travels - Billing & Operations Portal
echo ========================================================
echo               DIVINE TRAVELS LOCAL PORTAL
echo ========================================================
echo Starting local web server... Please wait...
echo.

cd /d "%~dp0"

echo Launching browser at http://127.0.0.1:8000 ...
start "" "http://127.0.0.1:8000/"

echo ========================================================
echo Divine Travels server is running!
echo Keep this window open while using the software.
echo Close this window when you are done.
echo ========================================================
echo.

python manage.py runserver 8000
pause
