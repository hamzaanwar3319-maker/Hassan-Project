@echo off
setlocal
cd /d "%~dp0"
python -m pip install -r requirements.txt
if errorlevel 1 goto failed
python -m PyInstaller --noconfirm --clean --onefile --windowed --name "HAS-Admin" --add-data "templates;templates" --add-data "static;static" admin_launcher.py
if errorlevel 1 goto failed
python -m PyInstaller --noconfirm --clean --onefile --windowed --name "HAS-User" user_launcher.py
if errorlevel 1 goto failed
echo.
echo Build complete:
echo dist\HAS-Admin.exe
echo dist\HAS-User.exe
pause
exit /b 0
:failed
echo Build failed. Read the error above.
pause
exit /b 1
