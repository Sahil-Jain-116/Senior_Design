@echo off
echo First disconnect the video preview and close scrcpy or Android Studio.
echo This releases ADB so that Chrome or Edge can connect directly over USB.
"%~dp0scrcpy\adb.exe" kill-server
echo Now choose USB on the webpage and connect your phone.
pause
