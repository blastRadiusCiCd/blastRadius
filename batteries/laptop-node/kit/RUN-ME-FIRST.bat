@echo off
REM Laptop bootstrap kit - stage 1 (idempotent, safe to re-run)
REM Logs everything to %USERPROFILE%\laptop-kit\kit-log.txt
setlocal
set KIT=%USERPROFILE%\laptop-kit
if not exist "%KIT%" mkdir "%KIT%"
echo ==== kit run %DATE% %TIME% ==== >> "%KIT%\kit-log.txt"
where winget >> "%KIT%\kit-log.txt" 2>&1
if errorlevel 1 ( echo WINGET MISSING - install App Installer from Microsoft Store, then re-run. & pause & exit /b 1 )
winget --version >> "%KIT%\kit-log.txt" 2>&1
echo Stage 1 OK: winget present. Full provisioning runs via provision.ps1 (see kit-log).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0provision.ps1"
echo Done. The log at %KIT%\kit-log.txt is the receipt - nothing to send, it syncs back.
pause
