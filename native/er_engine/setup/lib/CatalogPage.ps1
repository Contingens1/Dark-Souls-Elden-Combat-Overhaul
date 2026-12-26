# Page "Graphics mods" of the launcher window (hooks at the end of Window.ps1). One card per mod of mods_catalog.json: open its
# page on Nexus Mods, add the archive found in Downloads (or a file / folder the player points at), remove it again.
. (Join-Path $SetupDir 'lib\ModCatalog.ps1')
$script:CatMods = @(Get-ModCatalog)
$script:CatBusy = ''       # id of the mod that is being unpacked
$script:CatNote = @{}      # id -> @(brush, text): the result of the last step

function Add-CatalogPage {
    if (-not $script:CatMods.Count) { return }
    $w = $script:W
    $w.NavCatalog.Visibility = 'Visible'
    $script:CatPanel = New-Object Windows.Controls.StackPanel
    $script:CatPanel.Margin = '0,0,14,10'
    $sv = New-Object Windows.Controls.ScrollViewer
    $sv.VerticalScrollBarVisibility = 'Auto'; $sv.Focusable = $false; $sv.Content = $script:CatPanel
    $w.PageCatalog.Children.Clear()
    [void]$w.PageCatalog.Children.Add($sv)
    # Back from the browser with a finished download: the card finds it by itself.
    $w.Window.Add_Activated({ if ($script:W.PageCatalog.Visibility -eq 'Visible') { Update-CatalogPage } })
    $w.NavCatalog.Add_Click({ Update-CatalogPage })
}

function New-CatButton([string]$text, [string]$id, [scriptblock]$click, [bool]$link = $false) {
    $b = New-Object Windows.Controls.Button
    if ($link) { $b.Style = $script:W.Window.Resources['LinkButton'] }
    $b.Content = $text; $b.Tag = $id; $b.Margin = '0,0,10,0'; $b.VerticalAlignment = 'Center'
    $b.IsEnabled = -not $script:CatBusy
    $b.Add_Click($click)
    return $b
}

function Get-CatItems([string]$id) {   # lines of the list of other mods that belong to this mod
    return @(@($script:W.ModsList.Items) | Where-Object { $e = Find-CatalogEntry $script:CatMods ([string]$_); $e -and $e.id -eq $id })
}

function Update-CatalogPage {
    if (-not $script:CatMods.Count) { return }
    $w = $script:W; $panel = $script:CatPanel
    $w.NavCatalog.Content = T 'nav_catalog'
    $panel.Children.Clear()
    foreach ($x in @('H1', 'nav_catalog', '0,0,0,8'), @('Small', 'cat_intro', '0,0,0,14')) {
        $h = New-Object Windows.Controls.TextBlock
        $h.Style = $w.Window.Resources[$x[0]]; $h.Text = T $x[1]; $h.TextWrapping = 'Wrap'; $h.Margin = $x[2]
        [void]$panel.Children.Add($h)
    }
    $downloads = Get-DownloadsDir
    foreach ($m in $script:CatMods | Sort-Object { [int]$_.place }) {
        $id = [string]$m.id
        $items = @(Get-CatItems $id)
        $found = if ($items.Count) { $null } else { Find-ModArchive $m $downloads }
        $box = New-Object Windows.Controls.Border
        $box.Style = $w.Window.Resources['Box']
        $sp = New-Object Windows.Controls.StackPanel
        $box.Child = $sp
        $t = New-Text ([string]$m.name) 17 'GoldHi'; $t.FontFamily = $w.Window.Resources['Serif']
        $a = New-Text (Get-Local $m.text) 13 'Text'; $a.Margin = '0,5,0,0'; $a.LineHeight = 18
        $n = New-Text (Get-Local $m.note) 12.5 'Muted'; $n.Margin = '0,4,0,0'; $n.LineHeight = 17
        foreach ($x in $t, $a, $n) { [void]$sp.Children.Add($x) }
        # One line of state, then the buttons that make sense now.
        $brush = 'Muted'; $text = T 'cat_step1'
        if ($script:CatBusy -eq $id) { $brush = 'Gold'; $text = T 'cat_busy' }
        elseif ($items.Count) {
            $brush = 'Good'; $text = T 'cat_added'
            $dir = $items | Where-Object { $_ -notlike '*.dll' } | Select-Object -First 1
            if ($dir) { $hits = Get-ModConflicts $dir $script:State; if ($hits.Count) { $text += ' ' + (T 'cat_common' $hits.Count) } }
        } elseif ($found) { $brush = 'Gold'; $text = T 'cat_found' $found.Name }
        if ($script:CatNote[$id] -and $script:CatBusy -ne $id -and -not $items.Count) { $brush, $text = $script:CatNote[$id] }
        $s = New-Text $text 12.5 $brush; $s.Margin = '0,9,0,10'
        [void]$sp.Children.Add($s)
        $row = New-Object Windows.Controls.StackPanel
        $row.Orientation = 'Horizontal'
        if ($items.Count) {
            [void]$row.Children.Add((New-CatButton (T 'cat_remove') $id { Remove-CatalogMod ([string]$this.Tag) }))
        } else {
            if ($found) { $b = New-CatButton (T 'cat_add') $id { Add-CatalogMod ([string]$this.Tag) ([string]$this.ToolTip) }; $b.ToolTip = $found.FullName; [void]$row.Children.Add($b) }
            [void]$row.Children.Add((New-CatButton (T 'cat_open') $id { $id = [string]$this.Tag; Start-Process ([string]($script:CatMods | Where-Object { $_.id -eq $id }).url) }))
            [void]$row.Children.Add((New-CatButton (T 'cat_file') $id { $p = Select-ModFile; if ($p) { Add-CatalogMod ([string]$this.Tag) $p } } $true))
            [void]$row.Children.Add((New-CatButton (T 'cat_dir') $id { $p = Select-Folder (T 'cat_dir') ''; if ($p) { Add-CatalogMod ([string]$this.Tag) $p } } $true))
        }
        [void]$sp.Children.Add($row)
        [void]$panel.Children.Add($box)
    }
    $f = New-Text (T 'cat_foot') 12 'Muted'; $f.Margin = '2,4,0,0'; $f.LineHeight = 17
    [void]$panel.Children.Add($f)
}

