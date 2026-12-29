@echo off
title ClassGuard public demo link
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\classguard.ps1" public %*
echo.
pause
