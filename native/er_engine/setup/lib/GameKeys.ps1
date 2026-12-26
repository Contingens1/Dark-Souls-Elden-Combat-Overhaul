# Keys of the jump and the roll on the page "Play". The mod jumps with the key "Jump" of the game's own control settings; while the
# game has the roll on the same key (its default: both Space) the jump is on J (GameJumpKey in er_engine.cpp). The game keeps
# its keys in DarkSoulsKeys.ini: DirectInput key codes, 256 + n = mouse button n, 300 = no key. Every action has a second key in
# the section _ALT, which works in the same way. Checked in the game 2026-12-26.
$script:KeyRows = @{ roll = 'ACTION_Action_BackStep'; jump = 'ACTION_Action_Jump' }
$script:KeyNone = 300
$script:KeyWait = ''        # roll / jump while the window waits for a key
$script:KeyNote = $null     # @(brush, text): the result of the last step

# --- The game's file ---------------------------------------------------------------------------------
function Get-GameKeysPath { return Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'FromSoftware\NBGI\DarkSouls\DarkSoulsKeys.ini' }
function Test-GameRunning { return [bool](Get-Process -Name 'DarkSoulsRemastered' -ErrorAction SilentlyContinue) }

function Read-GameKeys {   # row -> code, second keys as ALT|row; $null when the game has not written the file yet
    $path = Get-GameKeysPath
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { return $null }
    $keys = @{}; $sec = ''
    try { $lines = [IO.File]::ReadAllLines($path) } catch { return $null }
    foreach ($l in $lines) {
        if ($l -match '^\s*\[(.+)\]') { $sec = $Matches[1] }
        elseif ($sec -match '^KEYBOARD_AND_MOUSE(_ALT)?$' -and $l -match '^\s*(ACTION_\w+)\s*=\s*(\d+)') { $keys[$(if ($sec -like '*_ALT') { 'ALT|' }) + $Matches[1]] = [int]$Matches[2] }
    }
    foreach ($r in $script:KeyRows.Values) { if (-not $keys.ContainsKey($r)) { return $null } }
    return $keys
}

function Get-ActionKeys($keys, [string]$what) {   # "code+modifier" of the first and the second key
    foreach ($p in '', 'ALT|') { $r = $p + $script:KeyRows[$what]; if ($keys.ContainsKey($r) -and $keys[$r] -ne $script:KeyNone) { "$($keys[$r])+$($keys["${r}_mod"])" } }
}

function Write-GameKey([string]$what, [int]$code) {   # what = roll / jump: its only key from now on; the rest of the file stays byte for byte
    $path = Get-GameKeysPath
    $latin = [Text.Encoding]::GetEncoding(28591)
    $text = $latin.GetString([IO.File]::ReadAllBytes($path))
    $row = $script:KeyRows[$what]
    foreach ($s in @('KEYBOARD_AND_MOUSE', $code), @('KEYBOARD_AND_MOUSE_ALT', $script:KeyNone)) {
        $m = [regex]::Match($text, "(?s)\[$($s[0])\].*?(?=\n\s*\[|`$)")
        if (-not $m.Success -and $s[0] -like '*_ALT') { continue }
        $part = $m.Value
        foreach ($x in @($row, $s[1]), @("${row}_mod", $script:KeyNone)) {
            $re = New-Object regex "(?m)^(\s*$($x[0])\s*=\s*)\d+"
            if ($re.Matches($part).Count -ne 1) { throw "DarkSoulsKeys.ini: $($x[0])" }
            $part = $re.Replace($part, "`${1}$($x[1])")
        }
        $text = $text.Substring(0, $m.Index) + $part + $text.Substring($m.Index + $m.Length)
    }
    $keep = Join-Path (Split-Path -Parent $path) 'DarkSoulsKeys_before_launcher.ini'   # the player's own keys before the first change
    if (-not (Test-Path -LiteralPath $keep)) { Copy-Item -LiteralPath $path -Destination $keep }
    [IO.File]::WriteAllBytes($path, $latin.GetBytes($text))
}