function Select-ModFile {
    $dlg = New-Object Microsoft.Win32.OpenFileDialog
    $dlg.Filter = 'Nexus Mods (*.zip;*.7z;*.rar)|*.zip;*.7z;*.rar'
    $dlg.InitialDirectory = Get-DownloadsDir
    if ($dlg.ShowDialog($script:W.Window)) { return $dlg.FileName }
    return ''
}

function Add-CatalogMod([string]$id, [string]$pick) {
    $script:CatNote.Remove($id)
    if (Test-Path -LiteralPath $pick -PathType Container) { Complete-CatalogMod $id $pick; return }
    $script:CatBusy = $id
    Update-CatalogPage
    $ps = [PowerShell]::Create()
    [void]$ps.AddScript({
        param($PackageDir, $SetupDir, $Version, $ExpectedExeSha, $lang, $archive, $id)
        . (Join-Path $SetupDir 'lib\Core.ps1')
        . (Join-Path $SetupDir 'lib\ModCatalog.ps1')
        Set-Language $lang
        try { return (Expand-ModArchive $archive $id) } catch { return "!$($_.Exception.Message)" }
    })
    foreach ($a in $PackageDir, $SetupDir, $Version, $ExpectedExeSha, $script:Lang, $pick, $id) { [void]$ps.AddArgument($a) }
    $timer = New-Object Windows.Threading.DispatcherTimer
    $timer.Interval = [TimeSpan]::FromMilliseconds(200)
    $timer.Tag = @{ PS = $ps; Handle = $ps.BeginInvoke(); Id = $id }
    $timer.Add_Tick({
        $job = $this.Tag
        if (-not $job.Handle.IsCompleted) { return }
        $this.Stop()
        $res = ''; try { $res = [string](@($job.PS.EndInvoke($job.Handle)) | Select-Object -Last 1) } catch { $res = "!$($_.Exception.Message)" }
        $job.PS.Dispose()
        $script:CatBusy = ''
        if ($res -and -not $res.StartsWith('!')) { Complete-CatalogMod $job.Id $res; return }
        $script:CatNote[$job.Id] = @('Bad', $(if ($res) { T 'cat_failed' $res.Substring(1) } else { T 'cat_no_unpack' }))
        Update-CatalogPage
    })
    $timer.Start()
}

function Complete-CatalogMod([string]$id, [string]$dir) {
    $m = $script:CatMods | Where-Object { $_.id -eq $id }
    $r = Resolve-CatalogMod $m $dir
    if ($r.Ok) { Add-ExtraMod $r.Root; foreach ($d in $r.Dlls) { Add-ExtraMod $d } }
    else { $script:CatNote[$id] = @('Bad', $r.Message) }
    Update-CatalogPage
}

function Remove-CatalogMod([string]$id) {   # takes it off the list; the unpacked files stay in mods_user
    foreach ($x in @(Get-CatItems $id)) { $script:W.ModsList.Items.Remove($x) }
    $script:CatNote.Remove($id)
    Update-ModsNote
    Update-CatalogPage
}
