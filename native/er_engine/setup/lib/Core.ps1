# Launcher logic without a window: settings in bin\er_engine.ini, options and presets, Mod Engine 2 configs, the search for
# Mod Engine 2 and the game. Dot-sourced by Setup.ps1 and by its background search. Needs $PackageDir, $SetupDir, $Version
# and $ExpectedExeSha. ASCII only: every text for the user is in texts.json / options.json (Windows PowerShell 5.1).

$ModName = 'ER-Inspired DSR Remake'
$FileBase = 'ER-Inspired_DSR_Remake'
$LauncherExe = 'modengine2_launcher.exe'
$CustomDir = Join-Path $PackageDir 'custom'      # files made on this computer; Update.ps1 neither copies nor removes it
$TomlPath = Join-Path $CustomDir "$FileBase.toml"
$LogsTomlPath = Join-Path $CustomDir "${FileBase}_logs.toml"
$OldTomlPath = Join-Path $PackageDir "$FileBase.toml"   # up to 0.7.2: next to Setup.bat
$IniPath = Join-Path $PackageDir 'bin\er_engine.ini'
$BatPath = Join-Path $PackageDir "Launch_$FileBase.bat"
$RememberPath = Join-Path $SetupDir 'modengine2_path.txt'
$GameParamRel = 'param\GameParam\GameParam.parambnd.dcx'
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

function Read-Json([string]$path) { return [IO.File]::ReadAllText($path, [Text.Encoding]::UTF8) | ConvertFrom-Json }

# --- Texts -------------------------------------------------------------------------------------------
$script:Texts = Read-Json (Join-Path $SetupDir 'texts.json')
$script:Lang = 'pl'
function Set-Language([string]$lang) {   # pl, en or auto (the language of Windows)
    if ($lang -ne 'pl' -and $lang -ne 'en') {
        $lang = if ([Globalization.CultureInfo]::CurrentUICulture.TwoLetterISOLanguageName -eq 'pl') { 'pl' } else { 'en' }
    }
    $script:Lang = $lang
}
function T([string]$key) {   # T key [values for {0}, {1}...]
    $e = $script:Texts.$key
    if (-not $e) { throw "texts.json: no text '$key'" }
    $s = [string]$e.($script:Lang)
    if ($args.Count) { return [string]::Format($s, [object[]]$args) }
    return $s
}
function Get-Local($both) { if ($both) { return [string]$both.($script:Lang) } else { return '' } }

# --- Settings in bin\er_engine.ini -------------------------------------------------------------------
function Read-Ini {   # "Section|Key" -> value
    $r = @{}
    if (-not (Test-Path -LiteralPath $IniPath)) { return $r }
    $cur = ''
    foreach ($line in [IO.File]::ReadAllLines($IniPath)) {
        $t = $line.Trim()
        if ($t -match '^\[(.+)\]$') { $cur = $Matches[1]; continue }
        if ($t -match '^([^;=]+?)\s*=\s*(.*)$') { $k = "$cur|$($Matches[1])"; if (-not $r.ContainsKey($k)) { $r[$k] = $Matches[2].Trim() } }
    }
    return $r
}
function Get-IniValue([string]$section, [string]$key, [string]$default) {
    $ini = Read-Ini
    if ($ini.ContainsKey("$section|$key")) { return $ini["$section|$key"] }
    return $default
}

# $values: ordered "Section|Key" -> value. Existing keys are changed in place (comments stay), missing keys are
# added at the end of their section, missing sections at the end of the file.
function Set-IniValues($values) {
    if (-not $values.Count) { return }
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
    [IO.File]::WriteAllText($IniPath, ($lines -join "`r`n") + "`r`n", $Utf8NoBom)
}

