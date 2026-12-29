@echo off
title ClassGuard backup
echo.
echo  Backs up the database now. You can keep testing.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\scripts\classguard.ps1" ubuntu backup
echo.
pause
