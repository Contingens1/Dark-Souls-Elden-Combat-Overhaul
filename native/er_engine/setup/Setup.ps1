# ER-Inspired DSR Remake - end-user setup (called "Konfiguracja" in the UI; it installs nothing).
#
# Locates Mod Engine 2 (automatically or through a folder picker), validates it and writes the files that
# depend on its location: the Mod Engine 2 configs (.toml) and the launcher (.bat), optionally a desktop
# shortcut. Nothing is written outside the mod folder (except the optional shortcut) and the game files are
# never touched.
# Since 0.5.8 also the player's choices, saved in bin\er_engine.ini: the preset ([Launcher] Preset: Normal =
# movement + bosses, Easy = movement only), whole features back to the game ([Original]: camera, Estus, jump,
# attack speed, fall damage, lock-on rolls, lock-on, stamina, pick-up), the jump wall clip ([Jump] WallClip), the
# update check and other mods loaded after this one ([Launcher] ExtraMods, e.g. graphics mods, with a check for files
# both mods replace). The .toml files are written from them.
#
# Started by Setup.bat (double-click). Command line (no window):
#   powershell -ExecutionPolicy Bypass -File setup\Setup.ps1 -Silent -ModEngine2Path "D:\ModEngine2" [-Shortcut]
#   -Silent without -ModEngine2Path uses the first Mod Engine 2 found automatically.
#   -SelfTest builds the window without showing it (used by build_release.ps1).
#   -WriteConfigOnly writes only the two .toml files from the ini (used by Update.ps1 and build_release.ps1).
param(
    [string]$ModEngine2Path = '',
    [switch]$Silent,
    [switch]$Shortcut,
    [switch]$SelfTest,
    [switch]$WriteConfigOnly
)
$ErrorActionPreference = 'Stop'

$ModName = 'ER-Inspired DSR Remake'
$FileBase = 'ER-Inspired_DSR_Remake'
$Version = '{VERSION}'
$ExpectedExeSha = '{EXE_SHA256}'          # DarkSoulsRemastered.exe the DLL hooks were made for
$LauncherExe = 'modengine2_launcher.exe'
$PackageDir = Split-Path -Parent $PSScriptRoot
$TomlPath = Join-Path $PackageDir "$FileBase.toml"
$LogsTomlPath = Join-Path $PackageDir "${FileBase}_logs.toml"
$IniPath = Join-Path $PackageDir 'bin\er_engine.ini'
$BatPath = Join-Path $PackageDir "Launch_$FileBase.bat"
$RememberPath = Join-Path $PSScriptRoot 'modengine2_path.txt'

# --- Package check -----------------------------------------------------------------------------------
function Test-Package {
    $missing = @()
    foreach ($rel in 'bin\er_engine.dll', 'bin\er_engine.ini', 'files\movement\chr\c0000.anibnd.dcx', 'files\movement\chr\c0000.esd.dcx', 'files\bosses\chr\c4100.anibnd.dcx',
                     'files\params\cam_er\param\GameParam\GameParam.parambnd.dcx', 'files\params\bosses_cam_er\param\GameParam\GameParam.parambnd.dcx',
                     'files\params\cam_orig\param\GameParam\GameParam.parambnd.dcx',
                     'files\params\bosses_cam_orig\param\GameParam\GameParam.parambnd.dcx', 'files\player\estus_jump\chr\c0000.esd.dcx') {
        if (-not (Test-Path -LiteralPath (Join-Path $PackageDir $rel))) { $missing += $rel }
    }
    if ($missing.Count) { return "W folderze moda brakuje plików: $($missing -join ', '). Rozpakuj całe archiwum jeszcze raz." }
    if (Test-Path -LiteralPath (Join-Path $PackageDir 'DarkSoulsRemastered.exe')) {
        return 'Mod jest rozpakowany w katalogu gry. Przenieś folder moda w inne miejsce (np. Dokumenty) i uruchom Setup.bat ponownie.'
    }
    return ''
}

# --- Mod Engine 2 validation -------------------------------------------------------------------------
# Returns Ok (launcher present), Dsr (this build knows Dark Souls Remastered) and a message for the user.
function Test-ModEngine2([string]$dir) {
    $r = [pscustomobject]@{ Ok = $false; Dsr = $false; Path = ''; Message = '' }
    if ([string]::IsNullOrWhiteSpace($dir)) { $r.Message = 'Wskaż folder Mod Engine 2.'; return $r }
    $dir = $dir.Trim().Trim('"')
    if ($dir -like "*$LauncherExe") { $dir = Split-Path -Parent $dir }   # the user pasted the path of the exe
    if (-not (Test-Path -LiteralPath $dir -PathType Container)) { $r.Message = "Folder nie istnieje: $dir"; return $r }
    $dir = (Resolve-Path -LiteralPath $dir).ProviderPath.TrimEnd('\')
    $exe = Join-Path $dir $LauncherExe
    if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) {
        $r.Message = "W tym folderze nie ma pliku $LauncherExe. Wskaż folder, w którym leży ten plik."
        return $r
    }
    $r.Ok = $true
    $r.Path = $dir
    $dsr = (Test-Path -LiteralPath (Join-Path $dir 'launchmod_darksoulsremastered.bat')) -or
           (Test-Path -LiteralPath (Join-Path $dir 'config_darksoulsremastered.toml'))
    if (-not $dsr) {
        try {   # older or repacked builds: look for the game name inside the launcher itself
            $bytes = [IO.File]::ReadAllBytes($exe)
            $dsr = ([Text.Encoding]::ASCII.GetString($bytes) -match 'darksoulsremastered') -or
                   ([Text.Encoding]::Unicode.GetString($bytes) -match 'darksoulsremastered')
        } catch { $dsr = $false }
    }
    $r.Dsr = $dsr
    if ($dsr) { $r.Message = "Mod Engine 2 z obsługą Dark Souls Remastered: $dir" }
    else { $r.Message = "Znaleziono Mod Engine 2, ale ta wersja wygląda na wydanie BEZ obsługi Dark Souls Remastered (brak launchmod_darksoulsremastered.bat). Mod najpewniej się nie uruchomi." }
    return $r
}

