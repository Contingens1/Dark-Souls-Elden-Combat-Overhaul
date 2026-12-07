@echo off
setlocal
rem Seamless Co-op with the tester DLL: log (bin\er_engine.log), F8 and the test panel ([Debug] Panel=1).
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Setup-SeamlessCoop.ps1" -WithLogs %*
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
exit /b %RESULT%
