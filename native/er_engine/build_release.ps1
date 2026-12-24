# Builds the distributable package "ER-Inspired DSR Remake":
#   dist\release\ER-Inspired_DSR_Remake_v<Version>\  and  dist\release\ER-Inspired_DSR_Remake_v<Version>.zip
# Contents: release DLL (/DER_DIAG=0, no diagnostics), game files for Mod Engine 2, the end-user setup tool
# (Setup.bat + setup\Setup.ps1; called "Konfiguracja" in the UI - it installs nothing) and README. No third-party DLLs are bundled.
# Since 1.3 the Artorias boss rework (dev package dist\mods\bossy_nightreign\files_c4100_v2, docs\PLAN_PROJEKTU.md
# section 6a) ships inside files\: its anibnd and map AI script are added, and its GameParam (= the main mod's
# GameParam + the boss rows, built by tools\artorias_phase2.py) replaces the main one. The DLL turns the boss
# logic on when files\chr\c4100.anibnd.dcx is present ([Bosses] ArtoriasPhase2=2).
# Since 0.5.4 two more reworked bosses ship as test versions (game files only, no DLL logic, no params): Capra Demon
# with Omen Killer attacks from Elden Ring (dev package files_c2240_omen) and Gaping Dragon with an AI modelled on
# Nightreign (files_c5260_ai: anibnd + the Depths map AI script m10_00).
# Since 0.5.5: Gwyn with two phases as a third boss in testing (files_c5370_p2: anibnd + the Kiln map AI script
# m18_00; the DLL turns phase 2 on when files\chr\c5370.anibnd.dcx is present), so the GameParam now comes from the
# shared boss package files_bosses_param (main GameParam + Artorias rows + Gwyn rows, tools\boss_gameparam.py).
# Since 0.5.8: Centipede Demon (files_c5200_night, Nightreign attacks, variant A) and Stray Demon (files_c2230_night,
# Avatar strikes on the game's attack IDs, the game's AI) in testing, anibnd only. Also since 0.5.8 the Elden Ring
# enemy ports (Kaiden, Godfrey, Devonia; dev folder files_porty, see $devPorts) join the same boss module.
# Also since 0.5.5 a tester DLL bin\er_engine_diag.dll (/DER_DIAG=2: log + F8, no developer keys, no .text dump) with
# its own config ER-Inspired_DSR_Remake_logs.toml and launcher Launch_with_logs.bat; the main DLL stays /DER_DIAG=0.
# setup\Setup.sh = the Linux setup (experimental, Steam + Proton).
# Since 0.5.8 two modules (launcher presets, docs\PLAN_PROJEKTU.md task 16): files\movement\ = the ER movement
# (player animations and script, GameParam with the lock-on camera) and files\bosses\ = the reworked bosses (their
# anibnd and map AI scripts + the shared boss GameParam, which also holds the movement rows). Preset Normal loads
# files/bosses before files/movement (Mod Engine 2 takes a file from the first folder that has it), Easy only
# files/movement. Both live inside files\ because the 0.5.7 updater mirrors only bin, files and setup. The .toml files
# come from setup\Setup.ps1 -WriteConfigOnly ([Launcher] in the ini: Preset, ExtraMods = other mods loaded after ours).
# Launcher switches "przywróć oryginał" ([Original] in the ini) that need game files, loaded before the modules:
#   files\params\cam_er | cam_orig | bosses_cam_er | bosses_cam_orig = the GameParam (ER or the game's lock-on camera,
#     tools\gameparam_vanilla_cam.py, without or with the boss rows). Every preset loads one of them: the strong jump attack
#     (tools\strong_jump_attacks.py), the ring and the miracle have rows of their own in it,
#   files\player\estus | jump | estus_jump = player files with the game's Estus / jump (tools\make_original_variants.py).
# The module folders themselves hold no GameParam.
# -DllSource builds the DLL from another er_engine.cpp (e.g. a clean worktree of main) when the working folder holds
# uncommitted experiments; its folder must hold the headers it includes.
# Usage: powershell -ExecutionPolicy Bypass -File native\er_engine\build_release.ps1 [-Version 0.4.0] [-DllSource <path>] [-SkipInstallerTest]
param(
    [string]$Version = '0.5.12',
    [string]$Repo = 'Contingens1/Dark-Souls-Elden-Combat-Overhaul',   # GitHub repo whose latest release setup\Update.ps1 checks
    [string]$DllSource = '',
    [string]$GameMenu = 'F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED\menu\menu.drb.dcx',
    [switch]$SkipInstallerTest
)
$ErrorActionPreference = 'Stop'
$root = Split-Path (Split-Path $PSScriptRoot)
$fileBase = 'ER-Inspired_DSR_Remake'
$name = "${fileBase}_v$Version"
$out = Join-Path $root "dist\release\$name"
$mh = 'C:\Users\nemos\workspace\toolsy\minhook'
$dev = Join-Path $root 'dist\mods\c0000_er_engine'
$devBoss = Join-Path $root 'dist\mods\bossy_nightreign\files_c4100_v2'
$bossFiles = @('chr\c4100.anibnd.dcx', 'script\m12_01_00_00.luabnd.dcx')
# Shared boss GameParam (main + Artorias + Gwyn rows). boss_rows.txt names the sources it was built from.
$devBossParam = Join-Path $root 'dist\mods\bossy_nightreign\files_bosses_param'
$testBossFiles = [ordered]@{   # file in files\ -> dev folder it comes from (bosses in testing, see the header)
    'chr\c2240.anibnd.dcx'           = 'dist\mods\bossy_nightreign\files_c2240_omen'
    'chr\c5260.anibnd.dcx'           = 'dist\mods\bossy_nightreign\files_c5260_ai'
    'script\m10_00_00_00.luabnd.dcx' = 'dist\mods\bossy_nightreign\files_c5260_ai'
    'chr\c5370.anibnd.dcx'           = 'dist\mods\bossy_nightreign\files_c5370_p2'
    # script\m18_00_00_00.luabnd.dcx (Gwyn + Kaiden) comes from files_porty, see $devPorts
    'event\m18_00_00_00.emevd.dcx'   ='dist\mods\bossy_nightreign\files_c5370_p2'   # Gwyn: forced transition (tools\gwyn_event.py)
    'chr\c5200.anibnd.dcx'           = 'dist\mods\bossy_nightreign\files_c5200_night'   # Centipede Demon, variant A (0.5.8)
}
# Elden Ring enemy ports (0.5.8): Kaiden (c4050, Kiln m18_00), Godfrey (c4720, Anor Londo m15_01), Devonia (c5800,
# Sen's Fortress m15_00). files_porty is the merged output of tools\porty\build_porty_all.py: its GameParam (shared
# boss GameParam + port rows + balance) replaces files_bosses_param's, its m18 luabnd (Gwyn + Kaiden, GOAL_*
# constants) replaces files_c5370_p2's; every other file of it goes to files\bosses as is (one boss module).
# 0.6.0: + Asylum Demon (c2232 anibnd, m18_01 luabnd and map sfx; tools\porty\asylum), 35 -> 38 files.
# + Ordovis (c5810 chrbnd/anibnd, frpg_c5810 fev/fsb/itl, m12_00 msb/luabnd/emevd; field enemy in Darkroot), 39 -> 47 files.
$devPorts = Join-Path $root 'dist\mods\bossy_nightreign\files_porty'
# Stray Demon adds c2230.anibnd and shares the existing map and GameParam binders.
# + Dragonslayer Armour (c3160 chrbnd/anibnd, frpg_c3160 fev/fsb/itl, m10_01 msb/luabnd/emevd, remo scn100198), 51 -> 60 files.
# + Firesage (c3910 chrbnd/anibnd, m14_01 msb/luabnd/emevd, remo scn140199), 60 -> 66 files.
$portFileCount = 66
if (-not $DllSource) { $DllSource = Join-Path $PSScriptRoot 'er_engine.cpp' }
if (-not (Test-Path $DllSource)) { throw "DLL source not found: $DllSource" }
$DllSource = (Resolve-Path $DllSource).Path
$menuSource = $GameMenu
$movementMenu = Join-Path $dev 'files\menu\menu.drb.dcx'
if (Test-Path -LiteralPath $movementMenu) { $menuSource = $movementMenu }
if (-not (Test-Path -LiteralPath $menuSource -PathType Leaf)) { throw "Game menu not found: $menuSource (set -GameMenu)." }
$devModEngine2 = 'C:\Users\nemos\workspace\toolsy\ModEngine2'   # only for the installer test at the end
# DarkSoulsRemastered.exe the hooks were made for (docs\PLAN_PROJEKTU.md, section 3). The setup tool compares it.
$exeSha256 = 'A45AAA36DD2F6CC151670A639EA5547043CF38EA79FF4178B963C6ED71F98D7B'
$utf8Bom = New-Object System.Text.UTF8Encoding($true)
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

