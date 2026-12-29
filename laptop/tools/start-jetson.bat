@echo off
title ClassGuard Jetson
echo.
echo  ClassGuard Jetson. Keep this window open. Ctrl+C stops it.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\scripts\classguard.ps1" jetson %*
echo.
pause
