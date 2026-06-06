@echo off
chcp 65001 >nul
title Super 3D Pro - Local Engine
color 0A

echo ===================================================
echo     Welcome to Super 3D Pro
echo ===================================================
echo.

:: Try to find Python
where python 2>nul >nul
if %errorlevel% neq 0 (
    where python3 2>nul >nul
    if %errorlevel% neq 0 (
        where py 2>nul >nul
        if %errorlevel% neq 0 (
            echo [ERROR] Python not found! Please install Python 3.10+ and check "Add to PATH".
            echo Download: https://www.python.org/downloads/
            pause
            exit /b
        )
        set PYTHON=py
    ) else (
        set PYTHON=python3
    )
) else (
    set PYTHON=python
)

:: Check Python version
%PYTHON% -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" 2>nul
if %errorlevel% neq 0 (
    echo [WARNING] Python 3.10+ is recommended. Current version:
    %PYTHON% --version
    echo.
)

echo.

:: Network selection
echo [NETWORK SETUP]
echo [1] Global Network (Default for International users)
echo [2] Mainland China (uses Tsinghua mirror for faster downloads)
set /p net_choice="Select your network (1 or 2, then press Enter): "

set PIP_MIRROR=
if "%net_choice%"=="2" (
    echo [SYSTEM] Mainland China mode activated. Using Tsinghua PyPI and HF-Mirror...
    set PIP_MIRROR=-i https://pypi.tuna.tsinghua.edu.cn/simple
    set HF_ENDPOINT=https://hf-mirror.com
) else (
    echo [SYSTEM] Global network mode activated...
)

:: Check and create virtual environment
if not exist "venv\Scripts\python.exe" (
    echo [SYSTEM] Creating virtual environment...
    %PYTHON% -m venv venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment!
        pause
        exit /b
    )
)

:: Install dependencies
echo [SYSTEM] Installing dependencies (this may take a few minutes)...
venv\Scripts\python.exe -m pip install --upgrade pip %PIP_MIRROR%
venv\Scripts\python.exe -m pip install -r requirements.txt %PIP_MIRROR%
if %errorlevel% neq 0 (
    echo [WARNING] Some dependencies may have failed to install.
    echo You can manually run: venv\Scripts\pip install -r requirements.txt
)

echo.
echo [SYSTEM] ===================================================
echo [SYSTEM]  Starting server...
echo [SYSTEM]  Open browser to: http://localhost:8888
echo [SYSTEM]  Mobile access: http://YOUR_IP:8888
echo [SYSTEM] ===================================================
echo.

:: Start application
venv\Scripts\python.exe main.py

echo.
echo [SYSTEM] Server stopped.
pause

