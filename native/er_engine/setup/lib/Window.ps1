# The launcher window (WPF, part of Windows). Dot-sourced by Setup.ps1 after Core.ps1. ASCII only, texts are in texts.json.
# New-LauncherWindow builds it (nothing is shown), Show-LauncherWindow runs it.

Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase, System.Xaml, System.Windows.Forms
. (Join-Path $SetupDir 'lib\GameKeys.ps1')

# Colours of the window: key in Window.xaml -> colour. 'ember' is what the XAML holds.
$script:Themes = [ordered]@{
    ember  = @{}
    lordran = @{ Bg = '#17130D'; Side = '#110E09'; Panel = '#201A12'; PanelHi = '#2C2418'; Line = '#4A3D28'; Text = '#F0E8D6'; Muted = '#B5A88C'
                 Gold = '#D2AE63'; GoldHi = '#F2D795'; Accent = '#A67C32'; AccentHi = '#C0933F'; AccentText = '#171007'; Glow = '#D79A35' }
    abyss  = @{ Bg = '#0F1217'; Side = '#0B0D11'; Panel = '#171C24'; PanelHi = '#212936'; Line = '#323D4D'; Text = '#E3E8F0'; Muted = '#97A3B5'
                Gold = '#9FB4CF'; GoldHi = '#D3E0F0'; Accent = '#3A5677'; AccentHi = '#4A6C94'; AccentText = '#F2F7FF'; Glow = '#5B7FB8' }
}

# Line drawings of the preset cards (40 x 40).
$script:Icons = @{
    flame  = 'M20,3 C23,12 33,17 32,27 C31,34 26,37 20,37 C14,37 8,34 8,26 C8,19 13,17 14,11 C17,13 18,16 18,18 C21,14 21,8 20,3 Z M20,24 C22,28 25,29 24.5,32 C24,35 22,37 20,37 C17.5,37 15.5,35 15.5,32 C15.5,29 19,28 20,24 Z'
    shield = 'M20,4 L33,9 L33,19 C33,28 27,33 20,37 C13,33 7,28 7,19 L7,9 Z M20,10 L20,30 M13,17 L27,17'
    crown  = 'M6,31 L6,12 L13,20 L20,7 L27,20 L34,12 L34,31 Z M6,35 L34,35'
    roll   = 'M22,7 A3.4,3.4 0 1 1 28.8,7 A3.4,3.4 0 1 1 22,7 Z M22,13 L16.5,23 L24,27.5 L22.5,36 M16.5,23 L13,30 L5,30.5 M22,13 L29,18 L34,15 M22,13 L14,13.5 L10.5,19 M2,14 L7,14 M1,20 L5,20'
}

$script:W = @{}          # named elements of the window
$script:State = $null    # option id -> on / off, as shown
$script:Preset = ''      # the preset the choice is based on
$script:Dirty = $false
$script:Switches = @{}
$script:Search = $null

function Get-Brush([string]$key) { return $script:W.Window.Resources[$key] }

function New-LauncherWindow([string]$theme = 'ember') {
    $text = [IO.File]::ReadAllText((Join-Path $SetupDir 'lib\Window.xaml'), [Text.Encoding]::UTF8)
    $colors = $script:Themes[$theme]
    foreach ($k in $colors.Keys) { $text = [regex]::Replace($text, "(<SolidColorBrush x:Key=`"$k`" Color=`")#[0-9A-F]{6}", "`${1}$($colors[$k])") }
    if ($colors.Glow) { $text = $text.Replace('#C4561A', $colors.Glow).Replace('#55C4561A', '#55' + $colors.Glow.Substring(1)).Replace('#00C4561A', '#00' + $colors.Glow.Substring(1)) }
    $win = [Windows.Markup.XamlReader]::Parse($text)
    $script:W = @{ Window = $win }
    foreach ($m in [regex]::Matches($text, 'x:Name="(\w+)"')) {
        $e = $win.FindName($m.Groups[1].Value)
        if ($e) { $script:W[$m.Groups[1].Value] = $e }
    }
    $script:W.VersionText.Text = "v$Version"
    $ico = Join-Path $SetupDir 'launcher.ico'
    if (Test-Path -LiteralPath $ico) { try { $win.Icon = [Windows.Media.Imaging.BitmapFrame]::Create([Uri]$ico) } catch {} }
    $area = [Windows.SystemParameters]::WorkArea
    $win.Height = [Math]::Min($win.Height, $area.Height - 10)
    $win.Width = [Math]::Min($win.Width, $area.Width - 10)
    $win.MinHeight = [Math]::Min($win.MinHeight, $win.Height)
    $win.MinWidth = [Math]::Min($win.MinWidth, $win.Width)

    $script:PathReadable = Test-ReadablePath $PackageDir
    $script:Preset = Get-PresetId
    $script:State = Get-OptionStates
    $script:Saved = Get-StateText
    Add-WindowHandlers
    $script:W.ChkUpdate.IsChecked = (Get-IniValue 'Update' 'CheckForUpdates' '1') -ne '0'
    $script:W.ChkPanel.IsChecked = (Get-IniValue 'Debug' 'Panel' '0') -eq '1'
    $sc = Get-IniValue 'Launcher' 'Shortcut' 'window'
    $script:W.ChkShortcut.IsChecked = $sc -ne 'none'
    $script:W.ChkShortcutWindow.IsChecked = $sc -ne 'game'
    foreach ($e in Get-ExtraMods) { [void]$script:W.ModsList.Items.Add($e) }
    Add-KeysBar
    Invoke-CatalogHook 'Add-CatalogPage'
    if ($script:Lang -eq 'pl') { $script:W.LangPl.IsChecked = $true } else { $script:W.LangEn.IsChecked = $true }
    Update-Texts
    return $win
}

