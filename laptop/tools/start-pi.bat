@echo off
title ClassGuard Raspberry Pi
echo.
echo  ClassGuard Raspberry Pi. Keep this window open. Ctrl+C stops it.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\scripts\classguard.ps1" pi %*
echo.
pause
