# The bar "jump and roll keys" on the page Play: works on made-up control settings of the game, never on the real ones.
#   powershell -NoProfile -ExecutionPolicy Bypass -File tools\launcher\test_keys.ps1 -Pkg <package>
param([string]$Pkg)
$ErrorActionPreference = 'Stop'
$work = Join-Path ([IO.Path]::GetTempPath()) ('er keys ' + [char]0x0142 + ' ' + [Guid]::NewGuid().ToString('N').Substring(0, 6))
New-Item -ItemType Directory "$work\pkg", "$work\game" | Out-Null
$n = 0
function Assert-That([bool]$ok, [string]$what) { if (-not $ok) { throw "test_keys: $what" }; $script:n++ }
$ini = "$work\game\DarkSoulsKeys.ini"; $kept = "$work\game\DarkSoulsKeys_before_launcher.ini"
# Rows in the order and form of the real file; the same rows stand again in the sections of the second keys and of the pads.
$rows = 'Move_Forward=17 Move_Shift=56 Camera_Lockon=16 Equip_ChangeRightWep=268+42 Action_RightAction=256 Action_RightSubAction=256+42 Action_UseGoods=19 Action_BackStep=57 Action_Jump=57 Action_Action=18 MenuCtrl_Enterv=28'
function Get-Section([string]$name, [bool]$keys) {
    $l = foreach ($r in $rows.Split(' ')) { $k, $v = $r.Split('='); $c, $m = $v.Split('+'); "ACTION_$k = $(if ($keys) { $c } elseif ($name -eq 'XINPUT') { 11 } else { 300 })"; if ($name -ne 'XINPUT') { "ACTION_${k}_mod = $(if ($keys -and $m) { $m } else { 300 })" } }
    return "[$name]`r`n" + ($l -join "`r`n") + "`r`n`r`n`r`n"
}
$default = "[META]`r`nFILE_VERSION = 18`r`n`r`n`r`n" + (Get-Section 'KEYBOARD_AND_MOUSE' $true) + (Get-Section 'KEYBOARD_AND_MOUSE_ALT' $false) + (Get-Section 'XINPUT' $false)
function Reset-File { [IO.File]::WriteAllText($ini, $default); $script:KeyNote = $null; Update-KeysBar }
function Get-Text { return [IO.File]::ReadAllText($ini) }
function Expect([int]$roll, [int]$jump) {   # the whole file: only the two rows of the first section may differ from the default (no second keys)
    $a, $b = $default.Split([string[]]@('[KEYBOARD_AND_MOUSE_ALT]'), 'None')
    return $a.Replace('BackStep = 57', "BackStep = $roll").Replace('Jump = 57', "Jump = $jump") + '[KEYBOARD_AND_MOUSE_ALT]' + $b
}
function Send-Key([string]$key) {
    $e = New-Object Windows.Input.KeyEventArgs([Windows.Input.Keyboard]::PrimaryDevice, [Windows.PresentationSource]::FromVisual($w.Window), 0, [Windows.Input.Key]$key)
    $e.RoutedEvent = [Windows.Input.Keyboard]::PreviewKeyDownEvent; $w.Window.RaiseEvent($e); return $e.Handled
}
function Send-Mouse([string]$button) {
    $e = New-Object Windows.Input.MouseButtonEventArgs([Windows.Input.Mouse]::PrimaryDevice, 0, [Windows.Input.MouseButton]$button)
    $e.RoutedEvent = [Windows.Input.Mouse]::PreviewMouseDownEvent; $w.Window.RaiseEvent($e); return $e.Handled
}
try {
    Copy-Item -LiteralPath "$Pkg\setup", "$Pkg\bin" "$work\pkg" -Recurse
    $PackageDir = "$work\pkg"; $SetupDir = "$PackageDir\setup"; $Version = '0'; $ExpectedExeSha = ''
    $script:LangChoice = 'auto'; $script:PkgError = ''
    . "$SetupDir\lib\Core.ps1"
    . "$SetupDir\lib\Window.ps1"
    . "$SetupDir\lib\SelfTest.ps1"
    $global:TestKeys = $ini; $global:TestRunning = $false
    function global:Get-GameKeysPath { return $global:TestKeys }
    function global:Test-GameRunning { return $global:TestRunning }
    Set-Language 'pl'
    $win = New-LauncherWindow; $w = $script:W
    $win.WindowStartupLocation = 'Manual'; $win.Left = -5000; $win.Top = -5000; $win.ShowInTaskbar = $false; $win.ShowActivated = $false
    $win.Show()

    # no file yet: the text says what to do, nothing can be set
    Assert-That ($w.KeysBar.Visibility -eq 'Visible' -and $w.KeysText.Text -eq (T 'keys_no_file') -and -not $w.BtnKey_roll.IsEnabled -and $w.KeysQuick.Visibility -eq 'Collapsed') 'without the file of the game'
    [IO.File]::WriteAllText($ini, "[KEYBOARD_AND_MOUSE]`r`nrubbish"); Update-KeysBar
    Assert-That ($w.KeysText.Text -eq (T 'keys_no_file')) 'a file without the rows'

    foreach ($lang in 'en', 'pl') {
        Set-Language $lang; Remove-Item -LiteralPath $kept -ErrorAction SilentlyContinue; Reset-File
        Assert-That ($w.KeysTitle.Text -eq (T 'keys_shared_title') -and $w.KeysQuick.Visibility -eq 'Visible' -and $w.BtnKey_jump.Content -eq (T 'keys_jump' (Get-KeyName 57))) "$lang the default of the game"
        Invoke-Click $w.BtnQuickMouse
        Assert-That ((Get-Text) -ceq (Expect 260 57)) "$lang quick choice, side button"
        Assert-That ([IO.File]::ReadAllText($kept) -ceq $default) "$lang the first keys were not kept"
        Assert-That ($w.KeysTitle.Text -eq (T 'keys_ok_title' (Get-KeyName 57)) -and $w.KeysQuick.Visibility -eq 'Collapsed' -and $w.KeysNote.Text -eq (T 'keys_saved')) "$lang separate keys"
        Invoke-Click $w.BtnQuickCtrl
        Assert-That ((Get-Text) -ceq (Expect 29 57) -and [IO.File]::ReadAllText($kept) -ceq $default) "$lang quick choice, Ctrl"
    }

    # pressing a key or a mouse button
    foreach ($c in @('C', 46), @('Tab', 15), @('RightCtrl', 157), @('Insert', 210), @('Up', 200), @('NumPad8', 72), @('Space', 57), @('OemSemicolon', 39), @('CapsLock', 58)) {
        Reset-File; Invoke-Click $w.BtnKey_roll
        Assert-That ($w.BtnKey_roll.Content -eq (T 'keys_wait')) "$($c[0]): the window does not wait"
        Assert-That ((Send-Key $c[0]) -and (Get-Text) -ceq (Expect $c[1] 57)) "$($c[0]) -> $($c[1])"
        Assert-That (-not $script:KeyWait -and $w.BtnKey_roll.Content -eq (T 'keys_roll' (Get-KeyName $c[1]))) "$($c[0]): shown as $($w.BtnKey_roll.Content)"
    }
    foreach ($c in @('Middle', 258), @('XButton1', 259), @('XButton2', 260)) {
        Reset-File; Invoke-Click $w.BtnKey_jump
        Assert-That ((Send-Mouse $c[0]) -and (Get-Text) -ceq (Expect 57 $c[1])) "$($c[0]) -> $($c[1])"
    }
    # ways out: Esc, a click, keys that cannot be used, no waiting at all
    Reset-File
    Invoke-Click $w.BtnKey_roll; Assert-That ((Send-Key 'Escape') -and -not $script:KeyWait -and (Get-Text) -ceq $default) 'Esc'
    Invoke-Click $w.BtnKey_roll; Assert-That (-not (Send-Mouse 'Left') -and -not $script:KeyWait -and (Get-Text) -ceq $default) 'left click'
    foreach ($k in 'F8', 'LWin', 'VolumeUp') { Invoke-Click $w.BtnKey_roll; [void](Send-Key $k); Assert-That ($w.KeysNote.Text -eq (T 'keys_refused') -and (Get-Text) -ceq $default) "$k was accepted" }
    Assert-That (-not (Send-Key 'C') -and -not (Send-Mouse 'XButton1') -and (Get-Text) -ceq $default) 'a key was taken without a click'
    # a key the game uses for something else: saved, with a warning; a modifier counts too, the menus of the game do not
    foreach ($c in @(18, 'Action'), @(19, 'UseGoods'), @(56, 'Shift'), @(42, 'ChangeRightWep')) {
        Reset-File; Set-GameKey 'roll' $c[0]
        Assert-That ((Get-Text) -ceq (Expect $c[0] 57) -and $w.KeysNote.Text.Contains((Get-Local $script:Texts."key_$($c[1])"))) "no warning for $($c[0]): $($w.KeysNote.Text)"
    }
    Reset-File; Set-GameKey 'roll' 28; Assert-That ($w.KeysNote.Text -eq (T 'keys_saved')) 'a key of the menus is no clash'
    # second keys of the game (its other column): both count, a new key replaces both
    function Set-Second([string]$row, [int]$code) { $a, $b = (Get-Text).Split([string[]]@('[KEYBOARD_AND_MOUSE_ALT]'), 'None'); [IO.File]::WriteAllText($ini, $a + '[KEYBOARD_AND_MOUSE_ALT]' + (New-Object regex "ACTION_$row = \d+").Replace($b, "ACTION_$row = $code", 1)); Update-KeysBar }
    Reset-File; Set-Second 'Action_BackStep' 260
    Assert-That ($w.KeysTitle.Text -eq (T 'keys_shared_title') -and $w.BtnKey_roll.Content -eq (T 'keys_roll' "$(Get-KeyName 57) / $(Get-KeyName 260)")) "second key of the roll: $($w.BtnKey_roll.Content)"
    Set-GameKey 'roll' 260
    Assert-That ($w.KeysTitle.Text -eq (T 'keys_ok_title' (Get-KeyName 57)) -and $w.BtnKey_roll.Content -eq (T 'keys_roll' (Get-KeyName 260))) 'the new key did not replace both'
    Assert-That ((Get-Text) -ceq (Expect 260 57)) 'second key: the rest of the file changed'
    Set-Second 'Action_BackStep' 57; Assert-That ($w.KeysTitle.Text -eq (T 'keys_shared_title')) 'the roll has the key of the jump in the second column'
    Reset-File; [IO.File]::WriteAllText($ini, $default.Replace('Action_Jump = 57', 'Action_Jump = 300')); Update-KeysBar
    Assert-That ($w.KeysTitle.Text -eq (T 'keys_shared_title') -and $w.KeysText.Text -eq (T 'keys_no_jump') -and $w.BtnKey_jump.Content -eq (T 'keys_jump' (T 'keys_none'))) 'no key for the jump'
    # the game is running, the file cannot be written
    Reset-File; $global:TestRunning = $true
    Invoke-Click $w.BtnKey_roll; Assert-That (-not $script:KeyWait -and $w.KeysNote.Text -eq (T 'keys_running')) 'running game, button'
    Invoke-Click $w.BtnQuickCtrl; Assert-That ((Get-Text) -ceq $default) 'running game, quick choice'
    $global:TestRunning = $false
    (Get-Item -LiteralPath $ini).IsReadOnly = $true
    Set-GameKey 'roll' 29; Assert-That ((Get-Text) -ceq $default -and $script:KeyNote[0] -eq 'Bad') 'write-protected file'
    (Get-Item -LiteralPath $ini).IsReadOnly = $false
    # without the option "jump" the bar has nothing to say
    $script:State['jump'] = $false; Update-View; Assert-That ($w.KeysBar.Visibility -eq 'Collapsed') 'bar without the jump'
    $win.Close()
    "test_keys OK: $n checks"
} finally { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue }
