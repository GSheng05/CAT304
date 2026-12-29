@echo off
title ClassGuard setup
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\classguard.ps1" setup
echo.
pause