if (Test-Path $out) { Remove-Item -Recurse -Force $out }
$mov = "$out\files\movement"
$bos = "$out\files\bosses"
New-Item -ItemType Directory -Force "$out\bin", $mov, $bos, "$out\setup", "$out\obj" | Out-Null

# 1. Release DLL (ER_DIAG=0).
$vcvars = 'C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
$cl = "cl /nologo /utf-8 /O2 /MT /W3 /EHsc /LD /DER_DIAG=0 /I`"$mh\include`" `"$DllSource`" `"$mh\src\buffer.c`" `"$mh\src\hook.c`" `"$mh\src\trampoline.c`" `"$mh\src\hde\hde64.c`" /Fo`"$out\obj\\`" /Fe`"$out\bin\er_engine.dll`" /link /DEF:`"$PSScriptRoot\dinput8.def`" user32.lib gdi32.lib"
cmd /c "`"$vcvars`" >nul && $cl" | Select-String 'error' | ForEach-Object { throw "Compile error: $_" }
Remove-Item -Recurse -Force "$out\obj"
# Tester DLL (ER_DIAG=2): the same source with the log and F8 only, used by Launch_with_logs.bat.
New-Item -ItemType Directory -Force "$out\obj" | Out-Null
$clDiag = $cl.Replace('/DER_DIAG=0', '/DER_DIAG=2').Replace("$out\bin\er_engine.dll", "$out\bin\er_engine_diag.dll")
cmd /c "`"$vcvars`" >nul && $clDiag" | Select-String 'error' | ForEach-Object { throw "Compile error (tester DLL): $_" }
Remove-Item -Recurse -Force "$out\obj"
Get-ChildItem "$out\bin" -Exclude er_engine.dll, er_engine_diag.dll | Remove-Item -Force
if (-not (Test-Path "$out\bin\er_engine.dll")) { throw 'er_engine.dll was not built.' }
if (-not (Test-Path "$out\bin\er_engine_diag.dll")) { throw 'er_engine_diag.dll was not built.' }
# The main release DLL must not contain diagnostic code: the F8 marker string exists only under ER_DIAG=1/2.
$dllText = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes("$out\bin\er_engine.dll"))
if ($dllText.Contains('===== ZNACZNIK')) { throw 'Release DLL contains diagnostic strings - was it built with /DER_DIAG=0?' }
# The tester DLL: log and F8 yes, the developer extras (.text dump of the game, A/B keys) no.
$diagText = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes("$out\bin\er_engine_diag.dll"))
if (-not $diagText.Contains('===== ZNACZNIK') -or -not $diagText.Contains('.prev.log')) { throw 'Tester DLL is not an ER_DIAG=2 build.' }
if ($diagText.Contains('text_dump_') -or $diagText.Contains('OMNIROLL: %s')) { throw 'Tester DLL contains developer diagnostics (.text dump / A/B keys).' }

