@echo off
echo ==========================================
echo      Saber Analysis Tool Launcher
echo       (NiceGUI - Premium Version)
echo ==========================================

echo [1/2] Checking Dependencies...
py -3.12 -m pip install nicegui plotly -q

echo [2/2] Launching Application...
py -3.12 saber_nicegui.py "Sample/sample 4.adicht"

pause
