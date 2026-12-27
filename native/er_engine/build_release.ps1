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
# Since 0.7 the launcher switches every boss and enemy separately: after everything is put together as before, step 2b
#   (tools\launcher\split_package.py, owners in tools\launcher\modules.json) moves the files of files\bosses into one folder per
#   option and writes setup\layers.json. A new boss file without an owner in modules.json, or without an option in
#   setup\options.json, stops the build.
# -DevRoot = the main folder with dist\ and work\ when this script runs from a git worktree; -OutDir = where the package and
# the ZIP go (default dist\release); -PrevZip = the release the update test starts from (default: the newest older ZIP in -OutDir).
# Usage: powershell -ExecutionPolicy Bypass -File native\er_engine\build_release.ps1 [-Version 0.4.0] [-DllSource <path>] [-SkipInstallerTest]
param(
    [string]$Version = '0.7.4',
    [string]$Repo = 'Contingens1/Dark-Souls-Elden-Combat-Overhaul',   # GitHub repo whose latest release setup\Update.ps1 checks
    [string]$DllSource = '',
    [string]$GameMenu = 'F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED\menu\menu.drb.dcx',
    [string]$DevRoot = '',
    [string]$OutDir = '',
    [string]$PrevZip = '',
    [switch]$SkipInstallerTest
)
$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path (Split-Path $PSScriptRoot)   # this checkout: setup files and tools\launcher
$root = if ($DevRoot) { (Resolve-Path -LiteralPath $DevRoot).ProviderPath } else { $repoRoot }
if (-not $OutDir) { $OutDir = Join-Path $root 'dist\release' }
New-Item -ItemType Directory -Force $OutDir | Out-Null
$OutDir = (Resolve-Path -LiteralPath $OutDir).ProviderPath
$sfDir = Join-Path $root 'work\scratch\sf\pub'
$fileBase = 'ER-Inspired_DSR_Remake'
$name = "${fileBase}_v$Version"
$out = Join-Path $OutDir $name
$mh = 'C:\Users\nemos\workspace\toolsy\minhook'
$dev = Join-Path $root 'dist\mods\c0000_er_engine'
# Shared boss GameParam (main + Artorias + Gwyn rows). boss_rows.txt names the sources it was built from.
$devBossParam = Join-Path $root 'dist\mods\bossy_nightreign\files_bosses_param'
# Since 0.6.0 the whole boss module (reworked bosses, Elden Ring / Dark Souls 3 ports, Capra Demon's arena) is one folder merged by
# tools\porty\merge_release.py from the packs under dist\mods; which pack a file came from: files_release_sources.tsv next to it.
$devPorts = Join-Path $root 'dist\mods\bossy_nightreign\files_release'
$portFileCount = 106
# Map files with the optional bonfire before Bed of Chaos (merge_release.py)
$devOptions = Join-Path $root 'dist\mods\bossy_nightreign\files_release_options'
# Whips: weapon models with the draw-out clip of the jump attack (tools\whip_jump_clips.py), part of the movement module
$devWhips = Join-Path $root 'dist\mods\bicze_proba\files\parts'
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
# The newest Visual Studio or Build Tools with the C++ compiler, wherever it is installed (vswhere comes with the installer).
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
$vsRoots = @(if (Test-Path -LiteralPath $vswhere) { & $vswhere -products * -prerelease -sort -property installationPath })
$vcvars = $vsRoots | ForEach-Object { Join-Path $_ 'VC\Auxiliary\Build\vcvars64.bat' } | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $vcvars) { throw 'No Visual Studio / Build Tools with the C++ compiler found (vcvars64.bat).' }
"Compiler: $vcvars"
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
    'Bosses' = "[Bosses]`r`n; Artorias phase 2 (option Artorias in Setup.bat)`r`n; 2 = automatic: on when the game runs with the files of this boss, 1 = on, 0 = off (Artorias then dies at 0 HP, no phase 2)`r`nArtoriasPhase2=2`r`n; Gwyn phase 2 (option Gwyn in Setup.bat)`r`n; 2 = automatic, 1 = on, 0 = off (Gwyn then dies at 0 HP; for the original Gwyn switch him off in Setup.bat)`r`nGwynPhase2=2`r`n; Faster attacks of Ornstein, Smough, Quelaag and other base-game bosses (option in Setup.bat)`r`n; 1 = faster, 0 = the game's tempo, 2 = automatic: Setup.bat writes 1 or 0 for the chosen preset`r`nBossTempo=2"
    'Launcher' = "[Launcher]`r`n; Set by Setup.bat (read by Setup.bat and the updater; the DLL ignores it). Run Setup.bat after editing by hand.`r`n; Normal = the whole mod, Easy = Elden Ring movement with the original bosses and no new enemies, OriginalBosses = as Normal, but the`r`n; Dark Souls bosses as in the game, Movement = as Easy, but stamina and falls as in the game. Single options: [Content] and the sections above`r`nPreset=Normal`r`n; language of the window: auto (as Windows), pl, en`r`nLanguage=auto`r`n; desktop shortcut: window (opens Setup.bat), game (starts the game), none`r`nShortcut=window`r`n; other mods loaded after this one (graphics mods etc.): Mod Engine 2 mod folders and DLLs, full paths separated by |`r`nExtraMods="
    'Debug' = "[Debug]`r`n; Test panel (digit keys, Home = key menu; list in README), works only when the game is started with Launch_with_logs.bat`r`n; WARNING: its cheats and the arena reset (boss back) change your save. 1 = on, 0 = off`r`nPanel=0"
    'Update' = "[Update]`r`n; 1 = the launcher checks GitHub for a newer version of the mod before every start and asks before installing it`r`n; 0 = no check`r`nCheckForUpdates=1"
}
foreach ($s in $iniSections.Keys) {
    if ($iniText -notmatch "(?m)^\[$s\]") { $iniText = $iniText.TrimEnd() + "`r`n`r`n" + $iniSections[$s] + "`r`n" }
}
[IO.File]::WriteAllText("$out\bin\er_engine.ini", $iniText, $utf8NoBom)
Copy-Item "$dev\files\*" "$mov\" -Recurse
New-Item -ItemType Directory -Force "$mov\parts" | Out-Null
foreach ($w in Get-ChildItem $devWhips -File) { if (Test-Path "$mov\parts\$($w.Name)") { throw "Whip file is already in the movement module: $($w.Name)" }; Copy-Item $w.FullName "$mov\parts\" }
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
if ($bossParam.LastWriteTime -lt $sharedParam.LastWriteTime) { throw 'Ports GameParam is older than the shared boss one - rerun tools\porty\build_porty_all.py, deploy_porty_all.py --apply and merge_release.py.' }
$gwynScript = Get-Item (Join-Path $root 'dist\mods\bossy_nightreign\files_c5370_p2\script\m18_00_00_00.luabnd.dcx')
if ((Get-Item "$devPorts\script\m18_00_00_00.luabnd.dcx").LastWriteTime -lt $gwynScript.LastWriteTime) { throw 'Ports m18 luabnd is older than the Gwyn one - rerun tools\porty\build_porty_all.py and deploy_porty_all.py --apply.' }
Copy-Item $bossParam.FullName "$prm\bosses_cam_er\param\GameParam\GameParam.parambnd.dcx" -Force
& python "$root\tools\gameparam_vanilla_cam.py" --src $bossParam.FullName --out "$prm\bosses_cam_orig\param\GameParam\GameParam.parambnd.dcx"
if ($LASTEXITCODE -ne 0) { throw 'tools\gameparam_vanilla_cam.py failed.' }
# Boss module: every file but the GameParam (copied to files\params above), none may clash with a file already placed.
$portFiles = @(Get-ChildItem $devPorts -Recurse -File | ForEach-Object { $_.FullName.Substring($devPorts.Length + 1) })
if ($portFiles.Count -ne $portFileCount) { throw "files_release holds $($portFiles.Count) files, expected $portFileCount (see files_release_sources.tsv)." }
foreach ($f in $portFiles) {
    if ($f -eq 'param\GameParam\GameParam.parambnd.dcx') { continue }
    if ($f -eq 'menu\menu.drb.dcx') { continue }   # the release menu (version label) gets the icon sprite below
    if ((Test-Path "$bos\$f") -or (Test-Path "$mov\$f")) { throw "Boss module file would overwrite a mod file: $f" }
    # New items (Ring of the Crucible, Crucible Tremor, player weapons in parts\) stay in the save, so their texts, icons, models and
    # the ring's no-stacking event load in every preset (movement module). Their GameParam rows are added to cam_er below;
    # test_package.py (ITEMS) checks that every choice has them.
    $dst = if ($f -like 'msg\*' -or $f -like 'parts\wp_*' -or $f -eq 'menu\menu_0.tpf.dcx' -or $f -eq 'event\common.emevd.dcx') { "$mov\$f" } else { "$bos\$f" }
    New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
    Copy-Item "$devPorts\$f" $dst -Force
}
# The bonfire before Bed of Chaos shares the map file of Firesage and Demon Prince: take the file with everything in it, step 2b
# makes the mixes without the bonfire (or without the others).
Copy-Item "$devOptions\bed_of_chaos_bonfire\bosses\*" "$bos\" -Recurse -Force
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
# Axe of Gwynfrey (Gwynfrey's reward) also stays in the save: its icon sprite and rows in every preset, like the ring.
& python -B "$root\tools\axe_godfrey\apply_axe.py" menu --in $releaseMenu --out $releaseMenu
if ($LASTEXITCODE -ne 0) { throw 'apply_axe.py menu failed.' }
& python -B "$root\tools\axe_godfrey\apply_axe.py" gameparam --in "$prm\cam_er\param\GameParam\GameParam.parambnd.dcx" --out "$prm\cam_er\param\GameParam\GameParam.parambnd.dcx"
if ($LASTEXITCODE -ne 0) { throw 'apply_axe.py gameparam (cam_er) failed.' }
& python "$root\tools\gameparam_vanilla_cam.py" --src "$prm\cam_er\param\GameParam\GameParam.parambnd.dcx" --out "$prm\cam_orig\param\GameParam\GameParam.parambnd.dcx"
if ($LASTEXITCODE -ne 0) { throw 'tools\gameparam_vanilla_cam.py (cam_orig) failed.' }
# The strong jump attack clips point at rows 340-342: every GameParam variant must have them.
$variants = 'cam_er', 'cam_orig', 'bosses_cam_er', 'bosses_cam_orig' | ForEach-Object { "$prm\$_\param\GameParam\GameParam.parambnd.dcx" }
& python -B "$root\tools\axe_godfrey\verify_params.py" @variants
if ($LASTEXITCODE -ne 0) { throw 'The GameParam variants do not hold the same Axe of Gwynfrey.' }
& python -B "$root\tools\strong_jump_attacks.py" check @variants --anibnd "$mov\chr\c0000.anibnd.dcx"
if ($LASTEXITCODE -ne 0) { throw 'Strong jump attack clips and GameParam rows do not match - see the order in tools\strong_jump_attacks.py.' }
# Player files with the game's Estus / jump (built from files\movement\chr, so they follow every movement change).
& python "$root\tools\make_original_variants.py" --mod-chr "$mov\chr" --out "$out\files\player"
if ($LASTEXITCODE -ne 0) { throw 'tools\make_original_variants.py failed.' }
foreach ($v in 'estus', 'jump', 'estus_jump') { if (-not (Test-Path "$out\files\player\$v\chr\c0000.esd.dcx")) { throw "Variant files\player\$v is missing." } }
"DLL source: $DllSource"

# 2b. One folder per launcher option (see the header), and the choice of each in the ini (auto = as the preset says).
& python -B "$repoRoot\tools\launcher\split_package.py" --pkg $out --sf-dir $sfDir
if ($LASTEXITCODE -ne 0) { throw 'tools\launcher\split_package.py failed.' }
$layers = [IO.File]::ReadAllText("$out\setup\layers.json") | ConvertFrom-Json
$iniText = [IO.File]::ReadAllText("$out\bin\er_engine.ini").TrimEnd() + "`r`n`r`n[Content]`r`n; Set by Setup.bat (the DLL ignores it): bosses and enemies one by one. auto = as the preset, 1 = the mod's, 0 = as in the game`r`n" +
    ((@($layers.content) | ForEach-Object { "$_=auto`r`n" }) -join '')
[IO.File]::WriteAllText("$out\bin\er_engine.ini", $iniText, $utf8NoBom)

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
if exist "%~dp0modengine2_path.txt" set /p MODENGINE2=<"%~dp0modengine2_path.txt"
if not exist "%MODENGINE2%\modengine2_launcher.exe" (
    echo Najpierw uruchom Setup.bat i wskaz folder Mod Engine 2.
    echo Run Setup.bat first and choose the Mod Engine 2 folder.
    pause
    exit /b 1
)
echo Gra z logiem do zglaszania bledow: F8 w grze zapisuje bin\er_engine.log.
echo Game with the bug-report log: F8 in the game saves bin\er_engine.log.
for %%I in ("%MODENGINE2%\modengine2_launcher.exe") do for %%C in ("%~dp0..\custom\${fileBase}_logs.toml") do "%%~dpsImodengine2_launcher.exe" -t dsr -c "%%~dpsC${fileBase}_logs.toml"
"@ | Set-Content -Encoding ascii "$out\setup\Launch_with_logs.bat"

# 4. Launcher and setup. The scripts are saved with a BOM: Windows PowerShell 5.1 reads BOM-less files as ANSI and
#    would break Polish text. options.json, texts.json and Window.xaml are read as UTF-8 by the scripts themselves.
New-Item -ItemType Directory -Force "$out\setup\lib", "$out\setup\docs" | Out-Null
foreach ($f in 'Setup.ps1', 'Update.ps1', 'lib\Core.ps1', 'lib\Window.ps1', 'lib\GameKeys.ps1', 'lib\ModCatalog.ps1', 'lib\CatalogPage.ps1', 'lib\SelfTest.ps1') {
    $s = [IO.File]::ReadAllText("$PSScriptRoot\setup\$f", [Text.Encoding]::UTF8)
    $s = $s.Replace('{VERSION}', $Version).Replace('{EXE_SHA256}', $exeSha256).Replace('{REPO}', $Repo)
    [IO.File]::WriteAllText("$out\setup\$f", $s.Replace("`r`n", "`n").Replace("`n", "`r`n"), $utf8Bom)
}
Copy-Item "$PSScriptRoot\setup\options.json", "$PSScriptRoot\setup\texts.json", "$PSScriptRoot\setup\mods_catalog.json" "$out\setup\"
Copy-Item "$PSScriptRoot\setup\lib\Window.xaml" "$out\setup\lib\"
& powershell -NoProfile -ExecutionPolicy Bypass -File "$repoRoot\tools\launcher\make_icon.ps1" -Out "$out\setup\launcher.ico"
if ($LASTEXITCODE -ne 0) { throw 'tools\launcher\make_icon.ps1 failed.' }
& powershell -NoProfile -ExecutionPolicy Bypass -File "$out\setup\Setup.ps1" -WriteConfigOnly
if ($LASTEXITCODE -ne 0) { throw "Setup.ps1 -WriteConfigOnly failed (exit $LASTEXITCODE)." }
# It also wrote BossTempo for the preset Normal. The package must keep "as in the preset": a player of Easy whose old ini has no
# such key (0.5.12) would get the faster bosses after the update.
$iniText = [IO.File]::ReadAllText("$out\bin\er_engine.ini")
if ([regex]::Matches($iniText, '(?m)^BossTempo=1\r?$').Count -ne 1) { throw 'BossTempo=1 not found once in the ini written by Setup.ps1.' }
[IO.File]::WriteAllText("$out\bin\er_engine.ini", ($iniText -replace '(?m)^BossTempo=1', 'BossTempo=2'), $utf8NoBom)
$mainToml = [IO.File]::ReadAllText("$out\custom\$fileBase.toml").Replace('"../', '"')
$logsToml = [IO.File]::ReadAllText("$out\custom\${fileBase}_logs.toml").Replace('"../', '"')
Remove-Item -LiteralPath "$out\custom" -Recurse -Force   # made on the player's computer by the first save; only checked here
if (-not $mainToml.Contains('"bin/er_engine.dll"') -or -not $logsToml.Contains('"bin/er_engine_diag.dll"')) { throw 'Generated tomls lack the DLL entries.' }
foreach ($l in $layers.layers | Where-Object { -not $_.none }) {   # with every option on: all folders but the mixes for options that are off
    $at = $mainToml.IndexOf("`"$($l.path)`"")
    if ($at -lt 0 -or ($at -gt $mainToml.IndexOf('"files/movement"')) -ne [bool]$l.last) { throw "Generated toml: $($l.path) must be there, before files/movement (behind it only with `"last`"; preset Normal)." }
}
# Linux setup (experimental): bash needs LF line endings and no BOM.
$sh = [IO.File]::ReadAllText("$PSScriptRoot\setup\Setup.sh", [Text.Encoding]::UTF8)
[IO.File]::WriteAllText("$out\setup\Setup.sh", $sh.Replace("`r`n", "`n"), $utf8NoBom)
$py = [IO.File]::ReadAllText("$PSScriptRoot\setup\linux_config.py", [Text.Encoding]::UTF8)
[IO.File]::WriteAllText("$out\setup\linux_config.py", $py.Replace("`r`n", "`n"), $utf8NoBom)
@'
@echo off
chcp 65001 >nul
rem ER-Inspired DSR Remake - launcher window: presets, options, Mod Engine 2, start of the game. Installs nothing.
cd /d "%~dp0"
if not exist "%~dp0setup\Setup.ps1" (
    echo Najpierw rozpakuj cale archiwum do zwyklego folderu, a potem uruchom Setup.bat.
    echo Extract the whole archive to a normal folder first, then run Setup.bat.
    pause
    exit /b 1
)
if not "%~1"=="" goto console
start "" /min powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0setup\Setup.ps1"
exit /b 0
:console
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup\Setup.ps1" %*
if errorlevel 1 pause
'@ | Set-Content -Encoding ascii "$out\Setup.bat"
# Seamless Co-op add-on (0.5.9, Windows, experimental): started from the window; SC itself is never packaged.
$coopSrc = "$PSScriptRoot\setup\seamless-coop"
Copy-Item "$coopSrc\Launch_SeamlessCoop.bat", "$coopSrc\Launch_SeamlessCoop_with_logs.bat", "$coopSrc\Setup-SeamlessCoop.ps1" "$out\setup\"

# Texts: README.txt = the short part everybody has to read; everything else is one page per language, opened from the window.
$docs = "$PSScriptRoot\docs"
$readme = [IO.File]::ReadAllText("$docs\README.txt", [Text.Encoding]::UTF8).Replace('{VERSION}', $Version).Replace("`r`n", "`n").Replace("`n", "`r`n")
[IO.File]::WriteAllText("$out\README.txt", $readme, $utf8Bom)
& python -B "$repoRoot\tools\launcher\make_manual.py" --version $Version --out "$out\setup\docs"
if ($LASTEXITCODE -ne 0) { throw 'tools\launcher\make_manual.py failed.' }
Copy-Item "$root\LICENSE" "$out\setup\docs\LICENSE.txt"
Copy-Item "$repoRoot\native\launcher_linux\THIRD_PARTY.txt" "$out\setup\docs\LICENSES_Setup_Linux.txt"

# The Linux window: one file with everything in it (.NET 10 SDK or newer; built here for Linux, tested by the GitHub workflow).
$linuxOut = Join-Path ([IO.Path]::GetTempPath()) 'er_launcher_linux'
if (Test-Path -LiteralPath $linuxOut) { Remove-Item -LiteralPath $linuxOut -Recurse -Force }
$said = & dotnet publish "$repoRoot\native\launcher_linux\Launcher.csproj" -c Release -r linux-x64 -o $linuxOut -nologo -v q
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath "$linuxOut\Setup_Linux")) { $said; throw 'The Linux window was not built (needs the .NET SDK 10 or newer: dotnet --list-sdks).' }
# The file is public: no path of this computer may be inside. The parts are looked at before packing (the file itself is compressed).
$parts = @(Get-ChildItem "$repoRoot\native\launcher_linux\obj\Release\net10.0\linux-x64\linked\*.dll") + @(Get-Item "$repoRoot\native\launcher_linux\obj\Release\net10.0\linux-x64\Setup_Linux.dll")
if ($parts.Count -lt 20) { throw "The parts of the Linux window were not found ($($parts.Count))." }
foreach ($p in $parts) {
    $b = [IO.File]::ReadAllBytes($p.FullName)
    foreach ($t in [Text.Encoding]::GetEncoding(28591).GetString($b), [Text.Encoding]::Unicode.GetString($b)) {
        foreach ($w in $repoRoot, $env:USERPROFILE) { if ($t.IndexOf($w, [StringComparison]::OrdinalIgnoreCase) -ge 0) { throw "$($p.Name) of the Linux window holds a path of this computer." } }
    }
}
Copy-Item "$linuxOut\Setup_Linux" "$out\"
Remove-Item -LiteralPath $linuxOut -Recurse -Force

