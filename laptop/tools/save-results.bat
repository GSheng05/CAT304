@echo off
title ClassGuard results
echo.
echo  Saves a table and the recordings, for the report.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\scripts\classguard.ps1" ubuntu save
echo.
pause