# 2. DLL settings and game files (loaded by Mod Engine 2; the game folder is never touched).
Copy-Item "$dev\bin\er_engine.ini" "$out\bin\"
# [Update] is read only by setup\Update.ps1 (the DLL ignores it); add it if the dev ini does not have it.
$iniText = [IO.File]::ReadAllText("$out\bin\er_engine.ini")
# Sections with the DLL defaults, added when the dev ini lacks them so that users see the switches.
$iniSections = [ordered]@{
    'Fixes'  = "[Fixes]`r`n; 1 = locked on with the target behind: a held direction ends the turn on the spot (0 = the game: the turn starts`r`n; over and over and the character does not walk until the direction is released)`r`nLockTurnLoop=1"
    'Bosses' = "[Bosses]`r`n; Artorias phase 2 (part of the boss module files\bosses, launcher preset Normal)`r`n; 2 = automatic: on when the game runs with the boss module, 1 = on, 0 = off (Artorias then dies at 0 HP, no phase 2)`r`nArtoriasPhase2=2`r`n; Gwyn phase 2 (in testing; boss module files\bosses)`r`n; 2 = automatic, 1 = on, 0 = off (Gwyn then dies at 0 HP; for the original Gwyn choose the preset Easy in Setup.bat)`r`nGwynPhase2=2`r`n; Faster attacks of Ornstein, Smough, Quelaag and other base-game bosses (trial)`r`n; 0 = the game's tempo, 1 = faster, 2 = automatic: faster when the game runs with the boss module`r`nBossTempo=0"
    'Launcher' = "[Launcher]`r`n; Set by Setup.bat (read by Setup.bat and the updater; the DLL ignores it). Run Setup.bat after editing by hand.`r`n; Normal = Elden Ring movement + the reworked bosses, Easy = Elden Ring movement only, the original bosses`r`nPreset=Normal`r`n; other mods loaded after this one (graphics mods etc.): Mod Engine 2 mod folders and DLLs, full paths separated by |`r`nExtraMods="
    'Debug' = "[Debug]`r`n; Test panel (digit keys, Home = key menu; list in README), works only when the game is started with Launch_with_logs.bat`r`n; WARNING: its cheats and the arena reset (boss back) change your save. 1 = on, 0 = off`r`nPanel=0"
    'Update' = "[Update]`r`n; 1 = the launcher checks GitHub for a newer version of the mod before every start and asks before installing it`r`n; 0 = no check`r`nCheckForUpdates=1"
}
foreach ($s in $iniSections.Keys) {
    if ($iniText -notmatch "(?m)^\[$s\]") { $iniText = $iniText.TrimEnd() + "`r`n`r`n" + $iniSections[$s] + "`r`n" }
}
[IO.File]::WriteAllText("$out\bin\er_engine.ini", $iniText, $utf8NoBom)
Copy-Item "$dev\files\*" "$mov\" -Recurse
if (-not (Test-Path "$mov\chr\c0000.esd.dcx")) { throw 'files\chr\c0000.esd.dcx is missing in the dev mod folder.' }
if (-not (Test-Path "$mov\param\GameParam\GameParam.parambnd.dcx")) { throw 'The movement GameParam is missing in the dev mod folder.' }
# The movement folder is loaded by both presets on Windows and Linux.
$releaseMenu = "$mov\menu\menu.drb.dcx"
& python -B "$root\tools\menu_version.py" --in $menuSource --out $releaseMenu --version $Version
if ($LASTEXITCODE -ne 0) { throw 'tools\menu_version.py failed.' }
$prm = "$out\files\params"
New-Item -ItemType Directory -Force "$prm\cam_er\param\GameParam", "$prm\bosses_cam_er\param\GameParam" | Out-Null
Move-Item "$mov\param\GameParam\GameParam.parambnd.dcx" "$prm\cam_er\param\GameParam\"
Remove-Item -Recurse -Force "$mov\param"

