@echo off
setlocal
cd /d "%~dp0"
echo 1. Walka z nowym AI
echo 2. Walka z oryginalnym AI
echo 3. Szeroki zamach z wypadem
echo 4. Drugi szeroki zamach z krokiem
echo 5. Uderzenie mlotem z gory
echo 6. Uderzenie mlotem z gory i odskok
echo 7. Daleki skok z uderzeniem o ziemie
echo 8. Podskok w miejscu z podmuchem
echo 9. Przednia fala
echo 0. Uderzenie po ktorym wybucha fala
choice /c 1234567890 /n /m "Wybierz probe: "
if errorlevel 255 exit /b 2
if not errorlevel 1 exit /b 2
if errorlevel 10 (set "mode=3007" & goto run)
if errorlevel 9 (set "mode=3006" & goto run)
if errorlevel 8 (set "mode=3005" & goto run)
if errorlevel 7 (set "mode=3004" & goto run)
if errorlevel 6 (set "mode=3003" & goto run)
if errorlevel 5 (set "mode=3002" & goto run)
if errorlevel 4 (set "mode=3001" & goto run)
if errorlevel 3 (set "mode=3000" & goto run)
if errorlevel 2 (set "mode=baseline" & goto run)
set "mode=mixed"

:run
if not exist "%mode%.toml" goto missing
if not "%mode%"=="baseline" if not exist "%mode%\script\m18_01_00_00.luabnd.dcx" goto missing
"@MODENGINE@" -t dsr -c "%~dp0%mode%.toml"
exit /b %errorlevel%

:missing
echo Brakuje plikow proby. Uruchom prepare_poc.py wedlug instrukcji w HANDOFF.md.
pause
exit /b 2
