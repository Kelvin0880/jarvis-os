@echo off
title JARVIS OS
cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
    echo No encontre el entorno virtual en venv\.
    echo Corre esto primero: python -m venv venv ^&^& venv\Scripts\python.exe -m pip install -r requirements.txt
    pause
    exit /b 1
)

echo Iniciando JARVIS OS...
"venv\Scripts\python.exe" -m hud.dashboard

if errorlevel 1 (
    echo.
    echo JARVIS se cerro con un error. Revisa el mensaje de arriba.
    pause
)
