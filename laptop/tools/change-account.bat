@echo off
title ClassGuard account
echo.
echo  Change the username and password of an account. The dashboard must be running.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\scripts\classguard.ps1" ubuntu account
echo.
pause