# The updater keeps every value of the old ini, also the defaults the user never touched, so a changed default does not
# reach people who update. Update.ps1 of the OLD version does the merge and then runs Setup.ps1 (-WriteConfigOnly);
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
    $ini = Read-Ini
    $vals = [ordered]@{}
    # Versions before the launcher window had only a shortcut straight to the game: keep what is on the desktop.
    $oldIni = Join-Path $PackageDir "_backup\v$from\bin\er_engine.ini"
    if ((Test-Path -LiteralPath $oldIni) -and [IO.File]::ReadAllText($oldIni) -notmatch '(?m)^Shortcut=') {
        $vals['Launcher|Shortcut'] = if (Test-Path -LiteralPath (Get-ShortcutPath)) { 'game' } else { 'none' }
    }
    foreach ($o in Get-Options | Where-Object { $_.formerly }) {
        if ((Test-Path -LiteralPath $oldIni) -and $ini["Content|$($o.id)"] -eq 'auto' -and [IO.File]::ReadAllText($oldIni) -match "(?m)^$($o.formerly)=0\s*$") { $vals["Content|$($o.id)"] = '0' }
    }
    foreach ($c in $ChangedDefaults) { if ($from -lt [version]$c[3] -and $c[1] -contains $ini[$c[0]]) { $vals[$c[0]] = $c[2] } }
    if ($vals.Count) { Set-IniValues $vals; Write-Host "New defaults (from v$from): $($vals.Keys -join ', ')" }
}

# --- Options and presets -----------------------------------------------------------------------------
# options.json says what exists and how it is stored, layers.json which folders belong to it in this package.
$script:Catalog = Read-Json (Join-Path $SetupDir 'options.json')
foreach ($o in $script:Catalog.options) {   # a reward is named only when the package has it
    if ($o.PSObject.Properties['reward'] -and (Test-Path -LiteralPath (Join-Path $PackageDir $o.reward.file))) { foreach ($l in 'pl', 'en') { $o.text.$l += ' ' + $o.reward.$l } }
}
$script:Layers = Read-Json (Join-Path $SetupDir 'layers.json')

# Only the options this package really has: a DLL without a key, or a package without the files, hides the option.
$script:OptionList = $null
function Get-Options {
    if ($script:OptionList) { return $script:OptionList }
    $ini = Read-Ini
    $script:OptionList = @($script:Catalog.options | Where-Object {
        $_.kind -eq 'always' -or ($_.kind -eq 'ini' -and $ini.ContainsKey([string]$_.key)) -or ($_.kind -eq 'content' -and $script:Layers.content -contains $_.id)
    })
    return $script:OptionList
}
function Get-Presets { return @($script:Catalog.presets) }
function Get-PresetById([string]$id) {
    foreach ($p in $script:Catalog.presets) { if ($p.id -eq $id) { return $p } }
    return $script:Catalog.presets[0]
}
function Get-PresetId { return [string](Get-PresetById (Get-IniValue 'Launcher' 'Preset' 'Normal')).id }

# Option id -> on / off as the preset wants it.
function Get-PresetStates([string]$presetId) {
    $off = @((Get-PresetById $presetId).off)
    $r = @{}
    foreach ($o in Get-Options) {
        if ($o.kind -eq 'always') { continue }
        $r[$o.id] = -not ($o.default -eq $false -or $off -contains $o.id -or $off -contains "@$($o.group)")
    }
    return $r
}

# Option id -> on / off as saved. A content option without a saved choice (auto) follows the preset.
function Get-OptionStates {
    $ini = Read-Ini
    $preset = Get-PresetStates (Get-PresetId)
    $r = @{}
    foreach ($o in Get-Options) {
        if ($o.kind -eq 'always') { continue }
        if ($o.kind -eq 'content') {
            $v = $ini["Content|$($o.id)"]
            $r[$o.id] = if ($v -eq '1') { $true } elseif ($v -eq '0') { $false } else { $preset[$o.id] }
            continue
        }
        $v = [string]$ini[[string]$o.key]
        if ($o.master -and $ini[[string]$o.master] -eq '1') { $r[$o.id] = $false }
        elseif ($o.explicit -and $v -ne $o.on -and $v -ne $o.off) { $r[$o.id] = $preset[$o.id] }
        elseif ($o.on -eq '0') { $r[$o.id] = $v -eq '0' }
        else { $r[$o.id] = $v -ne '0' }
    }
    return $r
}

