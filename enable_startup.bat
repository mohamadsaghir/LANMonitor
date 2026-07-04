@echo off
title Configure LAN Speed Monitor Startup
cls
echo ==================================================
echo       Configure LAN Speed Monitor Startup
echo ==================================================
echo.

:: Detect which EXE exists in the folder
set "TARGET_EXE="
if exist "%~dp0LANMonitor_x64.exe" (
    set "TARGET_EXE=%~dp0LANMonitor_x64.exe"
) else if exist "%~dp0LANMonitor_x86.exe" (
    set "TARGET_EXE=%~dp0LANMonitor_x86.exe"
)

if "%TARGET_EXE%"=="" (
    echo [ERROR] Could not find LANMonitor_x64.exe or LANMonitor_x86.exe in this folder.
    echo Please make sure the executable is present.
    pause
    exit /b 1
)

echo Creating startup shortcut...
set SCRIPT="%TEMP%\%RANDOM%-%RANDOM%.vbs"
echo Set oWS = WScript.CreateObject("WScript.Shell") >> %SCRIPT%
echo sLinkFile = "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\LANSpeedMonitor.lnk" >> %SCRIPT%
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> %SCRIPT%
echo oLink.TargetPath = "%TARGET_EXE%" >> %SCRIPT%
echo oLink.WorkingDirectory = "%~dp0" >> %SCRIPT%
echo oLink.Save >> %SCRIPT%
cscript /nologo %SCRIPT%
del %SCRIPT%

echo ==================================================
echo [SUCCESS] LAN Speed Monitor has been added to Startup!
echo The widget will start automatically when Windows boots.
echo ==================================================
echo.
pause
exit
