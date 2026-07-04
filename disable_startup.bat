@echo off
echo Removing startup shortcut...
del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\LANSpeedMonitor.lnk" 2>nul
echo ==================================================
echo LAN Speed Monitor has been removed from Windows Startup.
echo ==================================================
pause
