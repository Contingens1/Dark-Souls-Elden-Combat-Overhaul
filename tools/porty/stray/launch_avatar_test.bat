@echo off
setlocal
cd /d "%~dp0"
echo 1. Walka tylko z zestawem Drzewca
echo 2. Kombinacja dwoch ciosow
echo 3. Kombinacja trzech ciosow
echo 4. Skok zakonczony siadem
echo 5. Skok w przod z uderzeniem o ziemie
echo 6. Prawy cios z gory
echo 7. Lewy cios z gory
echo 8. Boczny zamach
echo 9. Krotki zamach z cofnieciem
choice /c 123456789 /n /m "Wybierz probe: "
if errorlevel 255 exit /b 2
if not errorlevel 1 exit /b 2
if errorlevel 9 (set "mode=action4" & goto run)
if errorlevel 8 (set "mode=action3" & goto run)
if errorlevel 7 (set "mode=action2" & goto run)
if errorlevel 6 (set "mode=action1" & goto run)
if errorlevel 5 (set "mode=action5" & goto run)
if errorlevel 4 (set "mode=action6" & goto run)
if errorlevel 3 (set "mode=action8" & goto run)
if errorlevel 2 (set "mode=action7" & goto run)
set "mode=mixed"

:run
if not exist "shared\chr\c2230.anibnd.dcx" goto missing
if not exist "shared\param\GameParam\GameParam.parambnd.dcx" goto missing
if not exist "%mode%\script\m18_01_00_00.luabnd.dcx" goto missing
if not exist "%mode%.toml" goto missing
"@MODENGINE@" -t dsr -c "%~dp0%mode%.toml"
exit /b %errorlevel%

:missing
echo Brakuje plikow proby. Uruchom prepare_avatar_poc.py wedlug instrukcji w HANDOFF.md.
pause
exit /b 2
