# Page "Graphics mods": made-up archives of every mod of mods_catalog.json go the way a player's download goes.
#   powershell -NoProfile -ExecutionPolicy Bypass -File tools\launcher\test_catalog.ps1 -Pkg <package>
# Works on the package's own scripts in a copy of its folders setup and bin (files stays empty); no game, no network.
param([string]$Pkg)
$ErrorActionPreference = 'Stop'
$work = Join-Path ([IO.Path]::GetTempPath()) ('er catalog ' + [char]0x0142 + ' ' + [Guid]::NewGuid().ToString('N').Substring(0, 6))
New-Item -ItemType Directory "$work\pkg", "$work\dl", "$work\src" | Out-Null
$tar = Join-Path $env:SystemRoot 'System32\tar.exe'
$n = 0
function Assert-That([bool]$ok, [string]$what) { if (-not $ok) { throw "test_catalog: $what" }; $script:n++ }
function Wait-Idle([int]$ms = 20000) {
    $end = [DateTime]::Now.AddMilliseconds($ms)
    do { $script:W.Window.Dispatcher.Invoke([Action] {}, [Windows.Threading.DispatcherPriority]::ApplicationIdle); Start-Sleep -Milliseconds 30 } while ($script:CatBusy -and [DateTime]::Now -lt $end)
    Assert-That (-not $script:CatBusy) 'unpacking did not end'
}
try {
    Copy-Item -LiteralPath "$Pkg\setup", "$Pkg\bin" "$work\pkg" -Recurse
    $PackageDir = "$work\pkg"; $SetupDir = "$PackageDir\setup"; $Version = '0'; $ExpectedExeSha = ''
    $script:LangChoice = 'auto'; $script:PkgError = ''
    . "$SetupDir\lib\Core.ps1"
    . "$SetupDir\lib\Window.ps1"
    function global:Get-DownloadsDir { return $global:TestDownloads }
    $global:TestDownloads = "$work\dl"
    foreach ($lang in 'pl', 'en') {
        Set-Language $lang
        $win = New-LauncherWindow; $w = $script:W
        Assert-That ($w.NavCatalog.Visibility -eq 'Visible' -and $script:CatPanel.Children.Count -eq $script:CatMods.Count + 3) "$lang page"
    }
    foreach ($m in $script:CatMods) {
        $id = [string]$m.id
        $src = "$work\src\$id\Some folder\inner"
        foreach ($f in @([string]$m.marker) + @($m.dlls)) { New-Item -ItemType Directory -Force (Split-Path -Parent "$src\$f") | Out-Null; [IO.File]::WriteAllText("$src\$f".Replace('/', '\'), $id) }
        Assert-That (-not (Find-ModArchive $m "$work\dl")) "$id found before the download"
        [IO.File]::WriteAllText("$work\dl\$($m.name)-$($m.nexus_id)-1-0-1712345678.zip.crdownload", '')   # a download that still runs
        Assert-That (-not (Find-ModArchive $m "$work\dl")) "$id a running download was taken"
        foreach ($ext in 'zip', '7z') {
            $a = "$work\dl\$($m.name)-$($m.nexus_id)-1-0-1712345678.$ext"
            & $tar -a -c -f (Join-Path (Get-PlainPath "$work\dl") (Split-Path -Leaf $a)) -C (Get-PlainPath "$work\src\$id") 'Some folder'
            Assert-That ($LASTEXITCODE -eq 0 -and (Find-ModArchive $m "$work\dl").FullName -eq $a) "$id.$ext not found in Downloads"
            Add-CatalogMod $id $a; Wait-Idle
            $items = @(Get-CatItems $id)
            Assert-That ($items.Count -eq 1 + @($m.dlls).Count -and -not $script:CatNote[$id]) "$id.$ext was not added: $($script:CatNote[$id])"
            Assert-That ($items[0] -eq "$work\pkg\mods_user\$id\Some folder\inner") "$id.$ext wrong folder $($items[0])"
            Save-Choices $script:State $script:Preset ([ordered]@{ 'Launcher|ExtraMods' = (@($w.ModsList.Items) -join '|') })
            Assert-That (@(Get-ExtraMods | Where-Object { $_ -like "*mods_user\$id*" }).Count -eq $items.Count) "$id.$ext not in the ini"
            Remove-CatalogMod $id
            Assert-That (-not @(Get-CatItems $id).Count) "$id.$ext was not taken off"
            Remove-Item -LiteralPath $a
        }
        Add-CatalogMod $id "$work\src\$id"   # an unpacked folder
        Assert-That (@(Get-CatItems $id).Count -eq 1 + @($m.dlls).Count) "$id unpacked folder"
        Remove-CatalogMod $id
    }
    # wrong and broken files leave a message and nothing on the list
    $first = $script:CatMods[0]
    New-Item -ItemType Directory "$work\src\empty" | Out-Null
    Add-CatalogMod $first.id "$work\src\empty"
    Assert-That ($script:CatNote[[string]$first.id] -and -not $w.ModsList.Items.Count) 'a wrong folder was accepted'
    [IO.File]::WriteAllText("$work\dl\broken.7z", 'not an archive')
    Add-CatalogMod $first.id "$work\dl\broken.7z"; Wait-Idle
    Assert-That ($script:CatNote[[string]$first.id] -and -not $w.ModsList.Items.Count -and -not (Test-Path -LiteralPath "$work\pkg\mods_user\$($first.id).new")) 'a broken archive was accepted'
    "test_catalog OK: $n checks, $($script:CatMods.Count) mods, zip + 7z + folder"
} finally { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue }
