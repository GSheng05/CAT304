@echo off
title ClassGuard dashboard
echo.
echo  ClassGuard dashboard. Keep this window open. Close it to stop.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\scripts\classguard.ps1" ubuntu run
echo.
pause