function Get-KeyUses([int]$code) {   # what else the game does with this key (its menus do not count)
    $keys = Read-GameKeys
    $names = New-Object System.Collections.Generic.List[string]
    foreach ($r in $keys.Keys | Sort-Object) {
        if ($r -match '_mod$|_MenuCtrl_|_Move_Walk' -or $script:KeyRows.Values -contains ($r -replace '^ALT\|')) { continue }
        $t = $script:Texts."key_$($r -replace '^(ALT\|)?ACTION_[A-Za-z]+_')"
        if ($t -and (($keys[$r] -eq $code -and $keys["${r}_mod"] -eq $script:KeyNone) -or $keys["${r}_mod"] -eq $code)) { $name = Get-Local $t; if (-not $names.Contains($name)) { $names.Add($name) } }
    }
    return @($names)
}

# --- Key codes ---------------------------------------------------------------------------------------
# Codes with a name in texts.json (keyname_<code>); the others are characters and take the letter of the keyboard's layout.
$script:KeyChars = @(2..13) + @(16..27) + @(30..41) + @(43..53)
$script:KeyExtended = @(0x21..0x28) + @(0x2D, 0x2E, 0x6F, 0xA3, 0xA5)   # virtual keys that share a scan code with the numeric pad or the left side
function Get-KeyMap([int]$code, [int]$type) {
    if (-not ('ErKeys.User32' -as [type])) { Add-Type -Namespace ErKeys -Name User32 -MemberDefinition '[DllImport("user32.dll")] public static extern uint MapVirtualKey(uint code, uint type);' }
    return [int][ErKeys.User32]::MapVirtualKey($code, $type)
}
function Get-KeyName([int]$code) {
    $t = $script:Texts."keyname_$code"
    if ($t) { return Get-Local $t }
    if ($script:KeyChars -contains $code) { $c = (Get-KeyMap (Get-KeyMap $code 1) 2) -band 0xFFFF; if ($c -gt 32) { return [string][char]$c } }
    return T 'key_unknown' $code
}
function Get-KeyCode([int]$vk) {   # virtual key -> the game's code; 0 = not a key for the jump or the roll
    $code = (Get-KeyMap $vk 0) -band 0xFF
    if (((Get-KeyMap $vk 4) -band 0xFF00) -and $script:KeyExtended -notcontains $vk) { return 0 }   # multimedia keys share scan codes with letters
    if ($script:KeyExtended -contains $vk) { $code = $code -bor 0x80 }
    if ($script:KeyChars -contains $code -or $script:Texts."keyname_$code") { return $code }
    return 0
}

# --- The bar in the window ---------------------------------------------------------------------------
function Add-KeysBar {
    $w = $script:W
    foreach ($k in 'roll', 'jump') { $b = $w["BtnKey_$k"]; $b.Tag = $k; $b.Add_Click({ Start-KeyWait ([string]$this.Tag) }) }
    foreach ($q in @('BtnQuickMouse', 260), @('BtnQuickCtrl', 29)) { $w[$q[0]].Tag = $q[1]; $w[$q[0]].Add_Click({ Set-GameKey 'roll' ([int]$this.Tag) }) }
    $w.Window.Add_PreviewKeyDown({
        if (-not $script:KeyWait) { return }
        $_.Handled = $true
        $key = if ($_.Key -eq 'System') { $_.SystemKey } else { $_.Key }
        if ($key -eq 'Escape') { Stop-KeyWait; return }
        Set-GameKey $script:KeyWait (Get-KeyCode ([Windows.Input.KeyInterop]::VirtualKeyFromKey($key)))
    })
    $w.Window.Add_PreviewMouseDown({
        if (-not $script:KeyWait) { return }
        $code = @{ Middle = 258; XButton1 = 259; XButton2 = 260 }[[string]$_.ChangedButton]
        if ($code) { $_.Handled = $true; Set-GameKey $script:KeyWait $code } else { Stop-KeyWait }   # left and right attack and block in the game
    })
    $w.Window.Add_Activated({ Update-KeysBar })     # the keys may have changed in the game meanwhile
    $w.Window.Add_Deactivated({ if ($script:KeyWait) { Stop-KeyWait } })
}

