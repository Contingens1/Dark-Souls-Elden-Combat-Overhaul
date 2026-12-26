# Setup.ps1 -SelfTest: builds the window without showing it and works it like a user would. Changes no file.
function Assert-Self([bool]$ok, [string]$what) { if (-not $ok) { throw "SelfTest: $what" } }
function Invoke-Click($control) {
    if ($control -is [Windows.Controls.Primitives.ToggleButton]) { $control.IsChecked = if ($control -is [Windows.Controls.RadioButton]) { $true } else { -not $control.IsChecked } }
    $control.RaiseEvent((New-Object Windows.RoutedEventArgs([Windows.Controls.Primitives.ButtonBase]::ClickEvent)))
}
function Invoke-SelfTest([string]$me2) {
    $before = [IO.File]::ReadAllText($IniPath)
    foreach ($l in 'pl', 'en') { foreach ($e in $script:Texts.PSObject.Properties) { if ($e.Name -ne '_comment') { Assert-Self ([bool]$e.Value.$l) "text $($e.Name) has no $l version" } } }
    foreach ($o in @($script:Catalog.options) + @($script:Catalog.presets)) { foreach ($l in 'pl', 'en') { Assert-Self ([bool]$o.title.$l -and [bool]$o.text.$l) "$($o.id) has no $l text" } }
    foreach ($id in $script:Layers.content) { Assert-Self (@($script:Catalog.options | Where-Object { $_.id -eq $id -and $_.kind -eq 'content' }).Count -eq 1) "the package has files of '$id', but options.json does not list it" }
    $win = New-LauncherWindow
    $w = $script:W
    foreach ($lang in $w.LangEn, $w.LangPl) {
        Invoke-Click $lang
        Assert-Self ($w.BtnPlay.Content -eq $script:Texts.btn_play.($script:Lang)) 'language button'
        Assert-Self ($w.Cards.Children.Count -eq @(Get-Presets).Count) 'preset cards'
        Assert-Self ($script:Switches.Count -eq @(Get-Options | Where-Object { $_.kind -ne 'always' }).Count) 'option switches'
        foreach ($c in @($w.Cards.Children)) {
            $id = [string]$c.Tag
            Invoke-Click $c
            Assert-Self (-not (Get-Differences $script:State $id).Count -and $w.CustomBar.Visibility -eq 'Collapsed' -and $c.IsChecked) "preset $id"
            foreach ($o in Get-Options) {   # every switch: the choice becomes the user's own, one click goes back
                if ($o.kind -eq 'always' -or -not $script:Switches[[string]$o.id].IsEnabled) { continue }
                Invoke-Click $script:Switches[[string]$o.id]
                Assert-Self ($w.CustomBar.Visibility -eq 'Visible' -and -not $c.IsChecked) "preset $id + $($o.id): still shown as the preset"
                Invoke-Click $w.BtnBack
                Assert-Self ($w.CustomBar.Visibility -eq 'Collapsed' -and $c.IsChecked) "preset $id + $($o.id): the way back"
            }
        }
    }
    Invoke-Click $w.Fold
    Assert-Self ($w.OptionsPanel.Visibility -eq 'Visible') 'the option list does not fold out'
    foreach ($p in @(if ($script:CatMods) { 'Catalog' }) + @('Mods', 'Settings', 'Play')) { Invoke-Click $w["Nav$p"]; Assert-Self ($w["Page$p"].Visibility -eq 'Visible') "page $p" }
    Add-ExtraMod (Join-Path $PackageDir 'files\movement')
    Assert-Self ($w.ModsList.Items.Count -eq @(Get-ExtraMods).Count) 'the folder of this mod was accepted as another mod'
    $w.Me2Path.Text = $me2
    $t = Test-ModEngine2 $me2
    Assert-Self ($w.BtnPlay.IsEnabled -eq ($t.Ok -and -not $script:PkgError)) 'the play button and Mod Engine 2'
    Assert-Self ([IO.File]::ReadAllText($IniPath) -eq $before) 'the ini was changed'
    Write-Host "SelfTest OK: presets=$($w.Cards.Children.Count) options=$($script:Switches.Count) languages=2 play_enabled=$($w.BtnPlay.IsEnabled) status=$($w.Me2Status.Text)"
    $win.Close()
}
