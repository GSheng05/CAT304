@echo off
title ClassGuard restore
echo.
echo  Goes back to the newest backup. Close the dashboard window first.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\scripts\classguard.ps1" ubuntu restore
echo.
pause
