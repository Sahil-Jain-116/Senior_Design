@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Stop-Camera-Bridge.ps1"
if errorlevel 1 pause