# --- Mod Engine 2 search -----------------------------------------------------------------------------
function Find-ModEngine2 {
    $found = New-Object System.Collections.Generic.List[string]
    $add = {
        param($dir)
        $t = Test-ModEngine2 $dir
        if ($t.Ok -and -not $found.Contains($t.Path)) { $found.Add($t.Path) }
    }
    # 1. Remembered from the previous run.
    if (Test-Path -LiteralPath $RememberPath) {
        try { & $add ((Get-Content -LiteralPath $RememberPath -Encoding UTF8 -TotalCount 1)) } catch {}
    }
    # 2. Next to the mod, 3. the user's folders, 4. the first levels of every fixed drive.
    $searches = New-Object System.Collections.Generic.List[object]
    $p = $PackageDir
    for ($i = 0; $i -lt 3 -and $p; $i++) { $searches.Add(@($p, 2)); $p = Split-Path -Parent $p }
    if ($env:USERPROFILE -and (Test-Path -LiteralPath $env:USERPROFILE)) {
        Get-ChildItem -LiteralPath $env:USERPROFILE -Directory -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -notin 'AppData', 'Application Data' -and -not $_.Name.StartsWith('.') } |
            ForEach-Object { $searches.Add(@($_.FullName, 3)) }
    }
    try {
        [IO.DriveInfo]::GetDrives() | Where-Object { $_.DriveType -eq 'Fixed' -and $_.IsReady } | ForEach-Object {
            Get-ChildItem -LiteralPath $_.RootDirectory.FullName -Directory -ErrorAction SilentlyContinue |
                Where-Object { $_.Name -notin 'Windows', 'ProgramData', '$Recycle.Bin', 'System Volume Information', 'Users' } |
                ForEach-Object { $searches.Add(@($_.FullName, 2)) }
        }
    } catch {}
    foreach ($s in $searches) {
        try {
            Get-ChildItem -LiteralPath $s[0] -Filter $LauncherExe -File -Recurse -Depth $s[1] -ErrorAction SilentlyContinue |
                ForEach-Object { & $add $_.DirectoryName }
        } catch {}
    }
    # Builds with Dark Souls Remastered support first.
    return @($found | Sort-Object { if ((Test-ModEngine2 $_).Dsr) { 0 } else { 1 } })
}

