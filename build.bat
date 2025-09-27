@echo off
REM Crypto Data Management System - Windows Build Script
REM This script creates a standalone executable for Windows using PyInstaller

echo ================================================
echo Building Crypto Data Management System
echo ================================================

REM Check if Python is available
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)

REM Check if virtual environment exists, create if not
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install/upgrade required packages
echo Installing build dependencies...
pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller auto-py-to-exe

REM Clean previous builds
echo Cleaning previous builds...
if exist "dist" rmdir /s /q dist
if exist "build" rmdir /s /q build
if exist "*.spec" del *.spec

REM Create executable
echo Building executable...
pyinstaller --onefile ^
    --windowed ^
    --name "CryptoDataManager" ^
    --icon=assets/icon.ico ^
    --add-data "src;src" ^
    --add-data "README.md;." ^
    --add-data "LICENSE;." ^
    --hidden-import PySide6.QtCore ^
    --hidden-import PySide6.QtGui ^
    --hidden-import PySide6.QtWidgets ^
    --hidden-import sqlite3 ^
    --hidden-import openpyxl ^
    --hidden-import pandas ^
    --hidden-import requests ^
    --hidden-import json ^
    --hidden-import datetime ^
    --hidden-import threading ^
    --hidden-import queue ^
    --hidden-import logging ^
    --hidden-import configparser ^
    --hidden-import fuzzywuzzy ^
    --hidden-import schedule ^
    --paths src ^
    main.py

if %errorlevel% neq 0 (
    echo ERROR: Build failed!
    pause
    exit /b 1
)

REM Create distribution folder
echo Creating distribution package...
if not exist "release" mkdir release
copy "dist\CryptoDataManager.exe" "release\"
copy "README.md" "release\"
copy "LICENSE" "release\"
copy "requirements.txt" "release\"

REM Create sample configuration
echo Creating sample configuration...
if not exist "release\config" mkdir release\config
echo {> release\config\sample_config.json
echo   "api": {>> release\config\sample_config.json
echo     "priority_order": ["Bybit", "Binance", "Kraken"],>> release\config\sample_config.json
echo     "timeout_seconds": 30,>> release\config\sample_config.json
echo     "retry_attempts": 3>> release\config\sample_config.json
echo   },>> release\config\sample_config.json
echo   "data_fetching": {>> release\config\sample_config.json
echo     "default_interval": "1h",>> release\config\sample_config.json
echo     "default_period_days": 365,>> release\config\sample_config.json
echo     "default_storage_format": "sqlite">> release\config\sample_config.json
echo   },>> release\config\sample_config.json
echo   "storage": {>> release\config\sample_config.json
echo     "data_directory": "data",>> release\config\sample_config.json
echo     "compress_csv": true,>> release\config\sample_config.json
echo     "compression_threshold_mb": 1.0>> release\config\sample_config.json
echo   }>> release\config\sample_config.json
echo }>> release\config\sample_config.json

REM Create startup script
echo Creating startup script...
echo @echo off> release\start.bat
echo echo Starting Crypto Data Management System...>> release\start.bat
echo CryptoDataManager.exe>> release\start.bat
echo pause>> release\start.bat

echo ================================================
echo Build completed successfully!
echo ================================================
echo.
echo Distribution files created in 'release' folder:
echo - CryptoDataManager.exe (Main executable)
echo - README.md (Documentation)
echo - LICENSE (MIT License)
echo - requirements.txt (Dependencies list)
echo - config\sample_config.json (Sample configuration)
echo - start.bat (Startup script)
echo.
echo You can now distribute the 'release' folder to users.
echo The executable is standalone and doesn't require Python installation.
echo.
pause
cd dist
if exist "C:\Program Files\7-Zip\7z.exe" (
    "C:\Program Files\7-Zip\7z.exe" a -tzip CryptoDataManager-windows.zip CryptoDataManager\
) else (
    powershell Compress-Archive -Path CryptoDataManager -DestinationPath CryptoDataManager-windows.zip
)

echo Build completed! Check dist\ folder for executable.