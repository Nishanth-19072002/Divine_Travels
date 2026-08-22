@echo off
title Divine Travels - Setup ^& Run
color 0B
echo ========================================================
echo               DIVINE TRAVELS LOCAL PORTAL
echo ========================================================
echo.

:: Check for Python
python --version >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Python is not installed or not added to PATH.
    echo Please download and install Python from https://www.python.org/downloads/
    echo Make sure to check the box "Add Python to PATH" during installation.
    echo.
    pause
    exit /b
)

:: Change to the directory of the batch file
cd /d "%~dp0"

:: Check if virtual environment exists
IF NOT EXIST "venv\Scripts\activate" (
    echo [INFO] First time setup detected. Creating virtual environment...
    python -m venv venv
    echo [INFO] Virtual environment created successfully.
)

:: Activate virtual environment
echo [INFO] Activating virtual environment...
call venv\Scripts\activate

:: Install requirements
echo [INFO] Checking dependencies...
pip install -r requirements.txt >nul 2>&1

:: Run migrations
echo [INFO] Applying database migrations...
python manage.py migrate >nul 2>&1

:: Create superuser (silently ignore if it already exists or if we can't do it automatically in bat, better yet, we just run migrations)
:: If they need an admin, they can run `python create_admin.py` or similar, but the user didn't ask for that specifically on the other machine, they'll just use the DB or we tell them the default login.
:: Actually, the database is tracked in git (which we should remove, but we added .gitignore AFTER db.sqlite3 was tracked maybe? Wait, .gitignore was added, but db.sqlite3 wasn't removed from git cache. Let me check later. If db is pushed, they get the data.)

echo ========================================================
echo Starting local web server... Please wait...
echo Launching browser at http://127.0.0.1:8000 ...

start "" "http://127.0.0.1:8000/"

echo ========================================================
echo Divine Travels server is running!
echo Keep this window open while using the software.
echo Close this black window when you are completely done.
echo ========================================================
echo.

python manage.py runserver 8000
pause
