@echo off
rem Stop the LAN relay process listening on port 8091.
setlocal
for /f "tokens=5" %%p in ('netstat -ano ^| findstr /r /c:":8091 " ^| findstr /c:"LISTENING"') do (
  echo stopping relay pid %%p
  taskkill /f /pid %%p >nul 2>nul
)
exit /b 0
