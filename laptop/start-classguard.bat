@echo off
title ClassGuard
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\classguard.ps1" start
echo.
pause