# Boss GameParam: the shared one (main mod's GameParam with the ER lock-on camera + Artorias rows + Gwyn rows), built
# by tools\boss_gameparam.py; an older one would drop newer changes of the main GameParam. Its Artorias rows equal the
# released files_c4100_v2 ones (checked 2026-11-16: `boss_gameparam.py --artorias-tag _v2 --dry-run --check`).
$mainParam = Get-Item "$dev\files\param\GameParam\GameParam.parambnd.dcx"
$sharedParam = Get-Item "$devBossParam\param\GameParam\GameParam.parambnd.dcx"
if ($sharedParam.LastWriteTime -lt $mainParam.LastWriteTime) { throw 'Boss GameParam is older than the main one - rerun tools\boss_gameparam.py.' }
$rows = [IO.File]::ReadAllText("$devBossParam\boss_rows.txt")
if ($rows -notmatch '(?m)^artorias:' -or $rows -notmatch '(?m)^gwyn:') { throw 'Shared boss GameParam lacks the Artorias or Gwyn rows (boss_rows.txt).' }
# The ports' GameParam is built on top of the shared one, so it must be newer (else rerun build_porty_all.py + deploy).
$bossParam = Get-Item "$devPorts\param\GameParam\GameParam.parambnd.dcx"
if ($bossParam.LastWriteTime -lt $sharedParam.LastWriteTime) { throw 'Ports GameParam is older than the shared boss one - rerun tools\porty\build_porty_all.py and deploy_porty_all.py --apply.' }
$gwynScript = Get-Item (Join-Path $root 'dist\mods\bossy_nightreign\files_c5370_p2\script\m18_00_00_00.luabnd.dcx')
if ((Get-Item "$devPorts\script\m18_00_00_00.luabnd.dcx").LastWriteTime -lt $gwynScript.LastWriteTime) { throw 'Ports m18 luabnd is older than the Gwyn one - rerun tools\porty\build_porty_all.py and deploy_porty_all.py --apply.' }
Copy-Item $bossParam.FullName "$prm\bosses_cam_er\param\GameParam\GameParam.parambnd.dcx" -Force
& python "$root\tools\gameparam_vanilla_cam.py" --src $bossParam.FullName --out "$prm\bosses_cam_orig\param\GameParam\GameParam.parambnd.dcx"
if ($LASTEXITCODE -ne 0) { throw 'tools\gameparam_vanilla_cam.py failed.' }
foreach ($f in $bossFiles) {
    if (-not (Test-Path "$devBoss\$f")) { throw "Boss file missing: $devBoss\$f" }
    if (Test-Path "$mov\$f") { throw "Boss file is also in the movement module: files\movement\$f" }
    New-Item -ItemType Directory -Force (Split-Path "$bos\$f") | Out-Null
    Copy-Item "$devBoss\$f" "$bos\$f" -Force
}
foreach ($f in $testBossFiles.Keys) {
    $src = Join-Path (Join-Path $root $testBossFiles[$f]) $f
    if (-not (Test-Path $src)) { throw "Test boss file missing: $src" }
    if ((Test-Path "$bos\$f") -or (Test-Path "$mov\$f")) { throw "Test boss file would overwrite a mod file: $f" }
    New-Item -ItemType Directory -Force (Split-Path "$bos\$f") | Out-Null
    Copy-Item $src "$bos\$f" -Force
}
# Ports: every file but the GameParam (copied to files\params above), none may clash with a file already placed.
$portFiles = @(Get-ChildItem $devPorts -Recurse -File | ForEach-Object { $_.FullName.Substring($devPorts.Length + 1) })
if ($portFiles.Count -ne $portFileCount) { throw "files_porty holds $($portFiles.Count) files, expected $portFileCount (verify_porty_all.py lists them)." }
foreach ($f in $portFiles) {
    if ($f -eq 'param\GameParam\GameParam.parambnd.dcx') { continue }
    if ($f -eq 'menu\menu.drb.dcx') { continue }   # the release menu (version label) gets the icon sprite below
    if ((Test-Path "$bos\$f") -or (Test-Path "$mov\$f")) { throw "Port file would overwrite a mod file: $f" }
    # Ring of the Crucible stays in the save, so its texts, icon and no-stacking event load in every preset (movement module)
    $dst = if ($f -like 'msg\*' -or $f -eq 'menu\menu_0.tpf.dcx' -or $f -eq 'event\common.emevd.dcx') { "$mov\$f" } else { "$bos\$f" }
    New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
    Copy-Item "$devPorts\$f" $dst -Force
}
& python -B "$root\tools\porty\apply_ring.py" menu --in $releaseMenu --out $releaseMenu
if ($LASTEXITCODE -ne 0) { throw 'apply_ring.py menu failed.' }
& python -B "$root\tools\porty\apply_ring.py" gameparam --in "$prm\cam_er\param\GameParam\GameParam.parambnd.dcx" --out "$prm\cam_er\param\GameParam\GameParam.parambnd.dcx"
if ($LASTEXITCODE -ne 0) { throw 'apply_ring.py gameparam (cam_er) failed.' }
# Crucible Tremor (Devonia's miracle) also stays in the save: its icon sprite and rows in every preset, like the ring.
# Its two effects ship in the boss module's CommonEffects only (with bosses off the miracle works but is invisible).
& python -B "$root\tools\porty\apply_cud.py" menu --in $releaseMenu --out $releaseMenu
if ($LASTEXITCODE -ne 0) { throw 'apply_cud.py menu failed.' }
& python -B "$root\tools\porty\apply_cud.py" gameparam --in "$prm\cam_er\param\GameParam\GameParam.parambnd.dcx" --out "$prm\cam_er\param\GameParam\GameParam.parambnd.dcx"
if ($LASTEXITCODE -ne 0) { throw 'apply_cud.py gameparam (cam_er) failed.' }
& python "$root\tools\gameparam_vanilla_cam.py" --src "$prm\cam_er\param\GameParam\GameParam.parambnd.dcx" --out "$prm\cam_orig\param\GameParam\GameParam.parambnd.dcx"
if ($LASTEXITCODE -ne 0) { throw 'tools\gameparam_vanilla_cam.py (cam_orig) failed.' }
# The strong jump attack clips point at rows 340-342: every GameParam variant must have them.
$variants = 'cam_er', 'cam_orig', 'bosses_cam_er', 'bosses_cam_orig' | ForEach-Object { "$prm\$_\param\GameParam\GameParam.parambnd.dcx" }
& python -B "$root\tools\strong_jump_attacks.py" check @variants --anibnd "$mov\chr\c0000.anibnd.dcx"
if ($LASTEXITCODE -ne 0) { throw 'Strong jump attack clips and GameParam rows do not match - see the order in tools\strong_jump_attacks.py.' }
# Player files with the game's Estus / jump (built from files\movement\chr, so they follow every movement change).
& python "$root\tools\make_original_variants.py" --mod-chr "$mov\chr" --out "$out\files\player"
if ($LASTEXITCODE -ne 0) { throw 'tools\make_original_variants.py failed.' }
foreach ($v in 'estus', 'jump', 'estus_jump') { if (-not (Test-Path "$out\files\player\$v\chr\c0000.esd.dcx")) { throw "Variant files\player\$v is missing." } }
"DLL source: $DllSource"

