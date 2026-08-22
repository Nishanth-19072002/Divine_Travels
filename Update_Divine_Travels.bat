@echo off
TITLE Divine Travels - Update System
color 0B

echo ========================================================
echo Divine Travels - Updater
echo ========================================================
echo.

:: Check if git is initialized
IF EXIST ".git" (
    echo [INFO] Pulling latest updates from GitHub...
    git pull origin main
    
    echo [INFO] Updating requirements...
    call venv\Scripts\activate
    pip install -r requirements.txt
    
    echo [INFO] Applying any new database changes...
    python manage.py migrate
    
    echo.
    echo ========================================================
    echo Update Complete! Your data is completely safe.
    echo You can now close this window and run Start_Divine_Travels.bat
    echo ========================================================
) ELSE (
    echo [WARNING] This folder is not connected to Git.
    echo If you downloaded the ZIP file manually from GitHub, you cannot auto-update.
    echo.
    echo HOW TO UPDATE MANUALLY WITHOUT LOSING DATA:
    echo 1. Download and extract the new ZIP from GitHub to a NEW folder.
    echo 2. Copy the "db.sqlite3" file from this old folder.
    echo 3. Paste it into the new folder (replace the file if asked).
    echo 4. Run Start_Divine_Travels.bat in the new folder.
    echo.
)

pause