function Get-StateText { return ((@($script:State.Keys) | Sort-Object | ForEach-Object { "$_=$($script:State[$_])" }) -join ';') + ";$($script:Preset)" }

# --- Texts and generated parts -----------------------------------------------------------------------
function New-Text([string]$text, [double]$size = 13, [string]$brush = 'Text', [bool]$wrap = $true) {
    $t = New-Object Windows.Controls.TextBlock
    $t.Text = $text
    $t.FontSize = $size
    $t.SetResourceReference([Windows.Controls.TextBlock]::ForegroundProperty, $brush)
    if ($wrap) { $t.TextWrapping = 'Wrap' }
    return $t
}

function Update-Texts {   # every text of the window in the current language; also builds the cards and the option list
    $w = $script:W
    $map = @{ NavPlay = 'nav_play'; NavMods = 'nav_mods'; NavSettings = 'nav_settings'; BtnPlay = 'btn_play'; BtnSave = 'btn_save'; BtnFixMe2 = 'btn_fix_me2'
              BtnAddDir = 'mods_add_dir'; BtnAddDll = 'mods_add_dll'; BtnUp = 'mods_up'; BtnDown = 'mods_down'; BtnDel = 'mods_del'
              BtnBrowse = 'btn_browse'; BtnFind = 'btn_find'; BtnGetMe2 = 'btn_get_me2'; NavHelp = 'nav_help'; ChkUpdate = 'chk_update'; ChkShortcut = 'chk_shortcut'; ChkShortcutWindow = 'chk_shortcut_window'
              BtnCoop = 'btn_coop'; BtnCoopHelp = 'btn_coop_help'; ChkPanel = 'chk_panel'; BtnLogs = 'btn_logs'; BtnIni = 'btn_ini'; BtnFolder = 'btn_folder' }
    foreach ($k in $map.Keys) { $w[$k].Content = T $map[$k] }
    $map = @{ PlayTitle = 'play_title'; FoldText = 'fold'; ModsTitle = 'mods_title'; ModsIntro = 'mods_intro'; ModsEmpty = 'mods_empty'; SetTitle = 'set_title'; Me2Intro = 'me2_intro'
              StartTitle = 'start_title'; CoopTitle = 'coop_title'; CoopText = 'coop_text'; TestTitle = 'test_title'; TestText = 'test_text' }
    foreach ($k in $map.Keys) { $w[$k].Text = T $map[$k] }
    [Windows.Automation.AutomationProperties]::SetName($w.BtnMin, 'Minimize')
    [Windows.Automation.AutomationProperties]::SetName($w.BtnClose, 'Close')

    $w.Cards.Children.Clear()
    foreach ($p in Get-Presets) {
        $sp = New-Object Windows.Controls.StackPanel
        $path = New-Object Windows.Shapes.Path
        $path.Data = [Windows.Media.Geometry]::Parse($script:Icons[[string]$p.icon])
        $path.StrokeThickness = 1.7
        $path.StrokeLineJoin = 'Round'; $path.StrokeStartLineCap = 'Round'; $path.StrokeEndLineCap = 'Round'
        $path.SetResourceReference([Windows.Shapes.Shape]::StrokeProperty, 'Gold')
        $icon = New-Object Windows.Controls.Canvas
        $icon.Width = 40; $icon.Height = 40; $icon.HorizontalAlignment = 'Left'; $icon.Margin = '-3,0,0,8'
        [void]$icon.Children.Add($path)
        $title = New-Text (Get-Local $p.title) 18 'Text'
        $title.FontFamily = $w.Window.Resources['Serif']
        $body = New-Text (Get-Local $p.text) 12.5 'Muted'
        $body.LineHeight = 17.5; $body.Margin = '0,6,0,0'
        foreach ($x in $icon, $title, $body) { [void]$sp.Children.Add($x) }
        $card = New-Object Windows.Controls.RadioButton
        $card.Style = $w.Window.Resources['PresetCard']
        $card.Content = $sp; $card.Tag = [string]$p.id; $card.Margin = '6,0'; $card.MinHeight = 196
        $card.VerticalContentAlignment = 'Top'
        [Windows.Automation.AutomationProperties]::SetName($card, (Get-Local $p.title))
        $card.Add_Click({ Select-Preset ([string]$this.Tag) })
        [void]$w.Cards.Children.Add($card)
    }

    $w.OptionsPanel.Children.Clear()
    $script:Switches = @{}
    $options = @(Get-Options)
    foreach ($g in $script:Catalog.groups) {
        $mine = @($options | Where-Object { $_.group -eq $g.id })
        if (-not @($mine | Where-Object { $_.kind -ne 'always' }).Count) { continue }
        $head = New-Object Windows.Controls.DockPanel
        $head.Margin = '2,18,2,6'
        $links = New-Object Windows.Controls.StackPanel
        $links.Orientation = 'Horizontal'
        [Windows.Controls.DockPanel]::SetDock($links, 'Right')
        foreach ($v in 'on', 'off') {
            $b = New-Object Windows.Controls.Button
            $b.Style = $w.Window.Resources['LinkButton']
            $b.Content = T "all_$v"; $b.Tag = "$($g.id)|$v"; $b.Margin = '14,0,0,0'; $b.FontSize = 12
            $b.Add_Click({ $id, $v = ([string]$this.Tag).Split('|'); Set-Group $id ($v -eq 'on') })
            [void]$links.Children.Add($b)
        }
        [void]$head.Children.Add($links)
        $h = New-Text (Get-Local $g.title) 17 'GoldHi'
        $h.FontFamily = $w.Window.Resources['Serif']
        [void]$head.Children.Add($h)
        [void]$w.OptionsPanel.Children.Add($head)
        $box = New-Object Windows.Controls.Border
        $box.CornerRadius = 4; $box.BorderThickness = 1
        $box.SetResourceReference([Windows.Controls.Border]::BackgroundProperty, 'Panel')
        $box.SetResourceReference([Windows.Controls.Border]::BorderBrushProperty, 'Line')
        $list = New-Object Windows.Controls.StackPanel
        $box.Child = $list
        foreach ($o in $mine) { [void]$list.Children.Add((New-OptionRow $o ($o -ne $mine[0]))) }
        [void]$w.OptionsPanel.Children.Add($box)
    }
    Update-View
    Update-ModEngine2
    Update-GameLine
    Update-ModsNote
}

