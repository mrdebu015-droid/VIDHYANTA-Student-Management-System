@echo off
title Advanced Student Management System
color 0A

echo.
echo ================================================================
echo    ADVANCED STUDENT MANAGEMENT SYSTEM
echo ================================================================
echo    Professional Educational Platform
echo    AI-Powered Features
echo    Mobile-Friendly Design
echo    Enterprise Security
echo ================================================================
echo.

echo Starting system...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)

REM Start the application
echo Opening browser and starting server...
echo.
echo ================================================================
echo    SYSTEM READY!
echo ================================================================
echo    URL: http://localhost:5000
echo    For Teachers: Register to get started
echo    For Students: Login with teacher credentials
echo ================================================================
echo.

REM Start the application
python app.py

pause
