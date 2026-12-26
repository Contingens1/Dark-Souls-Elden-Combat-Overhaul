# Installer tests on fresh copies extracted from the package ZIP into a temporary folder with spaces and Polish letters.
#   -Part window : the window builds and its choices work, silent setup, wrong folders, configs, saving from the window,
#                  shortcut, Seamless Co-op
#   -Part update : the package updated by itself (kept settings, stale files, backup)
#   -Part previous : an update from an older release (-PrevZip) with ITS updater; -Rounds: untouched settings, only Easy, only the
#                  bonfire before Bed of Chaos off (0.6.0 had it as BedOfChaosBonfire), many changed settings
# Run by run_tests.ps1 (all parts side by side). Never touches the desktop, the game or an installed copy of the mod.
param([string]$Zip, [string]$Part, [string]$PrevZip = '', [string]$ModEngine2, [string]$Rounds = 'untouched changed easy no_bonfire')
$ErrorActionPreference = 'Stop'
$fileBase = 'ER-Inspired_DSR_Remake'
$name = [IO.Path]::GetFileNameWithoutExtension($Zip)
# "Proba latki aes" with the Polish letters, written by code points: this file is read as ANSI by Windows PowerShell.
$tmp = Join-Path ([IO.Path]::GetTempPath()) ("er_launcher Pr$([char]0xF3)ba $([char]0x142)atki $([char]0x105)$([char]0x119)$([char]0x15B) " + [Guid]::NewGuid().ToString('N').Substring(0, 8))
function Assert([bool]$ok, [string]$what) { if (-not $ok) { throw "FAILED: $what" } }
function Run([string]$file) {   # exit code in $script:code, output in $script:said
    $script:said = (& powershell -NoProfile -ExecutionPolicy Bypass -File $file @args 2>&1 | Out-String)
    $script:code = $LASTEXITCODE
}
function Expand([string]$archive, [string]$to) {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::ExtractToDirectory($archive, $to)
}
# Folders of bosses and enemies in a config; files\bosses\_* are shared files, also used by an extra bonfire (which Easy keeps).
function Test-Bosses([string]$text) { return $text -match '"files/bosses/(?!bonfire_|izalith_light)[a-z]' }
function Read-Toml([string]$p) { return (Read-Text $p).Replace('"../', '"') }   # configs in custom\ name the folders of the mod as ../...
function Read-Text([string]$path) { return [IO.File]::ReadAllText($path) }
function Set-Key([string]$ini, [string]$key, [string]$value) {
    $t = Read-Text $ini
    Assert ($t -match "(?m)^$key=") "$ini has no $key"
    [IO.File]::WriteAllText($ini, ($t -replace "(?m)^$key=[^\r\n]*", "$key=$value"))
}
# The updater refuses to work while the game runs. On this computer another session may be playing its own copy; the folder
# of the test is not in use, so only there the check is pointed at a process that does not exist.
function Skip-GameCheck([string]$folder) {
    if (-not (Get-Process -Name DarkSoulsRemastered -ErrorAction SilentlyContinue)) { return }
    $u = Join-Path $folder 'setup\Update.ps1'
    $t = [IO.File]::ReadAllText($u, [Text.Encoding]::UTF8)
    Assert ($t.Contains('Get-Process -Name DarkSoulsRemastered ')) 'the updater does not check whether the game runs'
    [IO.File]::WriteAllText($u, $t.Replace('Get-Process -Name DarkSoulsRemastered ', 'Get-Process -Name NoSuchGame '), (New-Object System.Text.UTF8Encoding($true)))
    'note: the game is running, so its check is skipped in the copy of the test'
}
try {
    New-Item -ItemType Directory -Force $tmp | Out-Null
    if ($Part -ne 'previous') { Expand $Zip $tmp }
    $pkg = Join-Path $tmp $name
    $inst = Join-Path $pkg 'setup\Setup.ps1'
    $ini = Join-Path $pkg 'bin\er_engine.ini'
    $toml = Join-Path $pkg "custom\$fileBase.toml"
    $bat = Join-Path $pkg "Launch_$fileBase.bat"

    if ($Part -eq 'window') {
        Run $inst -SelfTest -ModEngine2Path $ModEngine2
        Assert ($code -eq 0 -and $said -match 'SelfTest OK') "-SelfTest: exit $code $said"
        $said.Trim()
        Run $inst -Silent -ModEngine2Path (Join-Path $tmp 'no_such_folder')
        Assert ($code -eq 1) "a folder without Mod Engine 2 was accepted (exit $code)"
        Run $inst -Silent -ModEngine2Path $ModEngine2
        Assert ($code -eq 0) "-Silent: exit $code $said"
        Assert ((Read-Text $bat).Contains("set `"MODENGINE2=$ModEngine2`"") -and (Read-Text $bat).Contains('setup\Update.ps1')) 'the launcher .bat lacks the Mod Engine 2 path or the update check'
        foreach ($p in 'Normal', 'Easy', 'OriginalBosses', 'Movement') {
            Run $inst -Silent -ModEngine2Path $ModEngine2 -Preset $p
            $t = Read-Toml $toml
            Assert ($code -eq 0 -and (Read-Text $ini) -match "(?m)^Preset=$p\r?$") "-Preset $p"
            Assert ($t.Contains('"files/bosses/gwyn"') -eq ($p -eq 'Normal') -and $t.Contains('"files/bosses/kaiden"') -eq ($p -in 'Normal', 'OriginalBosses') -and $t.Contains('"files/movement"')) "-Preset ${p}: wrong folders in the toml"
            Assert (((Read-Text $ini) -match '(?m)^Stamina=1') -eq ($p -eq 'Movement')) "-Preset ${p}: stamina"
        }
        Run $inst -Silent -ModEngine2Path $ModEngine2 -Preset Nonsense
        Assert ($code -eq 1) 'an unknown preset was accepted'
        # by hand in the ini, as README says
        Run $inst -Silent -ModEngine2Path $ModEngine2 -Preset Normal
        Set-Key $ini 'Preset' 'Easy'; Set-Key $ini 'Camera' '1'; Set-Key $ini 'Estus' '1'; Set-Key $ini 'Jump' '1'
        Run $inst -WriteConfigOnly
        $t = Read-Toml $toml
        Assert ($code -eq 0 -and -not (Test-Bosses $t) -and $t.Contains('"files/params/cam_orig"') -and $t.Contains('"files/player/estus_jump"')) 'Easy with the original camera, Estus and jump: wrong toml'
        # the window: choose, save, read back (the shortcut goes to a folder of the test)
        $desk = Join-Path $tmp 'desktop'
        New-Item -ItemType Directory $desk | Out-Null
        $probe = Join-Path $tmp 'probe.ps1'
        [IO.File]::WriteAllText($probe, @'
param($PackageDir, $engine, $desk)   # not $me2: Window.ps1 has a $script:Me2
$ErrorActionPreference = 'Stop'
$SetupDir = Join-Path $PackageDir 'setup'; $Version = 'x'; $ExpectedExeSha = ''; $script:PkgError = ''; $script:LangChoice = 'en'; $script:ShortcutFolder = $desk
. (Join-Path $SetupDir 'lib\Core.ps1'); . (Join-Path $SetupDir 'lib\Window.ps1'); . (Join-Path $SetupDir 'lib\SelfTest.ps1')
Set-Language 'en'
$lnk = Get-ShortcutPath
$null = New-LauncherWindow
$script:W.Me2Path.Text = $engine
Remove-Item -LiteralPath $BatPath   # a first run
Select-Preset 'Normal'
Invoke-Click $script:Switches['gwyn']; Invoke-Click $script:Switches['estus']; Invoke-Click $script:Switches['wallclip']
Assert-Self (Save-Window) "save: $($script:W.LineGame.Text)"
Assert-Self (Test-Path -LiteralPath $lnk) 'first run: no shortcut'
$sc = (New-Object -ComObject Shell.Application).NameSpace($desk).ParseName((Split-Path -Leaf $lnk)).GetLink
Assert-Self ($sc.Path -like '*powershell.exe' -and $sc.Arguments.Contains((Join-Path $SetupDir 'Setup.ps1')) -and $sc.WorkingDirectory -eq $PackageDir) 'the shortcut does not open the window'
Remove-Item -LiteralPath $lnk
Assert-Self ((Save-Window) -and -not (Test-Path -LiteralPath $lnk)) 'a shortcut deleted by the user came back'
$script:W.ChkShortcutWindow.IsChecked = $false
Assert-Self (Save-Window) "save 2: $($script:W.LineGame.Text)"
$sc = (New-Object -ComObject Shell.Application).NameSpace($desk).ParseName((Split-Path -Leaf $lnk)).GetLink
Assert-Self ($sc.Path -eq $BatPath) "the shortcut does not start the game: $($sc.Path)"
$script:W.ChkShortcut.IsChecked = $false
Assert-Self ((Save-Window) -and -not (Test-Path -LiteralPath $lnk)) 'the shortcut stayed after switching it off'
$null = New-LauncherWindow   # a new start of the window shows the saved choice
$d = (@(Get-Differences $script:State $script:Preset) | Sort-Object) -join ','
Assert-Self ($d -eq 'estus,gwyn,wallclip' -and $script:Preset -eq 'Normal') "saved choice read back as $($script:Preset) + $d"
# the folder of Seamless Co-op: a wrong one is refused, the inner one is taken as its parent
$sc = Join-Path $desk 'sc'; New-Item -ItemType Directory -Force "$sc\SeamlessCoop" | Out-Null
Assert-Self (-not (Save-CoopFolder $sc) -and -not (Save-CoopFolder '')) 'a folder without Seamless Co-op was accepted'
Set-Content -LiteralPath "$sc\SeamlessCoop\ds1sc.dll" -Value 'x'
foreach ($d in $sc, "$sc\SeamlessCoop") { Assert-Self ((Save-CoopFolder $d) -and [IO.File]::ReadAllText("$CustomDir\seamless_coop_path.txt") -eq $sc) "the folder of Seamless Co-op was not kept: $d" }
Remove-Item -LiteralPath $sc -Recurse
'window: saved and read back'
'@, (New-Object System.Text.UTF8Encoding($true)))
        [IO.File]::WriteAllText($ini, ([IO.File]::ReadAllText($ini) -replace '(?m)^(Camera|Estus|Jump)=1', '$1=0'))
        Run $probe $pkg $ModEngine2 $desk
        Assert ($code -eq 0 -and $said -match 'saved and read back') "saving from the window: $said"
        $t = Read-Toml $toml
        Assert (-not $t.Contains('"files/bosses/gwyn"') -and $t.Contains('"custom/params"') -and $t.Contains('m18_00_added"') -and $t.Contains('"files/player/estus"') -and (Read-Text $ini) -match '(?m)^WallClip=1' -and (Read-Text $ini) -match '(?m)^gwyn=0') 'the mixed choice of the window is not in the files'
        'Window and silent setup: OK (presets, a mixed choice, shortcut, wrong folder, unknown preset)'

        # Seamless Co-op add-on: config only, against a dummy SC folder (no SC files are needed or shipped).
        $sc = Join-Path $tmp 'fake_sc'
        New-Item -ItemType Directory -Force "$sc\SeamlessCoop" | Out-Null
        foreach ($f in 'ds1sc.dll', 'ds1sc_settings.ini') { Set-Content -LiteralPath "$sc\SeamlessCoop\$f" -Value 'x' }
        foreach ($v in @(@('coop', 'er_engine.dll', @()), @('coop_logs', 'er_engine_diag.dll', @('-WithLogs')))) {
            $more = $v[2]
            Run (Join-Path $pkg 'setup\Setup-SeamlessCoop.ps1') -SeamlessCoopPath $sc -ConfigureOnly @more
            Assert ($code -eq 0) "Setup-SeamlessCoop.ps1 ($($v[0])): exit $code $said"
            $c = Read-Toml (Join-Path $pkg "custom\${fileBase}_$($v[0]).toml")
            $a = $c.IndexOf('/ds1sc.dll'); $b = $c.IndexOf("`"bin/$($v[1])`"")
            Assert ($a -ge 0 -and $b -gt $a -and $c.Contains('"custom/params"')) "$($v[0]).toml: ds1sc.dll must come first and the choice must be the same"
        }
        'Seamless Co-op add-on: OK (both configs, ds1sc.dll first, same choice)'
    }

    if ($Part -eq 'update') {
        Run $inst -Silent -ModEngine2Path $ModEngine2 -Preset Easy
        Set-Key $ini 'OmniRoll' '0'; Set-Key $ini 'gwyn' '1'
        Run $inst -WriteConfigOnly
        Assert ((Read-Toml $toml).Contains('"custom/params"')) 'Easy + Gwyn needs a mixed GameParam'
        Set-Content -LiteralPath (Join-Path $pkg 'files\stale_file.txt') -Value 'x'
        Remove-Item -LiteralPath (Join-Path $pkg 'custom') -Recurse
        $batBefore = Read-Text $bat
        $version = $name -replace '^.*_v'
        Skip-GameCheck $pkg
        Run (Join-Path $pkg 'setup\Update.ps1') -FromZip $Zip -Yes
        Assert ($code -eq 0) "Update.ps1 -FromZip: exit $code $said"
        $i = Read-Text $ini
        Assert ($i -match '(?m)^OmniRoll=0' -and $i -match '(?m)^Preset=Easy' -and $i -match '(?m)^gwyn=1' -and $i -match '(?m)^CheckForUpdates=1') 'the updater did not keep the settings'
        $t = Read-Toml $toml
        Assert ($t.Contains('"files/bosses/gwyn"') -and -not $t.Contains('"files/bosses/artorias"') -and $t.Contains('"custom/params"')) 'the updater did not write the config for the kept choice'
        Assert (Test-Path -LiteralPath (Join-Path $pkg 'custom\params\param\GameParam\GameParam.parambnd.dcx')) 'the mixed GameParam was not made again'
        Assert (-not (Test-Path -LiteralPath (Join-Path $pkg 'files\stale_file.txt'))) 'a file that is not in the new package stayed'
        Assert (Test-Path -LiteralPath (Join-Path $pkg "_backup\v$version\files\stale_file.txt")) 'no backup of the previous files'
        Assert ((Read-Text $bat) -eq $batBefore) 'the updater changed the launcher .bat'
        foreach ($f in 'bin\er_engine.dll', 'bin\er_engine_diag.dll', "custom\${fileBase}_logs.toml", 'setup\Launch_with_logs.bat', 'setup\docs\Manual_PL.html', 'Setup_Linux', 'README.txt', 'setup\Setup.sh', 'setup\lib\Window.xaml', 'files\bosses\artorias\chr\c4100.anibnd.dcx') {
            Assert (Test-Path -LiteralPath (Join-Path $pkg $f)) "$f missing after the update"
        }
        'Update by itself: OK (settings and the mixed choice kept, stale file removed, backup made, launcher untouched)'
    }

    if ($Part -eq 'previous') {
        $old = Join-Path $tmp ([IO.Path]::GetFileNameWithoutExtension($PrevZip))
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        $za = [IO.Compression.ZipFile]::OpenRead($Zip)
        try {
            $e = $za.GetEntry("$name/bin/er_engine.ini")
            $sr = New-Object IO.StreamReader($e.Open()); $fresh = $sr.ReadToEnd() -split "\r?\n"; $sr.Dispose()
        } finally { $za.Dispose() }
        $done = @()
        $hasBonfire = $fresh -contains 'bonfire_izalith=auto'
        foreach ($round in $Rounds.Split(' ')) {
            if (Test-Path -LiteralPath $old) { Remove-Item -LiteralPath $old -Recurse -Force }
            Expand $PrevZip $tmp
            $oi = Join-Path $old 'bin\er_engine.ini'
            Run (Join-Path $old 'setup\Setup.ps1') -Silent -ModEngine2Path $ModEngine2
            Assert ($code -eq 0) "setup of the previous release: $said"
            $hadBonfire = (Read-Text $oi) -match '(?m)^BedOfChaosBonfire='   # 0.6.0 had a key of its own for it
            $hadWindow = (Read-Text $oi) -match '(?m)^Shortcut='   # since 0.7.0 the choice of the preset also writes BossTempo, and the shortcut is a setting
            if ($round -eq 'no_bonfire' -and -not $hadBonfire) { continue }
            if ($round -eq 'easy' -and $hadWindow) { Run (Join-Path $old 'setup\Setup.ps1') -Silent -ModEngine2Path $ModEngine2 -Preset Easy }
            elseif ($round -eq 'easy') { Set-Key $oi 'Preset' 'Easy'; Run (Join-Path $old 'setup\Setup.ps1') -WriteConfigOnly }
            if ($round -eq 'no_bonfire') { Set-Key $oi 'BedOfChaosBonfire' '0'; Run (Join-Path $old 'setup\Setup.ps1') -WriteConfigOnly }
            if ($round -eq 'changed') {
                Set-Key $oi 'Preset' 'Easy'; Set-Key $oi 'WallClip' '1'; Set-Key $oi 'Estus' '1'; Set-Key $oi 'LockOnRoll' '1'; Set-Key $oi 'ExtraMods' $tmp; Set-Key $oi 'AirTurnSpeed' '90'
                if ($hadBonfire) { Set-Key $oi 'BedOfChaosBonfire' '0' }
                Run (Join-Path $old 'setup\Setup.ps1') -WriteConfigOnly
            }
            $shortcut = [IO.File]::ReadAllLines($oi) -match '^Shortcut='
            Skip-GameCheck $old
            Run (Join-Path $old 'setup\Update.ps1') -FromZip $Zip -Yes
            Assert ($code -eq 0) "update from the previous release: exit $code $said"
            $now = [IO.File]::ReadAllLines($oi)
            # The start file of the old version stays after the update: the config it reads must be there, be the same as the new one
            # and name only folders that exist. Nothing else of the old version may be left next to Setup.bat.
            $t = Read-Toml (Join-Path $old "custom\$fileBase.toml")
            $read = [regex]::Match((Read-Text (Join-Path $old "Launch_$fileBase.bat")), '-c "%~dps0([^"]+)"').Groups[1].Value
            Assert ($read -and (Test-Path -LiteralPath (Join-Path $old $read))) "the start file reads a config that is not there: $read"
            $c = Read-Text (Join-Path $old $read)
            Assert ($c -eq $(if ($read -like 'custom*') { Read-Text (Join-Path $old $read) } else { $t })) 'the config read by the old start file is not the current choice'
            $base = Split-Path -Parent (Join-Path $old $read)
            $folders = @([regex]::Matches($c, 'path = "([^"]+)"') + [regex]::Matches($c, '(?m)^    "([^"]+\.dll)",') | ForEach-Object { $_.Groups[1].Value })
            Assert ($folders.Count -ge 4) "the config has only $($folders.Count) entries"   # the smallest choice: DLL, params, movement and one more
            $gone = @($folders | Where-Object { -not (Test-Path -LiteralPath (Join-Path $base $_)) })
            Assert (-not $gone.Count) "the config names folders that do not exist: $($gone -join ', ')"
            $top = @(Get-ChildItem -LiteralPath $old -File | ForEach-Object { $_.Name } | Sort-Object) -join ', '
            Assert ($top -eq "$(if ($read -like 'custom*') { '' } else { "$fileBase.toml, " })Launch_$fileBase.bat, README.txt, Setup.bat, Setup_Linux") "left in the mod folder after the update: $top"
            if ($round -ne 'changed') {   # every value the user did not touch must be as in this package (Shortcut keeps what is on the desktop)
                Assert ($fresh -contains 'BossTempo=2') 'the package does not leave the pace of the bosses to the preset'
                $want = $fresh -replace '^BossTempo=2$', "BossTempo=$([int]($round -ne 'easy'))"   # written out for the preset
                if ($round -eq 'easy') { $want = $want -replace '^Preset=Normal$', 'Preset=Easy' }
                if ($round -eq 'no_bonfire') { $want = $want -replace '^bonfire_izalith=auto$', 'bonfire_izalith=0' }
                $diff = Compare-Object @($want | Where-Object { $_ -and $_ -notlike 'Shortcut=*' }) @($now | Where-Object { $_ -and $_ -notlike 'Shortcut=*' }) | ForEach-Object { "$($_.SideIndicator) $($_.InputObject)" }
                Assert (-not $diff) "the ini differs from this package (changed default? add it to `$ChangedDefaults in Core.ps1):`n$($diff -join "`n")"
                if ($round -eq 'easy') { Assert (-not (Test-Bosses $t) -and $t.Contains('"files/params/cam_er"')) 'the config after the update is not Easy' }
                else { Assert ($t.Contains('"files/bosses/artorias"') -and $t.Contains('"files/params/bosses_cam_er"') -and -not $t.Contains('"files/bosses"')) 'the config after the update is not the whole mod' }
                if ($hasBonfire) { Assert (($t -match 'path = "[^"]*bonfire_izalith') -eq ($round -ne 'no_bonfire')) "$round, the bonfire before Bed of Chaos: wrong config after the update" }
                Assert (-not (Test-Path -LiteralPath (Join-Path $old 'files\bosses\chr'))) 'the old folder of all bosses stayed'
            } else {
                foreach ($l in 'Preset=Easy', 'WallClip=1', 'Estus=1', 'LockOnRoll=1', "ExtraMods=$tmp", 'AirTurnSpeed=90', 'gwyn=auto') { Assert ($now -contains $l) "after the update the ini has no $l" }
                if ($hadBonfire) { Assert ($now -contains 'bonfire_izalith=0' -and $t -notmatch 'path = "[^"]*bonfire_izalith') 'the bonfire switched off in the previous release came back' }
                Assert (-not (Test-Bosses $t) -and $t.Contains('"files/params/cam_er"') -and $t.Contains('"files/player/estus"')) 'the config after the update does not follow the changed settings'
                $m = [regex]::Match($t, "name = `"extra_1`", path = '([\x20-\x7E]+)'").Groups[1].Value   # the short name of `$tmp
                Assert ($m -and "$((Get-ChildItem -LiteralPath $m).Name)" -eq "$((Get-ChildItem -LiteralPath $tmp).Name)") "the other mod is lost after the update: $m"
            }
            if ($hadWindow) { Assert ("$($now -match '^Shortcut=')" -eq "$shortcut" -and $shortcut) 'the update changed the setting of the shortcut' }
            else { Assert (@($now | Where-Object { $_ -match '^Shortcut=(game|none)$' }).Count -eq 1) 'the old shortcut would be replaced without asking' }
            $done += $round
        }
        "Update from $(Split-Path -Leaf $PrevZip): OK ($($done -join ', '))"
    }
} finally {
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force }
}