function New-OptionRow($o, [bool]$line) {
    $w = $script:W
    $texts = New-Object Windows.Controls.StackPanel
    $first = New-Object Windows.Controls.DockPanel
    if ($o.place -or $o.kind -eq 'always') {
        $place = New-Text $(if ($o.place) { [string]$o.place } else { T 'always_on' }) 12 'Muted' $false
        $place.VerticalAlignment = 'Center'; $place.Margin = '12,0,0,0'
        [Windows.Controls.DockPanel]::SetDock($place, 'Right')
        [void]$first.Children.Add($place)
    }
    $t = New-Text (Get-Local $o.title) 13.5 'Text'
    $t.FontWeight = 'SemiBold'
    [void]$first.Children.Add($t)
    [void]$texts.Children.Add($first)
    $d = New-Text (Get-Local $o.text) 12.5 'Muted'
    $d.LineHeight = 17; $d.Margin = '0,2,0,0'
    [void]$texts.Children.Add($d)
    $row = New-Object Windows.Controls.Border
    $row.Padding = '16,10,18,10'
    if ($line) {
        $row.BorderThickness = '0,1,0,0'
        $row.SetResourceReference([Windows.Controls.Border]::BorderBrushProperty, 'Line')
    }
    if ($o.kind -eq 'always') {
        $texts.Margin = '50,0,0,0'
        $row.Child = $texts
        return $row
    }
    $c = New-Object Windows.Controls.CheckBox
    $c.Style = $w.Window.Resources['Switch']
    $c.HorizontalAlignment = 'Stretch'; $c.HorizontalContentAlignment = 'Stretch'
    $c.Content = $texts; $c.Tag = [string]$o.id
    if ($o.parent) {
        $c.Margin = '32,0,0,0'
        $parent = $script:Catalog.options | Where-Object { $_.id -eq $o.parent }
        $c.ToolTip = T 'needs' (Get-Local $parent.title)
    }
    [Windows.Automation.AutomationProperties]::SetName($c, (Get-Local $o.title))
    $c.Add_Click({ $script:State[[string]$this.Tag] = [bool]$this.IsChecked; Update-View })
    $script:Switches[[string]$o.id] = $c
    $row.Child = $c
    return $row
}

