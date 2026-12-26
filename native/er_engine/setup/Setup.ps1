# ER-Inspired DSR Remake - launcher and setup (it installs nothing).
#
# The window: presets, every option separately, other mods, Mod Engine 2, start of the game. It writes the files that
# depend on these choices: the Mod Engine 2 configs (custom\*.toml), the start file (.bat), bin\er_engine.ini and, for a
# mixed choice of bosses, one GameParam in custom\. Optionally a desktop shortcut. Nothing else is written outside the mod folder
# and the game files are never touched.
#
# Parts: options.json (options and presets), layers.json (which folders belong to them, made by the build), texts.json
# (Polish / English), lib\Core.ps1 (logic), lib\Window.xaml + lib\Window.ps1 (window). Every boss has a folder of its own in
# files\bosses, so each can be switched off; before that all of them were one folder.
#
# Started by Setup.bat (double-click) or the desktop shortcut. Command line (no window):
#   powershell -ExecutionPolicy Bypass -File setup\Setup.ps1 -Silent -ModEngine2Path "D:\ModEngine2" [-Shortcut] [-Preset Easy]
#   -Silent without -ModEngine2Path uses the first Mod Engine 2 found automatically.
#   -Preset <Normal|Easy|OriginalBosses|Movement> chooses a preset first (with -Silent or -WriteConfigOnly).
#   -WriteConfigOnly writes only the .toml files from the ini (used by Update.ps1 and build_release.ps1).
#   -SelfTest builds the window without showing it and tries the choices (used by build_release.ps1); it changes no file.
param(
    [string]$ModEngine2Path = '',
    [switch]$Silent,
    [switch]$Shortcut,
    [switch]$SelfTest,
    [switch]$WriteConfigOnly,
    [string]$Preset = ''
)
$ErrorActionPreference = 'Stop'

$Version = '{VERSION}'
$ExpectedExeSha = '{EXE_SHA256}'          # DarkSoulsRemastered.exe the DLL hooks were made for
$SetupDir = $PSScriptRoot
$PackageDir = Split-Path -Parent $SetupDir
$script:ShortcutFolder = ''

function Show-Failure([string]$text) {
    if ($Silent -or $WriteConfigOnly -or $SelfTest) { Write-Host $text; return }
    Add-Type -AssemblyName System.Windows.Forms
    [void][System.Windows.Forms.MessageBox]::Show($text, 'ER-Inspired DSR Remake', 'OK', 'Error')
}

try { . (Join-Path $SetupDir 'lib\Core.ps1') }
catch { Show-Failure "Setup files are missing or damaged. Extract the whole archive again.`nBrak plikow moda albo sa uszkodzone. Rozpakuj cale archiwum jeszcze raz.`n`n$($_.Exception.Message)"; exit 1 }
$script:LangChoice = Get-IniValue 'Launcher' 'Language' 'auto'
Set-Language $script:LangChoice
$script:PkgError = Test-Package

if (($Silent -or $WriteConfigOnly) -and $script:PkgError) { Write-Host (T 'silent_error' $script:PkgError); exit 1 }
if ($WriteConfigOnly) { try { Update-OldDefaults } catch { Write-Host "Old defaults stay in the ini: $($_.Exception.Message)" } }
if ($Preset -and ($Silent -or $WriteConfigOnly)) {
    if (@(Get-Presets | ForEach-Object { $_.id }) -notcontains $Preset) { Write-Host (T 'silent_error' "-Preset $Preset"); exit 1 }
    Save-Choices (Get-PresetStates $Preset) $Preset
}

# --- Configs only (updater, build) -------------------------------------------------------------------
if ($WriteConfigOnly) {
    Save-Choices (Get-OptionStates) (Get-PresetId)   # values that follow the preset (boss tempo) get written out
    try { Write-Tomls (Get-OptionStates) }
    catch {   # the game must start after an update: these options on is a set that needs no file made here
        Write-Host (T 'mixed_failed' $_.Exception.Message)
        $all = Get-OptionStates
        foreach ($g in $script:Layers.params.groups) { $all[$g] = $true }
        Write-Tomls $all
    }
    Remove-OldFiles
    Write-Host (T 'silent_written' "$TomlPath, $LogsTomlPath (preset $(Get-PresetId))")
    exit 0
}

# --- Silent mode -------------------------------------------------------------------------------------
if ($Silent) {
    if (-not $ModEngine2Path) {
        $auto = @(Find-ModEngine2)
        if (-not $auto.Count) { Write-Host (T 'silent_none'); exit 1 }
        $ModEngine2Path = $auto[0]
    }
    $t = Test-ModEngine2 $ModEngine2Path
    Write-Host $t.Message
    if (-not $t.Ok) { exit 1 }
    Save-Choices (Get-OptionStates) (Get-PresetId)
    Write-ModFiles $t.Path
    Write-Host (T 'silent_written' $TomlPath)
    Write-Host (T 'silent_written' $BatPath)
    if ($Shortcut) { Write-Host (T 'silent_shortcut' (Write-Shortcut 'game')) }
    Write-Host (Get-GameExeInfo).Message
    if (-not $t.Dsr) { exit 2 }
    exit 0
}

# --- Window ------------------------------------------------------------------------------------------
try {
    . (Join-Path $SetupDir 'lib\Window.ps1')
    if ($SelfTest) { . (Join-Path $SetupDir 'lib\SelfTest.ps1'); Invoke-SelfTest $ModEngine2Path; exit 0 }
    Show-LauncherWindow $ModEngine2Path
} catch {
    Show-Failure (T 'window_failed' "$($_.Exception.Message)`n$($_.ScriptStackTrace)")
    exit 1
}