# Options that differ from the preset (a child of an option that is off does not count).
function Get-Differences($states, [string]$presetId) {
    $want = Get-PresetStates $presetId
    return @(Get-Options | Where-Object { $_.kind -ne 'always' -and $states[$_.id] -ne $want[$_.id] -and -not ($_.parent -and -not $states[[string]$_.parent]) } | ForEach-Object { $_.id })
}

# Saves the choices. Keys of options that did not change are not touched, so values set by hand in the ini stay.
function Save-Choices($states, [string]$presetId, $more = $null) {
    $ini = Read-Ini
    $was = Get-OptionStates
    $want = Get-PresetStates $presetId
    $vals = [ordered]@{ 'Launcher|Preset' = $presetId }
    $options = @(Get-Options)
    foreach ($o in $options) {
        if ($o.kind -eq 'content') {
            $vals["Content|$($o.id)"] = if ($states[$o.id] -eq $want[$o.id]) { 'auto' } elseif ($states[$o.id]) { '1' } else { '0' }
        } elseif ($o.kind -eq 'ini') {
            $v = if ($states[$o.id]) { [string]$o.on } else { [string]$o.off }
            $raw = [string]$ini[[string]$o.key]
            $changed = $states[$o.id] -ne $was[$o.id]
            if ($o.master -and $ini[[string]$o.master] -eq '1') {
                # the old switch covers several options: it goes off and each of them gets its own value
                $siblings = @($options | Where-Object { $_.master -eq $o.master })
                $changed = @($siblings | Where-Object { $states[$_.id] -ne $was[$_.id] }).Count -gt 0
                if ($changed) { $vals[[string]$o.master] = '0' }
            }
            if ($changed -or ($o.explicit -and $raw -ne $o.on -and $raw -ne $o.off)) {
                $vals[[string]$o.key] = $v
                foreach ($a in $o.also) { $vals[[string]$a] = $v }
            }
        }
    }
    if ($more) { foreach ($k in $more.Keys) { $vals[$k] = $more[$k] } }
    foreach ($k in @($vals.Keys)) { if ($ini[$k] -ceq $vals[$k]) { $vals.Remove($k) } }
    Set-IniValues $vals
}

function Get-ExtraMods {   # [Launcher] ExtraMods: other mods (folders and DLLs, full paths separated by |)
    return @((Get-IniValue 'Launcher' 'ExtraMods' '').Split('|') | ForEach-Object { $_.Trim() } | Where-Object { $_ })
}

# --- Package check -----------------------------------------------------------------------------------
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
# False only on a drive without 8.3 names (the window then asks to move the folder).
function Test-ReadablePath([string]$path) {
    $p = Get-PlainPath $path
    $e = [Text.Encoding]::Default
    return $e.GetString($e.GetBytes($p)) -ceq $p
}

