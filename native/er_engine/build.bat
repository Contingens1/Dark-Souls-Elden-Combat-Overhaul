@echo off
rem Buduje dinput8.dll (proxy) do dist\mods\c0000_er_engine\bin\
setlocal
rem Visual Studio with the C++ tools: the newest one vswhere finds (any edition, any folder)
set VSDIR=
set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
for /f "usebackq delims=" %%i in (`"%VSWHERE%" -latest -prerelease -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VSDIR=%%i"
if not defined VSDIR (echo ERROR: Visual Studio with C++ tools not found & exit /b 1)
set "PATH=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer;%PATH%"
call "%VSDIR%\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
set OUT=%~dp0..\..\dist\mods\c0000_er_engine\bin
rem Optional argument: output directory (isolated test builds, e.g. dist\mods\c0000_er_engine_night\bin)
if not "%~1"=="" set OUT=%~1
if not exist "%OUT%" mkdir "%OUT%"
rem MinHook sources (include\MinHook.h, src\*.c): MINHOOK if set, else a folder "minhook" next to the repository, else the
rem maintainer's copy in the user profile
if not defined MINHOOK set "MINHOOK=%~dp0..\..\..\minhook"
if not exist "%MINHOOK%\include\MinHook.h" set "MINHOOK=%USERPROFILE%\workspace\toolsy\minhook"
set MH=%MINHOOK%
if not exist "%MH%\include\MinHook.h" (echo ERROR: MinHook not found in %MH% & exit /b 1)
rem /utf-8: the on-screen text of the debug panel is Polish
cl /nologo /utf-8 /O2 /MT /W3 /EHsc /LD /I"%MH%\include" "%~dp0er_engine.cpp" "%MH%\src\buffer.c" "%MH%\src\hook.c" "%MH%\src\trampoline.c" "%MH%\src\hde\hde64.c" /Fo"%OUT%\\" /Fe"%OUT%\dinput8.dll" /link /DEF:"%~dp0dinput8.def" user32.lib gdi32.lib || exit /b 1
del "%OUT%\*.obj" "%OUT%\*.exp" "%OUT%\*.lib" 2>nul
rem Ten sam modul jako zwykly DLL dla ModEngine2 (external_dlls) - zalecana droga.
copy /y "%OUT%\dinput8.dll" "%OUT%\er_engine.dll" >nul
echo OK: %OUT%\dinput8.dll