# 3. Mod Engine 2 configs (main + tester) are written by setup\Setup.ps1 -WriteConfigOnly in step 4 (one source for
#    the module list). Paths in them are relative to the file, so they work wherever the folder is unpacked.
# Its launcher reads the Mod Engine 2 folder remembered by Setup.bat (setup\modengine2_path.txt), so it needs no setup run.
@"
@echo off
chcp 65001 >nul
rem $fileBase - game start with the bug-report log (tester DLL bin\er_engine_diag.dll). Offline play only.
rem F8 in the game saves the log to bin\er_engine.log (the previous run is kept as bin\er_engine.prev.log).
cd /d "%~dp0"
set "MODENGINE2="
if exist "%~dp0setup\modengine2_path.txt" set /p MODENGINE2=<"%~dp0setup\modengine2_path.txt"
if not exist "%MODENGINE2%\modengine2_launcher.exe" (
    echo Najpierw uruchom Setup.bat i wskaz folder Mod Engine 2.
    echo Run Setup.bat first and choose the Mod Engine 2 folder.
    pause
    exit /b 1
)
echo Gra z logiem do zglaszania bledow: F8 w grze zapisuje bin\er_engine.log.
echo Game with the bug-report log: F8 in the game saves bin\er_engine.log.
"%MODENGINE2%\modengine2_launcher.exe" -t dsr -c "%~dp0${fileBase}_logs.toml"
"@ | Set-Content -Encoding ascii "$out\Launch_with_logs.bat"