function Test-Package {
    $need = @('bin\er_engine.dll', 'bin\er_engine.ini', "files\movement\chr\c0000.anibnd.dcx", 'files\movement\chr\c0000.esd.dcx',
              'files\player\estus\chr\c0000.esd.dcx', 'files\player\jump\chr\c0000.esd.dcx', 'files\player\estus_jump\chr\c0000.esd.dcx', $script:Layers.params.switches)
    $need += @($script:Layers.params.ready | ForEach-Object { "$($_.path)\$GameParamRel" })
    $need += @($script:Layers.layers | ForEach-Object { $_.path })
    $missing = @($need | ForEach-Object { ([string]$_).Replace('/', '\') } | Where-Object { -not (Test-Path -LiteralPath (Join-Path $PackageDir $_)) })
    if ($missing.Count) { return T 'pkg_missing' (($missing | Select-Object -First 4) -join ', ') }
    if (Test-Path -LiteralPath (Join-Path $PackageDir 'DarkSoulsRemastered.exe')) { return T 'pkg_in_game' }
    return ''
}

# --- GameParam for a mixed choice --------------------------------------------------------------------
# The full GameParam with the game's own bytes put back for every option in $off. The places come from
# files\params\switches.json (build time); each one is checked before it is written. Returns the Mod Engine 2 folder.
function ConvertFrom-HexString([string]$s) {
    $b = New-Object byte[] ($s.Length / 2)
    for ($i = 0; $i -lt $b.Length; $i++) { $b[$i] = [Convert]::ToByte($s.Substring(2 * $i, 2), 16) }
    return , $b
}
function Read-BigEndian([byte[]]$d, [int]$at) { return ([long]$d[$at] -shl 24) -bor ([long]$d[$at + 1] -shl 16) -bor ([long]$d[$at + 2] -shl 8) -bor [long]$d[$at + 3] }
function Write-BigEndian([byte[]]$d, [int]$at, [long]$v) { for ($i = 0; $i -lt 4; $i++) { $d[$at + $i] = [byte](($v -shr (24 - 8 * $i)) -band 255) } }
function Expand-Dcx([byte[]]$dcx) {   # DCX DFLT: 0x4C bytes of header, then a zlib stream
    $size = Read-BigEndian $dcx 0x1C
    $ms = New-Object IO.MemoryStream(, $dcx)
    $ms.Position = 0x4C + 2
    $ds = New-Object IO.Compression.DeflateStream($ms, [IO.Compression.CompressionMode]::Decompress)
    $out = New-Object IO.MemoryStream([int]$size)
    try { $ds.CopyTo($out) } finally { $ds.Dispose() }
    if ($out.Length -ne $size) { throw "GameParam: $($out.Length) bytes after unpacking, $size expected." }
    return , $out.ToArray()
}
function New-MixedGameParam([string[]]$off) {
    $sw = Read-Json (Join-Path $PackageDir ([string]$script:Layers.params.switches))
    $dcx = [IO.File]::ReadAllBytes((Join-Path (Join-Path $PackageDir ([string]$sw.base)) $GameParamRel))
    $raw = Expand-Dcx $dcx
    $sha = [Security.Cryptography.SHA256]::Create()
    if ([BitConverter]::ToString($sha.ComputeHash($raw)).Replace('-', '') -ne $sw.sha256) { throw 'GameParam: the package file is not the one the switches were made for.' }
    # The zlib checksum (Adler-32) is updated byte by byte instead of being computed again over the whole file.
    $n = [long]$raw.Length
    $adler = Read-BigEndian $dcx (0x4C + (Read-BigEndian $dcx 0x20) - 4)
    $a = $adler -band 0xFFFF; $b = $adler -shr 16
    foreach ($g in $off) {
        foreach ($p in $sw.off.$g) {
            $at = [int]$p[0]; $on = ConvertFrom-HexString $p[1]; $game = ConvertFrom-HexString $p[2]
            for ($i = 0; $i -lt $on.Length; $i++) {
                if ($raw[$at + $i] -ne $on[$i]) { throw "GameParam: unexpected byte at $($at + $i) ($g)." }
                $d = [long]$game[$i] - [long]$on[$i]
                $raw[$at + $i] = $game[$i]
                $a = ($a + $d) % 65521; if ($a -lt 0) { $a += 65521 }
                $b = ($b + $d * (($n - $at - $i) % 65521)) % 65521; if ($b -lt 0) { $b += 65521 }
            }
        }
    }
    $ms = New-Object IO.MemoryStream
    $ds = New-Object IO.Compression.DeflateStream($ms, [IO.Compression.CompressionLevel]::Optimal, $true)
    $ds.Write($raw, 0, $raw.Length); $ds.Dispose()
    $body = $ms.ToArray()
    $new = New-Object byte[] (0x4C + 2 + $body.Length + 4)
    [Array]::Copy($dcx, 0, $new, 0, 0x4E)   # the header and the two zlib bytes
    [Array]::Copy($body, 0, $new, 0x4E, $body.Length)
    Write-BigEndian $new 0x20 (2 + $body.Length + 4)
    Write-BigEndian $new (0x4E + $body.Length) (($b -shl 16) -bor $a)
    $back = Expand-Dcx $new
    if ([BitConverter]::ToString($sha.ComputeHash($back)) -ne [BitConverter]::ToString($sha.ComputeHash($raw))) { throw 'GameParam: the written file does not read back.' }
    $dir = Join-Path $CustomDir 'params'
    $file = Join-Path $dir $GameParamRel
    New-Item -ItemType Directory -Force (Split-Path -Parent $file) | Out-Null
    [IO.File]::WriteAllBytes("$file.new", $new)
    Move-Item -LiteralPath "$file.new" $file -Force
    [IO.File]::WriteAllText((Join-Path $dir 'made_for.txt'), "GameParam of $ModName v$Version with the game's own rows for: $($off -join ', ')`r`n", $Utf8NoBom)
    return 'custom/params'
}

# --- Mod Engine 2 configs ----------------------------------------------------------------------------
function ConvertTo-TomlString([string]$s) {
    if (-not $s.Contains("'")) { return "'$s'" }   # literal string: backslashes stay as they are
    return '"' + $s.Replace('\', '\\').Replace('"', '\"') + '"'
}

function Test-Condition($c, $states) {
    foreach ($i in $c.all) { if (-not $states[$i]) { return $false } }
    foreach ($i in $c.none) { if ($states[$i]) { return $false } }
    if ($c.any) { return @($c.any | Where-Object { $states[$_] }).Count -gt 0 }
    return $true
}

# Folders of this package for the choices, in the order Mod Engine 2 looks through them (it takes a file from the first
# folder that has it): player files with the game's Estus / jump, the GameParam, the folders of the bosses and enemies,
# the movement. Folders with "last" in layers.json (light of a map) come at the end, even after the player's other mods: a
# graphics mod with the same file wins there. Returns objects Name, Path, Note, Off (GameParam options that need the mixed file, else $null).
function Get-ActiveFolders($states) {
    $r = New-Object System.Collections.Generic.List[object]
    $add = { param($name, $path, $note, $mix, $last) $r.Add([pscustomobject]@{ Name = $name; Path = $path; Note = $note; Mix = $mix; Last = [bool]$last }) }
    $player = if (-not $states.estus -and -not $states.jump) { 'estus_jump' } elseif (-not $states.estus) { 'estus' } elseif (-not $states.jump) { 'jump' } else { '' }
    if ($player) { & $add 'player' "files/player/$player" '' $null }
    $off = @($script:Layers.params.groups | Where-Object { -not $states[$_] })
    $ready = ''
    foreach ($v in $script:Layers.params.ready) {
        if ((@($v.off) -join '|') -eq ($off -join '|') -and (Test-Condition $v $states)) { $ready = [string]$v.path; break }
    }
    if ($ready) { & $add 'params' $ready '' $null } else { & $add 'params' 'custom/params' '' $off }
    foreach ($l in $script:Layers.layers) {
        if (Test-Condition $l $states) { & $add (([string]$l.path) -replace '^files/bosses/_?' -replace '/', '_') ([string]$l.path) ([string]$l.note) $null $l.last }
    }
    & $add 'movement' 'files/movement' '' $null
    return @($r | Where-Object { -not $_.Last }) + @($r | Where-Object { $_.Last })
}

# Main config (bin/er_engine.dll) and the tester one (bin/er_engine_diag.dll, setup\Launch_with_logs.bat). Other mods come last:
# this mod wins where both change the same file (except in the folders marked Last).
# The comment behind the Artorias and Gwyn folders is read by the DLL: [Bosses] ArtoriasPhase2 / GwynPhase2 = 2 (automatic)
# turns the second phase on when the config loads a folder with that name.
# The configs are in custom\, so the mod's own folders are written as "../files/...". The start file of 0.7.2 and older reads the
# config next to Setup.bat: as long as that start file is there (it stays after an update), its config is written too.
function Test-OldStartFile { return (Test-Path -LiteralPath $BatPath) -and [IO.File]::ReadAllText($BatPath).Contains("%~dps0$FileBase.toml") }
function Write-Tomls($states) {
    $mods = New-Object System.Collections.Generic.List[string]
    $line = { param($f) $mods.Add("    { enabled = true, name = `"er_inspired_$($f.Name)`", path = `"../$($f.Path)`" }," + $(if ($f.Note) { "  # $($f.Note)" })) }
    $folders = @(Get-ActiveFolders $states)
    foreach ($f in $folders | Where-Object { -not $_.Last }) {
        if ($f.Mix) { [void](New-MixedGameParam $f.Mix) }
        & $line $f
    }
    $dlls = New-Object System.Collections.Generic.List[string]
    $n = 0
    foreach ($e in Get-ExtraMods) {
        if ($e -like '*.dll') {
            if (Test-Path -LiteralPath $e -PathType Leaf) { $dlls.Add("    $(ConvertTo-TomlString (Get-PlainPath $e)),") }
        } elseif (Test-Path -LiteralPath $e -PathType Container) {
            $n++
            $mods.Add("    { enabled = true, name = `"extra_$n`", path = $(ConvertTo-TomlString (Get-PlainPath $e)) },")
        }
    }
    foreach ($f in $folders | Where-Object { $_.Last }) { & $line $f }
    $preset = Get-PresetId
    $diff = @(Get-Differences $states $preset)
    $what = "preset $preset" + $(if ($diff.Count) { ", changed: $($diff -join ', ')" })
    New-Item -ItemType Directory -Force $CustomDir | Out-Null
    $files = @(, @($TomlPath, '../bin/er_engine.dll', '')) + @(, @($LogsTomlPath, '../bin/er_engine_diag.dll', ' with the bug-report log (F8)'))
    if (Test-OldStartFile) { $files += , @($OldTomlPath, '../bin/er_engine.dll', '') }
    foreach ($v in $files) {
        $text = @(
            "# $ModName v$Version - Mod Engine 2 configuration$($v[2]) (Dark Souls Remastered).",
            "# Generated by Setup.bat from bin\er_engine.ini ($what). Paths are relative to this file.",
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
        $text = $text -join "`r`n"
        if ($v[0] -eq $OldTomlPath) { $text = $text.Replace('"../', '"') }
        [IO.File]::WriteAllText($v[0], $text, $Utf8NoBom)
    }
}

# Files that 0.7.2 and older kept next to Setup.bat and that are now in setup\ or custom\. An update copies the new files over the
# old folder and leaves these behind. Only files of this mod go (checked by their text), nothing else in the folder is touched.
function Remove-OldFiles {
    $names = 'README.md', 'README_en.md', 'Dla_testerow.md', 'For_testers.md', 'Seamless_Coop.md', 'Seamless_Coop_en.md', 'Launch_with_logs.bat', 'Launch_SeamlessCoop.bat',
        'Launch_SeamlessCoop_with_logs.bat', 'Setup-SeamlessCoop.ps1', "${FileBase}_logs.toml", "${FileBase}_coop.toml", "${FileBase}_coop_logs.toml"
    if (-not (Test-OldStartFile)) { $names += "$FileBase.toml" }
    foreach ($n in $names) {
        $p = Join-Path $PackageDir $n
        try { if ((Test-Path -LiteralPath $p -PathType Leaf) -and [IO.File]::ReadAllText($p) -match 'ER-Inspired|er_engine|SeamlessCoop') { Remove-Item -LiteralPath $p -Force } } catch {}
    }
    try {
        $old = Join-Path $PackageDir 'LICENSE.txt'; $new = Join-Path $SetupDir 'docs\LICENSE.txt'
        if ((Test-Path -LiteralPath $old) -and (Test-Path -LiteralPath $new) -and ([IO.File]::ReadAllText($old) -replace '\s') -eq ([IO.File]::ReadAllText($new) -replace '\s')) { Remove-Item -LiteralPath $old -Force }
        $old = Join-Path $PackageDir 'seamless_coop_path.txt'; $new = Join-Path $CustomDir 'seamless_coop_path.txt'
        if (Test-Path -LiteralPath $old) { New-Item -ItemType Directory -Force $CustomDir | Out-Null; Move-Item -LiteralPath $old $new -Force }
    } catch {}
}

# Game files of another mod that this mod (with the given choices) also replaces; Mod Engine 2 then takes ours.
function Get-ModConflicts([string]$dir, $states) {
    $ours = @{}
    foreach ($f in Get-ActiveFolders $states | Where-Object { -not $_.Last }) {
        if ($f.Mix) { $ours[$GameParamRel.ToLower()] = $true; continue }
        $base = Join-Path $PackageDir $f.Path.Replace('/', '\')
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

# --- Mod Engine 2 ------------------------------------------------------------------------------------
# Returns Ok (launcher present), Dsr (this build knows Dark Souls Remastered) and a message for the user.
function Test-ModEngine2([string]$dir) {
    $r = [pscustomobject]@{ Ok = $false; Dsr = $false; Path = ''; Message = '' }
    if ([string]::IsNullOrWhiteSpace($dir)) { $r.Message = T 'me2_choose'; return $r }
    $dir = $dir.Trim().Trim('"')
    if ($dir -like "*$LauncherExe") { $dir = Split-Path -Parent $dir }   # the user pasted the path of the exe
    if (-not (Test-Path -LiteralPath $dir -PathType Container)) { $r.Message = T 'me2_no_folder' $dir; return $r }
    $dir = (Resolve-Path -LiteralPath $dir).ProviderPath.TrimEnd('\')
    $exe = Join-Path $dir $LauncherExe
    if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { $r.Message = T 'me2_no_exe' $LauncherExe; return $r }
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
    $r.Message = if ($dsr) { T 'me2_ok' $dir } else { T 'me2_not_dsr' }
    return $r
}

function Get-RememberedModEngine2 {
    if (Test-Path -LiteralPath $RememberPath) { try { return [string](Get-Content -LiteralPath $RememberPath -Encoding UTF8 -TotalCount 1) } catch {} }
    return ''
}

function Find-ModEngine2 {
    $found = New-Object System.Collections.Generic.List[string]
    $add = {
        param($dir)
        $t = Test-ModEngine2 $dir
        if ($t.Ok -and -not $found.Contains($t.Path)) { $found.Add($t.Path) }
    }
    # 1. Remembered from the previous run.
    & $add (Get-RememberedModEngine2)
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
# State: ok, other (a different exe), none (not found or not checked).
function Get-GameExeInfo {
    $r = [pscustomobject]@{ State = 'none'; Path = ''; Message = '' }
    try {
        $steam = (Get-ItemProperty -Path 'HKCU:\Software\Valve\Steam' -ErrorAction Stop).SteamPath
        if (-not $steam) { $r.Message = T 'game_no_steam'; return $r }
        $libs = @($steam)
        $vdf = Join-Path $steam 'steamapps\libraryfolders.vdf'
        if (Test-Path -LiteralPath $vdf) {
            Get-Content -LiteralPath $vdf | ForEach-Object { if ($_ -match '"path"\s+"(.+)"') { $libs += $Matches[1].Replace('\\', '\') } }
        }
        foreach ($lib in $libs) {
            $exe = Join-Path $lib 'steamapps\common\DARK SOULS REMASTERED\DarkSoulsRemastered.exe'
            if (Test-Path -LiteralPath $exe) {
                $r.Path = $exe
                if ((Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash -eq $ExpectedExeSha) { $r.State = 'ok'; $r.Message = T 'game_ok' }
                else { $r.State = 'other'; $r.Message = T 'game_other' }
                return $r
            }
        }
        $r.Message = T 'game_not_found'
    } catch { $r.Message = T 'game_unknown' }
    return $r
}

# --- Writing the mod files ---------------------------------------------------------------------------
# Configs and the launcher .bat. Paths inside the configs are relative to the config file, so the mod folder can be moved
# freely; only the .bat depends on where Mod Engine 2 is.
function Write-ModFiles([string]$me2Dir) {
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
    echo Mod Engine 2 not found. Run Setup.bat again and choose its folder.
    pause
    exit /b 1
)
rem Update check (GitHub). Switch off: bin\er_engine.ini, [Update] CheckForUpdates=0.
if exist "%~dp0setup\Update.ps1" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup\Update.ps1"
rem Short (8.3) names: Mod Engine 2 cannot read a path with letters from outside the Windows code page.
for %%I in ("%MODENGINE2%\$LauncherExe") do "%%~dpsI$LauncherExe" -t dsr -c "%~dps0custom\$FileBase.toml"
"@
    [IO.File]::WriteAllText($BatPath, $bat.Replace("`r`n", "`n").Replace("`n", "`r`n"), $Utf8NoBom)
    Write-Tomls (Get-OptionStates)   # after the start file: it decides whether the old config is still needed
    Remove-OldFiles
    [IO.File]::WriteAllText($RememberPath, $me2Dir, $Utf8NoBom)
}

# Desktop shortcut: to this window ('window') or straight to the game ('game'). $ShortcutFolder: another folder (tests).
function Get-ShortcutPath {
    $folder = if ($script:ShortcutFolder) { $script:ShortcutFolder } else { [Environment]::GetFolderPath('Desktop') }
    return Join-Path $folder "$ModName.lnk"
}
# After a save in the window: write it when the choice changed, refresh it when it is there (the folder may have moved),
# leave it alone when the user deleted it, remove it when the user switched it off.
function Update-Shortcut([string]$kind, [string]$was, [bool]$firstRun) {
    $lnk = Get-ShortcutPath
    $there = Test-Path -LiteralPath $lnk
    if ($kind -eq 'none') { if ($there -and $was -ne 'none') { Remove-Item -LiteralPath $lnk -Force } }
    elseif ($there -or $firstRun -or $kind -ne $was) { [void](Write-Shortcut $kind) }
}
# Through Shell.Application on an empty .lnk: WScript.Shell fails when the path has letters outside the code page of Windows
# (a folder with Polish letters on an English system).
function Write-Shortcut([string]$kind) {
    $lnk = Get-ShortcutPath
    $empty = New-Object byte[] 76   # header of a shell link: its size and its class id, nothing else
    $empty[0] = 0x4C
    [Array]::Copy(([Guid]'00021401-0000-0000-C000-000000000046').ToByteArray(), 0, $empty, 4, 16)
    [IO.File]::WriteAllBytes($lnk, $empty)
    $sc = (New-Object -ComObject Shell.Application).NameSpace((Split-Path -Parent $lnk)).ParseName((Split-Path -Leaf $lnk)).GetLink
    if ($kind -eq 'window') {
        $sc.Path = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
        $sc.Arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$(Join-Path $SetupDir 'Setup.ps1')`""
        $sc.ShowCommand = 7
    } else {
        $sc.Path = $BatPath
        $sc.Arguments = ''
        $sc.ShowCommand = 1
    }
    $sc.WorkingDirectory = $PackageDir
    $sc.Description = "$ModName v$Version (offline)"
    $ico = Join-Path $SetupDir 'launcher.ico'
    if (Test-Path -LiteralPath $ico) { $sc.SetIconLocation($ico, 0) }
    $sc.Save()
    return $lnk
}
