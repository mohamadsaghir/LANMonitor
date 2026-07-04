@echo off
title LAN Speed Monitor Installer (64-bit)
cls
echo ==================================================
echo     LAN Speed Monitor - 64-bit Installer
echo ==================================================
echo.

:: Check if Python is already installed
python --version >nul 2>&1
if %errorlevel% equ 0 (
    echo [INFO] Python is already installed and in your PATH.
    goto SETUP_WIDGET
)

:: Check default 64-bit installation folder
set "USER_PYTHON_64=%USERPROFILE%\AppData\Local\Programs\Python\Python38\python.exe"

if exist "%USER_PYTHON_64%" (
    echo [INFO] Python 3.8 (64-bit) found in default folder.
    goto SETUP_WIDGET
)

echo [INFO] Python 3.8 (64-bit) is not installed. Starting setup...
echo.

set "URL=https://www.python.org/ftp/python/3.8.10/python-3.8.10-amd64.exe"
echo [INFO] Downloading Python 3.8.10 (64-bit) installer...
echo Please wait...
echo.

:: Download using PowerShell with TLS 1.2 enabled
powershell -NoProfile -Command "[Net.ServicePointManager]::SecurityProtocol = 3072; (New-Object System.Net.WebClient).DownloadFile('%URL%', '%TEMP%\python_installer_x64.exe')"

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Failed to download Python. Please check your internet connection.
    pause
    exit /b 1
)

echo [INFO] Installing Python 3.8.10 (64-bit)...
echo Please wait until the installation progress bar completes.
echo.

:: Run installer
"%TEMP%\python_installer_x64.exe" /passive PrependPath=1 Include_test=0

:: Clean up
del "%TEMP%\python_installer_x64.exe" 2>nul

:: Verify
if not exist "%USER_PYTHON_64%" (
    echo.
    echo [ERROR] Python 64-bit installation was cancelled or failed.
    pause
    exit /b 1
)

echo [SUCCESS] Python 64-bit installed successfully!
echo.

:SETUP_WIDGET
echo ==================================================
echo             Setting Up LAN Speed Widget
echo ==================================================
echo.

set /p STARTUP_CHOICE="Do you want the widget to start automatically with Windows? (Y/N): "

if /i "%STARTUP_CHOICE%"=="Y" (
    echo.
    echo Creating startup shortcut...
    set SCRIPT="%TEMP%\%RANDOM%-%RANDOM%.vbs"
    echo Set oWS = WScript.CreateObject("WScript.Shell") >> %SCRIPT%
    echo sLinkFile = "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\LANSpeedMonitor.lnk" >> %SCRIPT%
    echo Set oLink = oWS.CreateShortcut(sLinkFile) >> %SCRIPT%
    echo oLink.TargetPath = "%~dp0start.bat" >> %SCRIPT%
    echo oLink.WorkingDirectory = "%~dp0" >> %SCRIPT%
    echo oLink.Save >> %SCRIPT%
    cscript /nologo %SCRIPT%
    del %SCRIPT%
    echo [SUCCESS] Added to Windows Startup.
) else (
    echo [INFO] Skipping startup configuration.
)

echo.
echo Launching the LAN Monitor Widget...
wscript.exe "%~dp0run_hidden.vbs"
echo.
echo ==================================================
echo [SUCCESS] Installation Complete!
echo ==================================================
echo.
pause
exit
