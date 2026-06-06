@echo off
chcp 65001 >nul
title Super 3D Pro - Dual Network Launcher
color 0A

echo ===================================================
echo     Welcome to Super 3D Pro Local Engine
echo ===================================================
echo.

:: Check Python Installation
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found! Please install Python 3.10+ and check "Add to PATH".
    pause
    exit /b
)

:: 🌟 核心国际化优化：双路网络智能选择
echo [NETWORK SETUP]
echo [1] Global Network (Default for International users)
echo [2] Mainland China (Mainland users press 2 to use Mirrors)
set /p net_choice="Select your network (1 or 2, then press Enter): "

set PIP_MIRROR=
if "%net_choice%"=="2" (
    echo [SYSTEM] Mainland China mode activated. Using Tsinghua PyPI and HF-Mirror...
    :: 设置 pip 走清华镜像
    set PIP_MIRROR=-i https://pypi.tuna.tsinghua.edu.cn/simple
    :: 设置 AI 权重下载走国内镜像代理
    set HF_ENDPOINT=https://hf-mirror.com
) else (
    echo [SYSTEM] Global network mode activated...
)

:: Check and Create Virtual Environment
if not exist "venv\Scripts\python.exe" (
    echo [SYSTEM] Creating Virtual Environment...
    python -m venv venv
)

:: Install Dependencies
echo [SYSTEM] Checking dependencies... (This may take a few minutes)
venv\Scripts\python.exe -m pip install --upgrade pip %PIP_MIRROR%
venv\Scripts\python.exe -m pip install -r requirements.txt %PIP_MIRROR%

echo.
echo [SYSTEM] Starting Server... Will open in browser automatically.
echo ===================================================

:: Start Application
venv\Scripts\python.exe main.py

pause