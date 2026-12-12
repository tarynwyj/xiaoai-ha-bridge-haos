@echo off
rem Start the LAN relay for the loopback-only llama-server (idle if already up).
setlocal
set HERE=%~dp0
set PYTHONPATH=

netstat -ano | findstr /r /c:":8091 " | findstr /c:"LISTENING" >nul 2>nul
if not errorlevel 1 exit /b 0

rem Prefer the windowless interpreter; fall back to python and fail visibly.
set PYW=pythonw
where pythonw >nul 2>nul
if errorlevel 1 set PYW=python

where %PYW% >nul 2>nul
if errorlevel 1 (
    echo python not found on PATH
    exit /b 1
)

start "" "%PYW%" "%HERE%relay.py"
exit /b 0
