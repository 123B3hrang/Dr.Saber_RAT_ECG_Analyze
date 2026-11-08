@echo off
cd /d "%~dp0"

REM If standalone EXE exists, launch it directly in windowed mode
if exist "dist\SaberECG.exe" (
    start "" "dist\SaberECG.exe"
    exit /b 0
)

REM Otherwise launch pythonw (windowless python) from virtual environment
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" saber_nicegui.py
    exit /b 0
)

start "" pythonw saber_nicegui.py
exit /b 0
