@echo off
title ClassGuard test alert
echo.
echo  Plays a computer voice through the real detection. The Jetson must be stopped.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\scripts\classguard.ps1" ubuntu test
echo.
pause