function Start-KeyWait([string]$what) {
    if (Test-GameRunning) { $script:KeyNote = @('Warn', (T 'keys_running')) } else { $script:KeyNote = $null; $script:KeyWait = $what }
    Update-KeysBar
}
function Stop-KeyWait { $script:KeyWait = ''; Update-KeysBar }

function Set-GameKey([string]$what, [int]$code) {
    $script:KeyWait = ''
    if (Test-GameRunning) { $script:KeyNote = @('Warn', (T 'keys_running')) }
    elseif (-not $code) { $script:KeyNote = @('Bad', (T 'keys_refused')) }
    else {
        try {
            Write-GameKey $what $code
            $uses = @(Get-KeyUses $code)
            $script:KeyNote = if ($uses.Count) { @('Warn', (T 'keys_also' (Get-KeyName $code) ($uses -join ', '))) } else { @('Good', (T 'keys_saved')) }
        } catch { $script:KeyNote = @('Bad', (T 'keys_failed' $_.Exception.Message)) }
    }
    Update-KeysBar
}

function Update-KeysBar {
    $w = $script:W
    $w.KeysBar.Visibility = if ($script:State['jump']) { 'Visible' } else { 'Collapsed' }   # without the option the game jumps in its own way
    if (-not $script:State['jump']) { return }
    $keys = Read-GameKeys
    $of = @{}; $name = @{}
    foreach ($k in 'roll', 'jump') {
        $of[$k] = @(if ($keys) { Get-ActionKeys $keys $k } else { "57+$($script:KeyNone)" })
        $name[$k] = @($of[$k] | ForEach-Object { $c, $m = $_.Split('+'); $(if ([int]$m -ne $script:KeyNone) { "$(Get-KeyName $m) + " }) + (Get-KeyName $c) }) -join ' / '
        if (-not $name[$k]) { $name[$k] = T 'keys_none' }
    }
    $both = @($of.jump | Where-Object { $of.roll -contains $_ })
    $shared = [bool]$both.Count -or -not $of.jump.Count      # the same question as in GameJumpKey: then the jump is on J
    $w.KeysTitle.Text = if ($shared) { T 'keys_shared_title' } else { T 'keys_ok_title' $name.jump }
    $w.KeysText.Text = if (-not $keys) { T 'keys_no_file' } elseif ($both.Count) { T 'keys_shared' (Get-KeyName $both[0].Split('+')[0]) } elseif ($shared) { T 'keys_no_jump' } else { T 'keys_ok' }
    if ($script:KeyWait) { $w.KeysText.Text = T 'keys_press' }
    $w.BtnKey_roll.Content = if ($script:KeyWait -eq 'roll') { T 'keys_wait' } else { T 'keys_roll' $name.roll }
    $w.BtnKey_jump.Content = if ($script:KeyWait -eq 'jump') { T 'keys_wait' } else { T 'keys_jump' $name.jump }
    foreach ($k in 'roll', 'jump') { $w["BtnKey_$k"].IsEnabled = [bool]$keys }
    $w.KeysQuick.Visibility = if ($both.Count -and $keys -and -not $script:KeyWait) { 'Visible' } else { 'Collapsed' }
    $w.KeysQuickText.Text = T 'keys_quick'
    $w.BtnQuickMouse.Content = Get-KeyName 260; $w.BtnQuickCtrl.Content = Get-KeyName 29
    $w.KeysNote.Visibility = if ($script:KeyNote -and -not $script:KeyWait) { 'Visible' } else { 'Collapsed' }
    if ($script:KeyNote) { $w.KeysNote.Text = $script:KeyNote[1]; $w.KeysNote.Foreground = Get-Brush $script:KeyNote[0] }
    $w.KeysBar.BorderBrush = Get-Brush $(if ($shared) { 'Gold' } else { 'Line' })
}
