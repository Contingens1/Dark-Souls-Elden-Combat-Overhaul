# Draws the launcher window of a package into PNG files, so that its look can be judged without installing anything.
#   powershell -NoProfile -ExecutionPolicy Bypass -File tools\launcher\render_preview.ps1 -Pkg <package> -Out <folder>
#       [-Looks ember,lordran,abyss] [-Langs pl,en] [-Scales 100,150] [-Views play,options,custom,keys,keyswait,mods,catalog,catalogadd,settings,nome2]
# The window is opened off the screen; the package is not changed. A scale draws the same layout with that many pixels, as
# Windows does; -Width / -Height give the window size in units of 1/96 inch (a 1920 x 1080 screen at 150 % has 1280 x 680 free).
param([string]$Pkg, [string]$Out, [string]$Looks = 'ember', [string]$Langs = 'pl', [string]$Scales = '100', [string]$Views = 'play', [int]$Width = 0, [int]$Height = 0, [string]$ShownMe2 = 'C:\ModEngine2')
$ErrorActionPreference = 'Stop'
# Parameter names must not be those of variables in Window.ps1 ($Themes, $Me2): a typed parameter would turn them into text.
$PackageDir = (Resolve-Path -LiteralPath $Pkg).ProviderPath
$SetupDir = Join-Path $PackageDir 'setup'
$Version = ([regex]::Match([IO.File]::ReadAllText((Join-Path $SetupDir 'Setup.ps1')), "Version = '([^']+)'")).Groups[1].Value
$ExpectedExeSha = ''
$script:LangChoice = 'auto'; $script:PkgError = ''
. (Join-Path $SetupDir 'lib\Core.ps1')
. (Join-Path $SetupDir 'lib\Window.ps1')
# Made-up control settings of the game: the look must not depend on this computer. keys = separate keys, keyswait = waits for a key.
function global:Get-GameKeysPath { return Join-Path ([IO.Path]::GetTempPath()) 'er_keys_preview.ini' }
function Set-PreviewKeys([int]$roll) { [IO.File]::WriteAllText((Get-GameKeysPath), "[KEYBOARD_AND_MOUSE]`r`nACTION_Action_BackStep = $roll`r`nACTION_Action_BackStep_mod = 300`r`nACTION_Action_Jump = 57`r`nACTION_Action_Jump_mod = 300`r`n") }
Set-PreviewKeys 57
New-Item -ItemType Directory -Force $Out | Out-Null

function Invoke-Layout($win) {
    $win.UpdateLayout()
    $win.Dispatcher.Invoke([Action] {}, [Windows.Threading.DispatcherPriority]::ApplicationIdle)
}
function Save-View($win, [string]$file, [int]$scale) {
    Invoke-Layout $win
    $root = $script:W.Root
    $k = $scale / 100
    $bmp = New-Object Windows.Media.Imaging.RenderTargetBitmap([int]($root.ActualWidth * $k), [int]($root.ActualHeight * $k), (96 * $k), (96 * $k), [Windows.Media.PixelFormats]::Pbgra32)
    $bmp.Render($root)
    $enc = New-Object Windows.Media.Imaging.PngBitmapEncoder
    $enc.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($bmp))
    $fs = [IO.File]::Create($file)
    try { $enc.Save($fs) } finally { $fs.Dispose() }
    Write-Host $file
}
foreach ($theme in $Looks.Split(',')) {
    foreach ($lang in $Langs.Split(',')) {
        Set-Language $lang
        $script:Game = 'ok'
        $win = New-LauncherWindow $theme
        $w = $script:W
        if ($Width) { $win.Width = $Width }; if ($Height) { $win.Height = $Height }
        $win.WindowStartupLocation = 'Manual'; $win.Left = -5000; $win.Top = -5000; $win.ShowInTaskbar = $false; $win.ShowActivated = $false
        $win.Show()
        foreach ($view in $Views.Split(',')) {
            Set-PreviewKeys 57; $script:KeyWait = ''; $script:KeyNote = $null
            Set-Page 'Play'; Select-Preset 'Normal'; $w.Fold.IsChecked = $false; $w.OptionsPanel.Visibility = 'Collapsed'; $w.PagePlay.ScrollToTop()
            $w.ModsList.Items.Clear()
            # A status line without the paths of this computer: as if Mod Engine 2 were found.
            $good = { $script:Me2 = [pscustomobject]@{ Ok = $true; Dsr = $true; Path = $ShownMe2; Message = (T 'me2_ok' $ShownMe2) } }
            $w.Me2Path.Text = if ($view -eq 'nome2') { '' } else { $ShownMe2 }
            if ($view -ne 'nome2') {
                & $good
                $w.Me2Status.Text = T 'me2_ok' $ShownMe2; $w.Me2Status.Foreground = Get-Brush 'Good'; $w.DotMe2.Fill = Get-Brush 'Good'
                $w.LineMe2.Text = T 'line_me2_ok'; $w.BtnFixMe2.Visibility = 'Collapsed'
                foreach ($b in 'BtnPlay', 'BtnSave', 'BtnLogs', 'BtnCoop') { $w[$b].IsEnabled = $true }
            }
            switch -Wildcard ($view) {
                'options*' {
                    $w.Fold.IsChecked = $true; $w.OptionsPanel.Visibility = 'Visible'
                    Invoke-Layout $win
                    $n = [int]("0" + $view.Substring(7))
                    $w.PagePlay.ScrollToVerticalOffset($(if ($n) { $n * ($w.PagePlay.ViewportHeight - 40) } else { 150 }))
                }
                'custom' { $script:State['gwyn'] = $false; $script:State['estus'] = $false; $script:State['wallclip'] = $true; Update-View }
                'mods' {
                    Set-Page 'Mods'
                    foreach ($i in 'D:\Mods\Shader Overhaul', 'D:\Mods\Shader Overhaul\dsr-lighting.dll', 'D:\Mods\Classic Armor Pack') { [void]$w.ModsList.Items.Add($i) }
                    Update-ModsNote
                }
                'catalog*' {   # catalog = nothing downloaded yet; catalogadd = one archive in Downloads, one mod added (made-up files in a temp folder)
                    $fake = Join-Path ([IO.Path]::GetTempPath()) 'er_catalog_preview'
                    if (Test-Path -LiteralPath $fake) { Remove-Item -LiteralPath $fake -Recurse -Force }
                    New-Item -ItemType Directory -Force "$fake\dl", "$fake\vo\param\DrawParam" | Out-Null
                    function global:Get-DownloadsDir { return Join-Path ([IO.Path]::GetTempPath()) 'er_catalog_preview\dl' }
                    if ($view -eq 'catalogadd') {
                        [IO.File]::WriteAllText("$fake\dl\DSR Shader Overhaul-652-0-2-2-1712345678.zip", 'x')
                        [IO.File]::WriteAllText("$fake\vo\param\DrawParam\a10_DrawParam.parambnd.dcx", 'x')
                        [void]$w.ModsList.Items.Add("$fake\vo")
                    }
                    Set-Page 'Catalog'; Update-CatalogPage
                }
                'keys' { Set-PreviewKeys 260; $script:KeyNote = @('Good', (T 'keys_saved')); Update-KeysBar }
                'keyswait' { $script:KeyWait = 'roll'; Update-KeysBar }
                'settings' { Set-Page 'Settings' }
            }
            foreach ($s in $Scales.Split(',')) { Save-View $win (Join-Path $Out "${view}_${lang}_${theme}_$s.png") ([int]$s) }
        }
        $win.Close()
    }
}