# --- Game version check (information only) -----------------------------------------------------------
function Get-GameExeInfo {
    try {
        $steam = (Get-ItemProperty -Path 'HKCU:\Software\Valve\Steam' -ErrorAction Stop).SteamPath
        if (-not $steam) { return 'Nie znaleziono Steama - pominięto sprawdzenie wersji gry.' }
        $libs = @($steam)
        $vdf = Join-Path $steam 'steamapps\libraryfolders.vdf'
        if (Test-Path -LiteralPath $vdf) {
            Get-Content -LiteralPath $vdf | ForEach-Object {
                if ($_ -match '"path"\s+"(.+)"') { $libs += $Matches[1].Replace('\\', '\') }
            }
        }
        foreach ($lib in $libs) {
            $exe = Join-Path $lib 'steamapps\common\DARK SOULS REMASTERED\DarkSoulsRemastered.exe'
            if (Test-Path -LiteralPath $exe) {
                $sha = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
                if ($sha -eq $ExpectedExeSha) { return "Wersja gry zgodna z modem ($exe)." }
                return "UWAGA: DarkSoulsRemastered.exe ma inną wersję niż ta, dla której powstał mod. Mechaniki z DLL mogą się nie włączyć (szczegóły: bin\er_engine.log). Plik: $exe"
            }
        }
        return 'Nie znaleziono Dark Souls Remastered w bibliotekach Steama - pominięto sprawdzenie wersji gry.'
    } catch {
        return 'Nie udało się sprawdzić wersji gry (pominięto).'
    }
}

# --- Settings in bin\er_engine.ini ---------------------------------------------------------------------
function Get-IniValue([string]$section, [string]$key, [string]$default) {
    if (-not (Test-Path -LiteralPath $IniPath)) { return $default }
    $cur = ''
    foreach ($line in [IO.File]::ReadAllLines($IniPath)) {
        $t = $line.Trim()
        if ($t -match '^\[(.+)\]$') { $cur = $Matches[1]; continue }
        if ($cur -eq $section -and $t -match '^([^;=]+?)\s*=\s*(.*)$' -and $Matches[1] -eq $key) { return $Matches[2].Trim() }
    }
    return $default
}

# $values: ordered "Section|Key" -> value. Existing keys are changed in place (comments stay), missing keys are
# added at the end of their section, missing sections at the end of the file.
function Set-IniValues($values) {
    $lines = New-Object System.Collections.Generic.List[string]
    if (Test-Path -LiteralPath $IniPath) { $lines.AddRange([string[]][IO.File]::ReadAllLines($IniPath)) }
    $done = @{}
    $cur = ''
    for ($i = 0; $i -lt $lines.Count; $i++) {
        $t = $lines[$i].Trim()
        if ($t -match '^\[(.+)\]$') { $cur = $Matches[1]; continue }
        if ($t -match '^([^;=]+?)\s*=' -and $values.Contains("$cur|$($Matches[1])")) {
            $lines[$i] = "$($Matches[1])=$($values["$cur|$($Matches[1])"])"
            $done["$cur|$($Matches[1])"] = $true
        }
    }
    foreach ($k in $values.Keys) {
        if ($done[$k]) { continue }
        $sec, $key = $k.Split('|', 2)
        $start = -1
        for ($i = 0; $i -lt $lines.Count; $i++) { if ($lines[$i].Trim() -eq "[$sec]") { $start = $i; break } }
        if ($start -lt 0) {
            while ($lines.Count -and -not $lines[$lines.Count - 1].Trim()) { $lines.RemoveAt($lines.Count - 1) }
            $lines.Add(''); $lines.Add("[$sec]"); $lines.Add("$key=$($values[$k])")
            continue
        }
        $end = $lines.Count
        for ($i = $start + 1; $i -lt $lines.Count; $i++) { if ($lines[$i].Trim() -match '^\[.+\]$') { $end = $i; break } }
        while ($end -gt $start + 1 -and -not $lines[$end - 1].Trim()) { $end-- }
        $lines.Insert($end, "$key=$($values[$k])")
    }
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [IO.File]::WriteAllText($IniPath, ($lines -join "`r`n") + "`r`n", $utf8NoBom)
}

# The updater keeps every value of the old ini, also the defaults the user never touched, so a changed default does not
# reach people who update. Update.ps1 of the OLD version does the merge and then runs this script (-WriteConfigOnly);
# the version it came from is the name of its backup folder. Values equal to an old default are replaced once, only when
# coming from a version before the one named here; anything else, and any later choice, is the user's.
# When a default in er_engine.ini changes, add a row (build_release.ps1 compares the ini after an update with the package).
$ChangedDefaults = @(   # Section|Key, old defaults, new default, first version whose update replaces them
    @('Jump|LandBlend', @('300'), '0', '0.5.12'),
    @('Jump|LandRunStart', @('150', '350'), '0', '0.5.12'),
    @('Jump|LandDashStart', @('300', '350'), '0', '0.5.12'),
    @('Jump|LandRunBlendIn', @('100'), '350', '0.5.12'),
    @('Jump|LandRunBlendOut', @('200'), '-1000', '0.5.12'),
    @('Jump|LandRunRootHold', @('130', '350'), '0', '0.5.12'),
    @('Jump|LandDropBridge', @('1'), '0', '0.5.12'),
    @('Jump|LandSmoothRate', @('15'), '0', '0.5.12'),
    @('Fall|DamagePercent', @('60'), '75', '0.5.12')
)
function Update-OldDefaults {
    $from = Get-ChildItem -LiteralPath (Join-Path $PackageDir '_backup') -Directory -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match '^v\d+(\.\d+)+$' } | ForEach-Object { [version]$_.Name.Substring(1) } | Sort-Object | Select-Object -Last 1
    if (-not $from) { return }
    $vals = [ordered]@{}
    foreach ($c in $ChangedDefaults) {
        $sec, $key = $c[0].Split('|', 2)
        if ($from -lt [version]$c[3] -and $c[1] -contains (Get-IniValue $sec $key '')) { $vals[$c[0]] = $c[2] }
    }
    if ($vals.Count) { Set-IniValues $vals; Write-Host "Nowe wartości domyślne (z v$from): $($vals.Keys -join ', ')" }
}

# [Launcher] Preset (Normal / Easy) and ExtraMods (other mods: folders and DLLs, full paths separated by |).
function Get-Preset {
    if ((Get-IniValue 'Launcher' 'Preset' 'Normal') -eq 'Easy') { return 'Easy' }
    return 'Normal'
}
function Get-ExtraMods {
    return @((Get-IniValue 'Launcher' 'ExtraMods' '').Split('|') | ForEach-Object { $_.Trim() } | Where-Object { $_ })
}

# --- Mod Engine 2 configs ----------------------------------------------------------------------------
function ConvertTo-TomlString([string]$s) {
    if (-not $s.Contains("'")) { return "'$s'" }   # literal string: backslashes stay as they are
    return '"' + $s.Replace('\', '\\').Replace('"', '\"') + '"'
}

# [Original] switches (whole features back to the game). Camera, Estus and Jump also pick game files below.
function Get-Original([string]$key) { return (Get-IniValue 'Original' $key '0') -eq '1' }
function Get-BocBonfire { return (Get-IniValue 'Launcher' 'BedOfChaosBonfire' '1') -ne '0' }

# Main config (bin/er_engine.dll) and the tester one (bin/er_engine_diag.dll, Launch_with_logs.bat). Mod Engine 2
# takes a game file from the first mods entry that has it, so the order is: player files with the game's Estus /
# jump (files/player/<variant>), the GameParam (files/params/<variant>: ER or the game's lock-on camera, with or
# without the boss rows; the strong jump attack has rows of its own in every one), the boss module, the movement module, other mods
# last (this mod wins where both change the same file).
# Mod Engine 2 reads paths through the Windows code page. A folder with other letters in its path (a Polish name on an English
# Windows) means a game without the mod (the config is not opened) or no game at all (Mod Engine 2 itself lies there), both
# without a message. So the launchers and configs name such a path by its 8.3 name, which is plain ASCII. The .bat files take it
# from "%%~dpsI" of a FILE: "%%~sI" of a folder ends in garbage when the short name is longer than the real one (cmd.exe bug).
# Here cmd.exe is asked too, because GetShortPathName leaves a short folder name with such a letter as it is.
function Get-PlainPath([string]$path) {
    if ($path -notmatch '[^\x20-\x7E]') { return $path }
    $isDir = Test-Path -LiteralPath $path -PathType Container
    $env:ER_LONG_PATH = if ($isDir) { $path.TrimEnd('\') + '\x' } else { $path }
    $short = [string](& cmd.exe /d /v:off /s /c 'for %I in ("%ER_LONG_PATH%") do @echo %~dpsI')
    if (-not $short -or $short -match '[^\x20-\x7E]') { return $path }   # a drive without 8.3 names
    if ($isDir) { return $short.TrimEnd('\') } else { return $short + [IO.Path]::GetFileName($path) }
}

function Write-Tomls {
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    $preset = Get-Preset
    $extra = @(Get-ExtraMods)
    $mods = New-Object System.Collections.Generic.List[string]
    $estus = Get-Original 'Estus'
    $jump = Get-Original 'Jump'
    $player = if ($estus -and $jump) { 'estus_jump' } elseif ($estus) { 'estus' } elseif ($jump) { 'jump' } else { '' }
    if ($player) { $mods.Add("    { enabled = true, name = `"er_inspired_dsr_remake_original`", path = `"files/player/$player`" },") }
    $cam = Get-Original 'Camera'
    $params = if ($preset -eq 'Normal') { if ($cam) { 'bosses_cam_orig' } else { 'bosses_cam_er' } } elseif ($cam) { 'cam_orig' } else { 'cam_er' }
    $mods.Add("    { enabled = true, name = `"er_inspired_dsr_remake_params`", path = `"files/params/$params`" },")
    # optional bonfire before Bed of Chaos: the same map file as the boss module's, so it comes first, with a copy for each preset
    if (Get-BocBonfire) { $mods.Add("    { enabled = true, name = `"er_inspired_dsr_remake_bonfire`", path = `"files/options/bed_of_chaos_bonfire/$(if ($preset -eq 'Normal') { 'bosses' } else { 'easy' })`" },") }
    if ($preset -eq 'Normal') { $mods.Add('    { enabled = true, name = "er_inspired_dsr_remake_bosses", path = "files/bosses" },') }
    $mods.Add('    { enabled = true, name = "er_inspired_dsr_remake", path = "files/movement" },')
    $dlls = New-Object System.Collections.Generic.List[string]
    $n = 0
    foreach ($e in $extra) {
        if ($e -like '*.dll') {
            if (Test-Path -LiteralPath $e -PathType Leaf) { $dlls.Add("    $(ConvertTo-TomlString (Get-PlainPath $e)),") }
        } elseif (Test-Path -LiteralPath $e -PathType Container) {
            $n++
            $mods.Add("    { enabled = true, name = `"extra_$n`", path = $(ConvertTo-TomlString (Get-PlainPath $e)) },")
        }
    }
    foreach ($v in @(@($TomlPath, 'bin/er_engine.dll', ''), @($LogsTomlPath, 'bin/er_engine_diag.dll', ' with the bug-report log (F8)'))) {
        $text = @(
            "# $ModName v$Version - Mod Engine 2 configuration$($v[2]) (Dark Souls Remastered).",
            "# Generated by Setup.bat from bin\er_engine.ini, section [Launcher] (preset $preset). Paths are relative to this file.",
            '[modengine]',
            'debug = false',
            'external_dlls = [',
            "    `"$($v[1])`","
        ) + $dlls + @(
            ']',
            '',
            '[extension.mod_loader]',
            'enabled = true',
            'loose_params = false',
            'mods = ['
        ) + $mods + @(
            ']',
            '',
            '[extension.scylla_hide]',
            'enabled = false',
            ''
        )
        [IO.File]::WriteAllText($v[0], ($text -join "`r`n"), $utf8NoBom)
    }
}

# Game files of another mod that this mod also replaces (Mod Engine 2 then takes ours). Relative paths.
function Get-ModConflicts([string]$dir, [string]$preset) {
    $ours = @{}
    $roots = @('files\movement', 'files\params\cam_er')   # every GameParam variant has the same path
    if ($preset -eq 'Normal') { $roots += 'files\bosses' }
    if (Get-BocBonfire) { $roots += 'files\options\bed_of_chaos_bonfire\easy' }   # both copies hold the same paths
    foreach ($r in $roots) {
        $base = Join-Path $PackageDir $r
        if (-not (Test-Path -LiteralPath $base)) { continue }
        Get-ChildItem -LiteralPath $base -File -Recurse | ForEach-Object { $ours[$_.FullName.Substring($base.Length + 1).ToLower()] = $true }
    }
    $hits = New-Object System.Collections.Generic.List[string]
    if (Test-Path -LiteralPath $dir -PathType Container) {
        $full = (Resolve-Path -LiteralPath $dir).ProviderPath.TrimEnd('\')
        Get-ChildItem -LiteralPath $full -File -Recurse -ErrorAction SilentlyContinue | ForEach-Object {
            $rel = $_.FullName.Substring($full.Length + 1)
            if ($ours.ContainsKey($rel.ToLower())) { $hits.Add($rel) }
        }
    }
    return , $hits
}

# --- Writing the mod files ---------------------------------------------------------------------------
function Write-ModFiles([string]$me2Dir, [bool]$makeShortcut) {
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    # Paths inside the configs are relative to the config file, so the mod folder can be moved freely;
    # only the launcher .bat depends on where Mod Engine 2 is.
    Write-Tomls

    $bat = @"
@echo off
chcp 65001 >nul
rem $ModName v$Version - launcher generated by Setup.bat. Offline play only.
rem Mod Engine 2 location (run Setup.bat again if you move it):
set "MODENGINE2=$me2Dir"
cd /d "%~dp0"
if not exist "%MODENGINE2%\$LauncherExe" (
    echo Nie znaleziono Mod Engine 2 w "%MODENGINE2%".
    echo Uruchom ponownie Setup.bat i wskaz folder Mod Engine 2.
    pause
    exit /b 1
)
rem Update check (GitHub). Switch off: bin\er_engine.ini, [Update] CheckForUpdates=0.
if exist "%~dp0setup\Update.ps1" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup\Update.ps1"
rem Short (8.3) names: Mod Engine 2 cannot read a path with letters from outside the Windows code page.
for %%I in ("%MODENGINE2%\$LauncherExe") do "%%~dpsI$LauncherExe" -t dsr -c "%~dps0$FileBase.toml"
"@
    [IO.File]::WriteAllText($BatPath, $bat.Replace("`r`n", "`n").Replace("`n", "`r`n"), $utf8NoBom)
    [IO.File]::WriteAllText($RememberPath, $me2Dir, $utf8NoBom)

    $lnk = ''
    if ($makeShortcut) {
        $desktop = [Environment]::GetFolderPath('Desktop')
        $lnk = Join-Path $desktop "$ModName.lnk"
        $ws = New-Object -ComObject WScript.Shell
        $sc = $ws.CreateShortcut($lnk)
        $sc.TargetPath = $BatPath
        $sc.WorkingDirectory = $PackageDir
        $sc.Description = "$ModName v$Version (offline)"
        $sc.Save()
    }
    return $lnk
}

# --- Configs only (updater, build) -------------------------------------------------------------------
if ($WriteConfigOnly) {
    $pkg = Test-Package
    if ($pkg) { Write-Host "BŁĄD: $pkg"; exit 1 }
    try { Update-OldDefaults } catch { Write-Host "Stare wartości domyślne zostały w ini: $($_.Exception.Message)" }
    Write-Tomls
    Write-Host "Zapisano: $TomlPath, $LogsTomlPath (preset $(Get-Preset))"
    exit 0
}

# --- Silent mode -------------------------------------------------------------------------------------
if ($Silent) {
    $pkg = Test-Package
    if ($pkg) { Write-Host "BŁĄD: $pkg"; exit 1 }
    if (-not $ModEngine2Path) {
        $auto = Find-ModEngine2
        if (-not $auto.Count) { Write-Host 'BŁĄD: nie znaleziono Mod Engine 2. Podaj -ModEngine2Path.'; exit 1 }
        $ModEngine2Path = $auto[0]
    }
    $t = Test-ModEngine2 $ModEngine2Path
    Write-Host $t.Message
    if (-not $t.Ok) { exit 1 }
    $lnk = Write-ModFiles $t.Path ([bool]$Shortcut)
    Write-Host "Zapisano: $TomlPath"
    Write-Host "Zapisano: $BatPath"
    if ($lnk) { Write-Host "Skrót: $lnk" }
    Write-Host (Get-GameExeInfo)
    if (-not $t.Dsr) { exit 2 }
    exit 0
}

# --- Window ------------------------------------------------------------------------------------------
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[System.Windows.Forms.Application]::EnableVisualStyles()

function New-Ctl([string]$type, [int]$x, [int]$y, [int]$w, [int]$h, [string]$text = '') {
    $c = New-Object "System.Windows.Forms.$type"
    $c.Location = New-Object System.Drawing.Point($x, $y)
    $c.Size = New-Object System.Drawing.Size($w, $h)
    if ($text) { $c.Text = $text }
    return $c
}

$form = New-Object System.Windows.Forms.Form
$form.Text = "$ModName v$Version - konfiguracja"
$form.ClientSize = New-Object System.Drawing.Size(680, 566)
$form.StartPosition = 'CenterScreen'
$form.FormBorderStyle = 'FixedDialog'
$form.MaximizeBox = $false
$form.Font = New-Object System.Drawing.Font('Segoe UI', 9)

$tabs = New-Ctl TabControl 8 8 664 442
$form.Controls.Add($tabs)
$tabMe2 = New-Object System.Windows.Forms.TabPage; $tabMe2.Text = 'Mod Engine 2'
$tabGame = New-Object System.Windows.Forms.TabPage; $tabGame.Text = 'Rozgrywka'
$tabMods = New-Object System.Windows.Forms.TabPage; $tabMods.Text = 'Inne mody'
$tabs.TabPages.AddRange(@($tabMe2, $tabGame, $tabMods))

# Tab: Mod Engine 2
$intro = New-Ctl Label 12 12 632 68 ("Ten mod wymaga programu Mod Engine 2 w wersji z obsługą Dark Souls Remastered." + [Environment]::NewLine +
    "Wskaż folder, w którym leży $LauncherExe. To narzędzie tylko zapisuje tę ścieżkę i tworzy plik uruchamiający grę z modem." + [Environment]::NewLine +
    "Niczego nie instaluje ani nie kopiuje do gry ani do Mod Engine 2. Graj wyłącznie offline.")
$lblPath = New-Ctl Label 12 88 400 18 'Folder Mod Engine 2:'
$txtPath = New-Ctl TextBox 12 108 420 23
$btnBrowse = New-Ctl Button 440 106 98 27 'Przeglądaj...'
$btnFind = New-Ctl Button 544 106 98 27 'Szukaj'
$status = New-Ctl Label 12 142 632 58
$chkShortcut = New-Ctl CheckBox 12 206 400 22 'Utwórz skrót na pulpicie'
$chkShortcut.Checked = $true
$tabMe2.Controls.AddRange(@($intro, $lblPath, $txtPath, $btnBrowse, $btnFind, $status, $chkShortcut))

# Tab: Rozgrywka (preset, whole features back to the game, other switches)
$tip = New-Object System.Windows.Forms.ToolTip
$tip.AutoPopDelay = 15000
$grp = New-Ctl GroupBox 12 8 632 104 'Wariant moda'
$rbNormal = New-Ctl RadioButton 14 22 600 22 'Normal: ruch z Elden Ringa i przerobieni bossowie'
$lblNormal = New-Ctl Label 32 44 590 18 'Artorias i Gwyn z drugą fazą, Capra Demon z atakami z Elden Ringa, Gaping Dragon z nowym AI.'
$rbEasy = New-Ctl RadioButton 14 62 600 22 'Easy: tylko ruch z Elden Ringa, bossowie jak w oryginalnej grze'
$lblEasy = New-Ctl Label 32 84 590 18 'Bossowie, ich ataki, AI i parametry bez zmian.'
$grp.Controls.AddRange(@($rbNormal, $lblNormal, $rbEasy, $lblEasy))

# Whole features back to the game: [Original] <Key> = 1. Label, tooltip (what the game does instead).
$originals = @(
    @{ K = 'Camera'; L = 'Kamera'; T = 'Kamera namierzania z gry (dystans, FOV, wysokość) i wypychanie kamery przy dużych wrogach jak w grze.' },
    @{ K = 'Estus'; L = 'Picie Estusa'; T = 'Estus, dusze i człowieczeństwo używane w miejscu, całym ciałem, animacje z gry.' },
    @{ K = 'Jump'; L = 'Skok i lądowanie'; T = 'Skok tylko ze sprintu, animacje skoku i lądowania z gry, bez ataków z wyskoku i sterowania w locie.' },
    @{ K = 'AttackSpeed'; L = 'Tempo ataków'; T = 'Animacje ataków w tempie z gry (mod przyspiesza je do czasów z Elden Ringa).' },
    @{ K = 'FallDamage'; L = 'Obrażenia od upadku'; T = 'Mod: 75% obrażeń z gry, upadek zabija od 26 m. Gra: 100%, upadek zabija od 20 m.' },
    @{ K = 'LockOnRoll'; L = 'Przewroty przy namierzeniu'; T = '4 kierunki, przewrót od razu przy wciśnięciu, bez sprintu w każdą stronę i bez obrotu ataku do celu.' },
    @{ K = 'LockOn'; L = 'Namierzanie'; T = 'Gra sama przeskakuje między celami, zasięg 15 m.' },
    @{ K = 'Stamina'; L = 'Stamina przy sprincie'; T = 'Sprint zawsze zużywa staminę (mod: poza walką za darmo).' },
    @{ K = 'Pickup'; L = 'Podnoszenie przedmiotów'; T = 'Postać zatrzymuje się, żeby podnieść przedmiot.' }
)
$grpOrig = New-Ctl GroupBox 12 118 632 176 'Przywróć z oryginalnej gry (najedź na pole, żeby zobaczyć szczegóły)'
for ($i = 0; $i -lt $originals.Count; $i++) {
    $o = $originals[$i]
    $col = [int][Math]::Floor($i / 5)
    $chk = New-Ctl CheckBox (14 + 312 * $col) (24 + 29 * ($i % 5)) 300 22 $o.L
    $tip.SetToolTip($chk, $o.T)
    $o.Ctl = $chk
    $grpOrig.Controls.Add($chk)
}
$chkWallClip = New-Ctl CheckBox 14 302 620 22 'Przenikanie przez ściany na początku skoku (skipy: drzwi, mgła bossa)'
$tip.SetToolTip($chkWallClip, 'Skok zaczęty tuż przy ścianie przechodzi przez nią (także przez zamknięte drzwi i mgłę bossa). Wyłączone: kolizja jak w grze.')
$chkBonfire = New-Ctl CheckBox 14 328 620 22 'Dodatkowe ognisko przed Bed of Chaos (Lost Izalith)'
$tip.SetToolTip($chkBonfire, 'Nowe ognisko w małej wieży, ok. 45 m przed mgłą bossa. Wyłączone: ogniska jak w grze.')
$chkUpdate = New-Ctl CheckBox 14 354 400 22 'Sprawdzaj aktualizacje moda przy uruchomieniu gry'
$btnIni = New-Ctl Button 430 352 214 28 'Otwórz plik ustawień (er_engine.ini)'
$lblGameNote = New-Ctl Label 14 384 630 20 'Zmiany zapisujesz przyciskiem „Zapisz i utwórz launcher”. Działają od następnego uruchomienia gry.'
$tabGame.Controls.AddRange(@($grp, $grpOrig, $chkWallClip, $chkBonfire, $chkUpdate, $btnIni, $lblGameNote))
$jumpCtl = ($originals | Where-Object { $_.K -eq 'Jump' }).Ctl
$jumpCtl.Add_CheckedChanged({ $chkWallClip.Enabled = -not $jumpCtl.Checked })   # the game's jump has no take-off crouch

# Tab: Inne mody
$lblMods = New-Ctl Label 12 10 632 50 ('Mody graficzne i inne mody do Mod Engine 2: folder z plikami gry (np. chr, map, parts, sfx) albo plik DLL.' + [Environment]::NewLine +
    'Ładują się po tym modzie: gdy oba zmieniają ten sam plik, gra bierze plik z tego moda. Gry ani modów nic nie kopiuje.')
$lstMods = New-Ctl ListBox 12 66 480 210
$lstMods.HorizontalScrollbar = $true
$btnAddDir = New-Ctl Button 500 66 144 28 'Dodaj folder moda...'
$btnAddDll = New-Ctl Button 500 98 144 28 'Dodaj DLL...'
$btnDel = New-Ctl Button 500 130 144 28 'Usuń z listy'
$btnUp = New-Ctl Button 500 172 144 28 'W górę'
$btnDown = New-Ctl Button 500 204 144 28 'W dół'
$lblConf = New-Ctl Label 12 284 632 96
$tabMods.Controls.AddRange(@($lblMods, $lstMods, $btnAddDir, $btnAddDll, $btnDel, $btnUp, $btnDown, $lblConf))

# Bottom
$result = New-Ctl Label 16 456 648 52
$btnInstall = New-Ctl Button 16 516 200 34 'Zapisz i utwórz launcher'
$btnInstall.Enabled = $false
$btnPlay = New-Ctl Button 224 516 170 34 'Uruchom grę z modem'
$btnPlay.Enabled = $false
$btnClose = New-Ctl Button 554 516 110 34 'Zamknij'
$form.Controls.AddRange(@($result, $btnInstall, $btnPlay, $btnClose))
$form.AcceptButton = $btnInstall
$form.CancelButton = $btnClose

$green = [System.Drawing.Color]::FromArgb(0, 110, 40)
$red = [System.Drawing.Color]::FromArgb(180, 30, 30)
$amber = [System.Drawing.Color]::FromArgb(150, 95, 0)

# Current choices from the ini into the controls.
$loadChoices = {
    $rbNormal.Checked = (Get-Preset) -eq 'Normal'
    $rbEasy.Checked = -not $rbNormal.Checked
    foreach ($o in $originals) { $o.Ctl.Checked = Get-Original $o.K }
    $chkWallClip.Checked = (Get-IniValue 'Jump' 'WallClip' '0') -eq '1'
    $chkWallClip.Enabled = -not $jumpCtl.Checked
    $chkBonfire.Checked = Get-BocBonfire
    $chkUpdate.Checked = (Get-IniValue 'Update' 'CheckForUpdates' '1') -ne '0'
    $lstMods.Items.Clear()
    foreach ($e in Get-ExtraMods) { [void]$lstMods.Items.Add($e) }
}

$saveChoices = {
    $vals = [ordered]@{}
    $vals['Launcher|Preset'] = if ($rbEasy.Checked) { 'Easy' } else { 'Normal' }
    $vals['Launcher|ExtraMods'] = (@($lstMods.Items) -join '|')
    foreach ($o in $originals) { $vals["Original|$($o.K)"] = if ($o.Ctl.Checked) { '1' } else { '0' } }
    $vals['Jump|WallClip'] = if ($chkWallClip.Checked) { '1' } else { '0' }
    $vals['Launcher|BedOfChaosBonfire'] = if ($chkBonfire.Checked) { '1' } else { '0' }
    $vals['Update|CheckForUpdates'] = if ($chkUpdate.Checked) { '1' } else { '0' }
    Set-IniValues $vals
}

$showConflicts = {
    $lblConf.ForeColor = [System.Drawing.SystemColors]::ControlText
    $sel = [string]$lstMods.SelectedItem
    if (-not $sel) { $lblConf.Text = 'Wybierz mod z listy, żeby sprawdzić, czy zmienia te same pliki co ten mod.'; return }
    if ($sel -like '*.dll') {
        if (-not (Test-Path -LiteralPath $sel -PathType Leaf)) { $lblConf.ForeColor = $red; $lblConf.Text = "Nie ma takiego pliku (pominięty przy uruchomieniu): $sel"; return }
        $lblConf.Text = 'DLL ładowana przez Mod Engine 2 po DLL tego moda.'
        return
    }
    if (-not (Test-Path -LiteralPath $sel -PathType Container)) { $lblConf.ForeColor = $red; $lblConf.Text = "Nie ma takiego folderu (pominięty przy uruchomieniu): $sel"; return }
    $preset = if ($rbEasy.Checked) { 'Easy' } else { 'Normal' }
    $hits = Get-ModConflicts $sel $preset
    if (-not $hits.Count) {
        $lblConf.ForeColor = $green
        $lblConf.Text = 'Brak wspólnych plików z tym modem: oba działają razem.'
    } else {
        $lblConf.ForeColor = $amber
        $list = ($hits | Select-Object -First 5) -join ', '
        if ($hits.Count -gt 5) { $list += " i $($hits.Count - 5) innych" }
        $lblConf.Text = "Wspólne pliki ($($hits.Count)): $list." + [Environment]::NewLine + 'Gra weźmie je z tego moda, więc te zmiany tamtego moda nie zadziałają.'
    }
}

$addExtra = {
    param([string]$path)
    $full = [IO.Path]::GetFullPath($path).TrimEnd('\')
    $pkgFull = [IO.Path]::GetFullPath($PackageDir).TrimEnd('\')
    if ($full.StartsWith($pkgFull, [StringComparison]::OrdinalIgnoreCase)) {
        $lblConf.ForeColor = $red; $lblConf.Text = 'To jest folder tego moda - wskaż inny mod.'; return
    }
    foreach ($i in $lstMods.Items) { if ([string]$i -eq $full) { return } }
    [void]$lstMods.Items.Add($full)
    $lstMods.SelectedIndex = $lstMods.Items.Count - 1
}

$validate = {
    $t = Test-ModEngine2 $txtPath.Text
    $status.Text = $t.Message
    $status.ForeColor = if (-not $t.Ok) { $red } elseif ($t.Dsr) { $green } else { $amber }
    $btnInstall.Enabled = $t.Ok
}

$search = {
    $form.Cursor = [System.Windows.Forms.Cursors]::WaitCursor
    $status.ForeColor = [System.Drawing.SystemColors]::ControlText
    $status.Text = 'Szukam Mod Engine 2 na dyskach...'
    $form.Refresh()
    $found = @(Find-ModEngine2)
    $form.Cursor = [System.Windows.Forms.Cursors]::Default
    if ($found.Count) {
        $txtPath.Text = $found[0]
        & $validate
        if ($found.Count -gt 1) { $status.Text += [Environment]::NewLine + "(znaleziono $($found.Count) kopie; inną wskażesz przyciskiem Przeglądaj)" }
    } else {
        $status.ForeColor = $red
        $status.Text = 'Nie znaleziono Mod Engine 2. Pobierz go (README, sekcja Wymagania), rozpakuj i wskaż folder przyciskiem Przeglądaj.'
        $btnInstall.Enabled = $false
    }
}

$txtPath.Add_TextChanged($validate)
$btnFind.Add_Click($search)
$btnClose.Add_Click({ $form.Close() })
$lstMods.Add_SelectedIndexChanged($showConflicts)
$rbEasy.Add_CheckedChanged($showConflicts)

$btnBrowse.Add_Click({
    $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
    $dlg.Description = "Wskaż folder Mod Engine 2 (ten, w którym leży $LauncherExe)"
    $dlg.ShowNewFolderButton = $false
    $cur = (Test-ModEngine2 $txtPath.Text).Path
    if ($cur) { $dlg.SelectedPath = $cur }
    if ($dlg.ShowDialog($form) -eq [System.Windows.Forms.DialogResult]::OK) {
        $picked = $dlg.SelectedPath
        # Accept the parent of the real folder too (e.g. the unpacked archive with one subfolder inside).
        if (-not (Test-ModEngine2 $picked).Ok) {
            $inner = Get-ChildItem -LiteralPath $picked -Filter $LauncherExe -File -Recurse -Depth 2 -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($inner) { $picked = $inner.DirectoryName }
        }
        $txtPath.Text = $picked
    }
})

$btnAddDir.Add_Click({
    $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
    $dlg.Description = 'Wskaż folder moda (ten, w którym są foldery z plikami gry, np. chr, map, parts)'
    $dlg.ShowNewFolderButton = $false
    if ($dlg.ShowDialog($form) -eq [System.Windows.Forms.DialogResult]::OK) { & $addExtra $dlg.SelectedPath }
})
$btnAddDll.Add_Click({
    $dlg = New-Object System.Windows.Forms.OpenFileDialog
    $dlg.Filter = 'DLL (*.dll)|*.dll'
    $dlg.Title = 'Wskaż DLL innego moda'
    if ($dlg.ShowDialog($form) -eq [System.Windows.Forms.DialogResult]::OK) { & $addExtra $dlg.FileName }
})
$btnDel.Add_Click({
    if ($lstMods.SelectedIndex -ge 0) { $lstMods.Items.RemoveAt($lstMods.SelectedIndex) }
    & $showConflicts
})
$move = {
    param([int]$d)
    $i = $lstMods.SelectedIndex
    $j = $i + $d
    if ($i -lt 0 -or $j -lt 0 -or $j -ge $lstMods.Items.Count) { return }
    $item = $lstMods.Items[$i]
    $lstMods.Items.RemoveAt($i)
    $lstMods.Items.Insert($j, $item)
    $lstMods.SelectedIndex = $j
}
$btnUp.Add_Click({ & $move -1 })
$btnDown.Add_Click({ & $move 1 })
$btnIni.Add_Click({ if (Test-Path -LiteralPath $IniPath) { Start-Process -FilePath 'notepad.exe' -ArgumentList "`"$IniPath`"" } })

$btnInstall.Add_Click({
    $t = Test-ModEngine2 $txtPath.Text
    if (-not $t.Ok) { & $validate; $tabs.SelectedTab = $tabMe2; return }
    if (-not $t.Dsr) {
        $ans = [System.Windows.Forms.MessageBox]::Show($form,
            'Ta wersja Mod Engine 2 wygląda na wydanie bez obsługi Dark Souls Remastered. Mod najpewniej się nie uruchomi.' + [Environment]::NewLine + [Environment]::NewLine + 'Kontynuować mimo to?',
            $ModName, 'YesNo', 'Warning')
        if ($ans -ne [System.Windows.Forms.DialogResult]::Yes) { return }
    }
    try {
        & $saveChoices
        $lnk = Write-ModFiles $t.Path $chkShortcut.Checked
        $result.ForeColor = $green
        $msg = "Zapisano (wariant $(Get-Preset)). Grę z modem uruchamiasz plikiem Launch_$FileBase.bat"
        if ($lnk) { $msg += ' albo skrótem na pulpicie' }
        $result.Text = $msg + '.' + [Environment]::NewLine + (Get-GameExeInfo)
        $btnPlay.Enabled = $true
    } catch {
        $result.ForeColor = $red
        $result.Text = "Nie udało się zapisać plików: $($_.Exception.Message)"
    }
})

$btnPlay.Add_Click({
    if (Test-Path -LiteralPath $BatPath) {
        Start-Process -FilePath $BatPath -WorkingDirectory $PackageDir
        $form.Close()
    }
})

$pkgError = Test-Package
if ($pkgError) {
    $status.ForeColor = $red
    $status.Text = $pkgError
    $txtPath.Enabled = $false; $btnBrowse.Enabled = $false; $btnFind.Enabled = $false
} else {
    & $loadChoices
    & $showConflicts
    if ($ModEngine2Path) {
        $txtPath.Text = $ModEngine2Path
    } elseif (-not $SelfTest) {
        $form.Add_Shown($search)
    }
}

if ($SelfTest) {
    # Build check without showing the window: controls created, handlers attached, validation and choices callable.
    $txtPath.Text = $ModEngine2Path
    & $validate
    Write-Host "SelfTest OK: tabs=$($tabs.TabPages.Count) originals=$($originals.Count) preset=$(if ($rbEasy.Checked) { 'Easy' } else { 'Normal' }) install_enabled=$($btnInstall.Enabled) status=$($status.Text)"
    $form.Dispose()
    exit 0
}
[void]$form.ShowDialog()
$form.Dispose()
