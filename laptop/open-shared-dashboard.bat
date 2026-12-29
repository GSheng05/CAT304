@echo off
setlocal
set JETSON=ubuntu.local
echo.
echo  Open the shared ClassGuard dashboard on this laptop.
echo  Close any other ClassGuard dashboard on this laptop first.
echo.
curl -s -m 3 -o nul http://127.0.0.1:48800/ && (echo  Something is already using port 48800 on this laptop. Close that dashboard, then try again. & goto end)
set /p JETSON=Jetson name or address [%JETSON%]: 
set /p JETUSER=Jetson username: 
ping -4 -n 1 -w 3000 %JETSON% >nul || (echo  Cannot reach the Jetson. Join the same hotspot and try again. & goto end)
echo.
echo  Type the Jetson password below. Nothing shows while you type.
echo  After that this window stays blank. That means it is working.
echo  Then open http://127.0.0.1:48800 in the browser. Keep this window open.
echo.
ssh -N -o ExitOnForwardFailure=yes -L 48800:127.0.0.1:48800 %JETUSER%@%JETSON%
echo  Disconnected. The dashboard or Jetson may have stopped, or the password was wrong.
:end
echo.
pause