# The folder must stay easy to read: three files on top, everything else in bin, files and setup.
$top = @(Get-ChildItem -LiteralPath $out | Sort-Object Name | ForEach-Object { $_.Name }) -join ', '
if ($top -ne 'bin, files, README.txt, setup, Setup.bat, Setup_Linux') { throw "Unexpected files in the package folder: $top" }

# 5. Archive (with the top-level folder inside, so extracting gives one folder).
$zip = Join-Path $OutDir "$name.zip"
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
# Linux needs the right to execute stored in the ZIP (.NET on Windows cannot write it).
& python -B "$repoRoot\tools\launcher\zip_exec.py" $zip "$name/Setup_Linux" "$name/setup/Setup.sh"
if ($LASTEXITCODE -ne 0) { throw 'tools\launcher\zip_exec.py failed.' }
"ZIP entries: $($packed.Count), all with '/' in the names"
Get-ChildItem $out -Recurse -File | Select-Object @{n='File';e={$_.FullName.Substring($out.Length)}}, Length | Format-Table -AutoSize | Out-String -Width 160
"ZIP: $zip ($([int]((Get-Item $zip).Length/1KB)) KB)"

# 6. Tests on fresh copies extracted from the ZIP (the package itself stays clean): tools\launcher\test_installer.ps1 (window,
#    silent setup, update, Seamless Co-op) and tools\launcher\test_package.py (every choice against the files the game would load).
if (-not $SkipInstallerTest) {
    if (-not $PrevZip) {
        $PrevZip = Get-ChildItem $OutDir -Filter "${fileBase}_v*.zip" | Where-Object { $_.BaseName -match '_v(\d+(\.\d+)+)$' -and [version]$Matches[1] -lt [version]$Version } |
            Sort-Object { [version]($_.BaseName -replace '^.*_v') } | Select-Object -Last 1 -ExpandProperty FullName
    }
    & "$repoRoot\tools\launcher\run_tests.ps1" -Zip $zip -PrevZip $PrevZip -ModEngine2 $devModEngine2 -SfDir $sfDir
}