# --- Choices -----------------------------------------------------------------------------------------
function Select-Preset([string]$id) {
    $script:Preset = $id
    $script:State = Get-PresetStates $id
    Update-View
}
function Set-Group([string]$group, [bool]$on) {
    $default = Get-PresetStates 'Normal'
    foreach ($o in Get-Options) {
        if ($o.group -ne $group -or $o.kind -eq 'always') { continue }
        $script:State[$o.id] = $on -and $default[$o.id]   # "all on" leaves out the extras that no preset uses
    }
    Update-View
}

function Update-View {   # controls <- $State, $Preset
    $w = $script:W
    $options = @(Get-Options | Where-Object { $_.kind -ne 'always' })
    $diff = @(Get-Differences $script:State $script:Preset)
    $name = Get-Local (Get-PresetById $script:Preset).title
    foreach ($c in $w.Cards.Children) { $c.IsChecked = (-not $diff.Count) -and $c.Tag -eq $script:Preset }
    foreach ($o in $options) {
        $c = $script:Switches[[string]$o.id]
        $c.IsChecked = [bool]$script:State[$o.id]
        $c.IsEnabled = -not $o.parent -or [bool]$script:State[[string]$o.parent]
    }
    if ($diff.Count) {
        $names = @($diff | Select-Object -First 3 | ForEach-Object {
            $id = $_
            $o = $options | Where-Object { $_.id -eq $id }
            T $(if ($script:State[$id]) { 'custom_on' } else { 'custom_off' }) (Get-Local $o.title)
        })
        if ($diff.Count -gt 3) { $names += T 'custom_more' ($diff.Count - 3) }
        $n = $diff.Count
        $form = if ($n -eq 1) { 'custom_one' } elseif ($n % 10 -ge 2 -and $n % 10 -le 4 -and ($n % 100 -lt 12 -or $n % 100 -gt 14)) { 'custom_few' } else { 'custom_many' }
        $w.CustomText.Text = T 'custom' (T $form $name $n) ($names -join ', ')
        $w.BtnBack.Content = T 'back' $name
        $w.CustomBar.Visibility = 'Visible'
    } else { $w.CustomBar.Visibility = 'Collapsed' }

    $w.Summary.Children.Clear()
    $on = 0; $all = 0
    foreach ($g in $script:Catalog.groups) {
        $mine = @($options | Where-Object { $_.group -eq $g.id })
        if (-not $mine.Count) { continue }
        $mine = @($mine | Where-Object { $_.default -ne $false -or $script:State[$_.id] })   # extras count only when they are on
        $n = @($mine | Where-Object { $script:State[$_.id] -and $script:Switches[[string]$_.id].IsEnabled }).Count
        $on += $n; $all += $mine.Count
        $chip = New-Object Windows.Controls.StackPanel
        $chip.Orientation = 'Horizontal'; $chip.Margin = '2,0,12,4'
        $dot = New-Object Windows.Shapes.Ellipse
        $dot.Width = 7; $dot.Height = 7; $dot.Margin = '0,1,8,0'; $dot.VerticalAlignment = 'Center'
        $dot.SetResourceReference([Windows.Shapes.Shape]::FillProperty, $(if ($n) { 'Gold' } else { 'Line' }))
        [void]$chip.Children.Add($dot)
        [void]$chip.Children.Add((New-Text (Get-Local $g.title) 12.5 $(if ($n) { 'Text' } else { 'Muted' }) $false))
        $c = New-Text "$n/$($mine.Count)" 12.5 'Muted' $false
        $c.Margin = '7,0,0,0'
        [void]$chip.Children.Add($c)
        [void]$w.Summary.Children.Add($chip)
    }
    $w.FoldCount.Text = T 'fold_count' $on $all
    if ($script:Saved -ne (Get-StateText)) { Set-GameLine }
    Update-ModsNote
    Update-KeysBar
    Invoke-CatalogHook 'Update-CatalogPage'
}

function Set-Page([string]$page) {
    foreach ($p in 'Play', 'Mods', 'Catalog', 'Settings') {
        $script:W["Page$p"].Visibility = if ($p -eq $page) { 'Visible' } else { 'Collapsed' }
        $script:W["Nav$p"].IsChecked = $p -eq $page
    }
}

