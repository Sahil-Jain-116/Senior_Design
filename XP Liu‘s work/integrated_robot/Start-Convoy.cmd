@echo off
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0Start-Convoy.ps1" %*
if errorlevel 1 pause