# 4. Setup tool. Setup.ps1 is saved with a BOM: Windows PowerShell 5.1 reads BOM-less files as ANSI and
#    would break the Polish text in the window.
$ps1 = [IO.File]::ReadAllText("$PSScriptRoot\setup\Setup.ps1", [Text.Encoding]::UTF8)
$ps1 = $ps1.Replace('{VERSION}', $Version).Replace('{EXE_SHA256}', $exeSha256)
[IO.File]::WriteAllText("$out\setup\Setup.ps1", $ps1.Replace("`r`n", "`n").Replace("`n", "`r`n"), $utf8Bom)
$upd = [IO.File]::ReadAllText("$PSScriptRoot\setup\Update.ps1", [Text.Encoding]::UTF8)
$upd = $upd.Replace('{VERSION}', $Version).Replace('{REPO}', $Repo)
[IO.File]::WriteAllText("$out\setup\Update.ps1", $upd.Replace("`r`n", "`n").Replace("`n", "`r`n"), $utf8Bom)
& powershell -NoProfile -ExecutionPolicy Bypass -File "$out\setup\Setup.ps1" -WriteConfigOnly
if ($LASTEXITCODE -ne 0) { throw "Setup.ps1 -WriteConfigOnly failed (exit $LASTEXITCODE)." }
$mainToml = [IO.File]::ReadAllText("$out\$fileBase.toml")
$logsToml = [IO.File]::ReadAllText("$out\${fileBase}_logs.toml")
if (-not $mainToml.Contains('"bin/er_engine.dll"') -or -not $logsToml.Contains('"bin/er_engine_diag.dll"')) { throw 'Generated tomls lack the DLL entries.' }
if ($mainToml.IndexOf('"files/bosses"') -lt 0 -or $mainToml.IndexOf('"files/bosses"') -gt $mainToml.IndexOf('"files/movement"')) { throw 'Generated toml: files/bosses must come before files/movement (preset Normal).' }
# Linux setup (experimental): bash needs LF line endings and no BOM.
$sh = [IO.File]::ReadAllText("$PSScriptRoot\setup\Setup.sh", [Text.Encoding]::UTF8)
[IO.File]::WriteAllText("$out\setup\Setup.sh", $sh.Replace("`r`n", "`n"), $utf8NoBom)
@'
@echo off
chcp 65001 >nul
rem ER-Inspired DSR Remake - setup. Finds Mod Engine 2 and creates the launcher for the game. Installs nothing.
cd /d "%~dp0"
if not exist "%~dp0setup\Setup.ps1" (
    echo Najpierw rozpakuj cale archiwum do zwyklego folderu, a potem uruchom Setup.bat.
    echo Extract the whole archive to a normal folder first, then run Setup.bat.
    pause
    exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup\Setup.ps1" %*
if errorlevel 1 pause
'@ | Set-Content -Encoding ascii "$out\Setup.bat"
# Seamless Co-op add-on (0.5.9, Windows, experimental): the launcher must sit next to Setup.bat (it reads the
# package's toml and setup\modengine2_path.txt); SC itself is never packaged. Docs: setup\seamless-coop\README_coop*.md.
$coopSrc = "$PSScriptRoot\setup\seamless-coop"
Copy-Item "$coopSrc\Launch_SeamlessCoop.bat", "$coopSrc\Launch_SeamlessCoop_with_logs.bat", "$coopSrc\Setup-SeamlessCoop.ps1" "$out\"
foreach ($c in @(@('README_coop.md', 'Seamless_Coop.md'), @('README_coop_en.md', 'Seamless_Coop_en.md'))) {
    $t = [IO.File]::ReadAllText("$coopSrc\$($c[0])", [Text.Encoding]::UTF8)
    [IO.File]::WriteAllText("$out\$($c[1])", $t, $utf8Bom)
}

# Tester checklists (what still needs a check in the game), next to the README.
foreach ($c in @(@('TESTERS_release.md', 'Dla_testerow.md'), @('TESTERS_release_en.md', 'For_testers.md'))) {
    $t = [IO.File]::ReadAllText("$PSScriptRoot\$($c[0])", [Text.Encoding]::UTF8).Replace('{VERSION}', $Version)
    [IO.File]::WriteAllText("$out\$($c[1])", $t, $utf8Bom)
}
$readme = [IO.File]::ReadAllText("$PSScriptRoot\README_release.md", [Text.Encoding]::UTF8).Replace('{VERSION}', $Version)
[IO.File]::WriteAllText("$out\README.md", $readme, $utf8Bom)
$readmeEn = [IO.File]::ReadAllText("$PSScriptRoot\README_release_en.md", [Text.Encoding]::UTF8).Replace('{VERSION}', $Version)
[IO.File]::WriteAllText("$out\README_en.md", $readmeEn, $utf8Bom)
Copy-Item "$root\LICENSE" "$out\LICENSE.txt"

# 5. Archive (with the top-level folder inside, so extracting gives one folder).
$zip = Join-Path $root "dist\release\$name.zip"
if (Test-Path $zip) { Remove-Item $zip }
# Entries are written one by one with '/' in the names, as the ZIP format requires. Compress-Archive (Windows PowerShell)
# writes '\': on Linux unzip then leaves files\* unreadable and 7-Zip makes a flat list of files (0.5.9 and older).
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
$packed = @(Get-ChildItem -LiteralPath $out -Recurse -File -Force)
$za = [IO.Compression.ZipFile]::Open($zip, [IO.Compression.ZipArchiveMode]::Create)
try {
    foreach ($f in $packed) {
        $entry = $name + $f.FullName.Substring($out.Length).Replace('\', '/')
        [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($za, $f.FullName, $entry, [IO.Compression.CompressionLevel]::Optimal)
    }
} finally { $za.Dispose() }
$za = [IO.Compression.ZipFile]::OpenRead($zip)
try {
    $badNames = @($za.Entries | Where-Object { $_.FullName.Contains('\') -or -not $_.FullName.StartsWith("$name/") })
    if ($badNames.Count) { throw "ZIP entry names are not portable, e.g. $($badNames[0].FullName)" }
    if ($za.Entries.Count -ne $packed.Count) { throw "ZIP has $($za.Entries.Count) entries, the package $($packed.Count) files." }
} finally { $za.Dispose() }
"ZIP entries: $($packed.Count), all with '/' in the names"
Get-ChildItem $out -Recurse -File | Select-Object @{n='File';e={$_.FullName.Substring($out.Length)}}, Length | Format-Table -AutoSize | Out-String -Width 160
"ZIP: $zip ($([int]((Get-Item $zip).Length/1KB)) KB)"

# 6. Setup tool test on a fresh copy extracted from the ZIP (the package itself stays clean).
if (-not $SkipInstallerTest) {
    $tmp = Join-Path ([IO.Path]::GetTempPath()) ("er_remake_installer_test_" + [Guid]::NewGuid().ToString('N').Substring(0, 8))
    try {
        Expand-Archive -Path $zip -DestinationPath $tmp
        $pkg = Join-Path $tmp $name
        $inst = Join-Path $pkg 'setup\Setup.ps1'
        "--- setup tool test in $pkg"
        & powershell -NoProfile -ExecutionPolicy Bypass -File $inst -SelfTest -ModEngine2Path $devModEngine2
        if ($LASTEXITCODE -ne 0) { throw "Installer -SelfTest failed (exit $LASTEXITCODE)." }
        & powershell -NoProfile -ExecutionPolicy Bypass -File $inst -Silent -ModEngine2Path (Join-Path $tmp 'no_such_folder')
        if ($LASTEXITCODE -ne 1) { throw "Installer accepted a folder without Mod Engine 2 (exit $LASTEXITCODE)." }
        if (Test-Path $devModEngine2) {
            & powershell -NoProfile -ExecutionPolicy Bypass -File $inst -Silent -ModEngine2Path $devModEngine2
            if ($LASTEXITCODE -ne 0) { throw "Installer -Silent failed (exit $LASTEXITCODE)." }
            $bat = Join-Path $pkg "Launch_$fileBase.bat"
            if (-not (Test-Path $bat)) { throw 'Installer did not create the launcher .bat.' }
            if (-not ((Get-Content $bat -Raw).Contains("set `"MODENGINE2=$devModEngine2`""))) { throw 'Launcher .bat does not contain the Mod Engine 2 path.' }
            if (-not ((Get-Content $bat -Raw).Contains('setup\Update.ps1'))) { throw 'Launcher .bat does not run the update check.' }
            if (-not (Test-Path (Join-Path $pkg "$fileBase.toml"))) { throw 'Installer did not create the .toml.' }
            $ini = Join-Path $pkg 'bin\er_engine.ini'
            [IO.File]::WriteAllText($ini, ([IO.File]::ReadAllText($ini) -replace '(?m)^Preset=Normal', 'Preset=Easy'))
            & powershell -NoProfile -ExecutionPolicy Bypass -File $inst -WriteConfigOnly
            $t = [IO.File]::ReadAllText((Join-Path $pkg "$fileBase.toml"))
            if ($LASTEXITCODE -ne 0 -or $t.Contains('"files/bosses"') -or -not $t.Contains('"files/movement"')) { throw 'Preset Easy: the toml still loads the boss module (or lacks movement).' }
            if (-not $t.Contains('"files/params/cam_er"')) { throw 'Preset Easy: the toml lacks the ER camera GameParam.' }
            [IO.File]::WriteAllText($ini, ([IO.File]::ReadAllText($ini) -replace '(?m)^Camera=0', 'Camera=1' -replace '(?m)^Estus=0', 'Estus=1' -replace '(?m)^Jump=0', 'Jump=1'))
            & powershell -NoProfile -ExecutionPolicy Bypass -File $inst -WriteConfigOnly
            $t = [IO.File]::ReadAllText((Join-Path $pkg "$fileBase.toml"))
            if (-not $t.Contains('"files/params/cam_orig"') -or $t.IndexOf('"files/player/estus_jump"') -lt 0 -or $t.IndexOf('"files/player/estus_jump"') -gt $t.IndexOf('"files/movement"')) { throw 'Original camera / Estus / jump: wrong toml.' }
            [IO.File]::WriteAllText($ini, ([IO.File]::ReadAllText($ini) -replace '(?m)^Camera=1', 'Camera=0' -replace '(?m)^Estus=1', 'Estus=0' -replace '(?m)^Jump=1', 'Jump=0'))
            'Installer test: OK (window builds, wrong folder rejected, launcher and config generated, preset Easy drops the bosses)'

            # Seamless Co-op add-on: config only, against a dummy SC folder (no SC files are needed or shipped).
            $fakeSc = Join-Path $tmp 'fake_sc'
            New-Item -ItemType Directory -Force "$fakeSc\SeamlessCoop" | Out-Null
            Set-Content -LiteralPath "$fakeSc\SeamlessCoop\ds1sc.dll" -Value 'x'
            Set-Content -LiteralPath "$fakeSc\SeamlessCoop\ds1sc_settings.ini" -Value 'x'
            & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $pkg 'Setup-SeamlessCoop.ps1') -SeamlessCoopPath $fakeSc -ConfigureOnly
            if ($LASTEXITCODE -ne 0) { throw "Setup-SeamlessCoop.ps1 -ConfigureOnly failed (exit $LASTEXITCODE)." }
            $ct = [IO.File]::ReadAllText((Join-Path $pkg "${fileBase}_coop.toml"))
            $scAt = $ct.IndexOf('SeamlessCoop/ds1sc.dll'); $erAt = $ct.IndexOf('"bin/er_engine.dll"')
            if ($scAt -lt 0 -or $erAt -lt 0 -or $scAt -gt $erAt) { throw 'Co-op toml: ds1sc.dll must come before bin/er_engine.dll.' }
            & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $pkg 'Setup-SeamlessCoop.ps1') -SeamlessCoopPath $fakeSc -ConfigureOnly -WithLogs
            if ($LASTEXITCODE -ne 0) { throw "Setup-SeamlessCoop.ps1 -WithLogs failed (exit $LASTEXITCODE)." }
            $ct = [IO.File]::ReadAllText((Join-Path $pkg "${fileBase}_coop_logs.toml"))
            $scAt = $ct.IndexOf('SeamlessCoop/ds1sc.dll'); $erAt = $ct.IndexOf('"bin/er_engine_diag.dll"')
            if ($scAt -lt 0 -or $erAt -lt 0 -or $scAt -gt $erAt) { throw 'Co-op logs toml: ds1sc.dll must come before bin/er_engine_diag.dll.' }
            'Seamless Co-op add-on test: OK (coop and coop-with-logs tomls generated, ds1sc.dll first)'

            # Updater: install the same package over this copy from the local zip (no network).
            [IO.File]::WriteAllText($ini, ([IO.File]::ReadAllText($ini) -replace '(?m)^OmniRoll=1', 'OmniRoll=0'))
            Set-Content -LiteralPath (Join-Path $pkg 'files\stale_file.txt') -Value 'x'
            $batBefore = Get-Content $bat -Raw
            & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $pkg 'setup\Update.ps1') -FromZip $zip -Yes
            if ($LASTEXITCODE -ne 0) { throw "Update.ps1 -FromZip failed (exit $LASTEXITCODE)." }
            if (-not ([IO.File]::ReadAllText($ini) -match '(?m)^OmniRoll=0')) { throw 'Updater did not keep the user value in er_engine.ini.' }
            if (-not ([IO.File]::ReadAllText($ini) -match '(?m)^CheckForUpdates=1')) { throw 'Updater lost the [Update] section of the new ini.' }
            if (-not ([IO.File]::ReadAllText($ini) -match '(?m)^Preset=Easy')) { throw 'Updater did not keep the preset.' }
            if ([IO.File]::ReadAllText((Join-Path $pkg "$fileBase.toml")).Contains('"files/bosses"')) { throw 'Updater did not rewrite the toml for the kept preset Easy.' }
            if (-not (Test-Path (Join-Path $pkg 'files\bosses\chr\c4100.anibnd.dcx'))) { throw 'Boss module missing after the update.' }
            if (Test-Path (Join-Path $pkg 'files\stale_file.txt')) { throw 'Updater did not remove a file that is not in the new package.' }
            if (-not (Test-Path (Join-Path $pkg "_backup\v$Version\files\stale_file.txt"))) { throw 'Updater did not back up the previous files.' }
            if ((Get-Content $bat -Raw) -ne $batBefore) { throw 'Updater changed the launcher .bat.' }
            if (-not (Test-Path (Join-Path $pkg 'bin\er_engine.dll'))) { throw 'DLL missing after the update.' }
            foreach ($f in 'bin\er_engine_diag.dll', "${fileBase}_logs.toml", 'Launch_with_logs.bat', 'setup\Setup.sh') {
                if (-not (Test-Path (Join-Path $pkg $f))) { throw "$f missing after the update." }
            }
            'Updater test: OK (local package installed, ini values and preset kept, toml rewritten, stale file removed, backup made, launcher untouched)'

            # Update from the previous release with ITS updater: every ini value the user did not touch must end up as in this package.
            $prev = Get-ChildItem (Split-Path $zip) -Filter "${fileBase}_v*.zip" | Where-Object { $_.BaseName -match '_v(\d+(\.\d+)+)$' -and [version]$Matches[1] -lt [version]$Version } |
                Sort-Object { [version]($_.BaseName -replace '^.*_v') } | Select-Object -Last 1
            if ($prev) {
                Expand-Archive -Path $prev.FullName -DestinationPath "$tmp\prev"
                $old = Join-Path "$tmp\prev" $prev.BaseName
                & powershell -NoProfile -ExecutionPolicy Bypass -File "$old\setup\Update.ps1" -FromZip $zip -Yes
                if ($LASTEXITCODE -ne 0) { throw "Update from $($prev.BaseName) failed (exit $LASTEXITCODE)." }
                $diff = Compare-Object ([IO.File]::ReadAllLines("$out\bin\er_engine.ini")) ([IO.File]::ReadAllLines("$old\bin\er_engine.ini")) | ForEach-Object { "$($_.SideIndicator) $($_.InputObject)" }
                if ($diff) { throw "After the update from $($prev.BaseName) the ini differs from this package (changed default? add it to `$ChangedDefaults in Setup.ps1):`n$($diff -join "`n")" }
                "Update from the previous release: OK ($($prev.BaseName), untouched ini values as in this package)"
            } else { 'Update from the previous release: no older ZIP next to the new one - skipped' }
        } else {
            "Installer test: Mod Engine 2 not found at $devModEngine2 - generation step skipped"
        }
    } finally {
        if (Test-Path $tmp) { Remove-Item -Recurse -Force $tmp }
    }
}