# --- Mod Engine 2 and the game -----------------------------------------------------------------------
$script:Me2 = $null
$script:Me2Extra = ''
$script:Game = $null
function Update-ModEngine2 {
    $w = $script:W
    $script:Me2 = Test-ModEngine2 $w.Me2Path.Text
    $busy = [bool]$script:Search
    $color = if ($busy) { 'Muted' } elseif (-not $script:Me2.Ok) { 'Bad' } elseif ($script:Me2.Dsr) { 'Good' } else { 'Warn' }
    $w.Me2Status.Text = if ($busy) { T 'me2_searching' } elseif ($script:Me2Extra -eq 'none' -and -not $w.Me2Path.Text) { T 'me2_none' } else { $script:Me2.Message }
    if (-not $busy -and [int]("0$($script:Me2Extra -replace '\D')") -gt 1) { $w.Me2Status.Text += ' ' + (T 'me2_more' $script:Me2Extra) }
    $w.Me2Status.Foreground = Get-Brush $color
    $w.DotMe2.Fill = Get-Brush $color
    $w.LineMe2.Text = T $(if ($busy) { 'line_me2_search' } elseif (-not $script:Me2.Ok) { 'line_me2_none' } elseif ($script:Me2.Dsr) { 'line_me2_ok' } else { 'line_me2_warn' })
    $w.BtnFixMe2.Visibility = if (-not $busy -and -not ($script:Me2.Ok -and $script:Me2.Dsr)) { 'Visible' } else { 'Collapsed' }
    foreach ($b in 'BtnPlay', 'BtnSave', 'BtnLogs', 'BtnCoop') { $w[$b].IsEnabled = $script:Me2.Ok -and -not $script:PkgError }
    Update-GameLine
}
function Set-GameLine([string]$text = '', [string]$brush = 'Muted') {   # the second line of the bottom bar: the game or a message
    $w = $script:W
    if ($text) { $w.LineGame.Text = $text; $w.LineGame.Foreground = Get-Brush $brush; return }
    Update-GameLine
}
function Update-GameLine {
    $w = $script:W
    $w.LineGame.Foreground = Get-Brush 'Muted'
    if ($script:PkgError) { $w.LineGame.Text = $script:PkgError; $w.LineGame.Foreground = Get-Brush 'Bad'; $w.DotGame.Fill = Get-Brush 'Bad'; return }
    $moved = if (-not $script:PathReadable) { 'pkg_letters' } elseif ($script:Me2.Ok -and -not (Test-ReadablePath $script:Me2.Path)) { 'me2_letters' }
    if ($moved) { $w.LineGame.Text = T $moved; $w.LineGame.Foreground = Get-Brush 'Warn'; $w.DotGame.Fill = Get-Brush 'Warn'; return }
    if (-not $script:Game) { $w.LineGame.Text = T 'game_checking'; return }
    $w.LineGame.Text = (T "game_$($script:Game)") + ' ' + (T 'offline')
    $w.DotGame.Fill = Get-Brush $(switch ($script:Game) { 'ok' { 'Good' } 'other' { 'Warn' } default { 'Muted' } })
}

# Slow work (the search on the drives, the checksum of the game) runs in the background, so the window never freezes.
function Start-BackgroundWork([string]$what) {
    $ps = [PowerShell]::Create()
    [void]$ps.AddScript({
        param($PackageDir, $SetupDir, $Version, $ExpectedExeSha, $lang, $what)
        . (Join-Path $SetupDir 'lib\Core.ps1')
        Set-Language $lang
        if ($what -eq 'find') { return , @(Find-ModEngine2) }
        $i = Get-GameExeInfo
        if ($i.State -ne 'none') { return $i.State }
        if ($i.Message -eq (T 'game_not_found')) { return 'not_found' } elseif ($i.Message -eq (T 'game_no_steam')) { return 'no_steam' } else { return 'unknown' }
    })
    foreach ($a in $PackageDir, $SetupDir, $Version, $ExpectedExeSha, $script:Lang, $what) { [void]$ps.AddArgument($a) }
    $job = @{ What = $what; PS = $ps; Handle = $ps.BeginInvoke() }
    if ($what -eq 'find') { $script:Search = $job; Update-ModEngine2 }
    $timer = New-Object Windows.Threading.DispatcherTimer
    $timer.Interval = [TimeSpan]::FromMilliseconds(120)
    $timer.Tag = $job
    $timer.Add_Tick({
        $job = $this.Tag
        if (-not $job.Handle.IsCompleted) { return }
        $this.Stop()
        $res = @(); try { $res = @($job.PS.EndInvoke($job.Handle)) } catch {}
        $job.PS.Dispose()
        if ($job.What -eq 'find') {
            $script:Search = $null
            $found = @($res | ForEach-Object { $_ } | Where-Object { $_ })
            $script:Me2Extra = if ($found.Count) { "$($found.Count)" } else { 'none' }
            if ($found.Count) { $script:W.Me2Path.Text = [string]$found[0] }
            Update-ModEngine2
        } else {
            $script:Game = if ($res.Count) { [string]$res[0] } else { 'unknown' }
            Update-GameLine
        }
    })
    $timer.Start()
}

