@echo off
title ClassGuard reset
echo.
echo  Deletes all saved data. Close the dashboard window first.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\scripts\classguard.ps1" ubuntu reset
echo.
pause
