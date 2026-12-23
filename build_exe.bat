@echo off
python -m pip install -r requirements.txt
python -m PyInstaller --onefile --windowed --name HAS launcher.py
echo.
echo EXE output: dist\HAS.exe
pause