# --- Other mods --------------------------------------------------------------------------------------
function Update-ModsNote {
    $w = $script:W
    $w.ModsEmpty.Visibility = if ($w.ModsList.Items.Count) { 'Collapsed' } else { 'Visible' }
    $sel = [string]$w.ModsList.SelectedItem
    $brush = 'Muted'
    if (-not $sel) { $text = if ($w.ModsList.Items.Count) { T 'mods_pick' } else { '' } }
    elseif ($sel -like '*.dll') {
        if (Test-Path -LiteralPath $sel -PathType Leaf) { $text = T 'mods_dll' } else { $brush = 'Bad'; $text = T 'mods_no_file' $sel }
    } elseif (-not (Test-Path -LiteralPath $sel -PathType Container)) { $brush = 'Bad'; $text = T 'mods_no_folder' $sel }
    else {
        $hits = Get-ModConflicts $sel $script:State
        if (-not $hits.Count) { $brush = 'Good'; $text = T 'mods_clear' }
        else {
            $list = ($hits | Select-Object -First 5) -join ', '
            if ($hits.Count -gt 5) { $list += T 'mods_and_more' ($hits.Count - 5) }
            $brush = 'Warn'; $text = T 'mods_conflict' $hits.Count $list
        }
    }
    $w.ModsNote.Text = $text
    $w.ModsNote.Foreground = Get-Brush $brush
}
function Add-ExtraMod([string]$path) {
    $w = $script:W
    $full = [IO.Path]::GetFullPath($path).TrimEnd('\')
    $own = [IO.Path]::GetFullPath($PackageDir).TrimEnd('\')
    foreach ($o in @($own) + @('bin', 'files', 'setup', 'custom' | ForEach-Object { Join-Path $own $_ })) {
        if ($full.Equals($o, [StringComparison]::OrdinalIgnoreCase) -or ($o -ne $own -and $full.StartsWith("$o\", [StringComparison]::OrdinalIgnoreCase))) {
            $w.ModsNote.Text = T 'mods_own'; $w.ModsNote.Foreground = Get-Brush 'Bad'; return
        }
    }
    foreach ($i in $w.ModsList.Items) { if ([string]$i -eq $full) { return } }
    [void]$w.ModsList.Items.Add($full)
    $w.ModsList.SelectedIndex = $w.ModsList.Items.Count - 1
    Update-ModsNote
}
function Move-ExtraMod([int]$d) {
    $l = $script:W.ModsList
    $i = $l.SelectedIndex; $j = $i + $d
    if ($i -lt 0 -or $j -lt 0 -or $j -ge $l.Items.Count) { return }
    $item = $l.Items[$i]
    $l.Items.RemoveAt($i); $l.Items.Insert($j, $item); $l.SelectedIndex = $j
}

# --- Saving and starting -----------------------------------------------------------------------------
function Save-Window {   # $true when everything is written
    $w = $script:W
    $t = Test-ModEngine2 $w.Me2Path.Text
    if (-not $t.Ok) { Set-Page 'Settings'; Update-ModEngine2; return $false }
    if (-not $t.Dsr -and $script:AskedAbout -ne $t.Path) {
        if ([Windows.MessageBox]::Show($w.Window, (T 'me2_not_dsr_ask'), $ModName, 'YesNo', 'Warning') -ne 'Yes') { return $false }
        $script:AskedAbout = $t.Path
    }
    try {
        $kind = if (-not $w.ChkShortcut.IsChecked) { 'none' } elseif ($w.ChkShortcutWindow.IsChecked) { 'window' } else { 'game' }
        $was = Get-IniValue 'Launcher' 'Shortcut' 'window'
        $first = -not (Test-Path -LiteralPath $BatPath)
        Save-Choices $script:State $script:Preset ([ordered]@{
            'Launcher|ExtraMods' = (@($w.ModsList.Items) -join '|')
            'Launcher|Shortcut' = $kind
            'Launcher|Language' = $script:LangChoice
            'Update|CheckForUpdates' = $(if ($w.ChkUpdate.IsChecked) { '1' } else { '0' })
            'Debug|Panel' = $(if ($w.ChkPanel.IsChecked) { '1' } else { '0' })
        })
        Write-ModFiles $t.Path
        $script:Saved = Get-StateText
        Set-GameLine (T 'saved') 'Good'
        try { Update-Shortcut $kind $was $first } catch { Set-GameLine (T 'saved_no_shortcut' $_.Exception.Message) 'Warn' }
        return $true
    } catch {
        Set-GameLine (T 'save_failed' $_.Exception.Message) 'Bad'
        return $false
    }
}
function Start-FromWindow([string]$file) {
    if (-not (Save-Window)) { return }
    $path = Join-Path $PackageDir $file
    if (-not (Test-Path -LiteralPath $path)) { return }
    Start-Process -FilePath $path -WorkingDirectory $PackageDir
    $script:W.Window.Close()
}

# Seamless Co-op: its folder is asked for once, here; Setup-SeamlessCoop.ps1 reads it from the file (and asks itself if it is still missing).
function Save-CoopFolder([string]$dir) {   # the folder with ds1sc.dll or the one above it
    if (-not $dir) { return $false }
    if ((Split-Path -Leaf $dir) -eq 'SeamlessCoop' -and (Test-Path -LiteralPath (Join-Path $dir 'ds1sc.dll'))) { $dir = Split-Path -Parent $dir }
    if (-not (Test-Path -LiteralPath (Join-Path $dir 'SeamlessCoop\ds1sc.dll'))) { return $false }
    New-Item -ItemType Directory -Force $CustomDir | Out-Null
    [IO.File]::WriteAllText((Join-Path $CustomDir 'seamless_coop_path.txt'), $dir, $Utf8NoBom)
    return $true
}
function Start-Coop {
    $file = Join-Path $CustomDir 'seamless_coop_path.txt'
    $known = if (Test-Path -LiteralPath $file) { [IO.File]::ReadAllText($file).Trim() } else { '' }
    if (-not $known -or -not (Test-Path -LiteralPath (Join-Path $known 'SeamlessCoop\ds1sc.dll'))) {
        $picked = Select-Folder (T 'lx_coop_pick') ''
        if (-not $picked) { return }
        if (-not (Save-CoopFolder $picked)) { [void][Windows.MessageBox]::Show((T 'coop_wrong' $picked), $ModName, 'OK', 'Warning'); return }
    }
    Start-FromWindow 'setup\Launch_SeamlessCoop.bat'
}

# The manual: one page per language, opened in the browser. $part: the chapter to show (its id in the page).
function Open-Manual([string]$part) {
    $page = Join-Path $SetupDir "docs\Manual_$($script:Lang.ToUpper()).html"
    if (-not (Test-Path -LiteralPath $page)) { return }
    if ($part) {   # Windows opens the file without the chapter in the address: a small page in the temp folder leads there
        $go = ([Uri]$page).AbsoluteUri + $part
        $page = Join-Path ([IO.Path]::GetTempPath()) 'er_remake_manual.html'
        [IO.File]::WriteAllText($page, "<!DOCTYPE html><meta charset=`"utf-8`"><meta http-equiv=`"refresh`" content=`"0;url=$go`"><a href=`"$go`">ER-Inspired DSR Remake</a>", $Utf8NoBom)
    }
    Start-Process -FilePath $page
}

function Select-Folder([string]$text, [string]$start) {
    $dlg = New-Object Windows.Forms.FolderBrowserDialog
    $dlg.Description = $text
    $dlg.ShowNewFolderButton = $false
    if ($start) { $dlg.SelectedPath = $start }
    if ($dlg.ShowDialog() -eq [Windows.Forms.DialogResult]::OK) { return $dlg.SelectedPath }
    return ''
}

function Add-WindowHandlers {
    $w = $script:W
    foreach ($p in 'Play', 'Mods', 'Catalog', 'Settings') { $w["Nav$p"].Tag = $p; $w["Nav$p"].Add_Click({ Set-Page ([string]$this.Tag) }) }
    $w.BtnClose.Add_Click({ $script:W.Window.Close() })
    $w.BtnMin.Add_Click({ $script:W.Window.WindowState = 'Minimized' })
    $w.LangPl.Tag = 'pl'; $w.LangEn.Tag = 'en'
    foreach ($b in $w.LangPl, $w.LangEn) { $b.Add_Click({ $script:LangChoice = [string]$this.Tag; Set-Language $script:LangChoice; Update-Texts }) }
    $w.Fold.Add_Click({ $script:W.OptionsPanel.Visibility = if ($script:W.Fold.IsChecked) { 'Visible' } else { 'Collapsed' } })
    $w.BtnBack.Add_Click({ Select-Preset $script:Preset })
    $w.BtnSave.Add_Click({ [void](Save-Window) })
    $w.BtnPlay.Add_Click({ Start-FromWindow "Launch_$FileBase.bat" })
    $w.BtnLogs.Add_Click({ Start-FromWindow 'setup\Launch_with_logs.bat' })
    $w.BtnCoop.Add_Click({ Start-Coop })
    $w.BtnCoopHelp.Add_Click({ Open-Manual '#coop' })
    $w.NavHelp.Add_Click({ Open-Manual '' })
    $w.BtnGetMe2.Add_Click({ Start-Process -FilePath 'https://www.nexusmods.com/darksoulsremastered/mods/790' })
    $w.BtnIni.Add_Click({ Start-Process -FilePath 'notepad.exe' -ArgumentList "`"$IniPath`"" })
    $w.BtnFolder.Add_Click({ Start-Process -FilePath 'explorer.exe' -ArgumentList "`"$PackageDir`"" })
    $w.BtnFixMe2.Add_Click({ Set-Page 'Settings' })
    $w.ChkShortcut.Add_Checked({ $script:W.ChkShortcutWindow.IsEnabled = $true })
    $w.ChkShortcut.Add_Unchecked({ $script:W.ChkShortcutWindow.IsEnabled = $false })
    $w.Me2Path.Add_TextChanged({ Update-ModEngine2 })
    $w.BtnFind.Add_Click({ if (-not $script:Search) { Start-BackgroundWork 'find' } })
    $w.BtnBrowse.Add_Click({
        $picked = Select-Folder (T 'browse_me2') (Test-ModEngine2 $script:W.Me2Path.Text).Path
        if (-not $picked) { return }
        # Accept the parent of the real folder too (e.g. the unpacked archive with one subfolder inside).
        if (-not (Test-ModEngine2 $picked).Ok) {
            $inner = Get-ChildItem -LiteralPath $picked -Filter $LauncherExe -File -Recurse -Depth 2 -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($inner) { $picked = $inner.DirectoryName }
        }
        $script:Me2Extra = ''
        $script:W.Me2Path.Text = $picked
    })
    $w.ModsList.Add_SelectionChanged({ Update-ModsNote })
    $w.BtnAddDir.Add_Click({ $p = Select-Folder (T 'mods_pick_dir') ''; if ($p) { Add-ExtraMod $p } })
    $w.BtnAddDll.Add_Click({
        $dlg = New-Object Microsoft.Win32.OpenFileDialog
        $dlg.Filter = 'DLL (*.dll)|*.dll'
        $dlg.Title = T 'mods_pick_dll'
        if ($dlg.ShowDialog($script:W.Window)) { Add-ExtraMod $dlg.FileName }
    })
    $w.BtnUp.Add_Click({ Move-ExtraMod -1 })
    $w.BtnDown.Add_Click({ Move-ExtraMod 1 })
    $w.BtnDel.Add_Click({ $l = $script:W.ModsList; if ($l.SelectedIndex -ge 0) { $l.Items.RemoveAt($l.SelectedIndex) }; Update-ModsNote })
}

function Show-LauncherWindow([string]$me2Path) {
    $win = New-LauncherWindow
    # The remembered folder is used at once; the drives are searched only when there is none (or on the Search button).
    $script:W.Me2Path.Text = if ($me2Path) { $me2Path } else { Get-RememberedModEngine2 }
    $win.Add_ContentRendered({
        if ($script:PkgError) { return }
        if (-not $script:Me2.Ok) { Start-BackgroundWork 'find' }
        Start-BackgroundWork 'game'
    })
    [void]$win.ShowDialog()
}

# Place for the catalogue of graphics mods. A file lib\CatalogPage.ps1 may define
#   Add-CatalogPage     called once when the window is built: fill $script:W.PageCatalog, set the text of $script:W.NavCatalog
#                       and make it visible,
#   Update-CatalogPage  called after every change of the language or of the choice (optional).
# They can use Add-ExtraMod <path> (puts a mod folder or DLL on the list of other mods), $script:State (option -> on / off),
# $script:Preset, New-Text, Get-Brush, T and Get-Local. Without that file the page stays hidden.
$catalogPage = Join-Path $SetupDir 'lib\CatalogPage.ps1'
if (Test-Path -LiteralPath $catalogPage) { . $catalogPage }
function Invoke-CatalogHook([string]$name) { if (Get-Command $name -CommandType Function -ErrorAction SilentlyContinue) { & $name } }
