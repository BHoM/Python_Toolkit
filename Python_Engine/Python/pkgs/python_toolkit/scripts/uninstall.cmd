@echo off
rem Run uninstall.ps1 whatever the PowerShell execution policy. Arguments are passed on.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0uninstall.ps1" %*
set "result=%ERRORLEVEL%"
rem keep the window open when double-clicked
if "%~1"=="" pause
exit /b %result%
