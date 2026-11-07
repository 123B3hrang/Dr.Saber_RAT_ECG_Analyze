@echo off
title Dr. Saber Rat ECG Analysis Tool
echo ========================================================
echo      Dr. Saber Rat ECG Analysis Tool (Standalone)
echo         100%% Offline - Zero Internet Required
echo ========================================================
echo.
echo [1/2] Verifying Python Environment...
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python was not found in PATH!
    pause
    exit /b 1
)

echo [2/2] Launching Dr. Saber Analysis Dashboard...
echo Opening Web Interface at http://127.0.0.1:7860 ...
echo (Press Ctrl+C in this console to stop the application)
echo.

python saber_gradio.py

pause
